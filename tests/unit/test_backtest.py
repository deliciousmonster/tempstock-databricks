"""Walk-forward backtest: canary filtered, entry at close t+1, exit at close t+2, costs applied (S6)."""

from datetime import date, timedelta

import pytest

from weather_signal import asof
from weather_signal.analysis.backtest import walk_forward_backtest


def _setup(cal, n=30):
    sessions = cal.between(date(2026, 6, 1), date(2026, 8, 31))[:n]
    closes = {d: 100.0 * (1.01**i) for i, d in enumerate(sessions)}
    return sessions, closes, {d: cal.close(d) for d in sessions}


def _feats(rows_for):
    return lambda t, as_of: rows_for(t, as_of)


def test_entry_t_plus_1_exit_t_plus_2_with_costs(cal):
    sessions, closes, ct = _setup(cal)
    res = walk_forward_backtest(
        sessions,
        closes,
        ct,
        _feats(lambda t, a: [{"name": "x", "value": 1.0, "known_at": a}]),
        fit=lambda hist: lambda v: 1,
        costs_bps=5.0,
    )
    first = res.daily.iloc[0]
    expected = closes[sessions[2]] / closes[sessions[1]] - 1
    assert first["ret"] == pytest.approx(expected)
    assert first["pnl"] == pytest.approx(expected - 2 * 5 / 1e4)
    assert res.trades == len(sessions) - 2


def test_canary_row_raises(cal):
    sessions, closes, ct = _setup(cal)

    def feats(t, a):
        return [{"name": "x", "value": 1.0, "known_at": a + timedelta(minutes=1)}]

    with pytest.raises(asof.LookaheadError):
        walk_forward_backtest(sessions, closes, ct, feats, fit=lambda h: lambda v: 1)


def test_labels_reach_the_fit_only_once_known(cal):
    sessions = cal.between(date(2025, 12, 1), date(2026, 1, 31))
    closes = {d: 100.0 + i for i, d in enumerate(sessions)}
    seen = []

    def fit(hist):
        seen.append(len(hist))
        return lambda v: 0

    walk_forward_backtest(
        sessions,
        closes,
        {d: cal.close(d) for d in sessions},
        lambda t, a: [{"name": "x", "value": 0.0, "known_at": a}],
        fit,
    )
    december = len([d for d in sessions if d.month == 12])
    assert seen[-1] <= december - 2
