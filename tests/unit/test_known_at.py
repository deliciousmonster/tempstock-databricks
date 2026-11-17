"""ERA5 and price `known_at` constants; a null variable is never marked known."""

from datetime import date

from tests.conftest import fixture_json, utc
from weather_signal import asof


def test_era5_null_variable_never_known():
    daily = fixture_json("era5-now.json")["daily"]
    days = asof.era5_known_days(daily)
    assert days[-1] == date(2026, 11, 10)
    assert date(2026, 11, 11) not in days  # mean present, max and min null


def test_era5_backfill_constant_is_eight_days():
    assert asof.known_at_era5_backfill(date(2026, 11, 1)) == utc(2026, 11, 9)


def test_price_history_is_close_plus_24h():
    assert asof.known_at_price_history(utc(2026, 11, 17, 21)) == utc(2026, 11, 18, 21)
