"""The population-weighted temperature index and its normals over the 1991 to 2020 years present."""

from __future__ import annotations

import pandas as pd

N_METROS = 50
NORMALS_YEARS = (1991, 2020)
MIN_NORMAL_YEARS = 10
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


def normals(index_daily: pd.DataFrame) -> pd.DataFrame:
    """Mean index per day of year over the normals years present; null under MIN_NORMAL_YEARS."""
    d = pd.to_datetime(index_daily["date"])
    lo, hi = NORMALS_YEARS
    window = index_daily[(d.dt.year >= lo) & (d.dt.year <= hi)]
    when = pd.to_datetime(window["date"])
    g = window.assign(day_of_year=when.dt.day_of_year, year=when.dt.year)
    out = g.groupby("day_of_year", as_index=False).agg(
        normal_c=("index_c", "mean"), n_years=("year", "nunique")
    )
    return out.assign(normal_c=out["normal_c"].where(out["n_years"] >= MIN_NORMAL_YEARS))
