"""Ceasul livrării zilnice (ADR 0008): o funcție Lambda separată, pornită zilnic la 11:40, ora României, de EventBridge Scheduler
(`template.yaml`, `TickFunction`). Hotărăște ea dacă pornește taskul de pe claude.ai, prin API trigger: taskul nu mai are ceas
propriu, deci cu livrarea oprită nu pornește nicio sesiune și nu se consumă abonamentul.

La fiecare invocare (`tick`):
1. fără `ROUTINE_FIRE_URL` și `ROUTINE_TOKEN` (amândouă, cu forma cerută): nimic (`not_configured`);
2. livrarea oprită (`DLV.on`): nimic (`delivery_off`);
3. un lot în așteptare: amintirea, trimisă de aici (`batch.remind`: cel mult una pe zi, a treia oprește livrarea), fără Claude
   (`batch_pending`);
4. altfel pornește taskul (`POST <fire url>`, corp `{}`), o singură dată pe zi (ora României): ziua se ia înainte de apel în
   documentul `tick` și se dă înapoi dacă apelul pică, ca o reîncercare să poată porni rularea. Un eșec îi ajunge lui Alex în
   Telegram, într-un rând, cu indiciul pentru 400 (taskul pe pauză sau șters în claude.ai) și 401 / 403 (tokenul).

Endpointul „fire” (platform.claude.com/docs/en/api/claude-code/routines-fire, code.claude.com/docs/en/routines, citite pe
2026-12-21): `POST https://api.anthropic.com/v1/claude_code/routines/<trig_…>/fire`, `Authorization: Bearer <token per task>`,
`anthropic-version: 2023-06-01` (acceptă orice versiune de atunci încoace), `anthropic-beta: experimental-cc-routine-2026-04-01`
(cerut de prima pagină, opțional pe a doua); corpul are doar `text`, opțional. Rularea consumă abonamentul claude.ai, nu API
plătit per token. Întoarce după ce sesiunea e creată, fără cheie de idempotență: de aici documentul `tick`. Funcția e în research
preview: forma se poate schimba.

Tokenul și adresa taskului nu apar în jurnale, în rezultat sau în mesaje: erorile poartă coduri fixe.

`python3 -m ba_server.tick check`: îl cheamă `deploy.sh`, verifică forma celor două variabile, fără să le afișeze.
"""
from __future__ import annotations

import logging
import os
import sys
from typing import Any

from .batch import BatchError, Ctx, Skip, mutate, pending_summary, remind
from .config import ROUTINE_FIRE_URL_RE, ROUTINE_TOKEN_RE, Settings
from .http_client import HttpClient, HttpError, UrllibClient
from .telegram import TelegramError

log = logging.getLogger("ba_server.tick")

FIRE_TIMEOUT_S = 20.0
ANTHROPIC_VERSION = "2023-06-01"
ROUTINE_BETA = "experimental-cc-routine-2026-04-01"


