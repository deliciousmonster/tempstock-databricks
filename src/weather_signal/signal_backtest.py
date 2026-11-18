"""`gold.signal_backtest`: each CDW session since 2013-06-27 scored at horizon 0 with what was known.

A session's decision sits at `asof.backtest_as_of`. The forecast feature is the archived lead the
live frame would read; where none is visible, the latest observed ERA5 anomaly known by then.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd

from weather_signal import asof, score
from weather_signal.calendar import Calendar
from weather_signal.features import Features, Tables, build
from weather_signal.model import FORECAST_FEATURE, BaseSignalModel, SignalInput

START = date(2013, 6, 27)
HORIZON = 0
LEAD = asof.fitted_lead(HORIZON)
PRICE_WINDOW = timedelta(days=21)
FORECAST, OBSERVED, NO_INPUT = "forecast", "observed", "none"


@dataclass(frozen=True)
class Inputs:
    """The whole history the run reads; every row carries its `known_at`."""

    forecast: pd.DataFrame
    prices: pd.DataFrame
    observed: pd.DataFrame


def run_id(model: BaseSignalModel) -> str:
    return f"h{HORIZON}:{model.model_name}:{model.model_version}"


def sessions(prices: pd.DataFrame, now: datetime, start: date = START) -> list[date]:
    """CDW trade dates from `start` whose decision instant has passed."""
    days = {pd.Timestamp(d).date() for d in prices.loc[prices["ticker"] == "CDW", "trade_date"]}
    return sorted(d for d in days if d >= start and asof.backtest_as_of(d) <= now)


def _known(df: pd.DataFrame, as_of: datetime) -> pd.DataFrame:
    return df[pd.to_datetime(df["known_at"], utc=True) <= pd.Timestamp(asof.utc(as_of))]


def _use_observed(f: Features, observed: pd.DataFrame, as_of: datetime) -> bool:
    """Put the latest observed anomaly known at `as_of` in the forecast feature's place."""
    seen = _known(observed, as_of)
    if seen.empty:
        return False
    last = seen.sort_values("date").iloc[-1]
    f.values[FORECAST_FEATURE] = float(last["anomaly_c"])
    f.known_at.append(pd.Timestamp(last["known_at"]).to_pydatetime())
    f.extra |= {"observed_date": str(pd.Timestamp(last["date"]).date())}
    return True


def _window(inp: Inputs, day: date) -> Tables:
    # Trimming by date only shortens the search; `build` still filters on known_at.
    fc, px = inp.forecast, inp.prices
    td = pd.to_datetime(px["trade_date"]).dt.date
    return Tables(
        fc[(pd.to_datetime(fc["target_date"]).dt.date == day) & (fc["lead_days"] == LEAD)],
        px[(td >= day - PRICE_WINDOW) & (td <= day)],
    )


def day_row(
    day: date, inp: Inputs, cal: Calendar, model: BaseSignalModel, now: datetime
) -> dict[str, Any]:
    as_of = asof.backtest_as_of(day)
    f = build(day, day, _window(inp, day), as_of=as_of, cal=cal)
    kind = FORECAST if "forecast_known_at" in f.extra else NO_INPUT
    if kind == NO_INPUT and _use_observed(f, inp.observed, as_of):
        kind = OBSERVED
    asof.assert_no_lookahead([{"known_at": k} for k in f.known_at], as_of)
    sig = model.predict(SignalInput(as_of, day, HORIZON, f.values, f.inputs_known_at or as_of))
    row = score.row(as_of, day, HORIZON, sig, model, f, now)
    return row | {"backtest_run_id": run_id(model), "input_kind": kind, "created_at": now}


def rows(
    days: Iterable[date], inp: Inputs, cal: Calendar, model: BaseSignalModel, now: datetime
) -> list[dict[str, Any]]:
    return [day_row(d, inp, cal, model, now) for d in days]
