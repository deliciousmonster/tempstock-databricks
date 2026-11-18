"""Population-weighted index, normals over 1991 to 2020, and a 49-metro day dropped."""

from datetime import date

import pandas as pd
import pytest

from tests.conftest import SEED
from weather_signal import index


@pytest.fixture(scope="module")
def metros():
    return pd.read_csv(SEED / "metros.csv", dtype={"cbsa_code": str})


def _obs(metros, days, value):
    return pd.DataFrame(
        [
            {"date": d, "cbsa_code": c, "t_mean": value(d, i)}
            for d in days
            for i, c in enumerate(metros["cbsa_code"])
        ]
    )


def test_weighted_mean(metros):
    obs = _obs(metros, [date(2026, 1, 1)], lambda d, i: 10.0 if i == 0 else 0.0)
    out = index.weighted_index(obs, metros, ["date"], "t_mean")
    w0 = metros["weight"].iloc[0] / metros["weight"].sum()
    assert out["index_c"].iloc[0] == pytest.approx(10.0 * w0)


def test_49_metro_day_absent(metros):
    obs = _obs(metros, [date(2026, 1, 1), date(2026, 1, 2)], lambda d, i: 1.0)
    obs = obs[~((obs["date"] == date(2026, 1, 2)) & (obs["cbsa_code"] == metros["cbsa_code"][7]))]
    out = index.weighted_index(obs, metros, ["date"], "t_mean")
    assert list(out["date"]) == [date(2026, 1, 1)]


def test_normals_1991_to_2020_only():
    days = [date(y, 1, 15) for y in range(1985, 2026)]
    df = pd.DataFrame(
        {"date": days, "index_c": [0.0 if 1991 <= d.year <= 2020 else 100.0 for d in days]}
    )
    df.loc[df["date"].map(lambda d: d.year >= 2001 and d.year <= 2020), "index_c"] = 4.0
    n = index.normals(df)
    assert n["normal_c"].iloc[0] == pytest.approx((10 * 0.0 + 20 * 4.0) / 30)


def _years(day, month, years, value):
    return [(date(y, month, day), value) for y in years]


def test_normals_count_the_years_present_and_leave_thin_days_null():
    rows = _years(15, 1, range(1991, 2008), 1.0) + _years(15, 1, range(2014, 2021), 8.0)
    rows += _years(16, 1, range(2013, 2021), 5.0)
    n = index.normals(pd.DataFrame(rows, columns=["date", "index_c"])).set_index("day_of_year")
    assert n.loc[15, "n_years"] == 24
    assert n.loc[15, "normal_c"] == pytest.approx((17 * 1.0 + 7 * 8.0) / 24)
    assert n.loc[16, "n_years"] == 8 and pd.isna(n.loc[16, "normal_c"])
