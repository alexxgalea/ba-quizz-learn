"""Ziua calendaristică a României (grile-zilnice, tichetul 09): amintirea cere „cel mult un mesaj pe zi”, iar ziua lui Alex e cea de la
București, nu cea UTC (jobul rulează la 11:40, dar o zi UTC se termină la 02:00 sau 03:00, ora lui).

Fără `zoneinfo`: runtime-ul Lambda nu garantează baza de fusuri orare, iar regula UE e scurtă: ora de vară (UTC+3) începe în ultima
duminică din martie, la 01:00 UTC, și se termină în ultima duminică din octombrie, la 01:00 UTC; în rest e UTC+2.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone


def _last_sunday(year: int, month: int) -> date:
    last = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() + 1) % 7)


def ro_offset_hours(utc: datetime) -> int:
    year = utc.year
    start = datetime.combine(_last_sunday(year, 3), datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=1)
    end = datetime.combine(_last_sunday(year, 10), datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=1)
    return 3 if start <= utc < end else 2


def ro_today(now: datetime | None = None) -> str:
    """`AAAA-LL-ZZ` după ora României; `now` (UTC) doar pentru teste."""
    utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return (utc + timedelta(hours=ro_offset_hours(utc))).strftime("%Y-%m-%d")
