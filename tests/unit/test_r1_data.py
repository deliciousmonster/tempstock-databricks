import numpy as np
import pandas as pd
import pytest

from weather_signal.research import r1_data as rd


def _closes(start: str, n: int) -> pd.Series:
    idx = pd.bdate_range(start, periods=n)
    return pd.Series(100 + np.arange(n, dtype=float), index=idx)


def _feat(start: str, n: int) -> pd.Series:
    idx = pd.date_range(start, periods=n, freq="D")
    return pd.Series(np.arange(n, dtype=float), index=idx)


def test_anomaly_keys_on_sparks_day_of_year() -> None:
    idx = pd.Series([10.0, 11.0], index=pd.DatetimeIndex(["2020-12-31", "2021-12-31"]))
    normals = pd.Series({365: 1.0, 366: 2.0})
    assert rd.anomaly(idx, normals).tolist() == [8.0, 10.0]


def test_surprise_is_realized_minus_forecast_degree_days() -> None:
    d = pd.DatetimeIndex(["2022-01-01", "2022-01-02"])
    s = rd.surprise(pd.Series([8.333, 20.0], index=d), pd.Series([13.333, 25.0], index=d))
    assert s.tolist() == pytest.approx([5.0, -5.0], abs=1e-3)


def test_daily_row_uses_the_day_before_and_the_next_close() -> None:
    c, f = _closes("2021-01-04", 10), _feat("2020-12-20", 40)
    r = rd.daily_rows(c, f, "level")
    assert r.date[0] == np.datetime64("2021-01-04")
    assert r.x[0] == f[pd.Timestamp("2021-01-03")]
    assert r.ret[0] == pytest.approx(101 / 100 - 1)
    assert r.label_end[0] == np.datetime64("2021-01-05")
    assert len(r) == 9
    ch = rd.daily_rows(c, f, "change")
    assert ch.x[0] == 1.0


def test_weekly_row_window_ends_the_day_before_the_last_session() -> None:
    c, f = _closes("2021-01-04", 15), _feat("2020-12-01", 60)
    r = rd.weekly_rows(c, f, "level")
    assert r.date[0] == np.datetime64("2021-01-08")
    want = f.loc["2021-01-01":"2021-01-07"].mean()
    assert r.x[0] == pytest.approx(want)
    assert r.ret[0] == pytest.approx(109 / 104 - 1)
    assert r.label_end[0] == np.datetime64("2021-01-15")
    ch = rd.weekly_rows(c, f, "change")
    assert ch.x[0] == pytest.approx(7.0)


def test_window_with_a_gap_is_missing() -> None:
    f = _feat("2020-12-01", 60)
    f = f.drop(pd.Timestamp("2021-01-05"))
    r = rd.weekly_rows(_closes("2021-01-04", 15), f, "level")
    assert np.isnan(r.x[0])
    assert not np.isnan(r.x[1])


def test_excess_subtracts_the_benchmark_over_the_same_closes() -> None:
    a, b, f = _closes("2021-01-04", 10), _closes("2021-01-04", 10) * 2, _feat("2020-12-20", 40)
    r = rd.excess(a, b, lambda c: rd.daily_rows(c, f, "level"))
    assert r.ret == pytest.approx(np.zeros(9))


def test_quarter_window_and_earnings_row() -> None:
    assert rd.quarter_window(pd.Timestamp("2019-02-19")) == (
        pd.Timestamp("2018-11-01"),
        pd.Timestamp("2019-01-31"),
    )
    c = _closes("2018-10-01", 120)
    f = pd.Series(1.0, index=pd.date_range("2018-01-01", "2019-06-30"))
    r, seasons = rd.earnings_rows(c, f, pd.DatetimeIndex(["2019-02-19", "2019-02-16"]))
    assert seasons.tolist() == ["Jan", "Jan"]
    sat = 1  # 2019-02-16 is a Saturday: the next session, Monday the 18th, closes the reaction
    assert r.label_end[0] == np.datetime64("2019-02-18") and r.label_end[sat] == np.datetime64(
        "2019-02-19"
    )
    assert r.date[1] == np.datetime64("2019-02-18")
    assert r.x.tolist() == [1.0, 1.0]
