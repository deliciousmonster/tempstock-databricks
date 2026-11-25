"""The App's hit rate scores close t+1 to close t+2, the label the model learns and the gate scores
(owner, 2026-11-25: it scored close t to t+1)."""

from __future__ import annotations

import importlib.util
import random
from datetime import date, timedelta
from pathlib import Path

from weather_signal.signal import gate

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("ws_measure", ROOT / "app/ws_ui/measure.py")
assert _spec and _spec.loader
measure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(measure)
DAY = date(2007, 1, 3)


def _row(i: int, action: str, close: float, ret: float | None) -> dict:
    day = (DAY + timedelta(days=i)).isoformat()
    return {"target_date": day, "action": action, "close": close, "ret": ret}


def test_a_buy_is_scored_on_its_ret_not_on_the_next_close():
    # The next close rises each day while every `ret` falls: on the label, the buy misses.
    rows = [_row(0, "buy", 10.0, -0.01), _row(1, "hold", 11.0, -0.02), _row(2, "hold", 12.0, None)]
    m = measure.summary(rows)
    assert (m["n_days"], m["n_trades"], m["hit_rate"], m["always_buy"]) == (2, 1, 0.0, 0.0)


def test_a_session_without_ret_is_not_a_day():
    rows = [_row(0, "buy", 10.0, 0.01), _row(1, "sell", 9.0, -0.01), _row(2, "buy", 12.0, None)]
    m = measure.summary(rows)
    assert (m["n_days"], m["n_trades"], m["hit_rate"]) == (2, 2, 1.0)


def test_hits_and_always_buy_equal_the_gate_days_signs():
    rng = random.Random(20261125)
    acts = {1: "buy", -1: "sell", 0: "hold"}
    days = [
        gate.Day(DAY + timedelta(days=i), rng.choice((1, 1, -1, 0)), rng.choice((-0.01, 0.0, 0.01)))
        for i in range(400)
    ]
    rows = [_row(i, acts[d.pos], 100.0, d.ret) for i, d in enumerate(days)]
    m = measure.summary(rows)
    trades = [d for d in days if d.pos]
    assert m["n_trades"] == len(trades) == gate.judge(days).trades
    assert m["hit_rate"] == round(sum(d.pos * d.ret > 0 for d in trades) / len(trades), 4)
    assert m["always_buy"] == round(sum(d.ret > 0 for d in days) / len(days), 4)


def test_the_caption_names_the_label_it_scores():
    js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    assert "from close t+1 to close t+2" in js
    assert "next close" not in js
