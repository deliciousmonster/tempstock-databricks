"""The hour waits for the score job's post-verify instead of holding on the first `v_guard_hold` read."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.unit.agent.test_reconcile_guard import hourly
from weather_signal.agent import hour
from weather_signal.agent.budget import HARD_S, Budget

START_S = 600.0  # the LaunchAgent fires 10 min after the as_of


class Guarded:
    """Inputs at once; the guard verifies after `ok_after` reads, never when `None`."""

    def __init__(self, ok_after: int | None, *, incident: bool = False):
        self.ok_after, self.incident, self.reads, self.at = ok_after, incident, 0, []
        self.rows: list[dict] = []
        self.clock = [0.0]

    def inputs(self, as_of):
        return {"2026-11-20": {"signal_action": "hold"}}

    def guard(self, as_of):
        self.reads += 1
        self.at.append(self.clock[0] + START_S)
        if self.incident:
            return "incident"
        ok = self.ok_after is not None and self.reads > self.ok_after
        return "ok" if ok else "unverified"

    def guard_ok(self, as_of):
        # The base commit reads this once; it lets the base run the test to its outcome.
        return self.guard(as_of) == "ok"

    def writer(self):
        return "fake"

    def insert_run(self, row):
        self.rows.append(row)


def _run(tmp_path: Path, store: Guarded, monkeypatch) -> dict:
    as_of = datetime.now(UTC) - timedelta(seconds=START_S)
    h = hourly(tmp_path, as_of=as_of, budget=Budget(0.0, clock=lambda: store.clock[0]))

    def sleep(s):
        store.clock[0] += s

    def wrote(h, store, inputs, row):
        return hour._end(h, store, {**row, "outcome": "ok"})

    monkeypatch.setattr(hour, "open_store", lambda h: store)
    monkeypatch.setattr(hour, "_reconcile", lambda h, store: None)
    monkeypatch.setattr(hour.time, "sleep", sleep)
    monkeypatch.setattr(hour, "_explain_and_write", wrote)
    assert hour.run_hour(h) == 0
    return store.rows[-1]


@pytest.mark.parametrize("ok_after", [1, 6])
def test_a_guard_verified_after_some_reads_ends_ok(tmp_path, monkeypatch, ok_after):
    store = Guarded(ok_after)
    assert _run(tmp_path, store, monkeypatch)["outcome"] == "ok"
    assert store.reads == ok_after + 1


def test_a_guard_never_verified_holds_before_the_deadline(tmp_path, monkeypatch):
    store = Guarded(None)
    row = _run(tmp_path, store, monkeypatch)
    assert row["outcome"] == "guard_hold"
    assert store.reads > 1
    assert row["error"] == "v_guard_hold: unverified"
    assert max(store.at) - START_S <= hour.NO_NEW_READ_S < HARD_S


def test_an_open_incident_holds_without_waiting(tmp_path, monkeypatch):
    store = Guarded(0, incident=True)
    assert _run(tmp_path, store, monkeypatch)["outcome"] == "guard_hold"
    assert (store.reads, store.clock[0]) == (1, 0.0)
