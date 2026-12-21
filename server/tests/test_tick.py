"""Ceasul livrării (ADR 0008): o funcție Lambda pornită zilnic de EventBridge Scheduler care hotărăște dacă pornește taskul de pe
claude.ai (API trigger, `POST …/routines/<id>/fire`). Cu livrarea oprită nu pornește nimic, deci nu se consumă abonamentul; cu un
lot în așteptare trimite singură amintirea, fără Claude.

Telegram, GitHub și Anthropic sunt falsuri injectate; ceasul e al testului. Secretele de aici sunt de test: niciunul nu e real.
"""
from __future__ import annotations

import logging

import pytest

from ba_server import tick as ticks
from ba_server.batch import Ctx
from ba_server.http_client import HttpError, HttpResponse
from ba_server.store import MemoryStore
from test_batch import GH_TOKEN, World, lot
from test_delivery import BOT_TOKEN, CHAT, JOB_SECRET, make_settings
from test_reminder import DAY0, Clock

FIRE_URL = "https://api.anthropic.com/v1/claude_code/routines/trig_01FAKEforTESTSonly0123/fire"
ROUTINE_TOKEN = "sk-ant-oat01-FAKE_routine_token_for_tests_only_0123456789"


class FireWorld(World):
    """Telegram și GitHub din `World`, plus endpointul „fire” al taskului."""

    def __init__(self):
        super().__init__()
        self.fires: list[dict] = []
        self.fire_status = 200
        self.fire_down = False

    def post_json(self, url, headers, payload, timeout):
        if url.startswith("https://api.anthropic.com/"):
            if self.fire_down:
                raise HttpError("URLError")
            self.fires.append({"url": url, "headers": headers, "payload": payload})
            if self.fire_status == 200:
                return HttpResponse(200, {"type": "routine_fire", "claude_code_session_id": "s1", "claude_code_session_url": "https://claude.ai/code/s1"})
            return HttpResponse(self.fire_status, {"type": "error", "error": {"message": f"nope {ROUTINE_TOKEN}"}})
        return super().post_json(url, headers, payload, timeout)


def settings(**over):
    env = {"DELIVERY_GITHUB_TOKEN": GH_TOKEN, "ROUTINE_FIRE_URL": FIRE_URL, "ROUTINE_TOKEN": ROUTINE_TOKEN}
    env.update(over)
    return make_settings(**env)


@pytest.fixture
def world():
    return FireWorld()


@pytest.fixture
def store():
    return MemoryStore()


@pytest.fixture
def clock():
    return Clock()


def run(world, store, clock, **over):
    return ticks.tick(Ctx(settings(**over), store, world, clock))


def open_batch(world, store, clock):
    """Un lot trimis azi (DAY0), prin aceeași cale ca jobul; mesajele lui se uită."""
    from ba_server import batch as batches

    batches.receive(Ctx(settings(), store, world, clock), lot()["date"], lot()["pr"], lot()["items"])
    world.tg.clear()


# -- pornirea


def test_with_delivery_on_and_nothing_pending_the_clock_fires_the_task(world, store, clock):
    out = run(world, store, clock)
    assert out == {"fired": True, "date": DAY0}
    assert len(world.fires) == 1
    call = world.fires[0]
    assert call["url"] == FIRE_URL
    assert call["headers"]["Authorization"] == f"Bearer {ROUTINE_TOKEN}"
    assert call["headers"]["anthropic-version"] == "2023-06-01"
    assert call["headers"]["anthropic-beta"] == "experimental-cc-routine-2026-04-01"
    assert call["payload"] == {}
    assert world.tg == []  # pornirea nu trimite nimic în Telegram


def test_with_delivery_off_nothing_starts_and_nothing_is_sent(world, store, clock):
    store.delivery_update({"on": False})
    assert run(world, store, clock) == {"fired": False, "reason": "delivery_off"}
    assert world.fires == [] and world.tg == []


