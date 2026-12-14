"""Lotul în Telegram (grile-zilnice, tichetul 08): jobul trimite lotul, Alex hotărăște din butoane, serverul șterge fișierele
respinse, face merge sau închide PR-ul. Telegram și GitHub sunt falsuri injectate prin clientul HTTP al serverului.

Secretele de aici sunt de test: niciunul nu e real.
"""
from __future__ import annotations

import re
import urllib.parse

import pytest
from fastapi.testclient import TestClient

from ba_server import batch as batches
from ba_server.http_client import HttpError, HttpResponse, get_http
from ba_server.main import create_app
from ba_server.store import MemoryStore
from conftest import AUTH, SECRET
from test_delivery import BOT_TOKEN, CHAT, HOOK, HOOK_SECRET, IOANA, JOB, JOB_SECRET, make_settings

GH_TOKEN = "github_pat_FAKE_for_tests_only_0123456789"
DATE = "2026-12-14"
PR = 42
BRANCH = "claude/lot-2026-12-14"
DIR = f"src/loturi/{DATE}"


class World:
    """Telegram și GitHub într-un singur client HTTP fals; păstrează apelurile și o stare minimă a depozitului."""

    def __init__(self):
        self.tg: list[dict] = []
        self.gh: list[dict] = []
        self.next_id = 100
        self.tg_down = False
        self.gh_fail: dict[str, int] = {}  # "DELETE" -> cod
        self.files = {f"{DIR}/oop-31.md": "sha-a", f"{DIR}/oop-13.md": "sha-b", f"{DIR}/legare-oop.md": "sha-c"}
        self.pr_state = {"state": "open", "merged": False}
        self.prs: dict[int, str] = {}  # alte PR-uri deschise (număr -> ramură), pentru un al doilea lot
        self.contents_get_fail = 0  # cod HTTP la citirea unui fișier (0 = merge)
        self.on_delete = None  # un apel care rulează (o singură dată) în mijlocul primei ștergeri: a doua apăsare, simultană

    # -- Telegram
    def post_json(self, url, headers, payload, timeout):
        m = re.match(r"https://api\.telegram\.org/bot[^/]+/(\w+)$", url)
        assert m, url
        if self.tg_down:
            raise HttpError("URLError")
        method = m.group(1)
        self.tg.append({"method": method, "payload": payload})
        if method == "sendMessage":
            self.next_id += 1
            return HttpResponse(200, {"ok": True, "result": {"message_id": self.next_id}})
        return HttpResponse(200, {"ok": True, "result": True})

    def request_json(self, method, url, headers, payload, timeout):
        m = re.match(r"https://api\.github\.com/repos/alexxgalea/ba-quizz-learn(/.*)$", url)
        assert m, url
        assert headers["Authorization"] == f"Bearer {GH_TOKEN}" and headers["User-Agent"]
        path = m.group(1)
        self.gh.append({"method": method, "path": path, "payload": payload})
        if method in self.gh_fail:
            return HttpResponse(self.gh_fail[method], {"message": f"nope {GH_TOKEN}"})
        if method == "GET" and path == f"/pulls/{PR}":
            return HttpResponse(200, {**self.pr_state, "head": {"ref": BRANCH}})
        if method == "GET" and re.fullmatch(r"/pulls/(\d+)", path) and int(path.rsplit("/", 1)[1]) in self.prs:
            return HttpResponse(200, {"state": "open", "merged": False, "head": {"ref": self.prs[int(path.rsplit("/", 1)[1])]}})
        if method == "GET" and path.startswith("/pulls/"):
            return HttpResponse(404, {"message": "Not Found"})
        cm = re.match(r"/contents/([^?]+)", path)
        if cm:
            file = urllib.parse.unquote(cm.group(1))
            if method == "GET":
                if self.contents_get_fail:
                    return HttpResponse(self.contents_get_fail, {"message": "boom"})
                assert f"ref={urllib.parse.quote(BRANCH, safe='')}" in path
                return HttpResponse(200, {"sha": self.files[file]}) if file in self.files else HttpResponse(404, {})
            if method == "DELETE":
                if self.on_delete:
                    hook_, self.on_delete = self.on_delete, None
                    hook_()
                assert payload["sha"] in ("sha-a", "sha-b", "sha-c", "sha-x") and payload["branch"] == BRANCH and payload["message"]
                self.files.pop(file, None)
                return HttpResponse(200, {"commit": {}})
        if method == "PUT" and path == f"/pulls/{PR}/merge":
            self.pr_state = {"state": "closed", "merged": True}
            return HttpResponse(200, {"merged": True})
        if method == "PATCH" and path == f"/pulls/{PR}":
            self.pr_state = {"state": "closed", "merged": False}
            return HttpResponse(200, {})
        raise AssertionError((method, path))

    # -- ce s-a trimis
    def sent(self):
        return [c["payload"] for c in self.tg if c["method"] == "sendMessage"]

    def texts(self):
        return [p["text"] for p in self.sent()]

    def calls(self, method):
        return [c for c in self.gh if c["method"] == method]

    def edits(self):
        return [c["payload"] for c in self.tg if c["method"] == "editMessageReplyMarkup"]

    def answers(self):
        return [c["payload"] for c in self.tg if c["method"] == "answerCallbackQuery"]


