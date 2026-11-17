"""`score`: one `as_of` scored into the append-only `gold.signal` by an insert-only MERGE (F10, F11)."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from weather_signal import asof
from weather_signal.calendar import Calendar
from weather_signal.features import Tables, build
from weather_signal.model import HORIZON_CAP, BaseSignalModel, Signal, SignalInput


class DuplicateKey(AssertionError):
    """Two rows for one (as_of, target_date): the MERGE would insert both."""


def frame(
    as_of: datetime,
    p_hours: int,
    tables: Tables,
    cal: Calendar,
    model: BaseSignalModel,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    day = asof.decision_day(as_of, p_hours)
    rows = []
    for k in asof.horizons(as_of, p_hours):
        target = asof.target_date(day, k)
        if k >= HORIZON_CAP:
            feats_known, values, extra = None, {}, {}
            sig = Signal("hold", 0.0, 0.0, ("horizon_unavailable",))
        else:
            f = build(day, target, tables, as_of=as_of, cal=cal)
            feats_known, values, extra = f.inputs_known_at, f.values, f.extra
            sig = model.predict(SignalInput(as_of, target, k, values, feats_known or as_of))
        rows.append(
            {
                "as_of": as_of,
                "target_date": target,
                "horizon_days": k,
                "action": sig.action,
                "score": float(sig.score),
                "confidence": float(sig.confidence),
                "reasons": list(sig.reasons),
                "model_name": model.model_name,
                "model_version": model.model_version,
                "features": json.dumps({**values, **extra}, default=str, allow_nan=True),
                "inputs_max_known_at": feats_known,
                "scored_at": now or datetime.now(UTC),
            }
        )
    return rows


def assert_unique(rows: Iterable[dict[str, Any]]) -> None:
    counts = Counter((r["as_of"], r["target_date"]) for r in rows)
    dupes = [k for k, n in counts.items() if n > 1]
    if dupes:
        raise DuplicateKey(f"{len(dupes)} duplicated keys, first {dupes[0]}")


def merge_sql(signal_table: str, source_view: str) -> str:
    return (
        f"MERGE INTO {signal_table} t USING {source_view} s "
        "ON t.as_of = s.as_of AND t.target_date = s.target_date "
        "WHEN NOT MATCHED THEN INSERT *"
    )
