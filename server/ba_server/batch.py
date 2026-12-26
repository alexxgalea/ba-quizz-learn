"""Lotul în Telegram (grile-zilnice, tichetul 08; ADR 0007): trimiterea lotului, hotărârile din butoane, motivul respingerii și
publicarea (merge) sau închiderea PR-ului.

Starea stă în două documente ale partiției lui Alex (`store.doc_get` / `doc_cas`, scriere condiționată de versiune):
- `batch`: lotul în așteptare `{"date", "pr", "items": [{"id", "fel", "files", "msg", "state"}], "all_msg", "done", "reminders",
  "reminded"}`; `state` = `pending` | `accepted` | `rejected`; `reminders` = câte amintiri a primit lotul (la a treia, livrarea se oprește),
  `reminded` = ziua (ora României) ultimului mesaj despre lot (lotul însuși, apoi amintirile): cel mult un mesaj pe zi. Scrierea care face ultimul item hotărât pune `done` și doar ea publică (merge sau închidere), deci două
  apăsări simultane nu fac două merge-uri. Textele itemilor nu se păstrează: după trimitere nu mai trebuie.
- `redo`: lista „de refăcut” `[{"id", "fel", "date", "reason", "ask"}]` (`ask` = id-ul mesajului cu întrebarea motivului, cât motivul n-a venit).
  Stă separat de lot ca motivul să poată veni și după ce lotul s-a publicat.

Textul unui item vine de la job ca text simplu (blocurile ``` sunt cod); serverul îl scapă (`esc`), îl pune în HTML (`<pre>`,
`<tg-spoiler>`) și îl împarte sub limita unui mesaj Telegram (4096 de caractere după parsare; numărăm HTML-ul, deci
cu rezervă). Jurnalele nu poartă texte, id-ul chat-ului, tokenul sau secretele: doar coduri fixe.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Callable

from .clock import ro_today
from .config import Settings
from .github import GitHub, GitHubError
from .http_client import HttpClient
from .store import EventStore
from .telegram import TelegramError, answer_callback, edit_reply_markup, send_message

log = logging.getLogger("ba_server.batch")

MAX_LEN = 4096  # `sendMessage` › `text`: 1–4096 de caractere după parsarea entităților
PIECE = 800  # o linie mai lungă se taie în bucăți de atâtea caractere (`&amp;` o înmulțește cu cel mult 5)
REASON_MAX = 1000
LABELS = {"grila": "Grilă nouă", "rescriere": "Rescriere", "legare": "Legare de puncte"}
ITEM_PATH_RE = re.compile(r"^src/loturi/(\d{4}-\d{2}-\d{2})/[A-Za-z0-9._-]{1,100}\.md$")


class BatchError(Exception):
    """O cerere la lot refuzată: `status` HTTP și un `code` fix pentru job."""

    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status, self.code = status, code


def esc(text: str) -> str:
    """Scapă `&`, `<`, `>` (singurele cerute în HTML la Telegram)."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---- textul mesajelor --------------------------------------------------------------------------------------


def _blocks(text: str, spoiler: bool = False) -> list[tuple[str, str]]:
    """Împarte textul în blocuri `(fel, text)`: `p` (paragraf), `code` (între ```), `spoiler` (paragraf sub spoiler)."""
    out: list[tuple[str, str]] = []
    in_code, buf = False, []

    def flush(kind: str) -> None:
        body = "\n".join(buf).strip("\n")
        if body.strip():
            if kind == "p":
                for para in re.split(r"\n\s*\n", body):
                    if para.strip():
                        out.append(("spoiler" if spoiler else "p", para.strip("\n")))
            else:
                out.append(("spoiler" if spoiler else "code", body))
        buf.clear()

    for line in text.splitlines():
        if line.strip().startswith("```"):
            flush("code" if in_code else "p")
            in_code = not in_code
            continue
        buf.append(line)
    flush("code" if in_code else "p")
    return out


