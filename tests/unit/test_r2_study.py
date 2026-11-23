import numpy as np
import pandas as pd
import pytest

from weather_signal.research import r1_study as r1
from weather_signal.research import r1_walk as rw
from weather_signal.research import r2_study as r2
from weather_signal.signal import gate

from .test_r1_walk import _rows


def test_window_a_starts_at_the_first_lead6_row() -> None:
    r = _rows(3000)
    x = r.x.copy()
    x[:1500] = np.nan
    w = r1.window("A", r.with_x(x))
    assert w.date[0] == r.date[1500]
    assert len(w) == 1500


def test_month_orders_permute_one_calendar_month_among_years() -> None:
    keys = [(y, m) for y in range(2017, 2023) for m in range(1, 13)] + [(2016, 12)]
    for draw in rw.month_orders(keys, shuffles=30):
        assert set(draw) == set(keys)
        assert sorted(draw.values()) == sorted(keys)
        assert all(src[1] == k[1] for k, src in draw.items())
    draws = rw.month_orders(keys, shuffles=30)
    assert any(any(k != v for k, v in d.items()) for d in draws)
    assert draws == rw.month_orders(keys, shuffles=30)


def test_month_block_index_wraps_and_marks_empty_sources() -> None:
    d = np.array(["2020-01-02", "2020-01-03", "2020-01-06", "2021-01-04"], dtype="datetime64[D]")
    draw = {(2020, 1): (2021, 1), (2021, 1): (2020, 1)}
    assert rw.month_block_index(d, draw).tolist() == [3, 3, 3, 0]
    gone = {(2020, 1): (2022, 1), (2021, 1): (2021, 1)}
    idx = rw.month_block_index(d, gone)
    assert idx.tolist() == [-1, -1, -1, 3]
    x = rw.take_x(np.array([1.0, 2.0, 3.0, 4.0]), idx)
    assert np.isnan(x[:3]).all() and x[3] == 4.0


def test_use_months_below_eight_years() -> None:
    short = rw.Candidate("s", _rows(7 * 365, start="2017-01-01"), gate.COST, 30)
    long = rw.Candidate("l", _rows(8 * 366, start="2010-01-01"), gate.COST, 30)
    assert rw.use_months([short])
    assert not rw.use_months([long])


def test_month_search_moves_missing_x_with_its_block() -> None:
    r = _rows(2200, 3, "2016-11-21")
    c = rw.Candidate("none", r.with_x(np.full(len(r), np.nan)), gate.COST, 30)
    assert (rw.search([c], shuffles=5, months=True).null["none"] == 0).all()


def test_year_search_is_unchanged_by_the_month_option() -> None:
    a = rw.Candidate("a", _rows(1500, 1, "2000-01-03"), gate.COST, 30)
    assert rw.search([a], shuffles=10).null["a"] == pytest.approx(
        rw.search([a], shuffles=10, months=False).null["a"]
    )


def test_nasdaq_closes_parse_sort_and_reject_duplicates() -> None:
    body = {
        "data": {
            "tradesTable": {
                "rows": [
                    {"date": "11/20/2026", "close": "$42.69"},
                    {"date": "11/21/2016", "close": "1,023.39"},
                ]
            }
        }
    }
    s = r2.nasdaq_closes(body)
    assert s.index[0] == pd.Timestamp("2016-11-21")
    assert s.tolist() == [1023.39, 42.69]
    body["data"]["tradesTable"]["rows"].append({"date": "11/20/2026", "close": "1"})
    with pytest.raises(ValueError):
        r2.nasdaq_closes(body)


def test_holm_counts_research_1s_tests_beside_research_2s() -> None:
    s = {"families": {"C": {"candidates": [{"name": "C:a", "p": 0.2}, {"name": "C:b", "p": 0.4}]}}}
    hold = {"C": {"name": "C:a", "p": 0.6}}
    assert r1.search_tests(s, hold) == [
        ("search:C:a", 0.2),
        ("search:C:b", 0.4),
        ("holdout:C:a", 0.6),
    ]


def test_verdicts_need_search_holdout_and_holm() -> None:
    s = {
        "A": {"passed": True, "candidates": [{"name": "A:x"}, {"name": "A:y"}]},
        "B": {"passed": True, "candidates": [{"name": "B:x"}]},
    }
    hold = {"B": {"name": "B:x", "passed": False}}
    adj = {"search:A:x": 0.04, "search:A:y": 0.5, "search:B:x": 0.01, "holdout:B:x": 0.01}
    v = r1.verdicts(s, hold, adj)
    assert v["A"] == {"holm_p": 0.04, "survives": True}
    assert v["B"] == {"holm_p": 0.01, "survives": False}
