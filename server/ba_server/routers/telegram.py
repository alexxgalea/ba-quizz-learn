"""POST /telegram/webhook: webhook-ul botului Telegram (grile-zilnice, tichetul 07; ADR 0007).

Telegram nu știe de secretul aplicației. Cererea se acceptă doar cu secretul webhook-ului în antetul
`X-Telegram-Bot-Api-Secret-Token` (altfel 401, fără niciun efect) și doar de la chat-ul lui Alex (`TELEGRAM_CHAT_ID`):
orice alt chat primește 200 și nimic altceva (un non-2xx l-ar face pe Telegram să reîncerce mesajul străin). Fără
secretul webhook-ului sau fără id-ul chat-ului configurat, ruta refuză tot.

Comenzile: `/opreste`, `/porneste` (schimbă comutatorul), `/stare` (îl raportează); o altă comandă primește lista lor.
Un text care nu începe cu `/` contează doar ca răspuns la întrebarea „De ce?” a unui ✗ (motivul respingerii; `batch.on_reply`), altfel se ignoră.
Butoanele lotului (`callback_query`, tichetul 08): ✓ / ✗ pe item și „Acceptă tot ce a rămas” (`batch.on_callback`); la fel, doar de la chat-ul lui Alex. Trimiterea răspunsului
poate pica fără să strice nimic: starea s-a schimbat deja, iar webhook-ul răspunde tot 200.

`PUBLIC = True`: aici nu există secret de cont; verificarea e `verify_webhook_secret`, pusă pe fiecare rută a modulului.
Jurnalele nu poartă textul mesajului, id-ul chat-ului, tokenul sau secretele.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Request

from .. import batch as batches
from ..auth import same
from ..batch import Ctx
from ..config import Settings
from ..delivery import HELP, STARTED, STOPPED, full_state, main_store, set_on, state_text
from ..deps import get_settings
from ..http_client import HttpClient, get_http
from ..store import EventStore
from ..telegram import TelegramError, answer_callback, send_message

PUBLIC = True

log = logging.getLogger("ba_server.telegram")
router = APIRouter()


def verify_webhook_secret(request: Request, settings: Settings = Depends(get_settings)) -> None:
    given = request.headers.get("x-telegram-bot-api-secret-token", "")
    if not same(given, settings.telegram_webhook_secret) or not settings.telegram_chat_id:
        log.warning("webhook refused: secret")
        raise HTTPException(status_code=401, detail="unauthorized")


def _command(text: str) -> str:
    """`/Opreste@bot acum` -> `opreste`; "" dacă textul nu începe cu `/`."""
    if len(text) < 2 or text[0] != "/" or text[1].isspace():
        return ""
    return text[1:].split(None, 1)[0].split("@", 1)[0].lower()


def _callback(ctx: Ctx, cq: dict[str, Any]) -> None:
    """Butonul unui lot: doar din chat-ul lui Alex. Orice eșec se loghează fără conținut și răspunde tot 200."""
    msg = cq.get("message")
    chat = msg.get("chat") if isinstance(msg, dict) else None
    chat_id = chat.get("id") if isinstance(chat, dict) else None
    if isinstance(chat_id, bool) or not isinstance(chat_id, int) or not same(str(chat_id), ctx.settings.telegram_chat_id):
        log.warning("callback ignored: other chat")
        return
    if not ctx.settings.telegram_bot_token:
        return
    try:
        batches.on_callback(ctx, cq)
    except Exception as err:  # noqa: BLE001
        log.warning("callback failed: %s", type(err).__name__)
        # Fără răspuns, butonul rămâne cu rotița; Alex trebuie să știe că poate apăsa din nou.
        cid = cq.get("id")
        if isinstance(cid, str):
            try:
                answer_callback(ctx.http, ctx.settings.telegram_bot_token, cid, "Încearcă din nou.", alert=True)
            except Exception as err2:  # noqa: BLE001
                log.warning("callback not answered: %s", type(err2).__name__)


@router.post("/telegram/webhook", dependencies=[Depends(verify_webhook_secret)])
def webhook(
    payload: dict[str, Any] = Body(...),
    settings: Settings = Depends(get_settings),
    store: EventStore = Depends(main_store),
    http: HttpClient = Depends(get_http),
) -> dict[str, bool]:
    cq = payload.get("callback_query")
    if isinstance(cq, dict):
        _callback(Ctx(settings, store, http), cq)
        return {"ok": True}
    msg = payload.get("message")
    chat = msg.get("chat") if isinstance(msg, dict) else None
    text = msg.get("text") if isinstance(msg, dict) else None
    chat_id = chat.get("id") if isinstance(chat, dict) else None
    if isinstance(chat_id, bool) or not isinstance(chat_id, int) or not isinstance(text, str):
        return {"ok": True}
    if not same(str(chat_id), settings.telegram_chat_id):
        log.warning("webhook ignored: other chat")
        return {"ok": True}
    command = _command(text)
    if not command:
        replied = msg.get("reply_to_message") if isinstance(msg, dict) else None
        mid = replied.get("message_id") if isinstance(replied, dict) else None
        if isinstance(mid, int) and not isinstance(mid, bool) and settings.telegram_bot_token:
            try:
                batches.on_reply(Ctx(settings, store, http), mid, text)
            except Exception as err:  # noqa: BLE001 — un 5xx l-ar face pe Telegram să reîncerce același mesaj
                log.warning("reply failed: %s", type(err).__name__)
        return {"ok": True}
    if command == "opreste":
        set_on(store, False)
        reply = STOPPED
    elif command == "porneste":
        set_on(store, True)
        reply = STARTED
    elif command == "stare":
        reply = state_text(full_state(store))
    else:
        reply = HELP
    if settings.telegram_bot_token:
        try:
            send_message(http, settings.telegram_bot_token, settings.telegram_chat_id, reply)
        except TelegramError as err:
            log.warning("reply not sent: %s", err)
    return {"ok": True}
