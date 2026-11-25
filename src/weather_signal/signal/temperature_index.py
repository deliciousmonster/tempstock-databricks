"""The population-weighted temperature index and its normals over 1961 to 1990, every year present.

The window ends before the primary's first session (1991-01-02), so no normal draws on a scored year.
An archive missing any of those years takes its normals from the training half instead: the index
days before the middle session with both a close and an index, the split `train` uses.

Normals key on the calendar day (`month`, `day`), so a leap year's Mar 1 meets Mar 1's normal. Feb 29
is the mean of the Feb 28 and Mar 1 normals; its own days are not averaged (docs/design.md).
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

N_METROS = 50
NORMALS_YEARS = (1961, 1990)
MIN_FORECAST_WEIGHT = 0.97
KEY = ("month", "day")
LEAP_DAY = (2, 29)
LEAP_NEIGHBOURS = ((2, 28), (3, 1))


def key_sql(normals: str, day: str) -> str:
    """The join of a normals alias to a date expression, for every SQL reader of `signals.normals`."""
    return f"{normals}.month = month({day}) AND {normals}.day = dayofmonth({day})"


def training_half(index_daily: pd.DataFrame, closes: pd.Series) -> tuple[date, date] | None:
    """The first session with both a close and an index, and the middle one, which the half excludes."""
    both = sorted(
        set(pd.to_datetime(index_daily["date"]).dt.date) & set(pd.to_datetime(closes).dt.date)
    )
    return (both[0], both[len(both) // 2]) if len(both) >= 2 else None


def period_label(first: date, mid: date) -> str:
    return f"{first.year}-{(mid - timedelta(days=1)).year} (training half)"


def normals(index_daily: pd.DataFrame, closes: pd.Series | None = None) -> pd.DataFrame:
    """Mean index per calendar day over 1961-1990, null unless all 30 years are present; with
    `closes` and a year of that window missing, the training half's mean, any year counting."""
    d = pd.to_datetime(index_daily["date"])
    lo, hi = NORMALS_YEARS
    half = None if closes is None else training_half(index_daily, closes)
    if half and d[(d.dt.year >= lo) & (d.dt.year <= hi)].dt.year.nunique() < hi - lo + 1:
        first, mid = half
        out = _by_day(index_daily[(d.dt.date >= first) & (d.dt.date < mid)])
        return _with_leap_day(out.assign(period=period_label(first, mid)))
    out = _by_day(index_daily[(d.dt.year >= lo) & (d.dt.year <= hi)])
    full = out["n_years"] >= hi - lo + 1
    return _with_leap_day(out.assign(normal_c=out["normal_c"].where(full), period=f"{lo}-{hi}"))


def _by_day(g: pd.DataFrame) -> pd.DataFrame:
    when = pd.to_datetime(g["date"])
    g = g.assign(month=when.dt.month, day=when.dt.day, year=when.dt.year)
    g = g[~((g["month"] == LEAP_DAY[0]) & (g["day"] == LEAP_DAY[1]))]
    return g.groupby(list(KEY), as_index=False).agg(
        normal_c=("index_c", "mean"), n_years=("year", "nunique")
    )


def _with_leap_day(out: pd.DataFrame) -> pd.DataFrame:
    """Feb 29's row from its neighbours: null unless both have a normal; none if neither has a row."""
    nb = out.set_index(list(KEY)).reindex(list(LEAP_NEIGHBOURS))
    if nb["n_years"].isna().all():
        return out
    row = {
        "month": LEAP_DAY[0],
        "day": LEAP_DAY[1],
        "normal_c": nb["normal_c"].mean(skipna=False),
        "n_years": int(nb["n_years"].min()),
        "period": out["period"].iloc[0],
    }
    both = pd.concat([out, pd.DataFrame([row])], ignore_index=True)
    return both.sort_values(list(KEY), ignore_index=True)