@pytest.fixture
def world():
    return World()


@pytest.fixture
def store():
    return MemoryStore()


def make_client(world, store, **over):
    app = create_app(make_settings(**{"DELIVERY_GITHUB_TOKEN": GH_TOKEN, **over}), store)
    app.dependency_overrides[get_http] = lambda: world
    return TestClient(app)


@pytest.fixture
def client(world, store):
    return make_client(world, store)


def item(id="oop-31", fel="grila", **over):
    base = {
        "id": id,
        "fel": fel,
        "text": f"Care e rezultatul?\n\n```python\nprint(1 < 2)\n```\n\nA* True\nB False\n\nExplicație pentru {id} cu <b> & semne.",
        "files": [f"{DIR}/{id}.md"],
    }
    base.update(over)
    return base


def lot(*items, pr=PR, date=DATE):
    return {"date": date, "pr": pr, "items": list(items) or [item("oop-31"), item("oop-13", "rescriere", old="Explicația veche, de comparat."), item("legare-oop", "legare", text="Legare: 3 grile", files=[f"{DIR}/legare-oop.md"])]}


def send_lot(client, body=None):
    return client.post("/delivery/batch", json=body or lot(), headers=JOB)


def cb(data, mid=1, chat=CHAT, cid="cb1"):
    return {"update_id": 5, "callback_query": {"id": cid, "from": {"id": int(CHAT)}, "message": {"message_id": mid, "chat": {"id": int(chat), "type": "private"}}, "data": data}}


def hook(client, payload, headers=HOOK):
    return client.post("/telegram/webhook", json=payload, headers=headers)


def reply(text, to, chat=CHAT):
    return {"update_id": 6, "message": {"message_id": 9, "chat": {"id": int(chat)}, "from": {"id": int(chat)}, "text": text, "reply_to_message": {"message_id": to}}}


def buttons(world):
    """{callback_data} al tuturor butoanelor din mesajele trimise."""
    out = []
    for p in world.sent():
        for row in (p.get("reply_markup") or {}).get("inline_keyboard", []):
            out += [b["callback_data"] for b in row]
    return out


# ---- primirea lotului -------------------------------------------------------------------------------------------


def test_the_batch_sends_one_message_per_item_then_accept_all(client, world, store):
    r = send_lot(client)
    assert r.status_code == 200 and r.json() == {"ok": True, "items": 3}
    sent = world.sent()
    assert len(sent) == 4  # 3 itemi + „Acceptă tot ce a rămas”
    assert all(p["chat_id"] == int(CHAT) for p in sent)
    first = sent[0]
    assert first["parse_mode"] == "HTML"
    assert "[1/3] Grilă nouă · oop-31" in first["text"]
    assert "<pre>print(1 &lt; 2)</pre>" in first["text"]  # codul în <pre>, scăpat
    assert "A* True" in first["text"] and "&lt;b&gt; &amp; semne" in first["text"]
    assert [b["callback_data"] for b in first["reply_markup"]["inline_keyboard"][0]] == [f"a:{PR}:0", f"x:{PR}:0"]
    assert [b["text"] for b in first["reply_markup"]["inline_keyboard"][0]] == ["✓ Acceptă", "✗ Respinge"]
    assert "Rescriere · oop-13" in sent[1]["text"]
    assert "<tg-spoiler>Explicația veche, de comparat.</tg-spoiler>" in sent[1]["text"]
    assert "Legare de puncte · legare-oop" in sent[2]["text"]
    assert [b["text"] for b in sent[3]["reply_markup"]["inline_keyboard"][0]] == ["Acceptă tot ce a rămas"]
    assert sent[3]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"all:{PR}"
    assert store.delivery_get()["last_batch"] == DATE
    assert world.calls("GET")[0]["path"] == f"/pulls/{PR}"  # PR-ul a fost verificat
    assert not world.calls("DELETE") and not world.calls("PUT")


def test_a_batch_whose_file_is_not_on_the_pr_branch_is_refused_before_anything_is_sent(client, world, store):
    """Un path greșit ar face din ✗ o ștergere care nu șterge nimic: itemul respins s-ar publica totuși la merge."""
    del world.files[f"{DIR}/oop-13.md"]
    r = send_lot(client)
    assert r.status_code == 422 and r.json()["detail"] == "file_not_on_pr"
    assert world.tg == [] and store.doc_get("batch")[1] is None
    assert not world.calls("DELETE") and not world.calls("PUT")
    # cu fișierul la locul lui, același lot trece
    world.files[f"{DIR}/oop-13.md"] = "sha-b"
    assert send_lot(client).status_code == 200


def test_every_file_of_an_item_must_be_on_the_branch_and_a_github_error_is_a_502(client, world, store):
    body = lot(item("oop-31", files=[f"{DIR}/oop-31.md", f"{DIR}/oop-31-extra.md"]))
    assert send_lot(client, body).status_code == 422  # al doilea fișier lipsește
    world.files[f"{DIR}/oop-31-extra.md"] = "sha-x"
    world.contents_get_fail = 500
    r = send_lot(client, body)
    assert r.status_code == 502 and r.json()["detail"] == "github_unreachable"
    assert world.tg == [] and store.doc_get("batch")[1] is None