def test_a_second_tick_the_same_day_does_not_start_a_second_run(world, store, clock):
    # EventBridge Scheduler livrează „cel puțin o dată” și reîncearcă: a doua invocare din aceeași zi nu pornește nimic.
    run(world, store, clock)
    assert run(world, store, clock) == {"fired": False, "reason": "already_today"}
    assert len(world.fires) == 1
    clock.day = "2026-12-15"
    assert run(world, store, clock)["fired"] is True
    assert len(world.fires) == 2


def test_without_the_task_configured_the_clock_does_nothing(world, store, clock):
    for over in ({"ROUTINE_FIRE_URL": None}, {"ROUTINE_TOKEN": None}, {"ROUTINE_FIRE_URL": None, "ROUTINE_TOKEN": None}):
        assert run(world, store, clock, **over) == {"fired": False, "reason": "not_configured"}
    assert world.fires == [] and world.tg == []


# -- lotul în așteptare: amintirea, fără Claude


def test_a_pending_batch_gets_the_reminder_from_the_clock_and_no_run(world, store, clock):
    open_batch(world, store, clock)
    clock.day = "2026-12-15"
    out = run(world, store, clock)
    assert out["fired"] is False and out["reason"] == "batch_pending"
    assert out["reminder"]["sent"] is True and out["reminder"]["reminders"] == 1
    assert world.fires == []
    assert [c["method"] for c in world.tg] == ["sendMessage"]


def test_the_day_the_batch_was_sent_the_clock_sends_no_reminder(world, store, clock):
    open_batch(world, store, clock)
    out = run(world, store, clock)
    assert out["reason"] == "batch_pending" and out["reminder"]["sent"] is False
    assert world.fires == [] and world.tg == []


def test_the_third_reminder_from_the_clock_stops_delivery_and_the_next_day_nothing_runs(world, store, clock):
    open_batch(world, store, clock)
    for day in ("2026-12-15", "2026-12-16", "2026-12-17"):
        clock.day = day
        run(world, store, clock)
    assert store.delivery_get()["on"] is False
    clock.day = "2026-12-18"
    assert run(world, store, clock) == {"fired": False, "reason": "delivery_off"}
    assert world.fires == []


def test_a_failed_reminder_is_reported_in_the_result_and_starts_no_run(world, store, clock):
    open_batch(world, store, clock)
    clock.day = "2026-12-15"
    world.tg_down = True
    out = run(world, store, clock)
    assert out == {"fired": False, "reason": "batch_pending", "reminder": {"ok": False, "error": "telegram_unreachable"}}
    assert world.fires == []


# -- eșecul pornirii


@pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
def test_a_refused_fire_is_told_to_alex_once_and_can_run_again_the_same_day(world, store, clock, status):
    world.fire_status = status
    out = run(world, store, clock)
    assert out == {"fired": False, "reason": "fire_failed", "error": f"fire: refused (HTTP {status})"}
    sent = [c for c in world.tg if c["method"] == "sendMessage"]
    assert len(sent) == 1 and sent[0]["payload"]["text"].startswith("⚠ Ceasul livrării")
    # ziua nu rămâne „consumată”: o reîncercare (a Scheduler-ului sau de mână) pornește rularea
    world.fire_status = 200
    assert run(world, store, clock)["fired"] is True


def test_a_paused_or_unknown_task_gets_a_hint_about_claude_ai(world, store, clock):
    world.fire_status = 400
    run(world, store, clock)
    assert "claude.ai" in world.tg[-1]["payload"]["text"]
    world.tg.clear()
    world.fire_status = 401
    run(world, store, clock)
    assert "Tokenul" in world.tg[-1]["payload"]["text"]


def test_an_unreachable_anthropic_is_a_fire_failure_too(world, store, clock):
    world.fire_down = True
    out = run(world, store, clock)
    assert out == {"fired": False, "reason": "fire_failed", "error": "fire: unreachable"}


