"""One snapshot for the export tests: an outlook made 10:30, checked by the 11:30 guard, read 12:15."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from tests.contract.snapshot_contract import CALL
from weather_signal.ui import snapshot

NOW = datetime(2026, 11, 18, 12, 15)
AS_OF = datetime(2026, 11, 18, 10, 30)
# Model holds by horizon, with signal.reasons as the model writes them.
HOLDS = {4: ["no_normal"], 5: ["forecast_quarantined", "stale_prices"], 6: []}
INDEX = [
    {
        "date": date(2026, 10, 1) + timedelta(days=d),
        "cdw_close": 190.0 + d,
        "anomaly_c": (d % 9 - 4) / 2,
    }
    for d in range(48)
]


def document() -> dict:
    calls = []
    for k in range(7):
        c = {key: None for key in CALL}
        c.update(
            as_of=AS_OF,
            target_date=AS_OF.date() + timedelta(days=k),
            horizon_days=k,
            signal_action="buy",
            shown_action="hold",
            source="agent",
            written_at=AS_OF + timedelta(minutes=11),
            rationale="<img src=x onerror=alert(1)>",
        )
        if k in HOLDS:
            c.update(signal_action="hold", reasons=HOLDS[k])
        calls.append(c)
    rows = {
        "v_ui_calls": calls,
        "v_ui_outlook": calls,
        "v_ui_status": [
            {
                "open_incident": False,
                "post_verified_as_of": datetime(2026, 11, 18, 11, 30),
                "guarded_tables": 2,
                "read_at": NOW,
            }
        ],
        "v_ui_index": INDEX,
        "v_ui_agent_runs": [],
        "v_ui_sources": [],
    }
    return snapshot.build(rows, {}, None, NOW)
