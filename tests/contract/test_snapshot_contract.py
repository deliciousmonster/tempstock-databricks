"""The snapshot job's document is one the App accepts (its own sha256 check) and the page can render."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

from tests.contract.snapshot_contract import CALL, problems
from tests.unit.ui.test_integrity import ROOT
from weather_signal.ui import snapshot

NOW = datetime(2026, 11, 18, 12, 15)


def app_verify():
    import sys

    sys.path.insert(0, str(ROOT / "app"))
    from ws_ui import source

    return source._verify


SOURCES = [
    {
        "kind": "source",
        "layer": "bronze",
        "name": "alphavantage",
        "at": NOW,
        "state": None,
        "n": None,
        "n_bad": None,
    },
    {
        "kind": "fresh",
        "layer": "gold",
        "name": "temp_index_daily",
        "at": NOW,
        "state": None,
        "n": None,
        "n_bad": None,
    },
    {
        "kind": "update",
        "layer": "pipeline",
        "name": "update",
        "at": NOW,
        "state": "COMPLETED",
        "n": None,
        "n_bad": None,
    },
    {
        "kind": "expectations",
        "layer": "silver",
        "name": "prices_daily",
        "at": NOW,
        "state": None,
        "n": 100,
        "n_bad": 2,
    },
]


def rows() -> dict:
    calls = []
    for h in range(2):
        a = datetime(2026, 11, 18, 10 + h, 30)
        for k in range(7):
            c = {key: None for key in CALL}
            c.update(
                as_of=a,
                target_date=a.date() + timedelta(days=k),
                horizon_days=k,
                signal_action="buy",
                written_at=a + timedelta(minutes=11),
                forecast_anomaly_c=1.5,
                trace_id=f"tr-{h}{k}",
            )
            calls.append(c)
    return {
        "v_ui_calls": calls,
        "v_ui_outlook": calls[7:],
        "v_ui_status": [
            {
                "open_incident": False,
                "post_verified_as_of": datetime(2026, 11, 18, 10, 30),
                "guarded_tables": 2,
                "read_at": NOW,
            }
        ],
        "v_ui_index": [{"date": date(2026, 11, 17), "cdw_close": 200.0, "anomaly_c": None}],
        "v_ui_agent_runs": [
            {
                "as_of": datetime(2026, 11, 18, 11, 30),
                "started_at": datetime(2026, 11, 18, 11, 40),
                "route": "gateway",
                "outcome": "ok",
                "duration_s": 31.0,
            }
        ],
        "v_ui_sources": SOURCES,
    }


def test_a_built_snapshot_meets_the_contract_and_the_app_accepts_it():
    doc = json.loads(json.dumps(snapshot.build(rows(), {}, None, NOW)))
    assert problems(doc) == []
    assert app_verify()(doc)
    doc["payload"]["outlook"][0]["shown_action"] = "sell"
    assert not app_verify()(doc)


def test_every_field_the_page_reads_is_in_the_contract():
    """A call or source field app.js reads that the contract does not require is a gap (review build r2 S3)."""
    import re

    from tests.contract.snapshot_contract import SECTIONS

    js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    sources = js[js.index("function sourcesStrip") : js.index("function outlook")]
    read = set(re.findall(r"\br\.([a-z_][a-z0-9_]*)", sources))
    assert read <= SECTIONS["sources"], read - SECTIONS["sources"]
    page_only = {"trace_summary"}  # added by the route, not the snapshot
    calls = set(re.findall(r"\bc\.([a-z_][a-z0-9_]*)", js)) - page_only
    assert calls <= SECTIONS["outlook"], calls - SECTIONS["outlook"]


def test_a_built_snapshot_carries_every_source_kind():
    doc = json.loads(json.dumps(snapshot.build(rows(), {}, None, NOW)))
    kinds = {r["kind"] for r in doc["payload"]["sources"]}
    assert {"source", "fresh", "update", "expectations"} <= kinds and problems(doc) == []
