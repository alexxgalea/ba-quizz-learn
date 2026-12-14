"""Telegram (grile-zilnice, ADR 0007): trimiterea mesajelor și înregistrarea webhook-ului, prin clientul HTTP injectabil.

Tokenul botului stă în adresa Telegram (`/bot<token>/metoda`), deci adresa nu apare niciodată în jurnale sau erori;
erorile poartă doar coduri fixe. Fără `httpx`: tot `ba_server.http_client`.

Sursa: https://core.telegram.org/bots/api (setWebhook: `secret_token` 1–256 de caractere din `A-Za-z0-9_-`, trimis în antetul
`X-Telegram-Bot-Api-Secret-Token`; webhook doar pe https; un răspuns care nu e 2xx se reîncearcă), citită pe 2026-12-13.

La lansare, `deploy.sh` cheamă:
- `python3 -m ba_server.telegram check`: cele cinci variabile de mediu ale livrării (`TELEGRAM_BOT_TOKEN`,
  `TELEGRAM_WEBHOOK_SECRET`, `TELEGRAM_CHAT_ID`, `DELIVERY_SECRET`, `DELIVERY_GITHUB_TOKEN`) au forma cerută; spune care nu, fără valori;
- `python3 -m ba_server.telegram register <adresa funcției>`: înregistrează webhook-ul (citește tokenul și secretul din mediu).
"""
from __future__ import annotations

import json
import logging
import os
import sys
from typing import Any

import re

from .config import BOT_TOKEN_RE, CHAT_ID_RE, WEBHOOK_SECRET_RE
from .http_client import HttpClient, HttpError, UrllibClient

API = "https://api.telegram.org"
WEBHOOK_PATH = "/telegram/webhook"
# `callback_query` e pentru butoanele ✓ / ✗ ale loturilor (tichetul 08).
ALLOWED_UPDATES = ["message", "callback_query"]
TIMEOUT_S = 10.0

log = logging.getLogger("ba_server.telegram")


class TelegramError(Exception):
    """O cerere către Telegram n-a mers. Mesajul e un cod fix: nu are token, secret sau adresă."""


def _call(http: HttpClient, token: str, method: str, payload: dict[str, Any]) -> Any:
    try:
        res = http.post_json(f"{API}/bot{token}/{method}", {}, payload, TIMEOUT_S)
    except HttpError:
        raise TelegramError(f"{method}: unreachable") from None
    if res.status != 200 or not isinstance(res.body, dict) or res.body.get("ok") is not True:
        raise TelegramError(f"{method}: refused (HTTP {res.status})")
    return res.body.get("result")


def send_message(
    http: HttpClient,
    token: str,
    chat_id: str,
    text: str,
    *,
    html: bool = False,
    reply_markup: dict[str, Any] | None = None,
) -> int | None:
    """Un mesaj în chat; întoarce `message_id` (sau None dacă Telegram nu l-a dat). `html=True` = `parse_mode: HTML` (textul
    trebuie scăpat de apelant, vezi `batch.esc`). Ridică `TelegramError`; apelantul hotărăște dacă eșecul contează."""
    payload: dict[str, Any] = {"chat_id": _chat(chat_id), "text": text}
    if html:
        payload["parse_mode"] = "HTML"
        payload["link_preview_options"] = {"is_disabled": True}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    result = _call(http, token, "sendMessage", payload)
    mid = result.get("message_id") if isinstance(result, dict) else None
    return mid if isinstance(mid, int) and not isinstance(mid, bool) else None


def _chat(chat_id: str) -> Any:
    return int(chat_id) if chat_id.lstrip("-").isdigit() else chat_id


def answer_callback(http: HttpClient, token: str, callback_id: str, text: str = "", *, alert: bool = False) -> None:
    """`answerCallbackQuery`: oprește rotița de pe buton, cu un text scurt (≤ 200 de caractere) opțional."""
    payload: dict[str, Any] = {"callback_query_id": callback_id}
    if text:
        payload["text"] = text[:200]
        payload["show_alert"] = alert
    _call(http, token, "answerCallbackQuery", payload)


def edit_reply_markup(http: HttpClient, token: str, chat_id: str, message_id: int, markup: dict[str, Any]) -> None:
    """`editMessageReplyMarkup`: schimbă (sau, cu `{"inline_keyboard": []}`, scoate) butoanele unui mesaj."""
    _call(http, token, "editMessageReplyMarkup", {"chat_id": _chat(chat_id), "message_id": message_id, "reply_markup": markup})


