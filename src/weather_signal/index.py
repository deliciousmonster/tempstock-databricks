"""The population-weighted temperature index and its normals over 1961 to 1990, every year present.

The window ends before the primary's first session (1991-01-02), so no normal draws on a scored year.
"""

from __future__ import annotations

import calendar

import pandas as pd

N_METROS = 50
NORMALS_YEARS = (1961, 1990)
MIN_FORECAST_WEIGHT = 0.97


def weighted_index(
    obs: pd.DataFrame, metros: pd.DataFrame, by: list[str], value: str
) -> pd.DataFrame:
    """Weighted mean of `value` over the metros per `by`; groups missing any metro are dropped."""
    df = obs.merge(metros[["cbsa_code", "weight"]], on="cbsa_code")
    df = df.assign(wv=df[value] * df["weight"])
    g = df.groupby(by, as_index=False).agg(
        wsum=("wv", "sum"), weight=("weight", "sum"), n_metros=("cbsa_code", "nunique")
    )
    g = g[g["n_metros"] == N_METROS]
    return g.assign(index_c=g["wsum"] / g["weight"])[[*by, "index_c", "n_metros"]]


def expected_years(day_of_year: int) -> int:
    """Window years that have this day of year: all of them, or the leap years for day 366."""
    lo, hi = NORMALS_YEARS
    if day_of_year < 366:
        return hi - lo + 1
    return sum(calendar.isleap(y) for y in range(lo, hi + 1))


def normals(index_daily: pd.DataFrame) -> pd.DataFrame:
    """Mean index per day of year over the normals years; null unless every expected year is present."""
    d = pd.to_datetime(index_daily["date"])
    lo, hi = NORMALS_YEARS
    window = index_daily[(d.dt.year >= lo) & (d.dt.year <= hi)]
    when = pd.to_datetime(window["date"])
    g = window.assign(day_of_year=when.dt.day_of_year, year=when.dt.year)
    out = g.groupby("day_of_year", as_index=False).agg(
        normal_c=("index_c", "mean"), n_years=("year", "nunique")
    )
    full = out["n_years"] >= out["day_of_year"].map(expected_years)
    return out.assign(normal_c=out["normal_c"].where(full))
