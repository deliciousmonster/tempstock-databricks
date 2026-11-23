from datetime import UTC, date, datetime, timedelta

import numpy as np
import pytest

from weather_signal.research import r1_walk as rw
from weather_signal.signal import backtest_fit, gate


def _rows(n: int, seed: int = 0, start: str = "2000-01-03") -> rw.Rows:
    rng = np.random.default_rng(seed)
    d = np.datetime64(start, "D") + np.arange(n).astype("timedelta64[D]")
    return rw.Rows(d, rng.normal(0, 2, n), rng.normal(0, 0.01, n), d + np.timedelta64(1, "D"))


@pytest.mark.parametrize("seed", range(6))
def test_fit_matches_backtest_fit_on_its_grid(seed: int) -> None:
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 2, 400)
    ret = 0.002 * np.sign(x) * (seed % 2 * 2 - 1) + rng.normal(0, 0.01, 400)
    at = datetime(2020, 1, 1, tzinfo=UTC)
    ex = [
        backtest_fit.Example(float(a), float(b), at - timedelta(days=1))
        for a, b in zip(x, ret, strict=True)
    ]
    want = backtest_fit.fit(ex, at)
    coef, t = rw.fit_thresholds(x, ret, backtest_fit.GRID_C, backtest_fit.MIN_TRADES)
    assert (coef, t) == (want.coef, want.threshold)


def test_fit_holds_without_enough_trades_or_gain() -> None:
    x, ret = np.ones(10), np.full(10, 0.01)
    assert rw.fit_thresholds(x, ret, [0.0], 30)[0] == 0.0
    assert rw.fit_thresholds(np.ones(40), np.full(40, -0.0), [0.0], 30)[0] == 0.0


def test_walk_never_sees_a_label_after_its_refit() -> None:
    r = _rows(900)
    base = rw.walk(r).pos
    later = r.date >= np.datetime64("2001-06-01")
    ret = r.ret.copy()
    ret[later] = -ret[later] * 50
    moved = rw.walk(rw.Rows(r.date, r.x, ret, r.label_end)).pos
    upto = r.date < np.datetime64("2002-01-01")
    assert np.array_equal(base[upto], moved[upto])


def test_first_year_holds_and_missing_x_holds() -> None:
    r = _rows(900)
    x = r.x.copy()
    x[500] = np.nan
    w = rw.walk(r.with_x(x), min_trades=5)
    assert not w.pos[r.year == r.year[0]].any()
    assert w.pos[500] == 0


def test_net_is_the_sum_of_gate_pnl() -> None:
    pos, ret = np.array([1, 0, -1, 1]), np.array([0.01, 0.02, -0.03, 0.0])
    want = sum(gate.pnl(int(p), float(r), 0.005) for p, r in zip(pos, ret, strict=True))
    assert rw.net(pos, ret, 0.005) == pytest.approx(want)


def test_net_per_side_charges_changes_and_round_trips() -> None:
    pos, ret = np.array([1, 1, -1, 0]), np.zeros(4)
    assert rw.net_per_side(pos, ret) == pytest.approx(-0.0005 * (1 + 2 + 1))
    assert rw.net_per_side(pos, ret, round_trips=True) == pytest.approx(-0.001 * 3)


def test_block_index_reorders_as_the_gate_shuffles() -> None:
    days = [
        gate.Day(date(2000 + i // 7, 1, 1) + timedelta(days=i % 7), (-1) ** i, 0.001 * i)
        for i in range(35)
    ]
    years = np.array([d.session.year for d in days])
    pos, ret = np.array([d.pos for d in days]), np.array([d.ret for d in days])
    ys = sorted(set(years.tolist()))
    mine = [
        rw.net(pos[rw.block_index(years, ys, o)], ret, gate.COST)
        for o in gate.block_orders(len(ys))
    ]
    assert mine == pytest.approx(gate.shuffle_totals(days))


def test_search_reruns_the_grid_and_keeps_the_best() -> None:
    a = rw.Candidate("a", _rows(1500, 1), gate.COST, 30)
    b = rw.Candidate("b", _rows(1500, 2), gate.COST, 30)
    s = rw.search([a, b], shuffles=20)
    assert s.null_max == pytest.approx(np.maximum(s.null["a"], s.null["b"]))
    assert s.real[s.best] == max(s.real.values())
    assert 1 / 21 <= rw.p_value(s.real["a"], s.null["a"]) <= 1


@pytest.mark.parametrize("months", [False, True])
def test_a_planted_edge_beats_its_shuffles(months: bool) -> None:
    r = _rows(3000, 3)
    ret = 0.004 * np.sign(r.x) + r.ret * 0.2
    c = rw.Candidate("edge", rw.Rows(r.date, r.x, ret, r.label_end), gate.COST, 30)
    s = rw.search([c], shuffles=40, months=months)
    assert s.real["edge"] > s.null_max.max()
