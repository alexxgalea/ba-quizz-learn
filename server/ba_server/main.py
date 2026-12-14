"""Fabrica aplicației: `create_app(settings=None, store=None)`.

Pe Lambda pornește `uvicorn ba_server.main:create_app --factory` (vezi `run.sh`).
Testele dau un `Settings` și un `MemoryStore` (sau un `DynamoStore` peste moto).
"""
from __future__ import annotations

import importlib
import pkgutil
import threading
from datetime import datetime, timezone
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import routers
from .auth import bearer, require_secret, same
from .clock import ro_today
from .config import Settings
from .store import EventStore, PurgeInProgress


def _load_routers(app: FastAPI) -> None:
    """Include fiecare modul din `routers/` care are `router`.

    Sigur implicit: o rută are secretul cerut, afară de modulele cu `PUBLIC = True`.
    """
    for info in pkgutil.iter_modules(routers.__path__):
        mod = importlib.import_module(f"{routers.__name__}.{info.name}")
        router = getattr(mod, "router", None)
        if router is None:
            continue
        guard = [] if getattr(mod, "PUBLIC", False) else [Depends(require_secret)]
        app.include_router(router, dependencies=guard)


def _store_registry(settings: Settings, store: EventStore) -> Callable:
    main = settings.accounts[0].id if settings.app_secret and settings.accounts else None
    cache: dict[str, EventStore] = {main: store} if main else {}
    lock = threading.Lock()

    def store_for(account) -> EventStore:
        with lock:
            if account.id not in cache:
                cache[account.id] = store.for_pk(account.pk)
            return cache[account.id]

    return store_for


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def create_app(
    settings: Settings | None = None,
    store: EventStore | None = None,
    *,
    today: Callable[[], str] | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    if store is None:
        from .dynamo import DynamoStore

        store = DynamoStore.from_settings(settings)

    app = FastAPI(
        title="ba-quizz-learn server",
        # Fără documentație publică: adresa funcției e deschisă, secretul se verifică în cod.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.store = store
    # Un depozit pe cont (ADR 0006): `store` e al contului principal; celelalte, pe partiția lor, create o dată.
    app.state.store_for = _store_registry(settings, store)
    # Pentru /ai: ziua (UTC) a plafonului; testele dau una fixă. Clientul HTTP: `http_client.get_http`.
    app.state.today = today or _utc_today
    # Pentru amintirea livrării (tichetul 09): ziua calendaristică a României; testele dau una fixă.
    app.state.ro_today = ro_today

    # CORS în AWS: doar pe adresa funcției (template.yaml). Aici, doar pentru
    # rularea locală, când `LOCAL_CORS_ORIGIN` e setat; altfel aplicația nu pune
    # antete CORS (Lambda le-ar dubla).
    if settings.local_cors_origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.local_cors_origin],
            allow_methods=["GET", "POST"],
            allow_headers=["authorization", "content-type"],
            max_age=600,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        # Un corp stricat nu trebuie să dea detalii celui fără secret: FastAPI
        # citește corpul înaintea dependențelor, deci verificăm secretul aici.
        try:
            require_secret(request)
        except HTTPException as denied:
            # Rutele jobului (`/delivery/...`) au și secretul livrării: jobul își vede erorile de corp.
            if request.url.path.startswith("/delivery") and same(bearer(request), settings.delivery_secret):
                return await request_validation_exception_handler(request, exc)
            return JSONResponse({"detail": denied.detail}, status_code=denied.status_code)
        return await request_validation_exception_handler(request, exc)

    @app.exception_handler(PurgeInProgress)
    async def _purging(request: Request, exc: PurgeInProgress):
        # Doar după ce rutele au verificat secretul (excepția vine din interiorul unei rute protejate).
        return JSONResponse({"detail": "purge_in_progress"}, status_code=503, headers={"Retry-After": "2"})

    _load_routers(app)
    return app
