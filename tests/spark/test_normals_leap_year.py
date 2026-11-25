"""A leap year's Mar 1 and Dec 31 meet Mar 1's and Dec 31's normals in every reader of them.

Each test builds the normals with `transforms.normals` and reads them through the reader's own
join, so it holds whatever key the normals carry (findings 2026-11-18, the day-of-year shift).
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from tests.spark.helpers import Local as _Local
from tests.spark.helpers import local as _local
from weather_signal import asof
from weather_signal.config import Names
from weather_signal.jobs.backtest import backtest_inputs
from weather_signal.pipeline import transforms
from weather_signal.serving import views

N = Names("workspace", "dev_")
MAR_1, DEC_31 = date(2024, 3, 1), date(2024, 12, 31)
# Every window day is month * 100 + day plus year % 3, whose 1961-1990 mean is 1.0.
WANT = {MAR_1: 302.0, DEC_31: 1232.0, date(2023, 3, 1): 302.0, date(2024, 2, 28): 229.0}


@pytest.fixture(scope="module")
def normals(spark):
    first = date(1961, 1, 1)
    days = (first + timedelta(days=i) for i in range((date(1991, 1, 1) - first).days))
    rows = [(d, float(d.month * 100 + d.day + d.year % 3)) for d in days]
    norms = transforms.normals(spark.createDataFrame(rows, "date date, index_c double"))
    norms.cache().createOrReplaceTempView("signals__normals")
    return norms


def _view(spark, name: str, rows: list[tuple], schema: str) -> None:
    spark.createDataFrame(rows, schema).createOrReplaceTempView(name)


def test_the_forecast_index_takes_the_calendar_days_normal(spark, metros, normals):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, d, 2, 0.0, None) for c in codes for d in WANT]
    daily = spark.createDataFrame(
        rows, "cbsa_code string, target_date date, lead_days int, temp_c double, known_at timestamp"
    )
    none = spark.createDataFrame(
        [], "cbsa_code string, target_date date, lead_days int, known_at timestamp"
    )
    out = transforms.forecast_index(daily, metros, normals, none).collect()
    got = {r["target_date"]: r["normal_c"] for r in out}
    assert got == pytest.approx(WANT)


def test_the_backtests_observed_anomaly_takes_the_calendar_days_normal(spark, normals):
    _view(
        spark,
        "signals__forecast_index",
        [],
        "target_date DATE, lead_days INT, anomaly_c DOUBLE, quarantined BOOLEAN, known_at TIMESTAMP",
    )
    _view(
        spark,
        "daily__prices_daily",
        [],
        "ticker STRING, trade_date DATE, close DOUBLE, known_at TIMESTAMP",
    )
    _view(spark, "signals__temp_index_daily", [(d, 0.0) for d in WANT], "date DATE, index_c DOUBLE")
    _view(
        spark,
        "daily__era5_first_seen",
        [(d, asof.known_at_era5_backfill(d)) for d in WANT],
        "date DATE, known_at TIMESTAMP",
    )
    obs = backtest_inputs(_Local(spark), N).observed
    got = {
        d.date(): -a
        for d, a in zip(obs["date"].astype("datetime64[ns]"), obs["anomaly_c"], strict=True)
    }
    assert got == pytest.approx(WANT)


def test_the_index_view_takes_the_calendar_days_normal(spark, normals):
    _view(
        spark,
        "signals__temp_index_daily",
        [(d, 0.0, 50) for d in WANT],
        "date DATE, index_c DOUBLE, n_metros BIGINT",
    )
    _view(
        spark,
        "daily__prices_daily",
        [],
        "ticker STRING, trade_date DATE, close DOUBLE, known_at TIMESTAMP, ret DOUBLE",
    )
    out = spark.sql(_local(views.selects(N)["v_ui_index"])).collect()
    assert {r["date"]: r["normal_c"] for r in out} == pytest.approx(WANT)
