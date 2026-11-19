"""Review r1 S4: one earlier row the table rejects doesn't stop the hour, and stays for the next one."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path

from weather_signal.agent import hour, runlog
from weather_signal.agent.budget import Budget


class Rejecting:
    def __init__(self, *bad: str):
        self.bad, self.inserted = set(bad), []

    def run_ids_present(self, ids):
        return set()

    def insert_run(self, row):
        if row["run_id"] in self.bad:
            raise RuntimeError("[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES] route_valid")
        self.inserted.append(row["run_id"])


def hourly(
    tmp_path: Path,
    *,
    as_of: datetime = datetime(2026, 11, 18, 14, 30, tzinfo=UTC),
    budget: Budget | None = None,
) -> hour.Hour:
    return hour.Hour(
        run_id="now",
        as_of=as_of,
        started_at=datetime.now(UTC),
        hourly=True,
        args=argparse.Namespace(dry_run=False, eval_run=None, fixture=None),
        seams=None,
        cache=tmp_path,
        log_path=tmp_path / runlog.HOURLY,
        budget=budget or Budget(0.0, clock=lambda: 0.0),
    )


def test_a_rejected_row_is_kept_and_the_rest_insert(tmp_path):
    h = hourly(tmp_path)
    for rid in ("bad", "good"):
        runlog.append(h.log_path, {"run_id": rid, "as_of": "x", "outcome": "ok", "route": "none"})
    runlog.append(h.log_path, {"run_id": "now", "line": "started", "route": "none"})
    runlog.deadline_path(tmp_path, "bad").write_text("", encoding="utf-8")
    store = Rejecting("bad")
    hour._reconcile(h, store)
    assert store.inserted == ["good"]
    left = {line["run_id"] for line in runlog.read(h.log_path)}
    assert left == {"bad", "now"}
    assert runlog.deadline_path(tmp_path, "bad").exists()


def test_a_row_refused_for_a_day_is_dropped(tmp_path):
    """agent break r2 S1: a row the table never takes is not retried every hour for ever."""
    h = hourly(tmp_path)
    old = (h.started_at - hour.KEEP_REFUSED - timedelta(minutes=1)).isoformat()
    young = (h.started_at - timedelta(hours=1)).isoformat()
    for rid, at in (("bad", old), ("bad-young", young)):
        runlog.append(
            h.log_path, {"run_id": rid, "started_at": at, "outcome": "ok", "route": "none"}
        )
        runlog.deadline_path(tmp_path, rid).write_text("", encoding="utf-8")
    store = Rejecting("bad", "bad-young")
    hour._reconcile(h, store)
    assert {line["run_id"] for line in runlog.read(h.log_path)} == {"bad-young"}
    assert not runlog.deadline_path(tmp_path, "bad").exists()
    assert runlog.deadline_path(tmp_path, "bad-young").exists()
