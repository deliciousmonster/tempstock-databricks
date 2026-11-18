"""Source states: cadence keys are the foundation's own strings, and nothing is hidden."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

from weather_signal.ui import sources

NOW = datetime(2026, 11, 18, 12, 0)
INGEST = Path(__file__).resolve().parents[3] / "src" / "weather_signal" / "ingest"


def test_cadence_keys_are_the_foundations_source_strings():
    text = "".join(p.read_text(encoding="utf-8") for p in INGEST.glob("*.py"))
    for key in sources.CADENCE:
        assert re.search(rf"['\"]{re.escape(key)}['\"]", text), key


def test_states():
    assert sources.source_state("alphavantage", NOW - timedelta(minutes=90), NOW) == "ok"
    assert sources.source_state("alphavantage", NOW - timedelta(hours=3), NOW) == "stale"
    assert sources.source_state("open-meteo-era5", NOW - timedelta(hours=30), NOW) == "ok"
    assert sources.source_state("yahoo", NOW - timedelta(days=90), NOW) == "backfill"
    assert sources.source_state("alphavantage", None, NOW) == "not landed"


def test_strip_names_unlabelled_and_missing_sources():
    rows = [
        {"kind": "source", "name": "somewhere-new", "at": NOW},
        {"kind": "source", "name": "yahoo", "at": datetime(2026, 11, 17)},
        {"kind": "fresh", "name": "temp_index_daily", "at": datetime(2007, 12, 27)},
    ]
    got = {(r["kind"], r["name"]): r for r in sources.strip(rows, NOW)}
    assert got[("source", "somewhere-new")]["state"] == "unlabelled source"
    assert got[("source", "yahoo")]["label"] == "backfill, 2026-11-17"
    assert got[("source", "alphavantage")]["state"] == "not landed"
    assert got[("fresh", "temp_index_daily")]["label"] == "latest data day"


def test_an_update_not_completed_makes_no_clean_claim():
    rows = [
        {"kind": "expectations", "name": "prices_daily", "state": "FAILED"},
        {"kind": "update", "name": "last_update", "state": "COMPLETED"},
    ]
    labels = [r["label"] for r in sources.strip(rows, NOW)[:2]]
    assert labels == ["pipeline update FAILED", "checked"]
