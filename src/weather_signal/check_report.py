"""The `check` task's metrics as findings: each warns or fails on its own threshold (F13 to F17)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Literal

Level = Literal["warn", "fail"]
YAHOO_WARN_DAYS, YAHOO_FAIL_DAYS = 3, 14
SLIP_WARN_H = 1.0
BOUNDARY_MARGIN_H = 2.0
UNREACHABLE_RUN = 3
DISAGREE_FAIL = 5
CALENDAR_WARN = timedelta(days=180)
FILL_ALERT_METROS = 5
FILL_ALERT_WINDOW = timedelta(days=7)


@dataclass(frozen=True)
class Finding:
    level: Level
    name: str
    detail: str


def yahoo_pending(summary: Mapping[str, Mapping[str, object]]) -> list[Finding]:
    out = []
    for t, s in summary.items():
        days = float(s.get("pending_days", 0) or 0)  # type: ignore[arg-type]
        if s.get("status") == "landed":
            continue
        if days >= YAHOO_FAIL_DAYS:
            out.append(Finding("fail", "yahoo_pending", f"{t} pending {days:.1f} days"))
        elif days >= YAHOO_WARN_DAYS:
            out.append(Finding("warn", "yahoo_pending", f"{t} pending {days:.1f} days"))
    return out


def forecast_timing(slip_h: float, boundary_h: float, p_hours: int) -> list[Finding]:
    out = []
    if slip_h > SLIP_WARN_H:
        out.append(
            Finding("warn", "forecast_slip", f"first sighting {slip_h:.1f} h after expected")
        )
    if boundary_h + BOUNDARY_MARGIN_H > p_hours:
        out.append(
            Finding(
                "warn",
                "forecast_boundary",
                f"24 h boundary {boundary_h:.1f} h plus margin above P={p_hours}",
            )
        )
    return out


def stale_prices(day: date, hold_hours: int, failed_calls: int, carried: int) -> list[Finding]:
    """Hold hours with no failed call mean the bar was served late, not lost."""
    if hold_hours and not failed_calls:
        return [
            Finding(
                "warn",
                "late_serving",
                f"{day}: {hold_hours} stale_prices hours, {carried} carried, no failed call",
            )
        ]
    return []


def av_unreachable(outcomes: Sequence[str]) -> list[Finding]:
    run = best = 0
    for o in outcomes:
        run = run + 1 if o == "unreachable" else 0
        best = max(best, run)
    if best >= UNREACHABLE_RUN:
        return [
            Finding("fail", "alphavantage_unreachable", f"{best} consecutive slots unreachable")
        ]
    return []


def disagreements(count_30_sessions: int) -> list[Finding]:
    if count_30_sessions > DISAGREE_FAIL:
        return [Finding("fail", "price_disagreements", f"{count_30_sessions} over 30 sessions")]
    return []


def calendar_end(today: date, end: date) -> list[Finding]:
    if end - today <= CALENDAR_WARN:
        return [Finding("warn", "calendar_end", f"session calendar ends {end}")]
    return []


def lineage(
    writers: Mapping[str, Iterable[str]], expected: Mapping[str, set[str]]
) -> list[Finding]:
    out = []
    for table, seen in writers.items():
        extra = sorted(set(seen) - expected.get(table, set()))
        if extra:
            out.append(
                Finding("warn", "unexpected_writer", f"{table} written by {', '.join(extra)}")
            )
    return out


def as_utc(t: datetime) -> datetime:
    """Spark's `collect()` gives naive timestamps; the tables hold UTC."""
    return t.replace(tzinfo=UTC) if t.tzinfo is None else t


def forecast_filled(
    summary: Iterable[Mapping[str, object]], now: datetime, alerted: Collection[str] = ()
) -> list[Finding]:
    """A lead quarantined at FILL_ALERT_METROS or more metros in one recent envelope is a fill,
    reported once: an envelope in `alerted` was reported by an earlier run."""
    out = []
    for r in (r for r in summary if r["path"] not in alerted):
        recent = as_utc(r["fetched_at"]) >= now - FILL_ALERT_WINDOW  # type: ignore[arg-type]
        if recent and int(r["n_metros"]) >= FILL_ALERT_METROS:  # type: ignore[call-overload]
            detail = (
                f"lead {r['lead_days']} at {r['n_metros']} metros, {r['hours']} h in {r['path']}"
            )
            out.append(Finding("fail", "forecast_filled", detail))
    return out


def verdict(findings: Iterable[Finding]) -> str:
    levels = {f.level for f in findings}
    return "fail" if "fail" in levels else ("warn" if levels else "ok")
