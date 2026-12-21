"""Livrarea zilnică de grile (grile-zilnice, ADR 0007): cine are voie la comutator, și textele despre el.

Starea (`on`, `last_batch`) stă în partiția contului principal (Alex), în articolul `DLV` (vezi `dynamo.py`).
O citesc contul lui Alex (aplicația) și jobul (secretul livrării, doar citire); o scriu doar contul lui Alex
(aplicația) și chat-ul lui din Telegram (`routers/telegram.py`). Serverul e autoritatea: filtrul din aplicație
(secțiunea apare doar pentru contul `alex`) e cosmetic.
"""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request

from .accounts import Account, find
from .auth import bearer, same
from .batch import pending_summary, reset_reminders
from .store import EventStore


def main_store(request: Request) -> EventStore:
    """Depozitul contului principal: starea livrării nu depinde de cine face cererea."""
    return request.app.state.store


def _caller(request: Request) -> tuple[str, Account | None]:
    """("owner" | "account" | "job", cont) sau 401. Compară mereu cu toate secretele (fără scurtături)."""
    settings = request.app.state.settings
    given = bearer(request)
    account = find(settings.accounts, given)
    is_job = same(given, settings.delivery_secret)
    if account is not None:
        return ("owner" if account.pk == settings.user_pk else "account"), account
    if is_job:
        return "job", None
    raise HTTPException(status_code=401, detail="unauthorized")


def can_read_delivery(request: Request) -> str:
    """Dependență: contul lui Alex sau secretul livrării. Alt cont primește 403."""
    kind, _ = _caller(request)
    if kind == "account":
        raise HTTPException(status_code=403, detail="forbidden")
    return kind


def can_write_delivery(request: Request) -> str:
    """Dependență: doar contul lui Alex. Secretul livrării și alt cont primesc 403."""
    kind, _ = _caller(request)
    if kind != "owner":
        raise HTTPException(status_code=403, detail="forbidden")
    return kind


def can_job(request: Request) -> str:
    """Dependență: doar jobul (secretul livrării). Contul lui Alex și alt cont primesc 403: lotul, eșecul și golirea listei
    „de refăcut” sunt ale jobului."""
    kind, _ = _caller(request)
    if kind != "job":
        raise HTTPException(status_code=403, detail="forbidden")
    return kind


def full_state(store: EventStore) -> dict[str, Any]:
    """Starea afișată: comutatorul, data ultimului lot și lotul în așteptare (`pending`, sau None)."""
    return {**store.delivery_get(), "pending": pending_summary(store)}


def set_on(store: EventStore, on: bool) -> dict[str, Any]:
    """Comutatorul, din aplicație sau din Telegram. Repornirea (oprită → pornită) resetează numărul de amintiri ale lotului deschis."""
    was_on = bool(store.delivery_get().get("on"))
    state = store.delivery_update({"on": on})
    if on and not was_on:
        reset_reminders(store)
    return {**state, "pending": pending_summary(store)}


def state_text(state: dict[str, Any]) -> str:
    """Răspunsul la `/stare`, în română (`state` = `full_state`)."""
    on = "pornită" if state.get("on") else "oprită"
    last = state.get("last_batch") or "încă niciunul"
    text = f"Livrarea zilnică: {on}.\nUltimul lot: {last}."
    p = state.get("pending")
    if p and not p["left"]:
        text += f"\nLotul {p['date']} e hotărât, dar PR-ul #{p['pr']} nu s-a publicat încă (în Telegram: „Reîncearcă publicarea”)."
    elif p:
        text += f"\nLotul {p['date']} așteaptă răspuns: {p['left']} din {p['total']} itemi nehotărâți, {p['reminders']} amintiri."
    return text


STOPPED = "Am oprit livrarea zilnică. Nicio rulare nu mai pornește până la /porneste."
STARTED = "Am pornit livrarea zilnică. Următoarea rulare e la 11:40 (dacă niciun lot nu așteaptă răspuns)."
HELP = "Comenzi: /stare (starea livrării), /opreste, /porneste."
