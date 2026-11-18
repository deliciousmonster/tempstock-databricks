"""Walk-forward backtest: decide at 21:30 UTC on session t, enter at close t+1, exit at close t+2."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

from weather_signal import asof

FeatureRows = list[Mapping[str, Any]]
Decide = Callable[[dict[str, float]], int]
Fit = Callable[[list[tuple[dict[str, float], float]]], Decide]
LABEL_DELAY = timedelta(hours=24)


@dataclass
class Result:
    daily: pd.DataFrame
    total: float
    trades: int


def _values(rows: FeatureRows) -> dict[str, float]:
    return {str(r["name"]): float(r["value"]) for r in rows}


def walk_forward_backtest(
    sessions: Sequence[date],
    closes: Mapping[date, float],
    close_time: Mapping[date, datetime],
    features: Callable[[date, datetime], FeatureRows],
    fit: Fit,
    costs_bps: float = 5.0,
    retrain: str = "yearly",
) -> Result:
    """Each decision sees only rows with known_at <= its instant; any other row raises LookaheadError."""
    history: list[tuple[date, dict[str, float], float]] = []
    decide: Decide = fit([])
    year = None
    rows = []
    cost = 2 * costs_bps / 1e4
    for i, t in enumerate(sessions[:-2]):
        as_of = asof.backtest_as_of(t)
        if retrain == "yearly" and t.year != year:
            year = t.year
            known = [
                (v, r)
                for (s, v, r) in history
                if close_time[sessions[sessions.index(s) + 2]] + LABEL_DELAY <= as_of
            ]
            decide = fit(known)
        feats = features(t, as_of)
        asof.assert_no_lookahead(feats, as_of)
        values = _values(feats)
        pos = decide(values) if values else 0
        entry, exit_ = sessions[i + 1], sessions[i + 2]
        ret = closes[exit_] / closes[entry] - 1
        pnl = pos * ret - (cost if pos else 0.0)
        history.append((t, values, ret))
        rows.append({"session": t, "position": pos, "ret": ret, "pnl": pnl})
    daily = pd.DataFrame(rows)
    return Result(
        daily,
        float(daily["pnl"].sum()) if len(daily) else 0.0,
        int((daily["position"] != 0).sum()) if len(daily) else 0,
    )


def shuffle_percentile(daily: pd.DataFrame, n: int = 200, seed: int = 0) -> float:
    """Percentile of the real total among year-block shuffles of the positions."""
    rng = np.random.default_rng(seed)
    years = pd.to_datetime(daily["session"]).dt.year.to_numpy()
    blocks = [daily["position"].to_numpy()[years == y] for y in np.unique(years)]
    real = float(daily["pnl"].sum())
    totals = []
    for _ in range(n):
        order = rng.permutation(len(blocks))
        pos = np.concatenate([blocks[j] for j in order])[: len(daily)]
        totals.append(float((pos * daily["ret"].to_numpy()).sum()))
    return float((np.array(totals) < real).mean() * 100)