class FireError(Exception):
    """Taskul n-a pornit. Mesajul e un cod fix (`fire: refused (HTTP 401)`), fără token sau adresă."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def fire(http: HttpClient, url: str, token: str) -> None:
    headers = {
        "Authorization": f"Bearer {token}",
        "anthropic-version": ANTHROPIC_VERSION,
        "anthropic-beta": ROUTINE_BETA,
    }
    try:
        res = http.post_json(url, headers, {}, FIRE_TIMEOUT_S)
    except HttpError:
        raise FireError("fire: unreachable") from None
    if not 200 <= res.status < 300:
        raise FireError(f"fire: refused (HTTP {res.status})", res.status)


def _hint(status: int) -> str:
    if status == 400:
        return " Taskul e probabil pe pauză sau șters în claude.ai (claude.ai/code/routines)."
    if status in (401, 403):
        return " Tokenul taskului nu mai e bun: generează altul în claude.ai/code/routines și relansează serverul cu el."
    if status == 429:
        return " Limita de rulări a taskului e atinsă; mâine merge din nou."
    return ""


def _failure_text(err: FireError, day: str) -> str:
    return f"⚠ Ceasul livrării n-a putut porni rularea din {day} ({err}).{_hint(err.status)}"


def tick(ctx: Ctx) -> dict[str, Any]:
    s, store = ctx.settings, ctx.store
    if not (s.routine_fire_url and s.routine_token):
        return {"fired": False, "reason": "not_configured"}
    if not store.delivery_get().get("on"):
        return {"fired": False, "reason": "delivery_off"}
    if pending_summary(store) is not None:
        try:
            reminder = remind(ctx)
        except BatchError as err:
            log.error("tick: amintirea n-a mers (%s)", err.code)
            reminder = {"ok": False, "error": err.code}
        return {"fired": False, "reason": "batch_pending", "reminder": reminder}

    today = ctx.ro_today()
    prev: dict[str, Any] = {}

    def take(doc: Any) -> Any:
        prev.clear()  # `mutate` reia de la citire după o scriere concurentă: contează doar ultima încercare
        if isinstance(doc, dict) and doc.get("fired") == today:
            raise Skip
        prev["doc"] = doc
        return {**(doc if isinstance(doc, dict) else {}), "fired": today}

    mutate(store, "tick", take)
    if "doc" not in prev:
        return {"fired": False, "reason": "already_today"}
    try:
        fire(ctx.http, s.routine_fire_url, s.routine_token)
    except FireError as err:
        _give_back(store, today, prev["doc"])
        log.error("tick: %s", err)
        if s.telegram_bot_token and s.telegram_chat_id:
            try:
                ctx.say(_failure_text(err, today))
            except TelegramError:
                log.error("tick: nici mesajul de eșec n-a plecat")
        return {"fired": False, "reason": "fire_failed", "error": str(err)}
    log.info("tick: rularea din %s a pornit", today)
    return {"fired": True, "date": today}


def _give_back(store: Any, today: str, before: Any) -> None:
    """Pornirea a picat: ziua revine la ce era, ca o reîncercare (a Scheduler-ului sau de mână) să poată porni rularea."""

    def back(doc: Any) -> Any:
        if not isinstance(doc, dict) or doc.get("fired") != today:
            raise Skip
        return before

    mutate(store, "tick", back)


def _ctx_from_env() -> Ctx:
    from .dynamo import DynamoStore

    settings = Settings.from_env()
    return Ctx(settings, DynamoStore.from_settings(settings), UrllibClient())


def handler(event: Any, context: Any) -> dict[str, Any]:
    """Intrarea Lambda (`Handler: ba_server.tick.handler`). Evenimentul Scheduler-ului nu poartă nimic de folosit."""
    logging.getLogger().setLevel(logging.INFO)
    result = tick(_ctx_from_env())
    log.info("tick: %s", result.get("reason", "fired"))
    return result


def check(env: dict[str, str]) -> list[str]:
    """Problemele de formă ale celor două variabile (fără valori)."""
    problems = []
    if not ROUTINE_FIRE_URL_RE.match(env.get("ROUTINE_FIRE_URL", "").strip()):
        problems.append("ROUTINE_FIRE_URL nu e adresa „Fire URL” a unui task (https://api.anthropic.com/v1/claude_code/routines/trig_…/fire)")
    if not ROUTINE_TOKEN_RE.match(env.get("ROUTINE_TOKEN", "").strip()):
        problems.append("ROUTINE_TOKEN nu are forma unui token de task (sk-ant-oat01-…)")
    return problems


def main(argv: list[str], env: dict[str, str] | None = None) -> int:
    e = dict(os.environ if env is None else env)
    if len(argv) != 2 or argv[1] != "check":
        print("Folosire: python3 -m ba_server.tick check", file=sys.stderr)
        return 2
    problems = check(e)
    for p in problems:
        print(f"Ceasul livrării: {p}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
