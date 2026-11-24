"""One Yahoo attempt from a start day: every session since lands once under its span; anything short
lands nothing."""

import json
from datetime import UTC, date, datetime, time

from tests.conftest import utc
from tests.unit.fakes import FakeStore
from weather_signal import config
from weather_signal.ingest import envelope, validate
from weather_signal.ingest import yahoo_history as h
from weather_signal.ingest.fetch import RawResponse

N = config.Names("workspace", "dev_")
NOW = utc(2026, 11, 18, 4, 20)
START = date(2026, 11, 10)


def chart(ticker, days):
    ts = [int(datetime.combine(d, time(14, 30), tzinfo=UTC).timestamp()) for d in days]
    quote = {"close": [100.0] * len(ts)}
    result = {"meta": {"symbol": ticker}, "timestamp": ts, "indicators": {"quote": [quote]}}
    return json.dumps({"chart": {"result": [result]}}).encode()


class Yahoo:
    def __init__(self, reply):
        self.reply, self.calls, self.params = reply, [], []

    def __call__(self, url, params, timeout):
        ticker = url.rsplit("/", 1)[1]
        self.calls.append(ticker)
        self.params.append(params)
        status, body = self.reply(ticker)
        return RawResponse(status, {}, body, NOW)


def full(cal, start=START):
    """Each ticker's body from `start`, as Yahoo answers it."""
    return lambda t: (200, chart(t, cal.between(start, cal.latest_closed_before(NOW))))


def test_a_tail_lands_once_under_its_span_from_the_start_it_was_given(cal):
    store, srv = FakeStore(), Yahoo(full(cal))
    got = h.attempt_for(store, N, srv, cal, NOW)("SPY", START)
    assert got[0] == "valid"
    (path,) = store.files
    assert path.startswith(f"{N.raw}/yahoo/2026/11/10/00/")
    env = envelope.decode(store.files[path])
    assert env["slot"] == "2026-11-10..2026-11-18" and env["source"] == "yahoo"
    assert env["request"]["params"]["period1"] == str(int(utc(2026, 11, 10).timestamp()))
    assert srv.params[0]["period1"] == env["request"]["params"]["period1"]


def test_a_one_session_tail_lands(cal):
    """A tail a day after the last landing holds one session; MIN_SESSIONS refused it."""
    store, last = FakeStore(), cal.latest_closed_before(NOW)
    assert h.attempt_for(store, N, Yahoo(full(cal, last)), cal, NOW)("SPY", last)[0] == "valid"
    (path,) = store.files
    assert envelope.decode(store.files[path])["slot"] == f"{last}..2026-11-18"


def test_a_one_session_history_validates_and_an_alpha_vantage_body_still_needs_five(cal):
    last = cal.latest_closed_before(NOW)
    body = chart("SPY", [last])
    assert validate.history(body, NOW, cal, last).ok
    assert "expected at least 5" in validate.prices(body, NOW, cal).reason


def test_a_body_from_before_the_start_is_invalid(cal):
    early = cal.between(date(2026, 11, 2), cal.latest_closed_before(NOW))
    store = FakeStore()
    got = h.attempt_for(store, N, Yahoo(lambda t: (200, chart(t, early))), cal, NOW)("SPY", START)
    assert got[0] == "invalid" and "2026-11-02" in got[1] and "2026-11-10" in got[1]
    assert store.files == {}


def test_429_is_throttled_and_lands_nothing(cal):
    store = FakeStore()
    yahoo = Yahoo(lambda t: (429, b"Too Many Requests"))
    got = h.attempt_for(store, N, yahoo, cal, NOW)("WMT", START)
    assert got == ("throttled", "http 429") and store.files == {}


def test_a_short_tail_is_invalid_not_throttled(cal):
    store = FakeStore()
    recent = cal.between(date(2026, 11, 13), cal.latest_closed_before(NOW))
    got = h.attempt_for(store, N, Yahoo(lambda t: (200, chart(t, recent))), cal, NOW)("WMT", START)
    assert got[0] == "invalid" and "after the first session 2026-11-10" in got[1]
    assert store.files == {}


def test_an_unknown_landing_is_retried_not_marked_landed(cal):
    store = FakeStore()
    srv = Yahoo(full(cal))
    attempt = h.attempt_for(store, N, srv, cal, NOW)
    attempt("SPY", START)
    (path,) = store.files
    store.files.clear()
    store.unknown_puts.add(path)
    assert attempt("SPY", START)[0] == "throttled"