def register_webhook(http: HttpClient, token: str, base_url: str, secret: str) -> None:
    """`setWebhook` către `<base_url>/telegram/webhook`, cu `secret_token`. Telegram cere https."""
    base = base_url.strip().rstrip("/")
    if not base.startswith("https://"):
        raise TelegramError("setWebhook: the url must be https")
    _call(http, token, "setWebhook", {"url": base + WEBHOOK_PATH, "secret_token": secret, "allowed_updates": ALLOWED_UPDATES})


# La lansare cerem cât primește șablonul (template.yaml: MaxLength 50 / 64 / 20 / 64), nu cât acceptă serverul la citire.
CHECKS = {
    "TELEGRAM_BOT_TOKEN": (re.compile(r"^(?=.{1,50}$)[0-9]{3,20}:[A-Za-z0-9_-]{20,100}$"), "tokenul botului, ca la BotFather (<cifre>:<litere și cifre>, cel mult 50 de caractere)"),
    "TELEGRAM_WEBHOOK_SECRET": (re.compile(r"^[A-Za-z0-9_-]{16,64}$"), "16–64 de caractere din A-Z a-z 0-9 _ - (make secret)"),
    "TELEGRAM_CHAT_ID": (CHAT_ID_RE, "un număr întreg (id-ul chat-ului tău cu botul)"),
    "DELIVERY_SECRET": (re.compile(r"^[\x21-\x7e]{32,64}$"), "32–64 de caractere ASCII, fără spații (make secret)"),
    "DELIVERY_GITHUB_TOKEN": (re.compile(r"^[A-Za-z0-9_]{20,100}$"), "tokenul GitHub al livrării (github_pat_…, litere, cifre și _, cel mult 100 de caractere)"),
}


def _account_secrets(path: str) -> list[str]:
    """Secretele din fișierul de conturi (`ACCOUNTS_FILE`, implicit `.accounts.json`). Fișier lipsă sau stricat: listă goală,
    fiindcă `ba_server.accounts` (rulat înaintea acestui pas, în `deploy.sh`) îl validează și spune ce nu e bine."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return [a["secret"].strip() for a in data if isinstance(a, dict) and isinstance(a.get("secret"), str)] if isinstance(data, list) else []


def check(env: dict[str, str]) -> list[str]:
    """Problemele celor cinci variabile (cele lipsă sau cu altă formă), fără valori. Gol = toate bune."""
    problems = [f"{name}: {why}" for name, (pattern, why) in CHECKS.items() if not pattern.match(env.get(name, "").strip())]
    secrets = [env.get(n, "").strip() for n in ("TELEGRAM_WEBHOOK_SECRET", "DELIVERY_SECRET", "BA_SECRET")]
    if len({s for s in secrets if s}) < len([s for s in secrets if s]):
        problems.append("secretul webhook-ului, secretul livrării și BA_SECRET trebuie să fie trei secrete diferite")
    # Un secret de livrare egal cu al unui cont nu pică la runtime, ci e golit în tăcere (`Settings.from_env`): jobul rămâne fără acces.
    accounts = set(_account_secrets(env.get("ACCOUNTS_FILE") or ".accounts.json"))
    if any(s and s in accounts for s in secrets[:2]):
        problems.append("secretul webhook-ului și secretul livrării nu pot fi secretul unui cont din fișierul de conturi")
    return problems


def main(argv: list[str], env: dict[str, str] | None = None, http: HttpClient | None = None) -> int:
    """`python3 -m ba_server.telegram check | register <adresa>`: le cheamă `deploy.sh`. Fără secrete în ieșire."""
    e = os.environ if env is None else env
    if len(argv) == 2 and argv[1] == "check":
        problems = check(dict(e))
        for p in problems:
            print(f"Livrarea zilnică: {p}", file=sys.stderr)
        return 1 if problems else 0
    if len(argv) != 3 or argv[1] != "register":
        print("Folosire: python3 -m ba_server.telegram check | register <adresa funcției>", file=sys.stderr)
        return 2
    token, secret = e.get("TELEGRAM_BOT_TOKEN", "").strip(), e.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
    if not BOT_TOKEN_RE.match(token) or not WEBHOOK_SECRET_RE.match(secret):
        print("TELEGRAM_BOT_TOKEN și TELEGRAM_WEBHOOK_SECRET lipsesc sau nu au forma cerută.", file=sys.stderr)
        return 1
    try:
        register_webhook(http or UrllibClient(), token, argv[2], secret)
    except TelegramError as err:
        print(f"Webhook-ul Telegram nu s-a înregistrat: {err}", file=sys.stderr)
        return 1
    print("Webhook-ul Telegram e înregistrat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