def _render(kind: str, raw: str) -> str:
    if kind == "code":
        return f"<pre>{esc(raw)}</pre>"
    if kind == "spoiler":
        return f"<tg-spoiler>{esc(raw)}</tg-spoiler>"
    return esc(raw)


def _pieces(kind: str, raw: str, limit: int) -> list[str]:
    """Un bloc mai lung decât `limit` (randat), tăiat pe linii (și, la o linie uriașă, pe caractere), fiecare bucată randată separat."""
    lines: list[str] = []
    for line in raw.split("\n"):
        if len(line) > PIECE:
            lines.extend(line[i : i + PIECE] for i in range(0, len(line), PIECE))
        else:
            lines.append(line)
    out, cur = [], ""
    for line in lines:
        cand = f"{cur}\n{line}" if cur else line
        if cur and len(_render(kind, cand)) > limit:
            out.append(_render(kind, cur))
            cur = line
        else:
            cur = cand
    if cur:
        out.append(_render(kind, cur))
    return out


def split_messages(header: str, blocks: list[tuple[str, str]], limit: int = MAX_LEN) -> list[str]:
    """Pachetează blocurile în mesaje HTML de cel mult `limit` de caractere. Un bloc întreg stă într-un singur mesaj cât încape;
    unul mai lung se taie pe linii (codul rămâne în `<pre>` în fiecare bucată). Antetul e în primul mesaj."""
    rendered: list[str] = []
    for kind, raw in blocks:
        r = _render(kind, raw)
        rendered.extend([r] if len(r) <= limit - len(header) - 2 else _pieces(kind, raw, limit - len(header) - 2))
    msgs: list[str] = []
    cur = header
    for r in rendered:
        cand = f"{cur}\n\n{r}" if cur else r
        if cur and len(cand) > limit:
            msgs.append(cur)
            cur = r
        else:
            cur = cand
    if cur:
        msgs.append(cur)
    return msgs


def item_messages(item: dict[str, Any], n: int, total: int) -> list[str]:
    """Mesajele HTML ale unui item: antet, textul (cod în `<pre>`) și, la o rescriere, explicația veche sub spoiler."""
    header = f"<b>[{n}/{total}] {LABELS.get(item['fel'], item['fel'])} · {esc(item['id'])}</b>"
    blocks = _blocks(item["text"])
    if item.get("old"):
        blocks.append(("p", "Explicația veche (atinge ca s-o vezi):"))
        blocks.extend(_blocks(item["old"], spoiler=True))
    return split_messages(header, blocks)


# ---- butoane -------------------------------------------------------------------------------------------------


def _kb(rows: list[list[tuple[str, str]]]) -> dict[str, Any]:
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}


def item_keyboard(pr: int, idx: int) -> dict[str, Any]:
    return _kb([[("✓ Acceptă", f"a:{pr}:{idx}"), ("✗ Respinge", f"x:{pr}:{idx}")]])


def all_keyboard(pr: int) -> dict[str, Any]:
    return _kb([[("Acceptă tot ce a rămas", f"all:{pr}")]])


def retry_keyboard(pr: int) -> dict[str, Any]:
    return _kb([[("Reîncearcă publicarea", f"r:{pr}")]])


def decided_keyboard(label: str) -> dict[str, Any]:
    return _kb([[(label, "n:0")]])


NO_KEYBOARD: dict[str, Any] = {"inline_keyboard": []}


# ---- contextul unei cereri -----------------------------------------------------------------------------------


@dataclass
class Ctx:
    settings: Settings
    store: EventStore
    http: HttpClient
    ro_today: Callable[[], str] = ro_today  # ziua calendaristică a României; testele dau una fixă

    @property
    def token(self) -> str:
        return self.settings.telegram_bot_token

    @property
    def chat(self) -> str:
        return self.settings.telegram_chat_id

    def github(self) -> GitHub:
        return GitHub(self.http, self.settings.github_token, self.settings.github_repo)

    def say(self, text: str, **kw: Any) -> int | None:
        return send_message(self.http, self.token, self.chat, text, **kw)


