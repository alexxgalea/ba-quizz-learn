"""Livrarea zilnică de grile (grile-zilnice, tichetele 07 și 08; ADR 0007).

Comutatorul (tichetul 07): `GET /delivery` întoarce `{"on": bool, "last_batch": "AAAA-LL-ZZ" | null}`; îl citesc contul lui Alex
(aplicația, Progres › Livrarea zilnică) și jobul programat (secretul livrării, doar citire). `POST /delivery` cu `{"on": bool}` îl
schimbă; îl poate scrie doar contul lui Alex (la fel din Telegram, `/opreste` și `/porneste`, în `routers/telegram.py`). Ruta e
POST, nu PUT: CORS-ul funcției permite doar GET și POST (template.yaml).

Lotul (tichetul 08), toate cu secretul livrării (jobul):
- `POST /delivery/batch`: lotul unei rulări, `{"date", "pr", "items": [{"id", "fel", "text", "old"?, "files"}]}`; serverul trimite
  în Telegram un mesaj pe item, cu ✓ / ✗, și „Acceptă tot ce a rămas” la final (`ba_server/batch.py`).
- `GET /delivery/redo` (și contul lui Alex): lista „de refăcut”, `{"items": [{"id", "fel", "date", "reason"}]}`;
  `POST /delivery/redo/clear` cu `{"ids": [...]}` o golește pentru itemii refăcuți.
- `POST /delivery/failure` cu `{"message": "..."}`: eșecul unei rulări, un rând în Telegram.

`PUBLIC = True`: secretul livrării nu e al unui cont, deci `require_secret` ar refuza jobul. Autorizarea e pe fiecare rută,
prin `can_read_delivery` / `can_write_delivery` / `can_job` (o rută nouă din acest modul trebuie să-și pună una).
"""
from __future__ import annotations

import logging
import re
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .. import batch as batches
from ..batch import BatchError, Ctx
from ..config import Settings
from ..delivery import can_job, can_read_delivery, can_write_delivery, main_store
from ..deps import get_settings
from ..http_client import HttpClient, get_http
from ..store import EventStore
from ..telegram import TelegramError

PUBLIC = True

log = logging.getLogger("ba_server.delivery")
router = APIRouter()

_DATE = r"^\d{4}-\d{2}-\d{2}$"


class DeliverySwitch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    on: bool


class BatchItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    fel: Literal["grila", "rescriere", "legare"]
    text: str = Field(min_length=1, max_length=30_000)
    old: str | None = Field(default=None, max_length=30_000)
    files: list[str] = Field(min_length=1, max_length=5)


class BatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    date: str = Field(pattern=_DATE)
    pr: int = Field(ge=1, le=10**9)
    items: list[BatchItem] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def _check(self) -> "BatchIn":
        ids = [i.id for i in self.items]
        if len(set(ids)) != len(ids):
            raise ValueError("id repetat")
        for item in self.items:
            for path in item.files:
                m = batches.ITEM_PATH_RE.match(path)
                if not m or m.group(1) != self.date:
                    raise ValueError("fișierul nu e din dosarul lotului")
        return self


class RedoClear(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    ids: list[str] = Field(max_length=50)

    @field_validator("ids")
    @classmethod
    def _ids(cls, v: list[str]) -> list[str]:
        if any(not re.match(r"^[A-Za-z0-9._-]{1,64}$", i) for i in v):
            raise ValueError("id invalid")
        return v


class Failure(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    message: str = Field(min_length=1, max_length=500)


@router.get("/delivery", dependencies=[Depends(can_read_delivery)])
def get_delivery(store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return store.delivery_get()


@router.post("/delivery", dependencies=[Depends(can_write_delivery)])
def set_delivery(body: DeliverySwitch, store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return store.delivery_update({"on": body.on})


@router.post("/delivery/batch", dependencies=[Depends(can_job)])
def post_batch(
    body: BatchIn,
    settings: Settings = Depends(get_settings),
    store: EventStore = Depends(main_store),
    http: HttpClient = Depends(get_http),
) -> dict[str, Any]:
    try:
        return batches.receive(Ctx(settings, store, http), body.date, body.pr, [i.model_dump() for i in body.items])
    except BatchError as err:
        raise HTTPException(status_code=err.status, detail=err.code) from None


@router.get("/delivery/redo", dependencies=[Depends(can_read_delivery)])
def get_redo(store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return {"items": batches.redo_list(store)}


@router.post("/delivery/redo/clear", dependencies=[Depends(can_job)])
def clear_redo(body: RedoClear, store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return {"items": batches.redo_clear(store, body.ids)}


@router.post("/delivery/failure", dependencies=[Depends(can_job)])
def post_failure(
    body: Failure,
    settings: Settings = Depends(get_settings),
    store: EventStore = Depends(main_store),
    http: HttpClient = Depends(get_http),
) -> dict[str, bool]:
    if not (settings.telegram_bot_token and settings.telegram_chat_id):
        raise HTTPException(status_code=503, detail="delivery_not_configured")
    line = " ".join(body.message.split())[:300]
    try:
        Ctx(settings, store, http).say(f"⚠ {line}")
    except TelegramError:
        raise HTTPException(status_code=502, detail="telegram_unreachable") from None
    return {"ok": True}
