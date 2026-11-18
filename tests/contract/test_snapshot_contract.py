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
        "v_ui_sources": [],
    }


def test_a_built_snapshot_meets_the_contract_and_the_app_accepts_it():
    doc = json.loads(json.dumps(snapshot.build(rows(), {}, None, NOW)))
    assert problems(doc) == []
    assert app_verify()(doc)
    doc["payload"]["outlook"][0]["shown_action"] = "sell"
    assert not app_verify()(doc)
