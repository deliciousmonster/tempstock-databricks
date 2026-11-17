"""The generated XNYS calendar reaches 2035-12-31; inside it a non-session fails, past it warns."""

from datetime import date


def test_calendar_reaches_2035(cal):
    assert cal.end == date(2035, 12, 31)
    assert cal.is_session(date(2035, 12, 31))


def test_check_trade_date(cal):
    assert cal.check_trade_date(date(2026, 11, 17)) == "ok"
    assert cal.check_trade_date(date(2026, 11, 26)) == "fail"  # Thanksgiving
    assert cal.check_trade_date(date(2026, 11, 21)) == "fail"  # Saturday
    assert cal.check_trade_date(date(2036, 1, 2)) == "warn"


def test_half_days_close_early(cal):
    assert cal.close(date(2026, 11, 27)).hour == 18
    assert cal.close(date(2025, 7, 3)).hour == 17
    assert cal.close(date(2026, 7, 15)).hour == 20