def mutate(store: EventStore, name: str, fn: Callable[[Any], Any]) -> tuple[Any, Any]:
    """Citește documentul, aplică `fn(date) -> date nouă` (sau ridică `Skip`) și scrie condiționat de versiune; reia de
    la citire cât timp altcineva a scris între timp. Întoarce `(vechi, nou)`; `(vechi, vechi)` dacă `fn` a ridicat `Skip`."""
    for _ in range(8):
        version, old = store.doc_get(name)
        try:
            new = fn(_copy(old))
        except Skip:
            return old, old
        if store.doc_cas(name, version, new):
            return old, new
    raise RuntimeError("doc_cas: too many conflicts")


class Skip(Exception):
    """`fn` din `mutate` nu are nimic de scris."""


def _copy(x: Any) -> Any:
    import copy

    return copy.deepcopy(x)


def decided(batch: dict[str, Any]) -> bool:
    return all(i["state"] != "pending" for i in batch["items"])


# ---- primirea lotului ----------------------------------------------------------------------------------------


def receive(ctx: Ctx, date: str, pr: int, items: list[dict[str, Any]]) -> dict[str, Any]:
    """Lotul de la job: verifică, salvează, trimite un mesaj pe item (butoane ✓ / ✗ pe ultimul mesaj al itemului) și, la final,
    „Acceptă tot ce a rămas”. Ridică `BatchError` (503 neconfigurat, 409 lot deschis, 422 PR neacceptabil, 502 rețea)."""
    s = ctx.settings
    if not (s.telegram_bot_token and s.telegram_chat_id and s.github_token):
        raise BatchError(503, "delivery_not_configured")
    version, current = ctx.store.doc_get("batch")
    if current is not None and current.get("done") and decided(current):
        # Un lot rămas hotărât și „terminat” înseamnă că a căzut procesul între hotărâre și merge (altfel `finish` l-ar fi golit):
        # PR-ul lui e încă deschis. Îl publicăm întâi; dacă nici acum nu merge, lotul rămâne (redeschis) și cel nou așteaptă.
        if not finish(ctx, current):
            raise BatchError(409, "batch_pending")
        version, current = ctx.store.doc_get("batch")
    if current is not None and not current.get("done"):
        raise BatchError(409, "batch_pending")
    gh = ctx.github()
    try:
        pull = gh.pr(pr)
        if pull["state"] == "open" and not pull["merged"]:
            # Fiecare fișier al fiecărui item trebuie să fie pe ramura PR-ului: la ✗, un path greșit ar șterge „nimic” (404 = deja șters)
            # și itemul respins s-ar publica totuși la merge.
            missing = [f for i in items for f in i["files"] if not gh.has_file(f, pull["branch"])]
    except GitHubError as err:
        raise BatchError(404 if err.status == 404 else 502, "pr_not_found" if err.status == 404 else "github_unreachable") from None
    if pull["state"] != "open" or pull["merged"]:
        raise BatchError(422, "pr_not_open")
    if missing:
        raise BatchError(422, "file_not_on_pr")
    batch = {
        "date": date,
        "pr": pr,
        "items": [{"id": i["id"], "fel": i["fel"], "files": list(i["files"]), "msg": None, "state": "pending"} for i in items],
        "all_msg": None,
        "done": False,
        "reminders": 0,
        "reminded": ctx.ro_today(),  # lotul e mesajul de azi: prima amintire vine mâine
    }
    if not ctx.store.doc_cas("batch", version, batch):
        raise BatchError(409, "batch_pending")
    try:
        msgs: list[int | None] = []
        total = len(items)
        for idx, item in enumerate(items):
            parts = item_messages(item, idx + 1, total)
            last = None
            for k, html in enumerate(parts):
                keyboard = item_keyboard(pr, idx) if k == len(parts) - 1 else None
                last = ctx.say(html, html=True, reply_markup=keyboard)
            msgs.append(last)
        all_msg = ctx.say(f"Lotul {date}: ai hotărât itemii de mai sus?", reply_markup=all_keyboard(pr))
    except TelegramError:
        _drop(ctx.store, pr)
        raise BatchError(502, "telegram_unreachable") from None

    def attach(b: Any) -> Any:
        if b is None or b.get("pr") != pr:
            raise Skip
        for it, mid in zip(b["items"], msgs):
            it["msg"] = mid
        b["all_msg"] = all_msg
        return b

    mutate(ctx.store, "batch", attach)
    ctx.store.delivery_update({"last_batch": date})
    return {"ok": True, "items": len(items)}


