"""Livrarea zilnică de grile (grile-zilnice, tichetul 07): comutatorul de pe server, citit de aplicație și de job,
scris de aplicație și din Telegram. Aplicația se creează în test, Telegram e un client HTTP fals, injectat.

Secretele de aici sunt de test: niciunul nu e real.
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from ba_server.config import Settings
from ba_server.http_client import HttpError, HttpResponse, get_http
from ba_server.main import create_app
from conftest import AUTH, SECRET, ev

IOANA_SECRET = "ioana-secret-not-a-real-one-0123456789abcd"
IOANA = {"Authorization": f"Bearer {IOANA_SECRET}"}
JOB_SECRET = "delivery-secret-not-a-real-one-0123456789"
JOB = {"Authorization": f"Bearer {JOB_SECRET}"}
BOT_TOKEN = "123456789:fake-bot-token-for-tests-only-ABCDEFGH"
HOOK_SECRET = "hook-secret_for-tests-0123456789abcdef"
HOOK = {"X-Telegram-Bot-Api-Secret-Token": HOOK_SECRET}
CHAT = "424242"
ACCOUNTS = json.dumps([{"id": "ioana", "secret": IOANA_SECRET, "name": "Ioana", "address": "f", "profile": ""}])


class FakeTelegram:
    """Păstrează apelurile spre Telegram; `fail` face ca trimiterea să pice."""

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def post_json(self, url, headers, payload, timeout):
        self.calls.append({"url": url, "headers": headers, "payload": payload, "timeout": timeout})
        if self.fail:
            raise HttpError("URLError")
        return HttpResponse(200, {"ok": True, "result": {}})

    @property
    def sent(self):
        return [c["payload"]["text"] for c in self.calls if c["url"].endswith("/sendMessage")]


def make_settings(**over):
    env = {
        "APP_SECRET": SECRET,
        "ACCOUNTS": ACCOUNTS,
        "TELEGRAM_BOT_TOKEN": BOT_TOKEN,
        "TELEGRAM_WEBHOOK_SECRET": HOOK_SECRET,
        "TELEGRAM_CHAT_ID": CHAT,
        "DELIVERY_SECRET": JOB_SECRET,
    }
    env.update(over)
    return Settings.from_env({k: v for k, v in env.items() if v is not None})


@pytest.fixture
def tg():
    return FakeTelegram()


@pytest.fixture
def store():  # doar memorie: contractul pe Dynamo e în test_store_contract.py
    from ba_server.store import MemoryStore

    return MemoryStore()


@pytest.fixture
def app(store, tg):
    a = create_app(make_settings(), store)
    a.dependency_overrides[get_http] = lambda: tg
    return a


@pytest.fixture
def client(app):
    return TestClient(app)


def update(text, chat=CHAT, **extra):
    """O actualizare Telegram cu un mesaj text, cum o trimite webhook-ul."""
    return {"update_id": 1, "message": {"message_id": 7, "chat": {"id": int(chat), "type": "private"}, "from": {"id": int(chat)}, "text": text, **extra}}


# ---- GET /delivery, POST /delivery -------------------------------------------------------------------


def test_the_state_starts_on_with_no_batch_yet(client):
    assert client.get("/delivery", headers=AUTH).json() == {"on": True, "last_batch": None, "pending": None}


def test_alex_turns_delivery_off_and_on_again(client):
    r = client.post("/delivery", json={"on": False}, headers=AUTH)
    assert r.status_code == 200 and r.json() == {"on": False, "last_batch": None, "pending": None}
    assert client.get("/delivery", headers=AUTH).json()["on"] is False
    assert client.post("/delivery", json={"on": True}, headers=AUTH).json()["on"] is True
    assert client.get("/delivery", headers=AUTH).json()["on"] is True


def test_the_job_secret_reads_the_state_but_cannot_write_it(client):
    client.post("/delivery", json={"on": False}, headers=AUTH)
    assert client.get("/delivery", headers=JOB).json() == {"on": False, "last_batch": None, "pending": None}
    r = client.post("/delivery", json={"on": True}, headers=JOB)
    assert r.status_code == 403
    assert client.get("/delivery", headers=AUTH).json()["on"] is False  # neschimbat


def test_another_account_can_neither_read_nor_write(client):
    assert client.get("/delivery", headers=IOANA).status_code == 403
    assert client.post("/delivery", json={"on": False}, headers=IOANA).status_code == 403
    assert client.get("/delivery", headers=AUTH).json()["on"] is True


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": f"Basic {SECRET}"}, {"Authorization": "Bearer "}])
def test_no_secret_or_a_wrong_one_is_unauthorized(client, headers):
    assert client.get("/delivery", headers=headers).status_code == 401
    r = client.post("/delivery", json={"on": False}, headers=headers)
    assert r.status_code == 401
    assert client.get("/delivery", headers=AUTH).json()["on"] is True


def test_a_malformed_body_does_not_tell_a_stranger_anything(client):
    assert client.post("/delivery", json={"nope": 1}).status_code == 401
    assert client.post("/delivery", json={"nope": 1}, headers=AUTH).status_code == 422
    assert client.post("/delivery", json={"on": "yes"}, headers=AUTH).status_code == 422
    assert client.post("/delivery", json={"on": False, "last_batch": "2026-12-14"}, headers=AUTH).status_code == 422  # data o scrie doar jobul, prin alt tichet
    assert client.get("/delivery", headers=AUTH).json() == {"on": True, "last_batch": None, "pending": None}


def test_without_a_delivery_secret_on_the_server_no_secret_acts_as_the_job(store, tg):
    a = create_app(make_settings(DELIVERY_SECRET=None), store)
    a.dependency_overrides[get_http] = lambda: tg
    c = TestClient(a)
    assert c.get("/delivery", headers={"Authorization": "Bearer "}).status_code == 401
    assert c.get("/delivery", headers=JOB).status_code == 401
    assert c.get("/delivery", headers=AUTH).status_code == 200


def test_a_delivery_secret_that_is_too_short_or_equals_an_account_secret_is_ignored():
    assert make_settings(DELIVERY_SECRET="short").delivery_secret == ""
    assert make_settings(DELIVERY_SECRET=IOANA_SECRET).delivery_secret == ""
    assert make_settings(DELIVERY_SECRET=SECRET).delivery_secret == ""
    assert make_settings().delivery_secret == JOB_SECRET


def test_the_job_secret_does_not_open_any_other_route(client):
    assert client.get("/me", headers=JOB).status_code == 401
    assert client.get("/events", headers=JOB).status_code == 401
    assert client.post("/ai", json={"user": "x"}, headers=JOB).status_code == 401
    assert client.post("/events/purge", json={"confirm": "purge-all-events"}, headers=JOB).status_code == 401


def test_the_switch_belongs_to_alexs_partition_and_survives_his_journal_being_wiped(client):
    client.post("/events", json={"events": [ev(1)]}, headers=AUTH)
    client.post("/delivery", json={"on": False}, headers=AUTH)
    client.post("/events/purge", json={"confirm": "purge-all-events"}, headers=AUTH)
    assert client.get("/delivery", headers=AUTH).json()["on"] is False


def test_another_accounts_purge_and_events_do_not_touch_the_switch(client):
    client.post("/delivery", json={"on": False}, headers=AUTH)
    client.post("/events", json={"events": [ev(1)]}, headers=IOANA)
    client.post("/events/purge", json={"confirm": "purge-all-events"}, headers=IOANA)
    assert client.get("/delivery", headers=AUTH).json()["on"] is False


def test_secrets_never_appear_in_a_response(client):
    for r in (client.get("/delivery", headers=AUTH), client.get("/delivery", headers=JOB), client.post("/delivery", json={"on": False}, headers=AUTH), client.get("/delivery")):
        for s in (SECRET, JOB_SECRET, BOT_TOKEN, HOOK_SECRET, CHAT):
            assert s not in r.text


# ---- webhook-ul Telegram -------------------------------------------------------------------------------------


def hook(client, payload, headers=HOOK):
    return client.post("/telegram/webhook", json=payload, headers=headers)


def test_stop_command_switches_delivery_off_and_answers_in_the_chat(client, tg):
    r = hook(client, update("/opreste"))
    assert r.status_code == 200
    assert client.get("/delivery", headers=AUTH).json()["on"] is False
    (call,) = tg.calls
    assert call["url"] == f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    assert call["payload"]["chat_id"] == int(CHAT)
    assert "oprit" in call["payload"]["text"]


def test_start_command_switches_delivery_back_on(client, tg):
    client.post("/delivery", json={"on": False}, headers=AUTH)
    assert hook(client, update("/porneste")).status_code == 200
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert "pornit" in tg.sent[-1]


def test_status_command_reports_the_real_state_without_changing_it(client, tg, store):
    hook(client, update("/stare"))
    assert "pornit" in tg.sent[-1] and "încă niciunul" in tg.sent[-1]
    client.post("/delivery", json={"on": False}, headers=AUTH)
    store.delivery_update({"last_batch": "2026-12-14"})
    hook(client, update("/stare"))
    assert "oprit" in tg.sent[-1] and "2026-12-14" in tg.sent[-1]
    assert client.get("/delivery", headers=AUTH).json() == {"on": False, "last_batch": "2026-12-14", "pending": None}


def test_commands_may_carry_the_bot_name_arguments_and_capitals(client, tg):
    hook(client, update("/Opreste@ba_quizz_bot acum"))
    assert client.get("/delivery", headers=AUTH).json()["on"] is False


def test_the_switch_from_the_app_and_from_telegram_is_one_state(client, tg):
    hook(client, update("/opreste"))
    assert client.get("/delivery", headers=JOB).json()["on"] is False
    client.post("/delivery", json={"on": True}, headers=AUTH)
    hook(client, update("/stare"))
    assert "pornit" in tg.sent[-1]


def test_a_wrong_or_missing_webhook_secret_is_refused_without_any_effect(client, tg):
    for headers in ({}, {"X-Telegram-Bot-Api-Secret-Token": "wrong"}, {"X-Telegram-Bot-Api-Secret-Token": ""}, AUTH, JOB):
        assert hook(client, update("/opreste"), headers).status_code == 401
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_the_app_secret_in_the_webhook_header_is_not_enough(client, tg):
    r = hook(client, update("/opreste"), {"X-Telegram-Bot-Api-Secret-Token": SECRET})
    assert r.status_code == 401 and tg.calls == []


def test_another_chat_is_ignored_without_effect_and_without_an_answer(client, tg):
    r = hook(client, update("/opreste", chat="999"))
    assert r.status_code == 200  # 2xx: Telegram nu reîncearcă la nesfârșit un mesaj străin
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_an_update_without_a_chat_or_text_is_ignored(client, tg):
    for payload in ({}, {"update_id": 1}, {"message": {}}, {"message": {"chat": {"id": int(CHAT)}}}, {"message": {"chat": {"id": int(CHAT)}, "text": 5}},
                    {"message": {"chat": "x", "text": "/opreste"}}, {"edited_message": update("/opreste")["message"]}):
        assert hook(client, payload).status_code == 200
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_a_text_that_is_not_a_command_is_left_alone(client, tg):
    hook(client, update("opreste"))
    hook(client, update("te rog /opreste"))
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_an_unknown_command_gets_the_list_of_commands(client, tg):
    hook(client, update("/ajutor"))
    assert all(c in tg.sent[-1] for c in ("/opreste", "/porneste", "/stare"))
    assert client.get("/delivery", headers=AUTH).json()["on"] is True


def test_when_telegram_is_unreachable_the_state_still_changes_and_the_webhook_still_answers_2xx(app):
    app.dependency_overrides[get_http] = lambda: FakeTelegram(fail=True)
    c = TestClient(app)
    assert hook(c, update("/opreste")).status_code == 200
    assert c.get("/delivery", headers=AUTH).json()["on"] is False


def test_without_the_telegram_configuration_the_webhook_is_closed(store, tg):
    for missing in ("TELEGRAM_WEBHOOK_SECRET", "TELEGRAM_CHAT_ID"):
        a = create_app(make_settings(**{missing: None}), store)
        a.dependency_overrides[get_http] = lambda: tg
        c = TestClient(a)
        assert hook(c, update("/opreste")).status_code in (401, 503)
        assert c.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_without_a_bot_token_the_command_works_but_nothing_is_sent(store, tg):
    a = create_app(make_settings(TELEGRAM_BOT_TOKEN=None), store)
    a.dependency_overrides[get_http] = lambda: tg
    c = TestClient(a)
    assert hook(c, update("/opreste")).status_code == 200
    assert c.get("/delivery", headers=AUTH).json()["on"] is False
    assert tg.calls == []


def test_a_webhook_secret_with_characters_telegram_does_not_allow_is_ignored():
    # Telegram acceptă doar A-Z a-z 0-9 _ - (1–256): altceva nu se poate înregistra, deci nu se acceptă.
    assert make_settings(TELEGRAM_WEBHOOK_SECRET="has space and !! chars").telegram_webhook_secret == ""
    assert make_settings(TELEGRAM_CHAT_ID="not-a-number").telegram_chat_id == ""
    assert make_settings(TELEGRAM_CHAT_ID="-1001234567890").telegram_chat_id == "-1001234567890"
    assert make_settings().telegram_webhook_secret == HOOK_SECRET


def test_telegram_secrets_stay_out_of_the_settings_repr_and_out_of_every_response(client, tg):
    r = repr(make_settings())
    for s in (BOT_TOKEN, HOOK_SECRET, JOB_SECRET):
        assert s not in r
    for resp in (hook(client, update("/stare")), hook(client, update("/opreste"), {}), client.get("/health")):
        for s in (BOT_TOKEN, HOOK_SECRET, JOB_SECRET):
            assert s not in resp.text


def test_logs_carry_no_secret_and_no_message_text(client, tg, caplog):
    caplog.set_level("DEBUG")
    hook(client, update("/opreste"), {})
    hook(client, update("/opreste", chat="999"))
    hook(client, update("/stare"))
    app_log = "\n".join(r.getMessage() for r in caplog.records)
    for s in (BOT_TOKEN, HOOK_SECRET, JOB_SECRET, SECRET, CHAT, "/opreste"):
        assert s not in app_log


# ---- înregistrarea webhook-ului la lansare ---------------------------------------------------------------------


def test_registering_the_webhook_sends_the_url_and_the_secret_token_to_telegram():
    from ba_server.telegram import register_webhook

    tg = FakeTelegram()
    register_webhook(tg, BOT_TOKEN, "https://abc.lambda-url.eu-central-1.on.aws/", HOOK_SECRET)
    (call,) = tg.calls
    assert call["url"] == f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
    p = call["payload"]
    assert p["url"] == "https://abc.lambda-url.eu-central-1.on.aws/telegram/webhook"
    assert p["secret_token"] == HOOK_SECRET
    assert set(p["allowed_updates"]) >= {"message"}


def test_registering_fails_loudly_when_telegram_refuses_and_does_not_leak_the_token():
    from ba_server.telegram import TelegramError, register_webhook

    class Refuses(FakeTelegram):
        def post_json(self, url, headers, payload, timeout):
            return HttpResponse(401, {"ok": False, "description": f"Unauthorized {BOT_TOKEN}"})

    with pytest.raises(TelegramError) as e:
        register_webhook(Refuses(), BOT_TOKEN, "https://x.example", HOOK_SECRET)
    assert BOT_TOKEN not in str(e.value) and HOOK_SECRET not in str(e.value)
    with pytest.raises(TelegramError):
        register_webhook(FakeTelegram(fail=True), BOT_TOKEN, "https://x.example", HOOK_SECRET)
    with pytest.raises(TelegramError):
        register_webhook(FakeTelegram(), BOT_TOKEN, "http://not-https.example", HOOK_SECRET)  # Telegram cere https


def test_a_slash_followed_by_a_space_or_alone_is_not_a_command(client, tg):
    hook(client, update("/ opreste"))
    hook(client, update("/"))
    assert client.get("/delivery", headers=AUTH).json()["on"] is True
    assert tg.calls == []


def test_the_register_command_reads_the_environment_and_prints_no_secret(capsys):
    from ba_server.telegram import main

    tg = FakeTelegram()
    env = {"TELEGRAM_BOT_TOKEN": BOT_TOKEN, "TELEGRAM_WEBHOOK_SECRET": HOOK_SECRET}
    assert main(["telegram", "register", "https://abc.lambda-url.eu-central-1.on.aws"], env, tg) == 0
    out = capsys.readouterr()
    assert BOT_TOKEN not in out.out + out.err and HOOK_SECRET not in out.out + out.err
    assert tg.calls[0]["payload"]["url"].endswith("/telegram/webhook")
    assert main(["telegram", "register", "https://x.example"], {}, tg) == 1  # fără configurare: nu apelează Telegram
    assert len(tg.calls) == 1
    assert main(["telegram"], env, tg) == 2
    assert main(["telegram", "register", "http://x.example"], env, tg) == 1


def test_check_names_the_bad_variables_without_printing_their_values(capsys):
    from ba_server.telegram import check, main

    good = {"TELEGRAM_BOT_TOKEN": BOT_TOKEN, "TELEGRAM_WEBHOOK_SECRET": HOOK_SECRET, "TELEGRAM_CHAT_ID": CHAT, "DELIVERY_SECRET": JOB_SECRET, "DELIVERY_GITHUB_TOKEN": "github_pat_FAKE_for_tests_only_0123456789", "BA_SECRET": SECRET}
    assert check(good) == []
    assert main(["telegram", "check"], good) == 0
    bad = {**good, "TELEGRAM_BOT_TOKEN": "nu-e-token", "TELEGRAM_CHAT_ID": "@alex", "DELIVERY_SECRET": "short", "DELIVERY_GITHUB_TOKEN": "x y"}
    assert [p.split(":")[0] for p in check(bad)] == ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "DELIVERY_SECRET", "DELIVERY_GITHUB_TOKEN"]
    assert main(["telegram", "check"], bad) == 1
    err = capsys.readouterr().err
    assert "nu-e-token" not in err and "@alex" not in err
    assert check({**good, "DELIVERY_SECRET": SECRET})  # trei secrete diferite
    assert check({**good, "DELIVERY_SECRET": HOOK_SECRET + "x" * 20}) == []  # lungimea nu e egalitate
    assert check({**good, "TELEGRAM_WEBHOOK_SECRET": "x" * 65})  # peste MaxLength din șablon


def test_check_refuses_a_delivery_secret_that_is_an_accounts_file_secret(tmp_path, capsys):
    """DELIVERY_SECRET = secretul unui cont din .accounts.json: la runtime e doar golit (jobul ar rămâne fără acces), deci lansarea trebuie să pice."""
    from ba_server.telegram import check, main

    good = {"TELEGRAM_BOT_TOKEN": BOT_TOKEN, "TELEGRAM_WEBHOOK_SECRET": HOOK_SECRET, "TELEGRAM_CHAT_ID": CHAT, "DELIVERY_SECRET": JOB_SECRET, "DELIVERY_GITHUB_TOKEN": "github_pat_FAKE_for_tests_only_0123456789", "BA_SECRET": SECRET}
    accounts = tmp_path / "accounts.json"
    accounts.write_text(ACCOUNTS)
    env = {**good, "ACCOUNTS_FILE": str(accounts)}
    assert check(env) == []
    for name in ("DELIVERY_SECRET", "TELEGRAM_WEBHOOK_SECRET"):
        clash = {**env, name: IOANA_SECRET}
        problems = check(clash)
        assert problems and all(IOANA_SECRET not in p for p in problems)
        assert main(["telegram", "check"], clash) == 1
        assert IOANA_SECRET not in capsys.readouterr().err
    # un fișier lipsă sau stricat nu e treaba acestui pas (îl prinde `ba_server.accounts`, înaintea lui, în deploy.sh)
    assert check({**good, "ACCOUNTS_FILE": str(tmp_path / "nu-exista.json")}) == []
    accounts.write_text("nu e json")
    assert check({**good, "ACCOUNTS_FILE": str(accounts)}) == []
