"""research-1's features and targets: anomaly, degree-day surprise, daily, weekly and earnings rows.

A daily row for session t uses the weather of calendar day t-1 and the return close t to close t+1.
A weekly row sits on the last session of each ISO week: the 7 days ending the day before, and the
return to the next week's last session. See agents/evidence/2026-11-23/research-1/prereg.md.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from weather_signal.research.r1_walk import Rows

BASE_C = 18.333  # 65 F
WINDOW = 7


def anomaly(index: pd.Series, normals: pd.Series) -> pd.Series:
    """Index minus the normal of its Spark day of year (1..366, no leap folding), as dev keys it."""
    s = index.sort_index()
    norm = normals.reindex(pd.DatetimeIndex(s.index).day_of_year).to_numpy()
    return pd.Series(s.to_numpy() - norm, index=s.index)


def degree_days(t: pd.Series) -> pd.Series:
    """HDD + CDD of a daily mean at 65 F."""
    return (t - BASE_C).abs()


def surprise(index: pd.Series, forecast: pd.Series) -> pd.Series:
    """Realized degree days minus the lead-6 forecast's, on days both exist."""
    both = pd.concat([index, forecast], axis=1, join="inner").dropna()
    return degree_days(both.iloc[:, 0]) - degree_days(both.iloc[:, 1])


def calendar(s: pd.Series) -> pd.Series:
    """Reindexed to every calendar day, gaps NaN."""
    s = s.sort_index()
    return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D"))


def _rows(dates: pd.DatetimeIndex, x: np.ndarray, ret: np.ndarray, end: pd.DatetimeIndex) -> Rows:
    ok = ~np.isnan(ret)
    return Rows(
        dates.to_numpy().astype("datetime64[D]")[ok],
        np.asarray(x, float)[ok],
        ret[ok],
        end.to_numpy().astype("datetime64[D]")[ok],
    )


def daily_rows(closes: pd.Series, feat: pd.Series, kind: str) -> Rows:
    """Session t: x is feat on day t-1 (`level`) or its change from t-2 (`change`)."""
    c = closes.dropna().sort_index()
    f = calendar(feat)
    base = f if kind == "level" else f.diff()
    x = base.reindex(pd.DatetimeIndex(c.index) - pd.Timedelta(days=1)).to_numpy()
    ret = (c.shift(-1) / c - 1).to_numpy()
    end = pd.DatetimeIndex(c.index.to_series().shift(-1).fillna(c.index[-1]))
    return _rows(pd.DatetimeIndex(c.index), x, ret, end)


def week_ends(sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The last session of each ISO week."""
    s = pd.Series(sessions, index=sessions)
    iso = sessions.isocalendar()
    return pd.DatetimeIndex(
        s.groupby([iso.year.to_numpy(), iso.week.to_numpy()]).max().sort_values()
    )


def window_mean(feat: pd.Series, ends: pd.DatetimeIndex, lag_days: int = 0) -> np.ndarray:
    """Mean over the WINDOW days ending the day before each end, less `lag_days`; any gap is NaN."""
    f = calendar(feat)
    full = f.rolling(WINDOW, min_periods=WINDOW).mean()
    return full.reindex(ends - pd.Timedelta(days=1 + lag_days)).to_numpy()


def weekly_rows(closes: pd.Series, feat: pd.Series, kind: str) -> Rows:
    """Last session of each week: the window's mean (`level`) or its change from the prior window."""
    c = closes.dropna().sort_index()
    ends = week_ends(pd.DatetimeIndex(c.index))
    x = window_mean(feat, ends)
    if kind == "change":
        x = x - window_mean(feat, ends, WINDOW)
    cw = c.reindex(ends)
    ret = (cw.shift(-1) / cw - 1).to_numpy()
    end = pd.DatetimeIndex(ends.to_series().shift(-1).fillna(ends[-1]))
    return _rows(ends, x, ret, end)


def excess(a: pd.Series, b: pd.Series, rows: Callable[[pd.Series], Rows]) -> Rows:
    """Rows of `a` with each return made `a`'s minus `b`'s over the same closes."""
    both = pd.concat([a, b], axis=1, join="inner").dropna()
    ra, rb = rows(both.iloc[:, 0]), rows(both.iloc[:, 1])
    if not np.array_equal(ra.date, rb.date):
        raise ValueError("excess rows do not line up")
    return Rows(ra.date, ra.x, ra.ret - rb.ret, ra.label_end)


SEASONS = {1: "Jan", 4: "Apr", 7: "Jul", 10: "Oct"}


def quarter_window(release: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The three calendar months ending at the last month-end before the release."""
    end = release.to_period("M").to_timestamp() - pd.Timedelta(days=1)
    start = (end.to_period("M") - 2).to_timestamp()
    return start, end


def earnings_rows(
    closes: pd.Series, anom: pd.Series, releases: pd.DatetimeIndex
) -> tuple[Rows, np.ndarray]:
    """Per release R, decided at the close before R: x is the quarter's mean anomaly, ret is close
    before R to close of R (the next session if R is not one). Also each row's season label."""
    c = closes.dropna().sort_index()
    days = pd.DatetimeIndex(c.index)
    f = calendar(anom)
    dates, xs, rets, ends, seasons = [], [], [], [], []
    for r in releases.sort_values():
        i = int(days.searchsorted(r))
        if i == 0 or i >= len(days):
            continue
        start, end = quarter_window(r)
        w = f.loc[start:end]
        full = len(w) == (end - start).days + 1 and not w.isna().any()
        dates.append(days[i - 1])
        xs.append(float(w.mean()) if full else np.nan)
        rets.append(c.iloc[i] / c.iloc[i - 1] - 1)
        ends.append(days[i])
        seasons.append(SEASONS[end.month])
    rows = _rows(pd.DatetimeIndex(dates), np.array(xs), np.array(rets), pd.DatetimeIndex(ends))
    return rows, np.array(seasons)
