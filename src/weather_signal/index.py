"""The population-weighted temperature index and its 1991 to 2020 normals."""

from __future__ import annotations

import pandas as pd

N_METROS = 50
NORMALS_YEARS = (1991, 2020)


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
    """Mean index per day of year over the normals years only."""
    d = pd.to_datetime(index_daily["date"])
    lo, hi = NORMALS_YEARS
    window = index_daily[(d.dt.year >= lo) & (d.dt.year <= hi)]
    doy = pd.to_datetime(window["date"]).dt.day_of_year
    g = window.assign(normal_c=window["index_c"], day_of_year=doy)
    return g.groupby("day_of_year", as_index=False).agg(normal_c=("normal_c", "mean"))
