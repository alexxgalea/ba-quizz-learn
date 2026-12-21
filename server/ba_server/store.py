"""Depozitul de evenimente: interfața mică și falsul în memorie.

Implementarea reală (DynamoDB) stă în `dynamo.py`. Contractul, pe care îl
verifică aceleași teste pentru ambele:

- `append` păstrează fiecare id o singură dată, oricâte ori e trimis (în același
  lot, în loturi diferite, din cereri simultane); primul câștigă.
- Evenimentelor noi li se dau numere de secvență 1, 2, 3, ... fără goluri, în
  ordinea sosirii (și în ordinea din lot).
- `read(after, limit)` întoarce evenimentele cu număr > `after`, în ordine, cel
  mult `limit`; `cursor` e numărul ultimului întors (sau `after`, dacă nu e nimic).
"""
from __future__ import annotations

import copy
import json
import re
import secrets
import threading
from dataclasses import dataclass, field
from typing import Any, Iterable, Protocol

# Epoca unui server care n-a fost șters niciodată.
INITIAL_EPOCH = "0"


def new_epoch() -> str:
    return secrets.token_hex(8)


# Starea livrării zilnice de grile (grile-zilnice, tichetul 07), în partiția contului principal. Un articol cu `sk = "DLV"`:
# `on` (comutatorul, pornit implicit) și `last_batch` (data ultimului lot, AAAA-LL-ZZ, sau None). Nu e jurnal: `purge` o lasă în pace.
DELIVERY_DEFAULT: dict[str, Any] = {"on": True, "last_batch": None}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def delivery_check(changes: dict[str, Any]) -> dict[str, Any]:
    """Validează o schimbare a stării livrării (ridică ValueError) și o întoarce neschimbată."""
    for key, value in changes.items():
        if key == "on":
            ok = isinstance(value, bool)
        elif key == "last_batch":
            ok = value is None or (isinstance(value, str) and bool(_DATE_RE.match(value)))
        else:
            ok = False
        if not ok:
            raise ValueError(f"starea livrării: {key} invalid")
    return changes


# Documentele livrării (tichetul 08), în aceeași partiție: `batch` (lotul în așteptare: PR-ul, itemii, hotărârile) și `redo`
# (lista „de refăcut”: itemii respinși, cu motivul). Fiecare e un JSON cu o versiune: `doc_cas` scrie doar dacă versiunea
# citită e încă cea de pe server, deci două apăsări de buton simultane nu se strivesc (cine pierde reia de la citire).
# `tick` (ADR 0008): ziua (ora României) în care ceasul a pornit ultima rulare, ca o invocare repetată să nu pornească alta.
DELIVERY_DOCS = ("batch", "redo", "tick")


def doc_name_check(name: str) -> str:
    if name not in DELIVERY_DOCS:
        raise ValueError(f"documentul livrării necunoscut: {name!r}")
    return name


# Un răspuns Lambda sincron are cel mult 6 MB; rămânem mult sub.
PAGE_BYTES = 3_000_000


class PurgeInProgress(Exception):
    """O ștergere a jurnalului e începută și neterminată: scrierile așteaptă (503, clientul reîncearcă)."""


@dataclass(frozen=True)
class AppendResult:
    accepted: list[str] = field(default_factory=list)  # ids noi, în ordine
    duplicates: list[str] = field(default_factory=list)  # ids deja păstrate
    cursor: int = 0  # cel mai mare număr de secvență de pe server, după scriere


@dataclass(frozen=True)
class Page:
    events: list[dict[str, Any]]
    cursor: int
    more: bool


@dataclass(frozen=True)
class PurgeResult:
    deleted: int  # evenimente șterse
    epoch: str  # epoca nouă


class EventStore(Protocol):
    def for_pk(self, pk: str) -> "EventStore":
        """Același fel de depozit, pe partiția altui cont (ADR 0006). Aplicația îl ține minte pe cont."""
        ...

    def append(self, events: list[dict[str, Any]]) -> AppendResult: ...

    def read(self, after: int, limit: int) -> Page: ...

    def epoch(self) -> str: ...

    def purge(self) -> PurgeResult: ...

    def take_ai_slot(self, day: str, cap: int) -> bool:
        """Contor zilnic pentru /ai (tichetul 06): crește atomic numărul cererilor din ziua
        `day` (AAAA-LL-ZZ, UTC) și întoarce True cât timp nu depășește `cap`; altfel False,
        fără să crească. `cap <= 0` refuză mereu (comutator de urgență pentru AI)."""
        ...

    def delivery_get(self) -> dict[str, Any]:
        """Starea livrării zilnice: `{"on": bool, "last_batch": str | None}` (implicit pornită, fără lot)."""
        ...

    def delivery_update(self, changes: dict[str, Any]) -> dict[str, Any]:
        """Îmbină `changes` (doar `on` și `last_batch`; ValueError la altceva) și întoarce starea nouă. Nu se șterge la `purge`."""
        ...