def _drop(store: EventStore, pr: int) -> None:
    """Golește lotul în așteptare, dacă e al PR-ului `pr`."""

    def clear(b: Any) -> Any:
        if b is None or b.get("pr") != pr:
            raise Skip
        return None

    mutate(store, "batch", clear)


# ---- butoanele -------------------------------------------------------------------------------------------------


def on_callback(ctx: Ctx, cq: dict[str, Any]) -> None:
    """`callback_query` de la chat-ul lui Alex (verificat de apelant). Un buton al unui lot vechi, un item deja hotărât sau
    un buton necunoscut primesc doar un răspuns scurt, fără efect."""
    cid = cq.get("id")
    if not isinstance(cid, str):
        return
    data = cq.get("data") if isinstance(cq.get("data"), str) else ""
    kind, _, rest = data.partition(":")
    parts = rest.split(":")
    try:
        pr = int(parts[0])
        idx = int(parts[1]) if len(parts) > 1 else -1
    except ValueError:
        kind, pr, idx = "", 0, -1
    if kind not in ("a", "x", "all", "r"):
        _answer(ctx, cid, "")
        return
    version, batch = ctx.store.doc_get("batch")
    if batch is None or batch["pr"] != pr or batch.get("done"):
        _answer(ctx, cid, "Lotul acesta nu mai e activ.")
        return
    if kind == "all":
        _accept_rest(ctx, cid, pr)
        return
    if kind == "r":
        _retry(ctx, cid, pr, cq.get("message"))
        return
    if not 0 <= idx < len(batch["items"]) or batch["items"][idx]["state"] != "pending":
        _answer(ctx, cid, "Itemul e deja hotărât.")
        return
    if kind == "a":
        _accept(ctx, cid, pr, idx)
    else:
        _reject(ctx, cid, pr, idx, batch)


def _answer(ctx: Ctx, cid: str, text: str, alert: bool = False) -> None:
    try:
        answer_callback(ctx.http, ctx.token, cid, text, alert=alert)
    except TelegramError as err:
        log.warning("callback not answered: %s", err)


def _set_markup(ctx: Ctx, mid: int | None, markup: dict[str, Any]) -> None:
    if mid is None:
        return
    try:
        edit_reply_markup(ctx.http, ctx.token, ctx.chat, mid, markup)
    except TelegramError as err:
        log.warning("buttons not updated: %s", err)