def test_a_message_longer_than_the_telegram_limit_is_split_without_breaking_the_code(client, world):
    long_code = "\n".join(f"x{i} = {i}  # " + "y" * 40 for i in range(120))
    long_text = "Explicație lungă. " * 400
    r = send_lot(client, lot(item("oop-31", text=f"Intro\n\n```python\n{long_code}\n```\n\n{long_text}\n\n& < >")))
    assert r.status_code == 200
    chunks = world.texts()[:-1]  # fără „Acceptă tot ce a rămas”
    assert len(chunks) >= 3
    assert all(len(t) <= 4096 for t in chunks)
    for t in chunks:
        assert t.count("<pre>") == t.count("</pre>")
    first_lines = "".join(chunks)
    assert first_lines.count("x119 = 119") == 1 and "x0 = 0" in first_lines  # nimic pierdut
    with_buttons = [p for p in world.sent()[:-1] if "reply_markup" in p]
    assert len(with_buttons) == 1 and with_buttons[0] is world.sent()[-2]  # butoanele doar pe ultima bucată


def test_one_huge_line_and_a_huge_spoiler_are_split_too(client, world):
    r = send_lot(client, lot(item("oop-13", "rescriere", text="Nou: " + "a" * 9000, old="q" * 9000 + "\n\n" + "w" * 100)))
    assert r.status_code == 200
    chunks = world.texts()[:-1]
    assert all(len(t) <= 4096 for t in chunks) and len(chunks) >= 5
    assert "".join(chunks).count("q") == 9000


def test_split_messages_respects_the_limit_with_escapes():
    msgs = batches.split_messages("<b>H</b>", [("p", "&" * 5000)], limit=4096)
    assert all(len(m) <= 4096 for m in msgs) and "".join(msgs).count("&amp;") == 5000


@pytest.mark.parametrize(
    "mutate",
    [
        lambda b: b["items"][0].update(files=["src/data_oop.js"]),  # în afara dosarului lotului
        lambda b: b["items"][0].update(files=[f"src/loturi/2026-01-01/oop-31.md"]),  # alt lot
        lambda b: b["items"][0].update(files=[f"{DIR}/../registru.json"]),
        lambda b: b["items"][0].update(files=[]),
        lambda b: b["items"][0].update(fel="altceva"),
        lambda b: b["items"][1].update(id="oop-31"),  # id repetat
        lambda b: b.update(items=[]),
        lambda b: b.update(pr=0),
        lambda b: b.update(date="azi"),
        lambda b: b.update(extra=1),
    ],
)
def test_a_malformed_batch_is_refused_and_nothing_is_sent(client, world, mutate):
    body = lot()
    mutate(body)
    assert send_lot(client, body).status_code == 422
    assert world.tg == [] and world.gh == []


def test_only_the_job_secret_sends_a_batch(client, world):
    assert client.post("/delivery/batch", json=lot()).status_code == 401
    assert client.post("/delivery/batch", json=lot(), headers=AUTH).status_code == 403  # nici Alex
    assert client.post("/delivery/batch", json=lot(), headers=IOANA).status_code == 403
    assert client.post("/delivery/batch", json=lot(), headers={"Authorization": f"Bearer {HOOK_SECRET}"}).status_code == 401
    assert world.tg == [] and world.gh == []


def test_a_malformed_body_is_a_422_for_the_job_but_a_401_for_a_stranger(client):
    assert client.post("/delivery/batch", json={"x": 1}, headers=JOB).status_code == 422
    assert client.post("/delivery/batch", json={"x": 1}).status_code == 401


def test_without_telegram_or_github_configured_the_batch_is_refused(world, store):
    for missing in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        c = make_client(world, store, **{missing: None})
        assert send_lot(c).status_code == 503
    c = make_client(world, store, DELIVERY_GITHUB_TOKEN=None)
    r = send_lot(c)
    assert r.status_code == 503 and r.json()["detail"] == "delivery_not_configured"
    assert world.tg == [] and world.gh == []


def test_a_second_batch_while_one_waits_is_refused(client, world):
    assert send_lot(client).status_code == 200
    n = len(world.tg)
    r = send_lot(client)
    assert r.status_code == 409 and r.json()["detail"] == "batch_pending"
    assert len(world.tg) == n


def test_a_pr_that_is_closed_or_unknown_is_refused(client, world):
    world.pr_state = {"state": "closed", "merged": False}
    assert send_lot(client).status_code == 422
    world.pr_state = {"state": "closed", "merged": True}
    assert send_lot(client).status_code == 422
    assert send_lot(client, lot(pr=999)).status_code == 404
    assert world.tg == []


def test_when_telegram_is_down_the_job_hears_it_and_no_batch_stays_open(client, world, store):
    world.tg_down = True
    r = send_lot(client)
    assert r.status_code == 502 and r.json()["detail"] == "telegram_unreachable"
    assert store.doc_get("batch")[1] is None
    world.tg_down = False
    assert send_lot(client).status_code == 200  # job-ul poate reîncerca


# ---- ✓ / ✗ ----------------------------------------------------------------------------------------------------