def dump(event: dict[str, Any]) -> str:
    """Forma stocată: JSON compact. Evită tipurile DynamoDB (float devine Decimal)."""
    return json.dumps(event, ensure_ascii=False, separators=(",", ":"))


def dedupe(events: Iterable[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Scoate id-urile repetate din același lot (primul câștigă)."""
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    repeated: list[str] = []
    for ev in events:
        if ev["id"] in seen:
            repeated.append(ev["id"])
        else:
            seen.add(ev["id"])
            unique.append(ev)
    return unique, repeated


def take_page(rows: Iterable[tuple[int, str]], after: int, limit: int) -> Page:
    """Taie o pagină din rânduri (număr, json) crescătoare: după `limit` și `PAGE_BYTES`."""
    out: list[dict[str, Any]] = []
    cursor = after
    size = 0
    more = False
    for seq, raw in rows:
        n = len(raw.encode("utf-8"))  # octeți: răspunsul Lambda se măsoară în octeți, nu în caractere
        if len(out) >= limit or (out and size + n > PAGE_BYTES):
            more = True
            break
        out.append(json.loads(raw))
        cursor = seq
        size += n
    return Page(events=out, cursor=cursor, more=more)


class MemoryStore:
    """Falsul din teste și din rularea locală. Sigur la fire de execuție."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rows: list[tuple[int, str]] = []  # (număr, json); număr = index + 1
        self._ids: set[str] = set()
        self._ai_days: dict[str, int] = {}
        self._epoch = INITIAL_EPOCH
        self._delivery: dict[str, Any] = dict(DELIVERY_DEFAULT)
        self._docs: dict[str, tuple[int, str | None]] = {}

    def for_pk(self, pk: str) -> "MemoryStore":
        return MemoryStore()

    def epoch(self) -> str:
        with self._lock:
            return self._epoch

    def purge(self) -> PurgeResult:
        with self._lock:
            deleted = len(self._rows)
            self._rows = []
            self._ids = set()
            self._epoch = new_epoch()
            return PurgeResult(deleted, self._epoch)

    def delivery_get(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._delivery)

    def delivery_update(self, changes: dict[str, Any]) -> dict[str, Any]:
        delivery_check(changes)
        with self._lock:
            self._delivery.update(changes)
            return dict(self._delivery)

    def doc_get(self, name: str) -> tuple[int, Any]:
        doc_name_check(name)
        with self._lock:
            version, raw = self._docs.get(name, (0, None))
            return version, (None if raw is None else json.loads(raw))

    def doc_cas(self, name: str, version: int, data: Any) -> bool:
        doc_name_check(name)
        with self._lock:
            if self._docs.get(name, (0, None))[0] != version:
                return False
            self._docs[name] = (version + 1, None if data is None else dump(data))
            return True

    def take_ai_slot(self, day: str, cap: int) -> bool:
        with self._lock:
            n = self._ai_days.get(day, 0)
            if cap <= 0 or n >= cap:
                return False
            self._ai_days[day] = n + 1
            return True

    def append(self, events: list[dict[str, Any]]) -> AppendResult:
        unique, repeated = dedupe(copy.deepcopy(events))
        with self._lock:
            accepted: list[str] = []
            duplicates = list(repeated)
            for ev in unique:
                if ev["id"] in self._ids:
                    duplicates.append(ev["id"])
                    continue
                self._ids.add(ev["id"])
                self._rows.append((len(self._rows) + 1, dump(ev)))
                accepted.append(ev["id"])
            return AppendResult(accepted, duplicates, len(self._rows))

    def read(self, after: int, limit: int) -> Page:
        with self._lock:
            rows = self._rows[after:]  # numerele încep de la 1: cele > after
        return take_page(iter(rows), after, limit)
