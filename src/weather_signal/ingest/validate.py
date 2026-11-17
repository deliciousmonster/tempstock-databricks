"""Validate a response before it lands (F3). Pure: bytes in, a verdict out."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from weather_signal import asof
from weather_signal.calendar import Calendar

N_LOCATIONS = 50
ERA5_DAYS = 14
ERA5_MAX_NULL_SUFFIX = 10
ERA5_VARS = ("temperature_2m_mean", "temperature_2m_max", "temperature_2m_min")
MIN_SESSIONS = 5


@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str = ""
    flag: str | None = None


OK = Verdict(True)


def parse_json(body: bytes) -> Any:
    try:
        return json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None


def _locations(doc: Any) -> list[dict[str, Any]]:
    if isinstance(doc, dict):
        return [doc]
    return doc if isinstance(doc, list) else []


def previous_runs(
    body: bytes, fetched_at: datetime, p_hours: int, *, hours: int = 216, n: int = N_LOCATIONS
) -> Verdict:
    locs = _locations(parse_json(body))
    if not locs or any("hourly" not in x for x in locs):
        return Verdict(False, "not a Previous Runs body")
    if len(locs) != n:
        return Verdict(False, f"{len(locs)} locations, expected {n}")
    for loc in locs:
        h = loc["hourly"]
        if len(h["time"]) != hours:
            return Verdict(False, f"{len(h['time'])} hours, expected {hours}")
        if any(v is None for v in h["temperature_2m"]):
            return Verdict(False, "null in temperature_2m")
        for lead in asof.LEADS:
            vals = h.get(f"temperature_2m_previous_day{lead}")
            if vals is None:
                return Verdict(False, f"lead {lead} missing")
            for t, v in zip(h["time"], vals, strict=True):
                vt = datetime.fromisoformat(t).replace(tzinfo=UTC)
                if v is None and asof.known_at_forecast(vt, lead, p_hours) <= fetched_at:
                    return Verdict(False, f"null at lead {lead} {t} although known")
    return OK


def _null_suffix(values: list[Any]) -> tuple[int, bool]:
    """Length of the trailing null run, and whether a null sits before it."""
    k = len(values)
    while k > 0 and values[k - 1] is None:
        k -= 1
    return len(values) - k, any(v is None for v in values[:k])


def era5_steady(body: bytes, *, days: int = ERA5_DAYS, n: int = N_LOCATIONS) -> Verdict:
    locs = _locations(parse_json(body))
    if not locs or any("daily" not in x for x in locs):
        return Verdict(False, "not an archive body")
    if len(locs) != n:
        return Verdict(False, f"{len(locs)} locations, expected {n}")
    interior = False
    for loc in locs:
        d = loc["daily"]
        if len(d["time"]) != days:
            return Verdict(False, f"{len(d['time'])} days, expected {days}")
        for var in ERA5_VARS:
            suffix, hole = _null_suffix(d[var])
            if suffix > ERA5_MAX_NULL_SUFFIX:
                return Verdict(False, f"{var} null for the last {suffix} days")
            interior = interior or hole
    return Verdict(True, flag="interior_null") if interior else OK


def price_dates(doc: Any) -> list[date] | None:
    """Session dates in an Alpha Vantage or Yahoo body, or None when it is neither."""
    if isinstance(doc, dict) and isinstance(doc.get("Time Series (Daily)"), dict):
        return sorted(date.fromisoformat(d) for d in doc["Time Series (Daily)"])
    try:
        ts = doc["chart"]["result"][0]["timestamp"]
    except (KeyError, IndexError, TypeError):
        return None
    return sorted(datetime.fromtimestamp(t, UTC).date() for t in ts)


def prices(body: bytes, fetched_at: datetime, cal: Calendar) -> Verdict:
    dates = price_dates(parse_json(body))
    if dates is None:
        return Verdict(False, "no Time Series (Daily) or chart.result: a rate note or another page")
    if len(dates) < MIN_SESSIONS:
        return Verdict(False, f"{len(dates)} sessions, expected at least {MIN_SESSIONS}")
    newest_closed = cal.latest_closed_before(fetched_at)
    floor = cal.previous(cal.previous(newest_closed))
    if dates[-1] < floor:
        return Verdict(
            False, f"newest bar {dates[-1]} more than two sessions behind {newest_closed}"
        )
    return OK


def history(body: bytes, fetched_at: datetime, cal: Calendar, start: date) -> Verdict:
    """A full history: every session from `start` to the newest bar, and recent."""
    first = prices(body, fetched_at, cal)
    if not first.ok:
        return first
    dates = set(price_dates(parse_json(body)) or [])
    if min(dates) > start:
        return Verdict(False, f"history starts {min(dates)}, after {start}")
    missing = [d for d in cal.between(start, max(dates)) if d not in dates]
    if missing:
        return Verdict(False, f"{len(missing)} sessions missing, first {missing[0]}")
    return OK
