"""The backtest's explicit model: a ThresholdModel refit each year on labels known by then.

The fit picks the sign and threshold whose trades earned the most next-session return over every
earlier session whose next close was known at the decision; with no such pair it holds.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

import pandas as pd

from weather_signal.config import PRIMARY
from weather_signal.signal.model import ThresholdModel

NAME, VERSION = "threshold_wf", "1"
GRID_C = (0.5, 1.0, 1.5, 2.0, 3.0)
MIN_TRADES = 30


@dataclass(frozen=True)
class Example:
    value: float
    ret: float
    known_at: datetime


def labels(prices: pd.DataFrame) -> dict[date, tuple[float, datetime]]:
    """Per primary session, the return to the next session's close and when that close was known."""
    px = prices[prices["ticker"] == PRIMARY].sort_values("trade_date")
    days = [pd.Timestamp(d).date() for d in px["trade_date"]]
    close, known = px["close"].tolist(), px["known_at"].tolist()
    return {
        days[i]: (close[i + 1] / close[i] - 1, pd.Timestamp(known[i + 1]).to_pydatetime())
        for i in range(len(days) - 1)
    }


def _pnl(examples: list[Example], coef: float, t: float) -> tuple[float, int]:
    pos = [(1 if coef * e.value > t else -1 if coef * e.value < -t else 0, e.ret) for e in examples]
    return sum(p * r for p, r in pos), sum(1 for p, _ in pos if p)


def fit(examples: Iterable[Example], as_of: datetime) -> ThresholdModel:
    """Only examples whose label was known at `as_of` take part."""
    seen = [e for e in examples if e.known_at <= as_of]
    best, best_pnl = (0.0, GRID_C[0]), 0.0
    for coef in (1.0, -1.0):
        for t in GRID_C:
            pnl, n = _pnl(seen, coef, t)
            if n >= MIN_TRADES and pnl > best_pnl:
                best, best_pnl = (coef, t), pnl
    return ThresholdModel(*best, model_name=NAME, model_version=VERSION)
