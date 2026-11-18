"""The backtest scores each session with only what was known at its 21:30 UTC decision (I1)."""

from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta

import pandas as pd
import pytest

from tests.conftest import utc
from tests.unit.tables import prices_at_close
from weather_signal import asof, signal_backtest
from weather_signal.model import AlwaysHold, ThresholdModel
from weather_signal.setup_ddl import BACKTEST_COLUMNS

DAY = date(2015, 3, 10)
AS_OF = asof.backtest_as_of(DAY)
NOW = utc(2026, 11, 18, 12)
MODEL = ThresholdModel(1.0, 0.5, model_name="m", model_version="7")


def _forecast(*cells: tuple[float, datetime]) -> pd.DataFrame:
    cols = ["target_date", "lead_days", "anomaly_c", "known_at", "quarantined"]
    return pd.DataFrame([(DAY, signal_backtest.LEAD, a, k, False) for a, k in cells], columns=cols)


def _observed(*days: tuple[date, float]) -> pd.DataFrame:
    """Observed anomalies, each known eight days after its day as the ERA5 backfill is."""
    rows = [(d, a, asof.known_at_era5_backfill(d)) for d, a in days]
    return pd.DataFrame(rows, columns=["date", "anomaly_c", "known_at"])


def _inputs(cal, forecast: pd.DataFrame, observed: pd.DataFrame) -> signal_backtest.Inputs:
    prices = prices_at_close(cal, DAY - timedelta(days=40), DAY + timedelta(days=10))
    return signal_backtest.Inputs(forecast, prices, observed)


def _row(cal, forecast, observed, model=MODEL):
    return signal_backtest.rows([DAY], _inputs(cal, forecast, observed), cal, model, NOW)[0]


def test_a_forecast_known_after_the_decision_is_not_used(cal):
    future = _forecast((3.0, AS_OF + timedelta(hours=1)))
    r = _row(cal, future, _observed((DAY - timedelta(days=8), -3.0)))
    assert (r["action"], r["input_kind"]) == ("sell", "observed")
    assert r["inputs_max_known_at"] <= AS_OF


def test_a_revision_known_after_the_decision_does_not_replace_the_forecast(cal):
    cells = _forecast((-3.0, AS_OF - timedelta(hours=1)), (3.0, AS_OF + timedelta(hours=1)))
    r = _row(cal, cells, _observed())
    assert (r["action"], r["input_kind"]) == ("sell", "forecast")


def test_an_observed_day_known_after_the_decision_is_not_used(cal):
    # t-7 lands at t+1 00:00, after the 21:30 decision on t; t-8, the latest known, at t 00:00.
    obs = _observed(
        (DAY - timedelta(days=10), 3.0),
        (DAY - timedelta(days=8), -3.0),
        (DAY - timedelta(days=7), 3.0),
    )
    r = _row(cal, _forecast(), obs)
    assert (r["action"], r["input_kind"]) == ("sell", "observed")
    assert '"observed_date": "2015-03-02"' in r["features"]


def test_nothing_known_holds_and_says_so(cal):
    r = _row(cal, _forecast(), _observed((DAY - timedelta(days=7), 3.0)))
    assert (r["action"], r["input_kind"], r["reasons"]) == ("hold", "none", ["stale_forecast"])


def test_a_visible_forecast_wins_over_the_observed(cal):
    r = _row(
        cal,
        _forecast((3.0, AS_OF - timedelta(hours=1))),
        _observed((DAY - timedelta(days=8), -3.0)),
    )
    assert (r["action"], r["input_kind"]) == ("buy", "forecast")


def test_sessions_start_on_the_first_day_and_stop_before_now(cal):
    prices = prices_at_close(cal, date(2013, 6, 1), date(2013, 7, 10))
    now = datetime.combine(date(2013, 7, 3), time(21), tzinfo=asof.UTC)
    assert signal_backtest.sessions(prices, now) == [
        date(2013, 6, 27),
        date(2013, 6, 28),
        date(2013, 7, 1),
        date(2013, 7, 2),
    ]


def test_row_matches_the_table_columns_in_order(cal):
    r = _row(cal, _forecast(), _observed(), AlwaysHold())
    names = [
        re.match(r"\s*(\w+)", c).group(1) for c in BACKTEST_COLUMNS.split(",") if " " in c.strip()
    ]
    assert list(r) == names
    assert (r["backtest_run_id"], r["horizon_days"], r["target_date"]) == (
        "h0:always_hold:1",
        0,
        DAY,
    )


@pytest.mark.parametrize("hours", [0, -1])
def test_an_input_known_at_the_decision_is_used(cal, hours):
    r = _row(cal, _forecast((3.0, AS_OF + timedelta(hours=hours))), _observed())
    assert r["input_kind"] == "forecast"
