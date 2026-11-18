"""The hourly snapshot: the App's and the export's payloads, built from view rows (plan, "The snapshot").

`build` is pure: rows in, one dict out. `snapshot_job` reads the views and writes the file.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from typing import Any

from weather_signal.ui import sources

log = logging.getLogger(__name__)
SCHEMA = 3
MAX_BYTES = 4 * 1024 * 1024
EVIDENCE_DAYS = 30
HISTORY_DAYS = 400
RUNS = 48
DEGRADE_DAYS = 7
UNAVAILABLE_RETRY = timedelta(hours=24)
HISTORY_COLUMNS = (
    "as_of",
    "target_date",
    "horizon_days",
    "signal_action",
    "shown_action",
    "source",
    "audit_problem",
    "last_close",
    "written_at",
)

Row = dict[str, Any]


def iso(v: Any) -> Any:
    """Timestamps as ISO 8601 with `Z` (naive values are UTC, as the session zone is)."""
    if isinstance(v, datetime):
        if v.tzinfo is not None:
            v = v.astimezone(UTC).replace(tzinfo=None)
        return v.isoformat(timespec="seconds") + "Z"
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, list | tuple):
        return [iso(x) for x in v]
    return v


def clean(rows: Iterable[Mapping[str, Any]]) -> list[Row]:
    return [{k: iso(v) for k, v in r.items()} for r in rows]


def evidence_cut(calls: list[Row], today: date) -> list[Row]:
    """Every row of the latest two `as_of`, plus the last `as_of` per (date, horizon) in 30 days."""
    as_ofs = sorted({c["as_of"] for c in calls if c.get("as_of")}, reverse=True)[:2]
    keep = [c for c in calls if c.get("as_of") in as_ofs]
    since = (today - timedelta(days=EVIDENCE_DAYS)).isoformat()
    last: dict[tuple[Any, Any], str] = {}
    for c in calls:
        if c.get("target_date") and c["target_date"] >= since:
            key = (c["target_date"], c.get("horizon_days"))
            last[key] = max(last.get(key, ""), c["as_of"] or "")
    keep += [
        c
        for c in calls
        if c.get("as_of") not in as_ofs
        and c.get("target_date")
        and last.get((c["target_date"], c.get("horizon_days"))) == c.get("as_of")
    ]
    return keep


def _summaries(
    evidence: list[Row], previous: Mapping[str, Any] | None, traces: Mapping[str, Row]
) -> dict[str, Row]:
    """Each summary still in the cut: newly searched first, else carried forward."""
    old = ((previous or {}).get("payload") or {}).get("traces") or {}
    out: dict[str, Row] = {}
    for c in evidence:
        tid = c.get("trace_id")
        if not tid:
            continue
        if tid in traces:
            out[tid] = traces[tid]
        elif tid in old:
            out[tid] = old[tid]
    return out


def wanted_traces(
    evidence: list[Row], previous: Mapping[str, Any] | None, now: datetime
) -> list[str]:
    """Trace ids to search: `tr-` ids not yet summarised, or `unavailable` and under 24 hours old."""
    old = ((previous or {}).get("payload") or {}).get("traces") or {}
    want = []
    for c in evidence:
        tid = c.get("trace_id")
        if not tid or not str(tid).startswith("tr-") or tid in want:
            continue
        have = old.get(tid)
        if have is None:
            want.append(tid)
        elif "unavailable" in have:
            written = _parse(c.get("written_at"))
            if written is None or now - written < UNAVAILABLE_RETRY:
                want.append(tid)
    return want


def _parse(v: Any) -> datetime | None:
    if not isinstance(v, str):
        return None
    try:
        return datetime.fromisoformat(v.replace("Z", "")).replace(tzinfo=None)
    except ValueError:
        return None


def build(
    rows: Mapping[str, Sequence[Mapping[str, Any]]],
    traces: Mapping[str, Row],
    previous: Mapping[str, Any] | None,
    now: datetime,
) -> dict[str, Any]:
    """The snapshot document; `now` is naive UTC, the job's read time."""
    calls = clean(rows["v_ui_calls"])
    status = clean(rows["v_ui_status"])
    evidence = evidence_cut(calls, now.date())
    since = (now.date() - timedelta(days=HISTORY_DAYS)).isoformat()
    history = [
        {k: c.get(k) for k in HISTORY_COLUMNS}
        for c in calls
        if c.get("horizon_days") in (0, 6) and (c.get("target_date") or "") >= since
    ]
    index_rows = clean(rows["v_ui_index"])
    newest = max((r["date"] for r in index_rows if r.get("cdw_close") is not None), default=None)
    first = (
        (date.fromisoformat(newest) - timedelta(days=HISTORY_DAYS)).isoformat() if newest else ""
    )
    payload: dict[str, Any] = {
        "status": status[0] if status else None,
        "sources": clean(sources.strip(rows["v_ui_sources"], now)),
        "outlook": clean(rows["v_ui_outlook"]),
        "evidence": evidence,
        "history": history,
        "index": sorted((r for r in index_rows if r["date"] >= first), key=lambda r: r["date"]),
        "runs": sorted(clean(rows["v_ui_agent_runs"]), key=lambda r: r.get("started_at") or "")[
            -RUNS:
        ],
        "traces": _summaries(evidence, previous, traces),
    }
    read_at = status[0]["read_at"] if status else iso(now)
    return _fit(
        {"schema": SCHEMA, "built_at": iso(now), "read_at": read_at, "payload": payload}, now
    )


def _encode(doc: dict[str, Any]) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()


def _fit(doc: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Over 4 MB: drop evidence older than 7 days, then rationales older than 7 days; log both."""
    cutoff = (now.date() - timedelta(days=DEGRADE_DAYS)).isoformat()
    steps: list[tuple[str, Callable[[Row], Row | None]]] = [
        ("evidence older than 7 days", lambda c: c if c.get("target_date", "") >= cutoff else None),
        (
            "rationales older than 7 days",
            lambda c: c if c.get("target_date", "") >= cutoff else {**c, "rationale": None},
        ),
    ]
    dropped = []
    for name, step in steps:
        if len(_encode(doc)) <= MAX_BYTES:
            break
        ev = doc["payload"]["evidence"]
        doc["payload"]["evidence"] = [x for x in (step(c) for c in ev) if x is not None]
        dropped.append(name)
    if dropped:
        log.warning("snapshot over %d bytes; dropped %s", MAX_BYTES, ", ".join(dropped))
        doc["degraded"] = dropped
    body = _encode(doc)
    if len(body) > MAX_BYTES:
        raise ValueError(f"snapshot is {len(body)} bytes without old evidence; limit {MAX_BYTES}")
    doc["sha256"] = hashlib.sha256(_encode(doc)).hexdigest()
    return doc


def verify(doc: Mapping[str, Any]) -> bool:
    """True when `sha256` matches the document without it and the schema is this one."""
    body = {k: v for k, v in doc.items() if k != "sha256"}
    return doc.get("schema") == SCHEMA and hashlib.sha256(_encode(body)).hexdigest() == doc.get(
        "sha256"
    )
