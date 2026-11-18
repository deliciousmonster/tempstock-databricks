"""Population-weighted index, normals over 1961 to 1990 with every year, and a 49-metro day dropped."""

from datetime import date, timedelta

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


def _years(doy, years, value):
    """Rows on day of year `doy`, which is a different calendar date in a leap year."""
    return [(date(y, 1, 1) + timedelta(days=doy - 1), value) for y in years]


def _normals(rows):
    return index.normals(pd.DataFrame(rows, columns=["date", "index_c"])).set_index("day_of_year")


def test_normals_window_is_1961_to_1990_and_a_scored_year_changes_nothing():
    base = _years(100, range(1961, 1991), 1.0)
    late = _years(100, range(1991, 2026), 100.0) + _years(100, range(1950, 1961), -100.0)
    assert index.NORMALS_YEARS == (1961, 1990)
    assert _normals(base).loc[100, "normal_c"] == _normals(base + late).loc[100, "normal_c"] == 1.0


def test_a_day_missing_one_window_year_has_no_normal():
    n = _normals(_years(100, [y for y in range(1961, 1991) if y != 1975], 1.0))
    assert n.loc[100, "n_years"] == 29 and pd.isna(n.loc[100, "normal_c"])


def test_day_366_needs_its_seven_leap_years_only():
    leap = [y for y in range(1961, 1991) if y % 4 == 0]
    assert index.expected_years(366) == len(leap) == 7 and index.expected_years(365) == 30
    assert _normals(_years(366, leap, 2.0)).loc[366, "normal_c"] == 2.0
    assert pd.isna(_normals(_years(366, leap[1:], 2.0)).loc[366, "normal_c"])
