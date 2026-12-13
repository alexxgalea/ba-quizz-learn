"""GET și POST /delivery: comutatorul livrării zilnice de grile (grile-zilnice, tichetul 07; ADR 0007).

`GET` întoarce `{"on": bool, "last_batch": "AAAA-LL-ZZ" | null}`; îl citesc contul lui Alex (aplicația, Progres › Livrarea
zilnică) și jobul programat (secretul livrării, doar citire). `POST` cu `{"on": bool}` îl schimbă; îl poate scrie doar contul
lui Alex (la fel din Telegram, `/opreste` și `/porneste`, în `routers/telegram.py`). Ruta e POST, nu PUT: CORS-ul funcției
permite doar GET și POST (template.yaml).

`PUBLIC = True`: secretul livrării nu e al unui cont, deci `require_secret` ar refuza jobul. Autorizarea e pe fiecare rută,
prin `can_read_delivery` / `can_write_delivery` (o rută nouă din acest modul trebuie să-și pună una).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from ..delivery import can_read_delivery, can_write_delivery, main_store
from ..store import EventStore

PUBLIC = True

router = APIRouter()


class DeliverySwitch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    on: bool


@router.get("/delivery", dependencies=[Depends(can_read_delivery)])
def get_delivery(store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return store.delivery_get()


@router.post("/delivery", dependencies=[Depends(can_write_delivery)])
def set_delivery(body: DeliverySwitch, store: EventStore = Depends(main_store)) -> dict[str, Any]:
    return store.delivery_update({"on": body.on})