def test_accepting_an_item_marks_it_and_removes_its_buttons(client, world, store):
    send_lot(client)
    mid = store.doc_get("batch")[1]["items"][0]["msg"]
    assert hook(client, cb(f"a:{PR}:0", mid)).status_code == 200
    assert store.doc_get("batch")[1]["items"][0]["state"] == "accepted"
    assert world.answers()[-1]["callback_query_id"] == "cb1"
    (edit,) = world.edits()
    assert edit["message_id"] == mid and edit["chat_id"] == int(CHAT)
    assert edit["reply_markup"]["inline_keyboard"][0][0]["text"] == "✓ Acceptat"
    assert not world.calls("DELETE") and not world.calls("PUT")  # nimic pe GitHub până nu sunt toți hotărâți


def test_rejecting_an_item_deletes_exactly_its_files_and_asks_why(client, world, store):
    body = lot(item("oop-31", files=[f"{DIR}/oop-31.md", f"{DIR}/oop-31-extra.md"]), item("oop-13", "rescriere"))
    world.files[f"{DIR}/oop-31-extra.md"] = "sha-x"
    send_lot(client, body)
    assert hook(client, cb(f"x:{PR}:0")).status_code == 200
    dels = world.calls("DELETE")
    assert [d["path"] for d in dels] == [f"/contents/{DIR}/oop-31.md", f"/contents/{DIR}/oop-31-extra.md"]
    assert f"{DIR}/oop-13.md" in world.files and f"{DIR}/oop-31.md" not in world.files  # numai ale itemului
    assert not world.calls("PUT") and not world.calls("PATCH")
    question = world.sent()[-1]
    assert "oop-31" in question["text"] and question["reply_markup"]["force_reply"] is True
    _, redo = store.doc_get("redo")
    assert redo == [{"id": "oop-31", "fel": "grila", "date": DATE, "reason": None, "ask": 100 + len(world.sent())}]
    assert store.doc_get("batch")[1]["items"][0]["state"] == "rejected"
    assert world.edits()[-1]["reply_markup"]["inline_keyboard"][0][0]["text"] == "✗ Respins"


def test_two_simultaneous_taps_on_reject_ask_why_once_and_keep_the_question_attached(client, world, store):
    """A doua apăsare pe ✗ ajunge între ștergerea fișierelor și hotărâre: doar cea care hotărăște pune întrebarea și scrie lista."""
    send_lot(client)
    world.on_delete = lambda: hook(client, cb(f"x:{PR}:0", cid="second"))
    assert hook(client, cb(f"x:{PR}:0", cid="first")).status_code == 200
    questions = [t for t in world.texts() if t.startswith("De ce ai respins")]
    assert len(questions) == 1
    _, redo = store.doc_get("redo")
    assert len(redo) == 1 and redo[0]["ask"] == 100 + len(world.sent())  # întrebarea unică e cea atașată
    assert hook(client, reply("motivul", redo[0]["ask"])).status_code == 200
    assert client.get("/delivery/redo", headers=JOB).json()["items"][0]["reason"] == "motivul"


def test_accept_all_on_a_batch_that_finished_in_the_meantime_says_it_is_no_longer_active(world, store):
    """Între citirea lotului și scrierea hotărârii, altcineva a încheiat lotul: nu mai spunem „Am acceptat”."""

    class Racy(MemoryStore):
        def doc_cas(self, name, version, data):
            if name == "batch" and data is not None and not getattr(self, "raced", False):
                self.raced = True
                super().doc_cas(name, version, None)  # lotul a fost încheiat și golit de altă cerere
                return False
            return super().doc_cas(name, version, data)

    racy = Racy()
    send_lot(make_client(world, racy))
    ctx = batches.Ctx(make_settings(**{"DELIVERY_GITHUB_TOKEN": GH_TOKEN}), racy, world)
    batches._accept_rest(ctx, "cid-r", PR)
    assert world.answers()[-1]["text"] == "Lotul acesta nu mai e activ."
    assert not world.calls("PUT")
    # fără niciun lot (None): nu cade
    empty = batches.Ctx(make_settings(**{"DELIVERY_GITHUB_TOKEN": GH_TOKEN}), MemoryStore(), world)
    batches._accept_rest(empty, "cid-e", PR)
    assert world.answers()[-1]["text"] == "Lotul acesta nu mai e activ."


def test_a_failure_inside_a_button_handler_answers_try_again_and_still_returns_200(client, world, monkeypatch):
    send_lot(client)

    def boom(ctx, cq):
        raise RuntimeError("doc_cas: too many conflicts")

    monkeypatch.setattr(batches, "on_callback", boom)
    assert hook(client, cb(f"a:{PR}:0", cid="oops")).status_code == 200
    last = world.answers()[-1]
    assert last["callback_query_id"] == "oops" and "Încearcă din nou" in last["text"]
    assert "RuntimeError" not in str(last) and "conflicts" not in str(last)
    # dacă nici răspunsul nu poate pleca, tot 200
    world.tg_down = True
    assert hook(client, cb(f"a:{PR}:0", cid="oops2")).status_code == 200