def _decide(ctx: Ctx, pr: int, changes: dict[int, str]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Pune stările din `changes` (indice → stare) pe itemii încă nehotărâți (sau, la respingere, și peste unul acceptat: fișierele
    lui au plecat deja din PR). Întoarce `(lotul de dinainte, lotul nou)`; `(x, x)` dacă n-a schimbat nimic (lot încheiat sau
    itemi deja hotărâți de altă cerere). Cine vrea să știe dacă a hotărât el, nu altcineva: `_won`; cine a hotărât ultimul item: `_finishing`."""

    def apply(b: Any) -> Any:
        if b is None or b["pr"] != pr or b.get("done"):
            raise Skip
        changed = False
        for idx, state in changes.items():
            it = b["items"][idx]
            if it["state"] == "pending" or (state == "rejected" and it["state"] != "rejected"):
                it["state"] = state
                changed = True
        if not changed:
            raise Skip
        if decided(b):
            b["done"] = True
        return b

    return mutate(ctx.store, "batch", apply)


def _won(old: dict[str, Any] | None, new: dict[str, Any] | None) -> list[int]:
    """Indicii itemilor pe care scrierea asta i-a hotărât (nu altă cerere, nici o scriere sărită)."""
    if old is None or new is None or old is new:
        return []
    return [i for i, (a, b) in enumerate(zip(old["items"], new["items"])) if a["state"] != b["state"]]


def _finishing(old: dict[str, Any] | None, new: dict[str, Any] | None) -> bool:
    return new is not None and bool(new.get("done")) and not (old or {}).get("done")


def _accept(ctx: Ctx, cid: str, pr: int, idx: int) -> None:
    old, batch = _decide(ctx, pr, {idx: "accepted"})
    won = bool(_won(old, batch))
    _answer(ctx, cid, "Acceptat." if won else "Itemul e deja hotărât.")
    if batch is None or not won:
        return
    _set_markup(ctx, batch["items"][idx]["msg"], decided_keyboard("✓ Acceptat"))
    if _finishing(old, batch):
        finish(ctx, batch)


def _accept_rest(ctx: Ctx, cid: str, pr: int) -> None:
    _, batch = ctx.store.doc_get("batch")
    if batch is None or batch["pr"] != pr or batch.get("done"):
        _answer(ctx, cid, "Lotul acesta nu mai e activ.")
        return
    pending = [i for i, it in enumerate(batch["items"]) if it["state"] == "pending"]
    old, new = _decide(ctx, pr, {i: "accepted" for i in pending})
    won = _won(old, new)
    if not won:
        # Nimic de hotărât (deja hotărât) sau lotul s-a încheiat între timp: nu spunem „Am acceptat”.
        _answer(ctx, cid, "Nu mai e nimic nehotărât." if not pending and new is not None else "Lotul acesta nu mai e activ.")
        return
    _answer(ctx, cid, "Am acceptat ce a rămas.")
    for i in won:
        _set_markup(ctx, new["items"][i]["msg"], decided_keyboard("✓ Acceptat"))
    if _finishing(old, new):
        finish(ctx, new)


def _reject(ctx: Ctx, cid: str, pr: int, idx: int, batch: dict[str, Any]) -> None:
    item = batch["items"][idx]
    try:
        gh = ctx.github()
        branch = gh.pr(pr)["branch"]
        gh.delete_files(item["files"], branch, f"Lot {batch['date']}: scos {item['id']} (respins din Telegram)")
    except GitHubError as err:
        log.warning("reject failed: %s", err)
        _answer(ctx, cid, "N-am putut șterge fișierele itemului din PR. Încearcă din nou.", alert=True)
        return
    # Doar cererea care hotărăște itemul (revendicarea e scrierea condiționată de versiune) scrie lista „de refăcut” și pune întrebarea:
    # două apăsări simultane pe ✗ n-au voie să trimită întrebarea de două ori, nici să-i șteargă a doua scriere legătura primei.
    old, new = _decide(ctx, pr, {idx: "rejected"})
    if idx not in _won(old, new):
        _answer(ctx, cid, "Itemul e deja hotărât.")
        return
    entry = {"id": item["id"], "fel": item["fel"], "date": batch["date"], "reason": None, "ask": None}
    mutate(ctx.store, "redo", lambda r: [e for e in (r or []) if e["id"] != item["id"]] + [entry])
    _answer(ctx, cid, "Respins.")
    _set_markup(ctx, item["msg"], decided_keyboard("✗ Respins"))
    try:
        ask = ctx.say(
            f"De ce ai respins {item['id']}? Răspunde la acest mesaj cu motivul (opțional: fără răspuns, respingerea rămâne fără motiv).",
            reply_markup={"force_reply": True, "input_field_placeholder": "Motivul (opțional)"},
        )
    except TelegramError as err:
        log.warning("reason not asked: %s", err)
        ask = None
    if ask is not None:
        mutate(ctx.store, "redo", lambda r: [dict(e, ask=ask) if e["id"] == item["id"] else e for e in (r or [])])
    if _finishing(old, new):
        finish(ctx, new)


# ---- sfârșitul lotului ---------------------------------------------------------------------------------------


def finish(ctx: Ctx, batch: dict[str, Any]) -> bool:
    """Toți itemii hotărâți (`done` e pus): merge (commit de merge) dacă a rămas vreun item acceptat, altfel închide PR-ul; apoi
    golește lotul și spune lui Alex. Dacă GitHub refuză, lotul NU se golește: se redeschide (`done` False, toți itemii hotărâți) și
    mesajul de eroare poartă butonul „Reîncearcă publicarea” (`r:<pr>`, `_retry`); la fel îl reia `receive` al lotului următor.
    Întoarce True dacă lotul s-a încheiat."""
    accepted = sum(1 for i in batch["items"] if i["state"] == "accepted")
    rejected = len(batch["items"]) - accepted
    pr, date = batch["pr"], batch["date"]
    _set_markup(ctx, batch.get("all_msg"), NO_KEYBOARD)
    keyboard = None
    ok = True
    try:
        gh = ctx.github()
        pull = gh.pr(pr)
        if pull["state"] != "open" or pull["merged"]:
            # Reluare după o cădere: PR-ul a fost îmbinat sau închis între timp, deci nu mai facem nimic pe el.
            text = f"Lotul {date}: PR-ul #{pr} nu mai e deschis ({'îmbinat' if pull['merged'] else 'închis'}), deci nu mai fac nimic pe el."
        elif accepted:
            gh.merge(pr, f"Lot {date}: {accepted} acceptate din Telegram")
            text = f"Lotul {date} se publică în câteva minute ({accepted} acceptate, {rejected} respinse)."
        else:
            gh.close(pr)
            text = f"Lotul {date} a fost respins în întregime: am închis PR-ul #{pr}."
    except GitHubError as err:
        log.warning("finish failed: %s", err)
        ok, keyboard = False, retry_keyboard(pr)
        text = (
            f"N-am putut {'îmbina' if accepted else 'închide'} PR-ul #{pr} ({err.status or 'rețea'}). Hotărârile tale sunt salvate: "
            "apasă butonul ca să reîncerc, sau fă-o de mână."
        )
    if ok:
        _drop(ctx.store, pr)
    else:
        _reopen(ctx.store, pr)
    try:
        ctx.say(text, reply_markup=keyboard)
    except TelegramError as err:
        log.warning("closing message not sent: %s", err)
    return ok


def _reopen(store: EventStore, pr: int) -> None:
    """Publicarea a eșuat: lotul (toți itemii hotărâți) rămâne, nepublicat, ca să se poată reîncerca."""

    def back(b: Any) -> Any:
        if b is None or b.get("pr") != pr or not b.get("done"):
            raise Skip
        b["done"] = False
        return b

    mutate(store, "batch", back)


def _retry(ctx: Ctx, cid: str, pr: int, message: Any) -> None:
    """„Reîncearcă publicarea”: doar pe un lot cu toți itemii hotărâți și nepublicat; revendică încheierea la fel ca ultima hotărâre
    (două apăsări nu fac două merge-uri)."""
    claimed: list[bool] = []

    def claim(b: Any) -> Any:
        claimed.clear()
        if b is None or b["pr"] != pr or b.get("done") or not decided(b):
            raise Skip
        b["done"] = True
        claimed.append(True)
        return b

    _, new = mutate(ctx.store, "batch", claim)
    if not claimed or new is None:
        _answer(ctx, cid, "Mai sunt itemi nehotărâți." if new is not None and not new.get("done") else "Lotul acesta nu mai e activ.")
        return
    _answer(ctx, cid, "Reîncerc.")
    mid = message.get("message_id") if isinstance(message, dict) else None
    _set_markup(ctx, mid if isinstance(mid, int) and not isinstance(mid, bool) else None, NO_KEYBOARD)
    finish(ctx, new)


# ---- motivul respingerii -------------------------------------------------------------------------------------


def on_reply(ctx: Ctx, to_message_id: int, text: str) -> None:
    """Un text trimis ca răspuns la întrebarea „De ce?”: devine motivul itemului respins. Alt răspuns se ignoră."""
    reason = " ".join(text.split())[:REASON_MAX]
    if not reason:
        return
    found: list[str] = []

    def apply(r: Any) -> Any:
        hit = [e for e in (r or []) if e.get("ask") == to_message_id]
        if not hit:
            raise Skip
        found.append(hit[0]["id"])
        return [dict(e, reason=reason, ask=None) if e is hit[0] else e for e in r]

    mutate(ctx.store, "redo", apply)
    if found:
        try:
            ctx.say(f"Am notat motivul pentru {found[0]}.")
        except TelegramError as err:
            log.warning("reason not confirmed: %s", err)


def redo_list(store: EventStore) -> list[dict[str, Any]]:
    """Lista „de refăcut” pentru job: `[{id, fel, date, reason}]` (fără id-ul mesajului)."""
    _, redo = store.doc_get("redo")
    return [{k: e[k] for k in ("id", "fel", "date", "reason")} for e in (redo or [])]


def redo_clear(store: EventStore, ids: list[str]) -> list[dict[str, Any]]:
    mutate(store, "redo", lambda r: [e for e in (r or []) if e["id"] not in ids] or None)
    return redo_list(store)


# ---- un singur lot în așteptare: amintirea (tichetul 09) ---------------------------------------------------------


REMIND_STOP_AT = 3  # a treia amintire oprește livrarea


def pending_summary(store: EventStore) -> dict[str, Any] | None:
    """Lotul în așteptare, pentru aplicație și job: `{date, pr, left, total, reminders}`; None dacă nu așteaptă niciunul. Un `done`
    rămas după un crash nu e în așteptare."""
    _, b = store.doc_get("batch")
    if b is None or b.get("done"):
        return None
    items = b["items"]
    return {
        "date": b["date"],
        "pr": b["pr"],
        "left": sum(1 for i in items if i["state"] == "pending"),
        "total": len(items),
        "reminders": b.get("reminders", 0),
    }


def reset_reminders(store: EventStore) -> None:
    """Repornirea livrării (din aplicație sau cu `/porneste`) începe numărătoarea de la zero; ziua ultimului mesaj rămâne."""

    def zero(b: Any) -> Any:
        if b is None or b.get("done") or not b.get("reminders"):
            raise Skip
        b["reminders"] = 0
        return b

    mutate(store, "batch", zero)


def _reminder_text(b: dict[str, Any], n: int) -> str:
    left = sum(1 for i in b["items"] if i["state"] == "pending")
    if not left:  # hotărât, dar PR-ul nepublicat (GitHub a refuzat): se reîncearcă din buton
        head = f"Lotul {b['date']} (PR #{b['pr']}) e hotărât, dar nu s-a publicat încă."
        if n >= REMIND_STOP_AT:
            return f"{head}\nAceasta e a {n}-a amintire, deci am oprit livrarea zilnică. Apasă „Reîncearcă publicarea” (sau fă-o de mână), apoi o pornești cu /porneste."
        return f"{head}\nAmintirea {n} din {REMIND_STOP_AT}. Apasă „Reîncearcă publicarea” sau fă-o de mână; cât așteaptă, nu fac alt lot."
    head = f"Lotul {b['date']} (PR #{b['pr']}) așteaptă răspunsul tău: {left} din {len(b['items'])} itemi nehotărâți."
    if n >= REMIND_STOP_AT:
        return (
            f"{head}\nAceasta e a {n}-a amintire, deci am oprit livrarea zilnică: nu fac alt lot cât acesta e deschis. "
            "O pornești din aplicație (Progres › Setări › Livrarea zilnică) sau cu /porneste, după ce hotărăști lotul."
        )
    return f"{head}\nAmintirea {n} din {REMIND_STOP_AT}. Hotărăște-i din mesajele lotului sau cu butonul de mai jos; cât așteaptă, nu fac alt lot."


def remind(ctx: Ctx) -> dict[str, Any]:
    """Amintirea pentru lotul deschis (jobul o cere în loc să facă un lot nou). Cel mult un mesaj pe zi (ora României); a treia
    amintire trimite un singur mesaj, de oprire, și oprește livrarea. Fără lot deschis, cu livrarea oprită sau cu mesajul deja
    trimis azi: nu trimite nimic și spune de ce (`reason`). Ridică `BatchError` (503 neconfigurat, 502 Telegram)."""
    s = ctx.settings
    if not (s.telegram_bot_token and s.telegram_chat_id):
        raise BatchError(503, "delivery_not_configured")
    if not ctx.store.delivery_get().get("on"):
        return {"ok": True, "sent": False, "reason": "delivery_off"}
    today = ctx.ro_today()
    claim: dict[str, Any] = {}

    def take(b: Any) -> Any:
        claim.clear()
        if b is None or b.get("done"):
            claim["why"] = "no_batch"
            raise Skip
        if b.get("reminded") == today:
            claim.update(why="already_today", n=b.get("reminders", 0))
            raise Skip
        claim.update(pr=b["pr"], prev=(b.get("reminders", 0), b.get("reminded")))
        b["reminders"] = claim["prev"][0] + 1
        b["reminded"] = today
        return b

    _, b = mutate(ctx.store, "batch", take)
    if "why" in claim:
        out: dict[str, Any] = {"ok": True, "sent": False, "reason": claim["why"]}
        if "n" in claim:
            out["reminders"] = claim["n"]
        return out
    n = b["reminders"]
    stop = n >= REMIND_STOP_AT
    try:
        undecided = any(i["state"] == "pending" for i in b["items"])
        keyboard = None if stop and undecided else (all_keyboard(b["pr"]) if undecided else retry_keyboard(b["pr"]))
        ctx.say(_reminder_text(b, n), reply_markup=keyboard)
    except TelegramError:
        _unclaim(ctx.store, claim["pr"], n, claim["prev"])
        raise BatchError(502, "telegram_unreachable") from None
    if stop:
        ctx.store.delivery_update({"on": False})
    return {"ok": True, "sent": True, "reminders": n, "stopped": stop}


def _unclaim(store: EventStore, pr: int, n: int, prev: tuple[int, Any]) -> None:
    """Mesajul n-a plecat: numărătoarea și ziua revin la ce erau, ca jobul să poată reîncerca."""

    def back(b: Any) -> Any:
        if b is None or b.get("pr") != pr or b.get("reminders") != n:
            raise Skip
        b["reminders"], b["reminded"] = prev
        return b

    mutate(store, "batch", back)


def nothing_to_do(ctx: Ctx, reason: str | None) -> None:
    """„Nimic de făcut”: mesajul către Alex, apoi livrarea se oprește. Dacă mesajul nu pleacă, livrarea rămâne pornită (ridică
    `BatchError` 502) și jobul spune din nou mâine."""
    s = ctx.settings
    if not (s.telegram_bot_token and s.telegram_chat_id):
        raise BatchError(503, "delivery_not_configured")
    why = " ".join((reason or "").split())[:300] or "nu mai e niciun modul de livrat și nicio temă în listă"
    try:
        ctx.say(f"Nimic de făcut: {why}.\nAm oprit livrarea zilnică. Adaugă teme în lista ta și pornește-o cu /porneste (sau din aplicație).")
    except TelegramError:
        raise BatchError(502, "telegram_unreachable") from None
    ctx.store.delivery_update({"on": False})
