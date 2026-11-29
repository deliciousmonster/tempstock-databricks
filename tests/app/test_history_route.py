"""Owner, 2026-11-29: History, clicked or loaded from its hash, stays on History.

The page runs under Node with a fake DOM (tests/app/page_harness.js); no browser is needed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "app" / "static"
HARNESS = Path(__file__).with_name("page_harness.js")

INDEX = [
    {"date": f"2026-11-{d:02d}", "close": 100.0 + d, "anomaly_c": 0.1 * d, "ticker": "WMT"}
    for d in range(1, 18)
]
CALLS = [
    {
        "target_date": "2026-11-10",
        "horizon_days": 0,
        "as_of": "2026-11-10T10:30:00Z",
        "shown_action": "buy",
        "signal_action": "buy",
        "signal_confidence": 0.6,
    }
]
OUTLOOK = [
    {
        "as_of": "2026-11-18T10:30:00Z",
        "target_date": "2026-11-18",
        "horizon_days": 0,
        "signal_action": "hold",
        "shown_action": None,
        "last_close": 117.0,
        "forecast_anomaly_c": 0.2,
    }
]


def api(outlook_ms: int = 0, history_ms: int = 0) -> list[dict]:
    hist = {
        "index": INDEX,
        "backtest": [],
        "calls": CALLS,
        "measured": None,
        "sampled": False,
        "n_days": len(INDEX),
        "first": INDEX[0]["date"],
        "last": INDEX[-1]["date"],
        "cap": 4000,
        "full": False,
    }
    return [
        {"match": "outlook", "delay_ms": outlook_ms, "body": {"data": OUTLOOK, "status": {}}},
        {"match": "sources", "delay_ms": outlook_ms, "body": {"data": []}},
        {"match": "history", "delay_ms": history_ms, "body": {"data": hist, "status": {}}},
        # What the page on main reads for History.
        {"match": "index", "delay_ms": history_ms, "body": {"data": INDEX}},
        {"match": "calls?horizon=0", "delay_ms": history_ms, "body": {"data": CALLS}},
    ]


def run(tmp_path: Path, hash_: str, steps=(), settle_ms: int = 400, **delays) -> dict:
    node = shutil.which("node")
    assert node, "Node is needed for the page harness"
    sc = tmp_path / "scenario.json"
    sc.write_text(
        json.dumps(
            {"hash": hash_, "steps": list(steps), "settle_ms": settle_ms, "api": api(**delays)}
        ),
        encoding="utf-8",
    )
    out = subprocess.run(
        [node, str(HARNESS), str(STATIC), str(sc)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return dict(json.loads(out.stdout))


def test_loading_the_history_hash_stays_on_history(tmp_path):
    got = run(tmp_path, "#/history")
    assert got["h2"] == ["History"] and got["hash"] == "#/history", got["log"]


def test_the_hash_without_a_slash_is_history_too(tmp_path):
    """The report's `#history` went to Outlook: the router matched only `#/history`."""
    got = run(tmp_path, "#history")
    assert got["h2"] == ["History"], got["log"]
    assert "outlook" not in got["fetched"], got["log"]


def test_clicking_history_stays_on_history(tmp_path):
    got = run(tmp_path, "#/outlook", steps=[{"at": 100, "hash": "#/history"}])
    assert got["h2"] == ["History"] and got["hash"] == "#/history", got["log"]


def test_a_slower_page_left_behind_does_not_paint_over_history(tmp_path):
    """Outlook answering after History drew History, then switched back to Outlook."""
    got = run(
        tmp_path,
        "#/outlook",
        steps=[{"at": 30, "hash": "#/history"}],
        settle_ms=600,
        outlook_ms=300,
        history_ms=10,
    )
    assert got["h2"] == ["History"] and got["hash"] == "#/history", got["log"]


def test_a_range_in_the_hash_survives_a_reload(tmp_path):
    got = run(tmp_path, "#/history?from=2026-11-05&to=2026-11-12")
    assert got["h2"] == ["History"], got["log"]
    assert got["hash"] == "#/history?from=2026-11-05&to=2026-11-12"
    assert "history?from=2026-11-05&to=2026-11-12" in got["fetched"], got["fetched"]


def test_the_page_says_it_is_loading_while_history_loads(tmp_path):
    """A click on History left Outlook on screen for the 19 s a cold /api/backtest took."""
    got = run(
        tmp_path, "#/outlook", steps=[{"at": 50, "hash": "#/history"}], settle_ms=200, history_ms=5000
    )
    assert got["h2"] == [] and got["text"].startswith("Loading History"), got["text"][:80]
