"""Recunoașterea: un secret pe cont (ADR 0006), în antetul `Authorization: Bearer <secret>`."""
from __future__ import annotations

import hmac

from fastapi import HTTPException, Request

from .accounts import find


def bearer(request: Request) -> str:
    """Secretul din `Authorization: Bearer <secret>`; "" dacă antetul lipsește sau are altă schemă."""
    scheme, _, given = request.headers.get("authorization", "").partition(" ")
    return given.strip() if scheme.lower() == "bearer" else ""


def same(a: str, b: str) -> bool:
    """Egalitate în timp constant; un secret neconfigurat (gol) nu se potrivește niciodată."""
    return bool(a) and bool(b) and hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def require_secret(request: Request) -> None:
    """Dependență pusă pe fiecare ruter care nu e public (vezi `main.py`).

    Găsește contul după secret și îl pune în `request.state.account` (de aici își iau
    ruterele depozitul, prin `get_store`). Același 401, fără detalii, pentru secret
    lipsă, greșit sau neconfigurat.
    """
    accounts = request.app.state.settings.accounts
    scheme, _, given = request.headers.get("authorization", "").partition(" ")
    given = given.strip()
    # Compară mereu, cu toate conturile, ca durata să nu spună dacă secretul lipsește sau e greșit.
    account = find(accounts, given)
    if not (given and scheme.lower() == "bearer" and account is not None):
        raise HTTPException(status_code=401, detail="unauthorized")
    request.state.account = account