def test_the_reply_to_the_question_becomes_the_reason_on_the_redo_list(client, world, store):
    send_lot(client)
    hook(client, cb(f"x:{PR}:1"))
    ask_id = 100 + len(world.sent())
    assert hook(client, reply("  Varianta B e și ea corectă,\n  deci grila e ambiguă ", ask_id)).status_code == 200
    r = client.get("/delivery/redo", headers=JOB)
    assert r.json() == {"items": [{"id": "oop-13", "fel": "rescriere", "date": DATE, "reason": "Varianta B e și ea corectă, deci grila e ambiguă"}]}
    assert client.get("/delivery/redo", headers=AUTH).json() == r.json()  # și Alex îl vede
    assert "oop-13" in world.texts()[-1]
    # un al doilea răspuns la aceeași întrebare nu schimbă motivul
    hook(client, reply("alt motiv", ask_id))
    assert client.get("/delivery/redo", headers=JOB).json()["items"][0]["reason"].startswith("Varianta B")


def test_a_rejection_without_a_reply_stays_on_the_list_without_a_reason(client, world):
    send_lot(client)
    hook(client, cb(f"x:{PR}:0"))
    assert client.get("/delivery/redo", headers=JOB).json()["items"] == [{"id": "oop-31", "fel": "grila", "date": DATE, "reason": None}]


def test_text_that_is_not_a_reply_to_a_question_is_not_a_reason(client, world):
    send_lot(client)
    hook(client, cb(f"x:{PR}:0"))
    hook(client, {"update_id": 7, "message": {"message_id": 8, "chat": {"id": int(CHAT)}, "text": "doar o remarcă"}})
    hook(client, reply("alt mesaj", 1))  # răspuns la alt mesaj
    assert client.get("/delivery/redo", headers=JOB).json()["items"][0]["reason"] is None


def test_a_reply_from_another_chat_is_not_a_reason(client, world):
    send_lot(client)
    hook(client, cb(f"x:{PR}:0"))
    ask_id = 100 + len(world.sent())
    hook(client, reply("de la altcineva", ask_id, chat="999"))
    assert client.get("/delivery/redo", headers=JOB).json()["items"][0]["reason"] is None


def test_the_last_decided_item_merges_the_pr_with_a_merge_commit_and_says_so(client, world, store):
    send_lot(client)
    hook(client, cb(f"a:{PR}:0"))
    hook(client, cb(f"x:{PR}:1"))
    assert not world.calls("PUT")
    hook(client, cb(f"a:{PR}:2"))
    (merge,) = world.calls("PUT")
    assert merge["path"] == f"/pulls/{PR}/merge" and merge["payload"]["merge_method"] == "merge"
    assert "Co-Authored-By" not in str(merge["payload"])
    assert not world.calls("PATCH")
    assert "se publică în câteva minute" in world.texts()[-1] and "2 acceptate, 1 respinse" in world.texts()[-1]
    assert store.doc_get("batch")[1] is None  # nu mai așteaptă nimic
    assert f"{DIR}/oop-13.md" not in world.files and f"{DIR}/oop-31.md" in world.files
    assert world.edits()[-1]["reply_markup"] == {"inline_keyboard": []}  # „Acceptă tot ce a rămas” a dispărut


def test_a_fully_rejected_batch_closes_the_pr_and_does_not_merge(client, world, store):
    send_lot(client)
    for i in range(3):
        hook(client, cb(f"x:{PR}:{i}", cid=f"c{i}"))
    assert not world.calls("PUT")
    (close,) = world.calls("PATCH")
    assert close["payload"] == {"state": "closed"}
    assert world.files == {}
    assert "respins în întregime" in world.texts()[-1] and f"#{PR}" in world.texts()[-1]
    assert store.doc_get("batch")[1] is None
    assert [e["id"] for e in client.get("/delivery/redo", headers=JOB).json()["items"]] == ["oop-31", "oop-13", "legare-oop"]


def test_accept_all_accepts_only_what_is_still_undecided(client, world, store):
    send_lot(client)
    hook(client, cb(f"x:{PR}:1"))
    hook(client, cb(f"all:{PR}", cid="c-all"))
    assert store.doc_get("batch")[1] is None  # lotul s-a închis: toți hotărâți
    assert f"{DIR}/oop-13.md" not in world.files  # cel respins rămâne respins
    assert f"{DIR}/oop-31.md" in world.files and f"{DIR}/legare-oop.md" in world.files
    assert len(world.calls("DELETE")) == 1  # accept-all nu șterge nimic
    (merge,) = world.calls("PUT")
    assert "2 acceptate, 1 respinse" in world.texts()[-1]
    assert [e["id"] for e in client.get("/delivery/redo", headers=JOB).json()["items"]] == ["oop-13"]  # nu s-a adăugat nimic nou


def test_accept_all_removes_the_buttons_of_the_items_it_accepts(client, world, store):
    send_lot(client)
    mids = [i["msg"] for i in store.doc_get("batch")[1]["items"]]
    hook(client, cb(f"a:{PR}:0"))
    n = len(world.edits())
    hook(client, cb(f"all:{PR}"))
    edited = [e["message_id"] for e in world.edits()[n:]]
    assert set(mids[1:]) <= set(edited) and mids[0] not in edited


