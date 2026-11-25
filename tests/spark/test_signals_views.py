"""The indexes drop any day missing a metro; normals need every 1961-1990 year, as pandas does."""

from datetime import date

import pandas as pd
import pytest

from weather_signal.pipeline import transforms
from weather_signal.signal import temperature_index
from weather_signal.signal.temperature_index import LEAP_NEIGHBOURS as LEAP_NEAR


def test_index_drops_partial_days(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 1), 10.0) for c in codes] + [
        (c, date(2026, 11, 2), 10.0) for c in codes[:49]
    ]
    obs = spark.createDataFrame(rows, "cbsa_code string, date date, t_mean double")
    out = transforms.temp_index_daily(obs, metros).collect()
    assert [r["date"] for r in out] == [date(2026, 11, 1)] and abs(out[0]["index_c"] - 10.0) < 1e-9


def test_forecast_index_drops_days_under_the_metro_minimum_and_subtracts_normals(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 20), 3, 12.0, None) for c in codes]
    rows += [(c, date(2026, 11, 21), 3, 12.0, None) for c in codes[6:]]
    daily = spark.createDataFrame(
        rows, "cbsa_code string, target_date date, lead_days int, temp_c double, known_at timestamp"
    )
    norms = spark.createDataFrame(
        [(11, 20, 10.0), (11, 21, 10.0)], "month int, day int, normal_c double"
    )
    none = spark.createDataFrame(
        [], "cbsa_code string, target_date date, lead_days int, known_at timestamp"
    )
    out = transforms.forecast_index(daily, metros, norms, none).collect()
    assert len(out) == 1 and abs(out[0]["anomaly_c"] - 2.0) < 1e-9


def _key(rows) -> dict:
    return {(r["month"], r["day"]): r for r in rows}


def _want(rows, closes=None) -> pd.DataFrame:
    pdf = pd.DataFrame(rows, columns=["date", "index_c"])
    c = None if closes is None else pd.Series(pd.to_datetime(closes))
    return temperature_index.normals(pdf, c).set_index(["month", "day"])


def test_normals_need_every_window_year_and_agree_with_pandas(spark):
    leap = [y for y in range(1961, 1991) if y % 4 == 0]
    rows = [(date(y, 4, 10), float(y % 7)) for y in range(1950, 2026)]
    rows += [(date(y, 4, 11), 1.0) for y in range(1961, 1991) if y != 1975]
    rows += [(date(y, m, d), float(y % 5 + d)) for y in range(1961, 1991) for m, d in LEAP_NEAR]
    rows += [(date(y, 2, 29), 99.0) for y in leap]
    df = spark.createDataFrame(rows, "date date, index_c double")
    got = {k: r["normal_c"] for k, r in _key(transforms.normals(df).collect()).items()}
    want = _want(rows)
    assert got[(4, 11)] is None and pd.isna(want.loc[(4, 11), "normal_c"])
    for k in ((4, 10), (2, 28), (2, 29), (3, 1)):
        assert got[k] == pytest.approx(want.loc[k, "normal_c"]), k
    assert got[(4, 10)] == pytest.approx(sum(y % 7 for y in range(1961, 1991)) / 30)
    # Feb 29 is its neighbours' mean, not the leap years' own 99.
    assert got[(2, 29)] == pytest.approx((got[(2, 28)] + got[(3, 1)]) / 2)


def test_feb_29_has_no_normal_when_a_neighbour_lacks_one(spark):
    rows = [(date(y, 2, 28), 1.0) for y in range(1961, 1991)]
    rows += [(date(y, 3, 1), 1.0) for y in range(1961, 1991) if y != 1975]
    df = spark.createDataFrame(rows, "date date, index_c double")
    got = _key(transforms.normals(df).collect())
    assert got[(2, 29)]["normal_c"] is None and pd.isna(_want(rows).loc[(2, 29), "normal_c"])


def _closes(spark, days):
    return spark.createDataFrame([(d,) for d in days], "trade_date date")


def test_normals_keep_1961_1990_when_every_year_is_there(spark):
    rows = [(date(y, 4, 10), float(y % 7)) for y in range(1961, 2001)]
    df = spark.createDataFrame(rows, "date date, index_c double")
    closes = [date(y, 4, 10) for y in range(1991, 2001)]
    got = transforms.normals(df, _closes(spark, closes)).collect()
    assert {r["period"] for r in got} == {"1961-1990"}


def test_normals_without_the_window_come_from_the_training_half_and_agree_with_pandas(spark):
    # 2000-2009 index on two days and Feb 28 and Mar 1, closes on Apr 10: the middle is 2005's.
    days = ((4, 10), (7, 19), *LEAP_NEAR)
    rows = [(date(y, m, d), float(y % 7 + m * d)) for y in range(2000, 2010) for m, d in days]
    closes = [date(y, 4, 10) for y in range(2000, 2010)]
    df = spark.createDataFrame(rows, "date date, index_c double")
    got = _key(transforms.normals(df, _closes(spark, closes)).collect())
    want = _want(rows, closes)
    assert {r["period"] for r in got.values()} == {"2000-2005 (training half)"}
    assert want["period"].unique().tolist() == ["2000-2005 (training half)"]
    for k in (*days, (2, 29)):
        assert got[k]["normal_c"] is not None
        assert got[k]["normal_c"] == pytest.approx(want.loc[k, "normal_c"]), k
    # Apr 10 of 2000-2004 only: the middle session (2005) and after stay for evaluation.
    assert got[(4, 10)]["normal_c"] == pytest.approx(sum(y % 7 + 40 for y in range(2000, 2005)) / 5)
