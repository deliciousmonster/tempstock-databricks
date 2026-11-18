"""A chunk body must match its chunk (M-3): every column as long as `time`, dates in the span, lead 7 present."""

import json
from datetime import date, timedelta

import pytest

from tests.unit.test_backfill_send import ERA5_YEAR, PREV_14, era5_body, prev_body
from weather_signal.ingest import backfill as bf


def _prev(mutate):
    doc = json.loads(prev_body(PREV_14, edge=True))
    for loc in doc:
        mutate(loc["hourly"])
    return json.dumps(doc).encode()


def _era5(mutate):
    doc = json.loads(era5_body(ERA5_YEAR))
    for loc in doc:
        mutate(loc["daily"])
    return json.dumps(doc).encode()


def _short_lead(h):
    h["temperature_2m_previous_day3"] = h["temperature_2m_previous_day3"][:10]


def _short_t2m(h):
    h["temperature_2m"] = h["temperature_2m"][:100]


def _lead7_empty(h):
    h["temperature_2m_previous_day7"] = [None] * len(h["time"])


def _prev_shifted(h):
    h["time"] = [t.replace("2021-", "2022-") for t in h["time"]]


def _era5_short_mean(d):
    d["temperature_2m_mean"] = d["temperature_2m_mean"][:50]


def _era5_other_year(d):
    d["time"] = [(date(2001, 1, 1) + timedelta(days=i)).isoformat() for i in range(len(d["time"]))]


@pytest.mark.parametrize(
    "body",
    [
        _prev(_short_lead),
        _prev(_short_t2m),
        _prev(_lead7_empty),
        _prev(_prev_shifted),
    ],
    ids=["lead 3 of 10 values", "temperature_2m of 100", "lead 7 null everywhere", "dates of 2022"],
)
def test_previous_runs_chunk_rejects_a_body_that_does_not_match(body):
    assert not bf.check(PREV_14, body).ok


@pytest.mark.parametrize(
    "body", [_era5(_era5_short_mean), _era5(_era5_other_year)], ids=["mean of 50", "dates of 2001"]
)
def test_era5_chunk_rejects_a_body_that_does_not_match(body):
    assert not bf.check(ERA5_YEAR, body).ok


def test_the_archive_edge_and_a_full_year_still_pass():
    assert bf.check(PREV_14, prev_body(PREV_14, edge=True)) == bf.validate.Verdict(
        True, flag="interior_null"
    )
    assert bf.check(ERA5_YEAR, era5_body(ERA5_YEAR)).ok