def test_an_item_cannot_be_decided_twice(client, world, store):
    send_lot(client)
    hook(client, cb(f"a:{PR}:0"))
    hook(client, cb(f"x:{PR}:0", cid="again"))
    assert store.doc_get("batch")[1]["items"][0]["state"] == "accepted"
    assert not world.calls("DELETE")
    assert "deja hotărât" in world.answers()[-1]["text"]


def test_a_button_of_an_old_batch_or_with_a_bad_index_does_nothing(client, world, store):
    send_lot(client)
    hook(client, cb(f"a:{PR + 1}:0"))
    hook(client, cb(f"a:{PR}:7"))
    hook(client, cb("a:x:y"))
    hook(client, cb("n:0"))
    hook(client, cb("nonsens"))
    assert [i["state"] for i in store.doc_get("batch")[1]["items"]] == ["pending"] * 3
    assert not world.calls("DELETE") and not world.calls("PUT")
    assert len(world.answers()) == 5  # fiecare apăsare e totuși închisă (fără rotiță)


def test_a_button_after_the_batch_finished_does_nothing(client, world, store):
    send_lot(client)
    hook(client, cb(f"all:{PR}"))
    puts = len(world.calls("PUT"))
    hook(client, cb(f"x:{PR}:0", cid="late"))
    assert len(world.calls("PUT")) == puts and not world.calls("DELETE")
    assert "nu mai e activ" in world.answers()[-1]["text"]


def test_a_foreign_chat_cannot_decide_anything(client, world, store):
    send_lot(client)
    calls_before = len(world.tg)
    for data in (f"a:{PR}:0", f"x:{PR}:1", f"all:{PR}"):
        assert hook(client, cb(data, chat="999")).status_code == 200  # 2xx: Telegram nu reîncearcă
    assert [i["state"] for i in store.doc_get("batch")[1]["items"]] == ["pending"] * 3
    assert len(world.tg) == calls_before  # nici măcar un răspuns spre chat-ul străin
    assert not world.calls("DELETE") and not world.calls("PUT") and not world.calls("PATCH")


def test_a_button_press_with_a_wrong_webhook_secret_is_refused(client, world, store):
    send_lot(client)
    for headers in ({}, {"X-Telegram-Bot-Api-Secret-Token": "wrong"}, {"X-Telegram-Bot-Api-Secret-Token": JOB_SECRET}):
        assert hook(client, cb(f"all:{PR}"), headers).status_code == 401
    assert [i["state"] for i in store.doc_get("batch")[1]["items"]] == ["pending"] * 3


def test_when_github_refuses_the_deletion_the_item_stays_undecided(client, world, store):
    send_lot(client)
    world.gh_fail["DELETE"] = 403
    assert hook(client, cb(f"x:{PR}:0")).status_code == 200
    assert store.doc_get("batch")[1]["items"][0]["state"] == "pending"
    assert store.doc_get("redo") == (0, None)
    assert world.answers()[-1]["show_alert"] is True
    world.gh_fail.clear()
    hook(client, cb(f"x:{PR}:0", cid="retry"))  # a doua încercare merge
    assert store.doc_get("batch")[1]["items"][0]["state"] == "rejected"


def test_a_file_already_gone_from_the_branch_does_not_block_the_rejection(client, world, store):
    send_lot(client)
    del world.files[f"{DIR}/oop-31.md"]
    hook(client, cb(f"x:{PR}:0"))
    assert store.doc_get("batch")[1]["items"][0]["state"] == "rejected"
    assert not world.calls("DELETE")


