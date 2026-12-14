"""Un singur lot în așteptare (grile-zilnice, tichetul 09): cât un lot n-are răspuns, jobul cere amintirea (cel mult un mesaj pe
zi, ora României); la a treia amintire serverul oprește livrarea. „Nimic de făcut” trimite mesajul și oprește livrarea.
Telegram și GitHub sunt falsuri injectate; ceasul e al testului.

Secretele de aici sunt de test: niciunul nu e real.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from ba_server.clock import ro_today
from ba_server.http_client import get_http
from ba_server.main import create_app
from ba_server.store import MemoryStore
from conftest import AUTH
from test_batch import GH_TOKEN, PR, World, cb, hook, lot, send_lot
from test_delivery import HOOK, IOANA, JOB, make_settings, update

DAY0 = "2026-12-14"  # ziua în care a plecat lotul (`DATE` din test_batch)


class Clock:
    def __init__(self, day=DAY0):
        self.day = day

    def __call__(self):
        return self.day


@pytest.fixture
def world():
    return World()


@pytest.fixture
def store():
    return MemoryStore()


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def client(world, store, clock):
    app = create_app(make_settings(DELIVERY_GITHUB_TOKEN=GH_TOKEN), store)
    app.dependency_overrides[get_http] = lambda: world
    app.state.ro_today = clock
    return TestClient(app)


def remind(client, headers=JOB):
    return client.post("/delivery/reminder", headers=headers)


def state(client):
    return client.get("/delivery", headers=AUTH).json()


def new_day(clock, day):
    clock.day = day


# ---- ceasul: ziua calendaristică a României ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "utc, day",
    [
        ("2026-12-14T21:59:00", "2026-12-14"),  # iarna: UTC+2, 23:59 la București
        ("2026-12-14T22:00:00", "2026-12-15"),  # miezul nopții la București
        ("2026-07-14T20:59:00", "2026-07-14"),  # vara: UTC+3
        ("2026-07-14T21:00:00", "2026-07-15"),
        ("2026-03-28T22:00:00", "2026-03-29"),  # înainte de trecerea la ora de vară (duminică 29 martie, 01:00 UTC)
        ("2026-03-29T00:59:00", "2026-03-29"),  # încă iarnă
        ("2026-03-29T01:00:00", "2026-03-29"),  # ora de vară începe: 04:00 la București
        ("2026-10-24T21:00:00", "2026-10-25"),  # vara încă
        ("2026-10-25T00:59:00", "2026-10-25"),  # vară până la 01:00 UTC
        ("2026-10-25T01:00:00", "2026-10-25"),  # iarna din nou (03:00 → 03:00)
        ("2026-10-25T21:59:00", "2026-10-25"),
        ("2026-10-25T22:00:00", "2026-10-26"),
    ],
)
def test_the_calendar_day_follows_romania_summer_and_winter_time(utc, day):
    assert ro_today(datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)) == day


def test_the_default_clock_is_a_date_string():
    assert len(ro_today()) == 10 and ro_today()[4] == "-"


# ---- amintirea ---------------------------------------------------------------------------------------------------


def test_without_an_open_batch_there_is_nothing_to_remind(client, world):
    r = remind(client)
    assert r.status_code == 200 and r.json() == {"ok": True, "sent": False, "reason": "no_batch"}
    assert world.tg == []


def test_the_day_the_batch_was_sent_gets_no_reminder_because_the_batch_was_the_message(client, world):
    send_lot(client)
    sent_before = len(world.sent())
    r = remind(client)
    assert r.json() == {"ok": True, "sent": False, "reason": "already_today", "reminders": 0}
    assert len(world.sent()) == sent_before


def test_the_next_day_one_reminder_is_sent_and_counted(client, world, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    before = len(world.sent())
    r = remind(client)
    assert r.status_code == 200 and r.json() == {"ok": True, "sent": True, "reminders": 1, "stopped": False}
    (msg,) = world.sent()[before:]
    assert DAY0 in msg["text"] and "3 din 3 itemi" in msg["text"] and "Amintirea 1 din 3" in msg["text"]
    assert msg["chat_id"] == 424242
    # același buton „Acceptă tot ce a rămas” al lotului, ca să nu mai cauți mesajul vechi
    assert msg["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"all:{PR}"
    assert state(client)["on"] is True


def test_a_second_reminder_the_same_day_sends_nothing(client, world, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    remind(client)
    before = len(world.sent())
    r = remind(client)
    assert r.json() == {"ok": True, "sent": False, "reason": "already_today", "reminders": 1}
    assert len(world.sent()) == before


def test_the_message_counts_only_the_items_still_undecided(client, world, clock):
    send_lot(client)
    hook(client, cb(f"a:{PR}:0"))
    new_day(clock, "2026-12-15")
    before = len(world.sent())
    remind(client)
    assert "2 din 3 itemi" in world.sent()[before]["text"]


def test_the_third_reminder_stops_delivery_and_says_so(client, world, clock):
    send_lot(client)
    for day, n in (("2026-12-15", 1), ("2026-12-16", 2)):
        new_day(clock, day)
        assert remind(client).json() == {"ok": True, "sent": True, "reminders": n, "stopped": False}
        assert state(client)["on"] is True
    new_day(clock, "2026-12-17")
    before = len(world.sent())
    r = remind(client)
    assert r.json() == {"ok": True, "sent": True, "reminders": 3, "stopped": True}
    third = world.sent()[before:]
    assert len(third) == 1  # un singur mesaj: cel de oprire
    assert "oprit" in third[0]["text"] and "/porneste" in third[0]["text"] and DAY0 in third[0]["text"]
    assert state(client)["on"] is False
    assert state(client)["pending"]["reminders"] == 3  # lotul rămâne deschis


def test_a_stopped_delivery_gets_no_reminders(client, world, clock):
    send_lot(client)
    client.post("/delivery", json={"on": False}, headers=AUTH)
    new_day(clock, "2026-12-15")
    before = len(world.sent())
    r = remind(client)
    assert r.json() == {"ok": True, "sent": False, "reason": "delivery_off"}
    assert len(world.sent()) == before and state(client)["pending"]["reminders"] == 0


def test_a_batch_decided_in_the_meantime_gets_no_more_reminders(client, world, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    remind(client)
    hook(client, cb(f"all:{PR}"))  # Alex hotărăște tot: merge, lotul dispare
    assert world.calls("PUT")
    new_day(clock, "2026-12-16")
    before = len(world.sent())
    r = remind(client)
    assert r.json() == {"ok": True, "sent": False, "reason": "no_batch"}
    assert len(world.sent()) == before
    assert state(client)["pending"] is None


def test_a_done_state_left_by_a_crash_does_not_block_the_next_batch(client, world, store, clock):
    send_lot(client)
    version, doc = store.doc_get("batch")
    assert store.doc_cas("batch", version, {**doc, "done": True})  # ca după un crash între „hotărât” și „golit”
    new_day(clock, "2026-12-15")
    assert remind(client).json()["reason"] == "no_batch"
    assert state(client)["pending"] is None
    world.pr_state = {"state": "open", "merged": False}
    new = lot(date="2026-12-15")
    for it in new["items"]:
        it["files"] = [f.replace(DAY0, "2026-12-15") for f in it["files"]]
        world.files.update({f: "sha-new" for f in it["files"]})
    assert send_lot(client, new).status_code == 200  # lot nou, fără 409


@pytest.mark.parametrize("how", ["app", "telegram"])
def test_restarting_delivery_resets_the_reminder_count(client, world, clock, how):
    send_lot(client)
    for day in ("2026-12-15", "2026-12-16", "2026-12-17"):
        new_day(clock, day)
        remind(client)
    assert state(client)["on"] is False and state(client)["pending"]["reminders"] == 3
    if how == "app":
        assert client.post("/delivery", json={"on": True}, headers=AUTH).json()["pending"]["reminders"] == 0
    else:
        assert hook(client, update("/porneste")).status_code == 200
    s = state(client)
    assert s["on"] is True and s["pending"]["reminders"] == 0
    new_day(clock, "2026-12-18")
    assert remind(client).json() == {"ok": True, "sent": True, "reminders": 1, "stopped": False}


def test_switching_on_when_already_on_does_not_reset_the_count(client, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    remind(client)
    client.post("/delivery", json={"on": True}, headers=AUTH)
    assert state(client)["pending"]["reminders"] == 1


def test_a_failed_telegram_send_does_not_count_and_can_be_retried(client, world, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    world.tg_down = True
    r = remind(client)
    assert r.status_code == 502 and r.json() == {"detail": "telegram_unreachable"}
    assert state(client)["pending"]["reminders"] == 0
    world.tg_down = False
    assert remind(client).json() == {"ok": True, "sent": True, "reminders": 1, "stopped": False}


def test_a_failed_stop_message_keeps_delivery_on_and_the_count_back(client, world, clock):
    send_lot(client)
    for day in ("2026-12-15", "2026-12-16"):
        new_day(clock, day)
        remind(client)
    new_day(clock, "2026-12-17")
    world.tg_down = True
    assert remind(client).status_code == 502
    assert state(client)["on"] is True and state(client)["pending"]["reminders"] == 2
    world.tg_down = False
    assert remind(client).json()["stopped"] is True and state(client)["on"] is False


def test_only_the_job_secret_asks_for_a_reminder(client, world, clock):
    send_lot(client)
    new_day(clock, "2026-12-15")
    assert client.post("/delivery/reminder").status_code == 401
    assert remind(client, {"Authorization": "Bearer wrong"}).status_code == 401
    assert remind(client, AUTH).status_code == 403  # nici Alex
    assert remind(client, IOANA).status_code == 403
    assert state(client)["pending"]["reminders"] == 0


def test_without_telegram_configured_the_reminder_is_refused(store, world, clock):
    app = create_app(make_settings(TELEGRAM_BOT_TOKEN=None), store)
    app.dependency_overrides[get_http] = lambda: world
    app.state.ro_today = clock
    assert remind(TestClient(app)).status_code == 503


# ---- starea lotului în `GET /delivery` și în `/stare` -------------------------------------------------------------


def test_the_state_shows_the_pending_batch_for_the_app_and_the_job(client):
    assert state(client)["pending"] is None
    send_lot(client)
    expected = {"date": DAY0, "pr": PR, "left": 3, "total": 3, "reminders": 0}
    assert state(client)["pending"] == expected
    assert client.get("/delivery", headers=JOB).json()["pending"] == expected
    hook(client, cb(f"a:{PR}:0"))
    assert state(client)["pending"]["left"] == 2


def test_the_state_never_carries_message_ids_or_files(client):
    send_lot(client)
    assert set(state(client)["pending"]) == {"date", "pr", "left", "total", "reminders"}


def test_the_stare_command_mentions_the_pending_batch(client, world):
    send_lot(client)
    before = len(world.sent())
    hook(client, update("/stare"))
    text = world.sent()[before]["text"]
    assert "așteaptă" in text and DAY0 in text


# ---- „Nimic de făcut” ----------------------------------------------------------------------------------------------


def test_nothing_to_do_sends_the_message_and_stops_delivery(client, world):
    r = client.post("/delivery/nothing", json={"reason": "toate modulele sunt gata și lista de teme e goală"}, headers=JOB)
    assert r.status_code == 200 and r.json() == {"ok": True}
    (msg,) = world.sent()
    assert msg["text"].startswith("Nimic de făcut") and "lista de teme e goală" in msg["text"] and "/porneste" in msg["text"]
    assert state(client)["on"] is False


def test_nothing_to_do_needs_no_reason(client, world):
    assert client.post("/delivery/nothing", headers=JOB).status_code == 200
    assert world.sent()[0]["text"].startswith("Nimic de făcut") and state(client)["on"] is False


def test_nothing_to_do_with_telegram_down_leaves_delivery_on(client, world):
    world.tg_down = True
    assert client.post("/delivery/nothing", headers=JOB).status_code == 502
    assert state(client)["on"] is True


def test_only_the_job_says_nothing_to_do(client, world):
    assert client.post("/delivery/nothing").status_code == 401
    assert client.post("/delivery/nothing", headers=AUTH).status_code == 403
    assert client.post("/delivery/nothing", headers=IOANA).status_code == 403
    assert world.tg == [] and state(client)["on"] is True


def test_nothing_to_do_rejects_a_stray_field(client, world):
    assert client.post("/delivery/nothing", json={"reason": "x", "extra": 1}, headers=JOB).status_code == 422
    assert world.tg == []


def test_a_decided_batch_whose_merge_failed_is_reminded_with_the_retry_button(client, world, store, clock):
    send_lot(client)
    world.gh_fail["PUT"] = 405
    hook(client, cb(f"all:{PR}"))
    world.gh_fail.clear()
    s = state(client)
    assert s["pending"]["left"] == 0
    new_day(clock, "2026-12-15")
    assert remind(client).json() == {"ok": True, "sent": True, "reminders": 1, "stopped": False}
    last = world.sent()[-1]
    assert "e hotărât" in last["text"] and "0 din" not in last["text"]
    assert last["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"r:{PR}"
    hook(client, cb(f"r:{PR}", cid="retry"))
    assert world.pr_state["merged"] and state(client)["pending"] is None
