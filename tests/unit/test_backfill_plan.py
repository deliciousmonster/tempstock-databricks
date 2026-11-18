"""The ERA5 plan from 1961: calendar years to 1990, then every slot already landed, cut as it was."""

from datetime import date, timedelta

import pytest

from weather_signal.ingest import backfill as bf

TODAY = date(2026, 11, 20)

# Sent under the 1991 start (agents evidence 2026-11-17 era5-start, plan-before and remaining.txt)
LANDED_1991 = (
    "1991-01-01..1991-12-31",
    "1992-01-01..1992-12-30",
    "1992-12-31..1993-12-30",
    "1993-12-31..1994-12-30",
    "1994-12-31..1995-12-30",
    "1995-12-31..1996-12-29",
    "1996-12-30..1997-12-29",
    "1997-12-30..1998-12-29",
    "1998-12-30..1999-12-29",
    "1999-12-30..2000-12-28",
    "2000-12-29..2001-12-28",
    "2001-12-29..2002-12-28",
    "2002-12-29..2003-12-28",
    "2003-12-29..2004-12-27",
    "2004-12-28..2005-12-27",
    "2005-12-28..2006-12-27",
    "2006-12-28..2007-12-27",
)
# Sent under the 2013-06-27 start (the same folder, plan-after.txt)
LANDED_2013 = (
    "2013-06-27..2014-06-26",
    "2014-06-27..2015-06-26",
    "2015-06-27..2016-06-25",
    "2016-06-26..2017-06-25",
    "2017-06-26..2018-06-25",
    "2018-06-26..2019-06-25",
    "2019-06-26..2020-06-24",
    "2020-06-25..2021-06-24",
    "2021-06-25..2022-06-24",
    "2022-06-25..2023-06-24",
    "2023-06-25..2024-06-23",
    "2024-06-24..2025-06-23",
    "2025-06-24..2026-06-23",
    "2026-06-24..2026-11-10",
)


def era5(today=TODAY):
    return bf.select(bf.plan(today), "open-meteo-era5")


def test_era5_starts_in_1961_by_calendar_year_not_at_the_price_history():
    chunks = era5()
    assert bf.ERA5_START == date(1961, 1, 1)
    assert chunks[0].slot == "1961-01-01..1961-12-31"
    years = [c for c in chunks if c.start.year <= 1990]
    assert [c.slot for c in years] == [f"{y}-01-01..{y}-12-31" for y in range(1961, 1991)]


def test_every_landed_slot_is_planned_verbatim():
    slots = {c.slot for c in era5()}
    assert set(LANDED_1991) <= slots
    assert set(LANDED_2013) <= slots


@pytest.mark.parametrize("today", [TODAY, date(2027, 3, 1)])
def test_every_day_from_1961_is_in_exactly_one_chunk(today):
    seen: dict[date, int] = {}
    for c in era5(today):
        for i in range(c.days):
            d = c.start + timedelta(days=i)
            seen[d] = seen.get(d, 0) + 1
    assert set(seen.values()) == {1}
    assert min(seen) == date(1961, 1, 1)
    gap = max(seen)
    assert today - timedelta(days=8 + bf.ERA5_TAIL_GRID_DAYS) < gap <= today - timedelta(days=8)
    assert len(seen) == (gap - date(1961, 1, 1)).days + 1


def test_the_gap_to_2013_is_six_chunks_and_the_whole_plan_costs_the_planned_quota():
    chunks = era5()
    gap = [c for c in chunks if date(2007, 12, 28) <= c.start < date(2013, 6, 27)]
    assert [c.slot for c in gap][-1] == "2012-12-26..2013-06-26" and len(gap) == 6
    assert len(chunks) == 67
    assert sum(c.cost for c in chunks) == pytest.approx(25773.2, abs=0.5)
