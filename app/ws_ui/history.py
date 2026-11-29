"""The History chart's rows: the whole period sampled to a bound, or every day of a range under a cap.

Sampling is per-bucket extremes (M4-style): the days are cut into equal stretches and each keeps
its first and last day, the close's high and low and the anomaly's high and low, so no extreme
is lost and the drawn line matches the full one at the chart's resolution. Every day with an
agent call or model signal (the page's trigger points) and both sides of every gap are kept;
each stretch keeps its strongest backtest buy and sell, so no stretch with trades looks empty.
"""

from __future__ import annotations

from datetime import date
from typing import Any

MAX_POINTS = 2000
CAP_DAYS = 4000
GAP_DAYS = 7  # app.js breaks the lines across more than 7 days
PER_BUCKET = 8  # first, last, close high and low, anomaly high and low, one buy, one sell


class TooMany(ValueError):
    """The range holds more days than the page draws at full resolution."""


def trigger(c: dict[str, Any]) -> str | None:
    """app.js trigger(): the agent's buy or sell, else the model's where the agent made none."""
    shown, signal = c.get("shown_action"), c.get("signal_action")
    if shown in ("buy", "sell"):
        return str(shown)
    if not shown and signal in ("buy", "sell"):
        return str(signal)
    return None


def _days_between(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _extremes(rows: list[dict[str, Any]], key: str) -> list[str]:
    have = [r for r in rows if r.get(key) is not None]
    if not have:
        return []
    return [min(have, key=lambda r: r[key])["date"], max(have, key=lambda r: r[key])["date"]]


def _strongest(trades: list[dict[str, Any]], action: str) -> str | None:
    picks = [b for b in trades if b.get("action") == action]
    if not picks:
        return None
    # Trades run by date and max() keeps the first of equals, so a tie goes to the earliest day.
    return str(max(picks, key=lambda b: abs(b.get("anomaly_c") or 0.0))["target_date"])


def sample(
    index: list[dict[str, Any]],
    trades: list[dict[str, Any]],
    keep: set[str],
    max_points: int = MAX_POINTS,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """At most `max_points` index rows, the backtest trades drawn on them, and the bucket count."""
    if len(index) <= max_points:
        return index, trades, 0
    dates = [r["date"] for r in index]
    forced = {d for d in dates if d in keep}
    for prev, cur in zip(dates, dates[1:], strict=False):
        if _days_between(prev, cur) > GAP_DAYS:
            forced |= {prev, cur}
    buckets = max(1, (max_points - len(forced)) // PER_BUCKET)
    size = -(-len(index) // buckets)
    by_date = {b["target_date"]: b for b in trades}
    chosen, shown = set(forced), set()
    for i in range(0, len(index), size):
        part = index[i : i + size]
        chosen |= {part[0]["date"], part[-1]["date"]}
        chosen |= set(_extremes(part, "close")) | set(_extremes(part, "anomaly_c"))
        span = [by_date[r["date"]] for r in part if r["date"] in by_date and r.get("close") is not None]
        for action in ("buy", "sell"):
            if (d := _strongest(span, action)) is not None:
                chosen.add(d)
                shown.add(d)
    rows = [r for r in index if r["date"] in chosen]
    return rows, [b for b in trades if b["target_date"] in shown], buckets


def build(
    index: list[dict[str, Any]],
    backtest: list[dict[str, Any]] | None,
    calls: list[dict[str, Any]],
    start: date | None,
    end: date | None,
) -> dict[str, Any]:
    """The whole period sampled when no range is given; every day of the range otherwise."""
    index = sorted(index, key=lambda r: r["date"])
    trades = sorted(
        (b for b in backtest or [] if b.get("action") in ("buy", "sell")),
        key=lambda b: b["target_date"],
    )
    first = index[0]["date"] if index else None
    last = index[-1]["date"] if index else None
    out: dict[str, Any] = {
        "first": first,
        "last": last,
        "n_days": len(index),
        "cap": CAP_DAYS,
        "max_points": MAX_POINTS,
        "run": backtest[0].get("backtest_run_id") if backtest else None,
        "backtest_first": min((b["target_date"] for b in backtest or []), default=None),
    }
    if start is None and end is None:
        keep = {c["target_date"] for c in calls if trigger(c)}
        rows, shown, buckets = sample(index, trades, keep)
        rows = _mark_gaps(index, rows)
        return out | {
            "full": False,
            "sampled": buckets > 0,
            "buckets": buckets,
            "index": rows,
            "backtest": shown if backtest is not None else None,
            "calls": calls,
        }
    lo = start.isoformat() if start else (first or "")
    hi = end.isoformat() if end else (last or "")
    if hi < lo:
        raise ValueError("the range must run forward")
    rows = [r for r in index if lo <= r["date"] <= hi]
    if len(rows) > CAP_DAYS:
        raise TooMany(
            f"{len(rows):,} days from {lo} to {hi}; at most {CAP_DAYS:,} are drawn at full "
            "resolution, so narrow the range"
        )
    return out | {
        "full": True,
        "sampled": False,
        "buckets": 0,
        "from": lo,
        "to": hi,
        "index": _mark_gaps(index, rows),
        "backtest": [b for b in trades if lo <= b["target_date"] <= hi]
        if backtest is not None
        else None,
        "calls": [c for c in calls if lo <= c["target_date"] <= hi],
    }


def _mark_gaps(index: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """`gap` on a row whose day before, in the full series, is more than GAP_DAYS earlier."""
    prev: dict[str, str] = {}
    for a, b in zip(index, index[1:], strict=False):
        prev[b["date"]] = a["date"]
    return [
        r | {"gap": r["date"] in prev and _days_between(prev[r["date"]], r["date"]) > GAP_DAYS}
        for r in rows
    ]
