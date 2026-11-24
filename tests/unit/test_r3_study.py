from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from weather_signal.research import r1_walk as rw
from weather_signal.research import r3_study as r3
from weather_signal.signal import gate

from .test_r1_walk import _rows


def test_walk_default_coefs_are_unchanged() -> None:
    r = _rows(1500, 2)
    assert np.array_equal(rw.walk(r).pos, rw.walk(r, coefs=rw.COEFS).pos)


def test_cold_buys_only_ever_buys_on_a_cold_tilt() -> None:
    r = _rows(1500, 3)
    pos = rw.walk(r, coefs=r3.COLD_BUYS).pos
    assert (pos[r.x > 0] <= 0).all() and (pos[r.x < 0] >= 0).all()
    assert all(f["coef"] in (0.0, -1.0) for f in rw.walk(r, coefs=r3.COLD_BUYS).refits)


def test_search_walks_each_candidate_with_its_coefs() -> None:
    r = _rows(1500, 4)
    x = r.x.copy()
    r = rw.Rows(r.date, x, 0.01 * np.sign(x), r.label_end)  # warm days rise: only +1 earns
    free = rw.Candidate("free", r, gate.COST, 30)
    cold = rw.Candidate("cold", r, gate.COST, 30, coefs=r3.COLD_BUYS)
    s = rw.search([free, cold], shuffles=3)
    assert s.real["free"] > 0 and s.real["cold"] == 0


def _closes(n: int, start: str = "2018-01-01") -> pd.Series:
    d = pd.bdate_range(start, periods=n)
    return pd.Series(np.linspace(10, 12, n), index=d)


def test_week_rows_use_the_day_before_the_last_session() -> None:
    c = _closes(15, "2020-01-06")  # Mon 2020-01-06 to Fri 2020-01-24
    feat = pd.Series(np.arange(30.0), index=pd.date_range("2020-01-01", periods=30))
    r = r3.week_rows(c, feat)
    assert r.date.tolist() == [np.datetime64("2020-01-10"), np.datetime64("2020-01-17")]
    assert r.x.tolist() == [8.0, 15.0]  # Thursdays' issue
    assert r.label_end.tolist() == [np.datetime64("2020-01-17"), np.datetime64("2020-01-24")]
    assert r.ret[0] == pytest.approx(c["2020-01-17"] / c["2020-01-10"] - 1)


def test_features_change_over_calendar_days_and_gaps_are_missing() -> None:
    t = pd.Series([1.0, 2.0, 4.0, 7.0, 11.0, 16.0, 22.0],
                  index=pd.date_range("2020-01-01", periods=7)).drop(pd.Timestamp("2020-01-04"))  # fmt: skip
    f = r3.features(t)
    assert f["d1"]["2020-01-03"] == 2.0
    assert np.isnan(f["d1"]["2020-01-04"]) and np.isnan(f["d1"]["2020-01-05"])
    assert f["d5"]["2020-01-06"] == 15.0


def test_splits_and_the_rows_across_them_are_dropped() -> None:
    c = _closes(10)
    c.iloc[5:] *= 4
    assert r3.splits(c) == [c.index[5]]
    r = r3.drop_spanning(rw.Rows(
        c.index.to_numpy().astype("datetime64[D]")[:-1], np.zeros(9), np.zeros(9),
        c.index.to_numpy().astype("datetime64[D]")[1:]), r3.splits(c))  # fmt: skip
    assert np.datetime64(c.index[4].date()) not in r.date
    assert len(r) == 8


def test_a_file_modified_after_the_decision_cutoff_is_late() -> None:
    assert not r3.late("20200102", datetime(2020, 1, 2, 20, 5))
    assert not r3.late("20200102", datetime(2020, 1, 3, 20, 0))
    assert r3.late("20200102", datetime(2020, 1, 3, 20, 1))


def test_window_keeps_labels_known_before_the_holdout() -> None:
    r = _rows(10, start="2018-12-25")
    w = r3.window(r)
    assert w.label_end.max() < r3.HOLDOUT
    assert len(w) == 6


def test_candidates_are_the_24_with_cold_buys() -> None:
    days = pd.date_range("2017-01-01", "2018-12-31")
    tilts = {lead: pd.Series(np.sin(np.arange(len(days))), index=days) for lead in r3.LEADS}
    ung = _closes(500, "2017-01-02")
    cs = r3.candidates(tilts, ung, ung * 2)
    assert len(cs) == 24 and len({c.name for c in cs}) == 24
    assert all(c.coefs == r3.COLD_BUYS for c in cs)
    ex = next(c for c in cs if c.name == "610:level:1d:UNG-SPY")
    assert np.allclose(ex.rows.ret, 0)


def test_verdict_needs_search_holdout_and_both_holm() -> None:
    ok = {"passed": True}
    assert r3.verdict(ok, ok, 0.01, 0.04)
    assert not r3.verdict(ok, ok, 0.01, 0.06)
    assert not r3.verdict(ok, {"passed": False}, 0.01, 0.01)


def test_holdout_walk_keeps_the_picks_signs() -> None:
    from weather_signal.research import r1_study as r1

    r = _rows(3000, 5, "2015-01-01")
    r = rw.Rows(r.date, r.x, 0.01 * np.sign(r.x), r.label_end)  # only +1 earns
    c = rw.Candidate("c", r, gate.COST, 30)
    pk = {"family": "F", "name": "c", "cost": gate.COST, "min_trades": 30, "round_trips": False,
          "ks": list(rw.KS)}  # fmt: skip
    assert r1.holdout_walk(pk, c)["trades"] > 0
    assert r1.holdout_walk(pk | {"coefs": [-1.0]}, c)["trades"] == 0
