"""The indexes drop any day missing a metro; normals need every 1961-1990 year, as pandas does."""

from datetime import date, timedelta

import pandas as pd
import pytest

from weather_signal import index, transform


def test_index_drops_partial_days(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 1), 10.0) for c in codes] + [
        (c, date(2026, 11, 2), 10.0) for c in codes[:49]
    ]
    obs = spark.createDataFrame(rows, "cbsa_code string, date date, t_mean double")
    out = transform.temp_index_daily(obs, metros).collect()
    assert [r["date"] for r in out] == [date(2026, 11, 1)] and abs(out[0]["index_c"] - 10.0) < 1e-9


def test_forecast_index_drops_days_under_the_metro_minimum_and_subtracts_normals(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 20), 3, 12.0, None) for c in codes]
    rows += [(c, date(2026, 11, 21), 3, 12.0, None) for c in codes[6:]]
    daily = spark.createDataFrame(
        rows, "cbsa_code string, target_date date, lead_days int, temp_c double, known_at timestamp"
    )
    norms = spark.createDataFrame([(324, 10.0), (325, 10.0)], "day_of_year int, normal_c double")
    none = spark.createDataFrame(
        [], "cbsa_code string, target_date date, lead_days int, known_at timestamp"
    )
    out = transform.forecast_index(daily, metros, norms, none).collect()
    assert len(out) == 1 and abs(out[0]["anomaly_c"] - 2.0) < 1e-9


def _doy(y: int, doy: int) -> date:
    return date(y, 1, 1) + timedelta(days=doy - 1)


def test_normals_need_every_window_year_and_agree_with_pandas(spark):
    leap = [y for y in range(1961, 1991) if y % 4 == 0]
    rows = [(_doy(y, 100), float(y % 7)) for y in range(1950, 2026)]
    rows += [(_doy(y, 101), 1.0) for y in range(1961, 1991) if y != 1975]
    rows += [(_doy(y, 366), float(y % 5)) for y in leap]
    df = spark.createDataFrame(rows, "date date, index_c double")
    got = {r["day_of_year"]: r["normal_c"] for r in transform.normals(df).collect()}
    want = index.normals(pd.DataFrame(rows, columns=["date", "index_c"])).set_index("day_of_year")
    assert got[101] is None and pd.isna(want.loc[101, "normal_c"])
    for doy in (100, 366):
        assert got[doy] == pytest.approx(want.loc[doy, "normal_c"]), doy
    assert got[100] == pytest.approx(sum(y % 7 for y in range(1961, 1991)) / 30)
    assert got[366] == pytest.approx(sum(y % 5 for y in leap) / len(leap))
