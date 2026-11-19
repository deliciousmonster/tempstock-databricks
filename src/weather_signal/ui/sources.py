"""The Sources strip: each `v_ui_sources` row with a state judged at render against its cadence."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from typing import Any

# Keyed by the foundation's own `source` strings (ingest/job.py, backfill.py, history.py).
CADENCE: dict[str, timedelta | None] = {
    "alphavantage": timedelta(hours=1),
    "open-meteo-previous-runs": timedelta(hours=1),
    "open-meteo-era5": timedelta(hours=24),
    "yahoo": None,
}
# A signals freshness row carries the newest data day, not a landing time (review r4).
DAY_DATASETS = frozenset({"temp_index_daily"})
# Expectations that count by design, keyed to the check that calls a run a fill (5 or more metros
# in one file and lead); counted only when that check ran clean in the same update.
COUNTED = {"forecast_fill_check": "forecast_fill_summary"}


def source_state(name: str, at: datetime | None, now: datetime) -> str:
    if name not in CADENCE:
        return "unlabelled source"
    if at is None:
        return "not landed"
    cadence = CADENCE[name]
    if cadence is None:
        return "backfill"
    return "stale" if now - at > 2 * cadence else "ok"


def _clean_checks(rows: list[Mapping[str, Any]]) -> set[Any]:
    return {
        r.get("name")
        for r in rows
        if r.get("kind") == "expectations" and r.get("state") == "COMPLETED" and r.get("n_bad") == 0
    }


def strip(rows: Iterable[Mapping[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Rows of `v_ui_sources` with `state` and `label` set; a `CADENCE` key with no row is added."""
    rows = list(rows)
    clean_checks = _clean_checks(rows)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        r = dict(row, counted=False)
        kind, name = r.get("kind"), r.get("name")
        if kind == "source":
            seen.add(str(name))
            r["state"] = source_state(str(name), r.get("at"), now)
            r["label"] = f"backfill, {r['at']:%Y-%m-%d}" if r["state"] == "backfill" else r["state"]
        elif kind == "fresh":
            r["label"] = "latest data day" if name in DAY_DATASETS else "latest known_at"
        elif kind in ("update", "expectations"):
            clean = r.get("state") == "COMPLETED"
            r["label"] = "checked" if clean else f"pipeline update {r.get('state') or 'unknown'}"
            if clean and name in COUNTED and COUNTED[name] in clean_checks:
                r["counted"] = True
                r["label"] = f"each under the 5-metro fill bar, {COUNTED[name]} checked; set aside"
        out.append(r)
    for name in CADENCE:
        if name not in seen:
            out.append(
                {
                    "kind": "source",
                    "layer": "raw",
                    "name": name,
                    "at": None,
                    "state": "not landed",
                    "label": "not landed",
                    "n": None,
                    "n_bad": None,
                    "counted": False,
                }
            )
    return out