def test_a_fire_failure_with_telegram_down_is_still_a_result_not_an_exception(world, store, clock):
    world.fire_status = 500
    world.tg_down = True
    assert run(world, store, clock)["reason"] == "fire_failed"


def test_no_secret_reaches_the_logs_or_the_result(world, store, clock, caplog):
    caplog.set_level(logging.DEBUG)
    world.fire_status = 401
    out = run(world, store, clock)
    open_batch(world, store, clock)
    clock.day = "2026-12-15"
    out2 = run(world, store, clock)
    blob = caplog.text + repr(out) + repr(out2) + repr(settings())
    for s in (ROUTINE_TOKEN, FIRE_URL, "trig_01FAKE", BOT_TOKEN, JOB_SECRET, GH_TOKEN, CHAT):
        assert s not in blob, s


# -- configurarea


def test_settings_accept_only_the_documented_fire_url_and_token_forms():
    good = settings()
    assert good.routine_fire_url == FIRE_URL and good.routine_token == ROUTINE_TOKEN
    for url in (
        "http://api.anthropic.com/v1/claude_code/routines/trig_01FAKEforTESTSonly0123/fire",
        "https://evil.example/v1/claude_code/routines/trig_01FAKEforTESTSonly0123/fire",
        "https://api.anthropic.com/v1/claude_code/routines/trig_01FAKEforTESTSonly0123",
        "https://api.anthropic.com/v1/claude_code/routines/../fire",
    ):
        assert settings(ROUTINE_FIRE_URL=url).routine_fire_url == "", url
    for tok in ("Bearer x", "sk-ant-oat01-short", "ghp_" + "a" * 36, "sk-ant-oat01-" + "a" * 30 + " b"):
        assert settings(ROUTINE_TOKEN=tok).routine_token == "", tok


def test_check_command_reports_problems_without_values():
    env = {"ROUTINE_FIRE_URL": FIRE_URL, "ROUTINE_TOKEN": ROUTINE_TOKEN}
    assert ticks.check(env) == []
    bad = ticks.check({"ROUTINE_FIRE_URL": "https://x", "ROUTINE_TOKEN": "nu"})
    assert len(bad) == 2 and not any("https://x" in p or "nu" == p for p in bad)
    assert ticks.main(["tick", "check"], env) == 0
    assert ticks.main(["tick", "check"], {"ROUTINE_FIRE_URL": FIRE_URL}) == 1
    assert ticks.main(["tick"], env) == 2


def test_the_lambda_handler_builds_everything_from_the_environment(monkeypatch, world, store, clock):
    built = {}

    def fake_ctx():
        built["ctx"] = Ctx(settings(), store, world, clock)
        return built["ctx"]

    monkeypatch.setattr(ticks, "_ctx_from_env", fake_ctx)
    assert ticks.handler({"source": "aws.scheduler"}, None) == {"fired": True, "date": DAY0}
    assert len(world.fires) == 1


def test_a_concurrent_tick_that_claims_the_day_first_wins_and_the_other_does_not_fire(world, store, clock):
    # Două invocări simultane: a doua citește ziua liberă, dar prima o ia înainte de scriere; `mutate` reia, iar a doua vede ziua luată.
    real_cas = store.doc_cas
    raced = {"done": False}

    def racing_cas(name, version, data):
        if name == "tick" and not raced["done"]:
            raced["done"] = True
            assert real_cas("tick", version, {"fired": clock()})  # cealaltă invocare câștigă
        return real_cas(name, version, data)

    store.doc_cas = racing_cas
    assert run(world, store, clock) == {"fired": False, "reason": "already_today"}
    assert world.fires == []


def test_the_tick_document_works_on_dynamodb_too(dynamo_table):
    from ba_server.dynamo import DynamoStore

    store, world, clock = DynamoStore(dynamo_table), FireWorld(), Clock()
    assert run(world, store, clock)["fired"] is True
    assert run(world, store, clock)["reason"] == "already_today"
    assert store.doc_get("tick")[1] == {"fired": DAY0}