def test_when_the_merge_fails_alex_is_told_and_the_batch_stays_for_a_retry(client, world, store):
    send_lot(client)
    world.gh_fail["PUT"] = 405
    hook(client, cb(f"all:{PR}"))
    assert "N-am putut îmbina" in world.texts()[-1] and "405" in world.texts()[-1] and f"#{PR}" in world.texts()[-1]
    assert BOT_TOKEN not in world.texts()[-1] and GH_TOKEN not in world.texts()[-1]
    # lotul nu dispare: toți itemii hotărâți, dar PR-ul încă nepublicat, cu buton de reîncercare pe mesajul de eroare
    _, batch = store.doc_get("batch")
    assert batch is not None and not batch["done"] and all(i["state"] == "accepted" for i in batch["items"])
    assert world.sent()[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"r:{PR}"
    assert client.get("/delivery", headers=AUTH).json()["pending"] == {"date": DATE, "pr": PR, "left": 0, "total": 3, "reminders": 0}
    world.gh_fail.clear()
    mid = 777
    hook(client, cb(f"r:{PR}", mid, cid="retry"))
    assert len(world.calls("PUT")) == 2 and world.pr_state["merged"]
    assert "se publică în câteva minute" in world.texts()[-1] and "3 acceptate" in world.texts()[-1]
    assert store.doc_get("batch")[1] is None
    assert {"chat_id": int(CHAT), "message_id": mid, "reply_markup": {"inline_keyboard": []}} in world.edits()  # butonul de reîncercare a dispărut


def test_when_closing_the_pr_fails_the_retry_closes_it(client, world, store):
    send_lot(client)
    world.gh_fail["PATCH"] = 500
    for i in range(3):
        hook(client, cb(f"x:{PR}:{i}", cid=f"c{i}"))
    assert "N-am putut închide" in world.texts()[-1]
    assert store.doc_get("batch")[1] is not None
    world.gh_fail.clear()
    hook(client, cb(f"r:{PR}", cid="retry"))
    assert world.pr_state == {"state": "closed", "merged": False} and "respins în întregime" in world.texts()[-1]
    assert store.doc_get("batch")[1] is None


def test_retry_does_nothing_while_items_are_undecided_or_after_the_batch_finished(client, world, store):
    send_lot(client)
    hook(client, cb(f"r:{PR}"))
    assert not world.calls("PUT") and not world.calls("PATCH") and [i["state"] for i in store.doc_get("batch")[1]["items"]] == ["pending"] * 3
    hook(client, cb(f"all:{PR}"))
    puts = len(world.calls("PUT"))
    hook(client, cb(f"r:{PR}", cid="late"))
    assert len(world.calls("PUT")) == puts and "nu mai e activ" in world.answers()[-1]["text"]


def test_a_batch_left_decided_by_a_crash_is_published_before_the_next_one_is_accepted(client, world, store):
    """Căderea dintre „hotărât” (done) și merge: PR-ul ar rămâne deschis și lotul orfan. Următorul lot îl publică întâi."""
    send_lot(client)
    version, doc = store.doc_get("batch")
    for it in doc["items"]:
        it["state"] = "accepted"
    assert store.doc_cas("batch", version, {**doc, "done": True})
    assert client.get("/delivery", headers=AUTH).json()["pending"] is None
    world.prs[43] = BRANCH
    world.files[f"{DIR}/oop-40.md"] = "sha-d"
    r = send_lot(client, lot(item("oop-40"), pr=43))
    assert r.status_code == 200
    (merge,) = world.calls("PUT")
    assert merge["path"] == f"/pulls/{PR}/merge" and world.pr_state["merged"]
    assert store.doc_get("batch")[1]["pr"] == 43 and store.doc_get("batch")[1]["items"][0]["id"] == "oop-40"


def test_a_crashed_batch_whose_merge_still_fails_blocks_the_next_one_until_it_is_published(client, world, store):
    send_lot(client)
    version, doc = store.doc_get("batch")
    for it in doc["items"]:
        it["state"] = "accepted"
    store.doc_cas("batch", version, {**doc, "done": True})
    world.gh_fail["PUT"] = 405
    world.prs[43] = BRANCH
    world.files[f"{DIR}/oop-40.md"] = "sha-d"
    r = send_lot(client, lot(item("oop-40"), pr=43))
    assert r.status_code == 409 and r.json()["detail"] == "batch_pending"
    assert store.doc_get("batch")[1]["pr"] == PR and not store.doc_get("batch")[1]["done"]


def test_a_finish_for_a_pr_that_is_no_longer_open_just_clears_the_batch(client, world, store):
    """Merge-ul a reușit, dar `_drop` n-a apucat: la reîncercare PR-ul e deja îmbinat, deci nu mai merge a doua oară."""
    send_lot(client)
    hook(client, cb(f"all:{PR}"))
    assert len(world.calls("PUT")) == 1
    version, doc = store.doc_get("batch")  # ar fi rămas, dacă `_drop` ar fi picat
    assert doc is None
    store.doc_cas("batch", version, {"date": DATE, "pr": PR, "items": [{"id": "x", "fel": "grila", "files": [], "msg": None, "state": "accepted"}], "all_msg": None, "done": True, "reminders": 0, "reminded": DATE})
    world.prs[43] = BRANCH
    world.files[f"{DIR}/oop-40.md"] = "sha-d"
    assert send_lot(client, lot(item("oop-40"), pr=43)).status_code == 200
    assert len(world.calls("PUT")) == 1  # al doilea merge nu s-a cerut


def test_a_new_batch_is_accepted_after_the_previous_one_finished(client, world):
    send_lot(client)
    hook(client, cb(f"all:{PR}"))
    world.pr_state = {"state": "open", "merged": False}
    world.files[f"{DIR}/oop-40.md"] = "sha-d"
    assert send_lot(client, lot(item("oop-40"), pr=PR, date="2026-12-14")).status_code == 200


# ---- lista „de refăcut” -----------------------------------------------------------------------------------------


def test_the_job_clears_the_redo_entries_it_redid(client, world):
    send_lot(client)
    hook(client, cb(f"x:{PR}:0"))
    hook(client, cb(f"x:{PR}:1", cid="c2"))
    assert len(client.get("/delivery/redo", headers=JOB).json()["items"]) == 2
    r = client.post("/delivery/redo/clear", json={"ids": ["oop-31", "nu-exista"]}, headers=JOB)
    assert [e["id"] for e in r.json()["items"]] == ["oop-13"]
    assert [e["id"] for e in client.get("/delivery/redo", headers=JOB).json()["items"]] == ["oop-13"]
    assert client.post("/delivery/redo/clear", json={"ids": ["oop-13"]}, headers=JOB).json() == {"items": []}


def test_the_redo_list_belongs_to_the_job_and_to_alex_only(client):
    assert client.get("/delivery/redo", headers=IOANA).status_code == 403
    assert client.get("/delivery/redo").status_code == 401
    assert client.post("/delivery/redo/clear", json={"ids": []}, headers=AUTH).status_code == 403
    assert client.post("/delivery/redo/clear", json={"ids": []}, headers=IOANA).status_code == 403
    assert client.post("/delivery/redo/clear", json={"ids": []}).status_code == 401
    assert client.post("/delivery/redo/clear", json={"ids": ["../x"]}, headers=JOB).status_code == 422


def test_a_rejected_item_rejected_again_replaces_its_entry(client, world, store):
    send_lot(client)
    hook(client, cb(f"x:{PR}:0"))
    hook(client, reply("primul motiv", 100 + len(world.sent())))
    store.doc_cas("batch", *(store.doc_get("batch")[0:1]), None)  # lotul s-a închis între timp
    world.files[f"{DIR}/oop-31.md"] = "sha-a"
    world.pr_state = {"state": "open", "merged": False}
    send_lot(client, lot(item("oop-31"), pr=PR))
    hook(client, cb(f"x:{PR}:0", cid="c9"))
    items = client.get("/delivery/redo", headers=JOB).json()["items"]
    assert len(items) == 1 and items[0]["reason"] is None


# ---- eșecul unei rulări ---------------------------------------------------------------------------------------


def test_a_failure_becomes_one_line_in_telegram(client, world):
    r = client.post("/delivery/failure", json={"message": "Livrarea 2026-12-14 a căzut la pasul 9 (poarta mecanică):\n  poarta a respins tot."}, headers=JOB)
    assert r.status_code == 200 and r.json() == {"ok": True}
    (text,) = world.texts()
    assert "\n" not in text and "a căzut la pasul 9" in text and "poarta a respins tot." in text
    assert world.sent()[0]["chat_id"] == int(CHAT)


def test_the_failure_route_is_the_jobs_and_needs_telegram(client, world, store):
    assert client.post("/delivery/failure", json={"message": "x"}, headers=AUTH).status_code == 403
    assert client.post("/delivery/failure", json={"message": "x"}).status_code == 401
    assert client.post("/delivery/failure", json={"message": ""}, headers=JOB).status_code == 422
    assert world.tg == []
    c = make_client(world, store, TELEGRAM_BOT_TOKEN=None)
    assert c.post("/delivery/failure", json={"message": "x"}, headers=JOB).status_code == 503
    world.tg_down = True
    assert client.post("/delivery/failure", json={"message": "x"}, headers=JOB).status_code == 502


# ---- secrete -------------------------------------------------------------------------------------------------


def test_no_secret_shows_up_in_a_response_or_in_the_logs(client, world, caplog):
    caplog.set_level("DEBUG")
    world.gh_fail["DELETE"] = 403  # GitHub întoarce un corp cu tokenul: nu are voie să iasă
    responses = [send_lot(client)]
    responses += [hook(client, cb(f"x:{PR}:0")), hook(client, cb(f"a:{PR}:0")), hook(client, cb(f"x:{PR}:0"), {}), client.get("/delivery/redo", headers=JOB)]
    responses += [client.post("/delivery/failure", json={"message": "x"}, headers=JOB), client.post("/delivery/batch", json={"x": 1}, headers=JOB)]
    log = "\n".join(r.getMessage() for r in caplog.records)
    for s in (GH_TOKEN, BOT_TOKEN, HOOK_SECRET, JOB_SECRET, SECRET, CHAT):
        assert s not in log
        for r in responses:
            assert s not in r.text
    for text in ("Care e rezultatul", "Explicație pentru"):
        assert text not in log  # nici textul itemilor


def test_the_github_token_is_validated_and_kept_out_of_repr():
    from ba_server.config import Settings

    assert make_settings(DELIVERY_GITHUB_TOKEN=GH_TOKEN).github_token == GH_TOKEN
    assert GH_TOKEN not in repr(make_settings(DELIVERY_GITHUB_TOKEN=GH_TOKEN))
    assert make_settings(DELIVERY_GITHUB_TOKEN="has space!").github_token == ""
    assert make_settings(DELIVERY_GITHUB_TOKEN="short").github_token == ""
    assert make_settings().github_token == "" and make_settings().github_repo == "alexxgalea/ba-quizz-learn"
    assert make_settings(GITHUB_REPO="x/y").github_repo == "x/y" and make_settings(GITHUB_REPO="nu un repo").github_repo == "alexxgalea/ba-quizz-learn"
    assert Settings().github_token == ""


# ---- aceleași fluxuri pe DynamoDB (moto) -------------------------------------------------------------------------


def test_the_whole_flow_works_on_dynamodb_too(dynamo_table, world):
    from ba_server.dynamo import DynamoStore

    store = DynamoStore(dynamo_table, sleep=lambda s: None)
    client = make_client(world, store)
    assert send_lot(client).status_code == 200
    assert send_lot(client).status_code == 409
    hook(client, cb(f"x:{PR}:1"))
    hook(client, reply("motiv", 100 + len(world.sent())))
    hook(client, cb(f"all:{PR}"))
    assert world.calls("PUT") and store.doc_get("batch")[1] is None
    assert client.get("/delivery/redo", headers=JOB).json()["items"][0]["reason"] == "motiv"
    assert client.post("/delivery/redo/clear", json={"ids": ["oop-13"]}, headers=JOB).json() == {"items": []}
    assert store.delivery_get()["last_batch"] == DATE
