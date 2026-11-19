"""Source states: cadence keys are the foundation's own strings, and nothing is hidden."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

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


def test_the_fill_check_counts_quarantined_runs_and_names_the_check_that_flags_a_fill():
    """2026-11-19 dev: 3 of 14,700 single-metro runs read as violations in red."""
    rows = [
        {"kind": "expectations", "name": "forecast_fill_check", "state": "COMPLETED", "n_bad": 3},
        {"kind": "expectations", "name": "forecast_fill_summary", "state": "COMPLETED", "n_bad": 0},
        {"kind": "expectations", "name": "prices_daily", "state": "COMPLETED", "n_bad": 2},
    ]
    got = {r["name"]: r for r in sources.strip(rows, NOW)}
    assert got["forecast_fill_check"]["counted"] is True
    assert "forecast_fill_summary checked" in got["forecast_fill_check"]["label"]
    assert "one metro" not in got["forecast_fill_check"]["label"]
    assert not got["forecast_fill_summary"]["counted"] and not got["prices_daily"]["counted"]


def test_a_fill_check_in_a_failed_update_is_not_called_weather():
    rows = [{"kind": "expectations", "name": "forecast_fill_check", "state": "FAILED", "n_bad": 3}]
    [r] = sources.strip(rows, NOW)[:1]
    assert not r["counted"] and r["label"] == "pipeline update FAILED"


@pytest.mark.parametrize(
    "summary",
    [
        [
            {
                "kind": "expectations",
                "name": "forecast_fill_summary",
                "state": "COMPLETED",
                "n_bad": 1,
            }
        ],
        [],
    ],
)
def test_the_fill_check_is_called_weather_only_when_the_fill_check_ran_clean(summary):
    """Break r1 S3: the label asserted single metros without looking; a fill row keeps it red."""
    rows = [
        {"kind": "expectations", "name": "forecast_fill_check", "state": "COMPLETED", "n_bad": 6},
        *summary,
    ]
    r = next(r for r in sources.strip(rows, NOW) if r["name"] == "forecast_fill_check")
    assert not r["counted"] and r["label"] == "checked"
