"""Validate before landing: what must land, what lands flagged, what never lands."""

import copy
import json

from tests.conftest import fixture_bytes, fixture_json, utc
from weather_signal.ingest import validate


def _many(doc, n=50):
    return json.dumps([copy.deepcopy(doc) for _ in range(n)]).encode()


def _era5(mutate=None, n=50):
    doc = fixture_json("era5-now.json")
    if mutate:
        mutate(doc["daily"])
    return validate.era5_steady(_many(doc, n), days=15)


def test_era5_trailing_nulls_land_unflagged():
    v = _era5()
    assert v.ok and v.flag is None


def test_previous_runs_payload_lands():
    body = _many(fixture_json("prevruns-1807.json"))
    assert validate.previous_runs(body, utc(2026, 11, 17, 18, 7), 30).ok


def test_interior_null_lands_flagged():
    def hole(d):
        d["temperature_2m_mean"][2] = None

    v = _era5(hole)
    assert v.ok and v.flag == "interior_null"


def test_49_locations_rejected():
    assert not _era5(n=49).ok
    body = _many(fixture_json("prevruns-1807.json"), 49)
    assert not validate.previous_runs(body, utc(2026, 11, 17, 18, 7), 30).ok


def test_suffix_of_eleven_days_rejected():
    def long(d):
        d["temperature_2m_max"][4:] = [None] * 11

    v = _era5(long)
    assert not v.ok and "11" in v.reason


def test_rate_note_and_html_rejected(cal):
    note = b'{"Note": "Thank you for using Alpha Vantage! Our standard API rate limit is 25 requests per day."}'
    assert not validate.prices(note, utc(2026, 11, 17, 20), cal).ok
    assert not validate.prices(fixture_bytes("stooq-pow.html"), utc(2026, 11, 17, 20), cal).ok


def test_real_price_bodies_land(cal):
    for name in ("av-cdw-compact.json", "av-spy-compact.json", "yahoo-cdw-daily.json"):
        assert validate.prices(fixture_bytes(name), utc(2026, 11, 17, 20, 28), cal).ok, name
