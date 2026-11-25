"""Index normals over 1961 to 1990, every year present, or the training half when one is missing."""

from datetime import date

import pandas as pd
import pytest

from weather_signal.signal import temperature_index


def _years(month, day, years, value):
    return [(date(y, month, day), value) for y in years]


def _normals(rows):
    return temperature_index.normals(pd.DataFrame(rows, columns=["date", "index_c"])).set_index(
        ["month", "day"]
    )


def test_normals_window_is_1961_to_1990_and_a_scored_year_changes_nothing():
    base = _years(4, 10, range(1961, 1991), 1.0)
    late = _years(4, 10, range(1991, 2026), 100.0) + _years(4, 10, range(1950, 1961), -100.0)
    assert temperature_index.NORMALS_YEARS == (1961, 1990)
    assert _normals(base).loc[(4, 10), "normal_c"] == 1.0
    assert _normals(base + late).loc[(4, 10), "normal_c"] == 1.0


def test_a_day_missing_one_window_year_has_no_normal():
    n = _normals(_years(4, 10, [y for y in range(1961, 1991) if y != 1975], 1.0))
    assert n.loc[(4, 10), "n_years"] == 29 and pd.isna(n.loc[(4, 10), "normal_c"])


def test_a_leap_years_days_average_with_the_same_calendar_day():
    # 1964's Mar 1 is day 61, which every other year spends on Mar 2.
    rows = _years(3, 1, range(1961, 1991), 3.01) + _years(3, 2, range(1961, 1991), 3.02)
    rows += _years(12, 31, range(1961, 1991), 12.31)
    n = _normals(rows)
    assert n.loc[(3, 1), "normal_c"] == pytest.approx(3.01)
    assert n.loc[(3, 2), "normal_c"] == pytest.approx(3.02)
    assert n.loc[(12, 31), "normal_c"] == pytest.approx(12.31) and n.loc[(12, 31), "n_years"] == 30


def test_feb_29_is_the_mean_of_its_neighbours_not_of_its_seven_leap_years():
    leap = [y for y in range(1961, 1991) if y % 4 == 0]
    rows = _years(2, 28, range(1961, 1991), 2.0) + _years(3, 1, range(1961, 1991), 4.0)
    rows += _years(2, 29, leap, 99.0)
    n = _normals(rows)
    assert n.loc[(2, 29), "normal_c"] == 3.0 and n.loc[(2, 29), "n_years"] == 30
    assert len(n) == 3


def test_feb_29_has_no_normal_when_a_neighbour_has_none():
    rows = _years(2, 28, range(1961, 1991), 2.0) + _years(3, 1, range(1962, 1991), 4.0)
    assert pd.isna(_normals(rows).loc[(2, 29), "normal_c"])
