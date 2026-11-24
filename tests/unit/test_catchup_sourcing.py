"""The catch-up asks Yahoo only for what is newer than the landed history (owner, 2026-11-24:
history comes only from data/). Audit 2026-11-24: a stale seed made it download every ticker's
whole history, and a ticker with nothing landed was downloaded whole too."""

from datetime import UTC, date, datetime

from tests.unit.fakes import FakeStore
from tests.unit.test_catchup import N, put
from tests.unit.test_history_attempt import chart
from weather_signal.ingest import catchup, envelope
from weather_signal.ingest.fetch import RawResponse

NOW = datetime(2026, 11, 24, 1, 5, tzinfo=UTC)  # the 2026-11-23 close is past
SPY = "https://query1.finance.yahoo.com/v8/finance/chart/SPY"


def stale() -> FakeStore:
    """data/'s SPY history, ending on the slot 2026-11-21; nothing for WMT or XLP, no weather."""
    s = FakeStore()
    put(s, "yahoo", datetime(1993, 1, 29, tzinfo=UTC), "1993-01-29..2026-11-21", SPY, name="SPY")
    return s


def run(s, cal):
    """One catch-up with a fake Yahoo answering each request from its own period1."""

    sent = []

    def yahoo(url, params, timeout):
        ticker = url.rsplit("/", 1)[1]
        sent.append((ticker, params))
        start = datetime.fromtimestamp(int(params["period1"]), UTC).date()
        days = cal.between(start, cal.latest_closed_before(NOW))
        return RawResponse(200, {}, chart(ticker, days), NOW)

    return catchup.run(s, N, yahoo, cal, NOW, lambda: NOW, lambda w: None), sent


def test_a_stale_ticker_asks_yahoo_for_the_tail_from_its_last_landed_day(cal):
    s = stale()
    rep, sent = run(s, cal)
    assert [t for t, _ in sent] == ["SPY"]
    period1 = datetime.fromtimestamp(int(sent[0][1]["period1"]), UTC).date()
    assert period1 == date(2026, 11, 21)
    landed = [p for p in s.files if "/yahoo/2026/11/21/00/" in p]
    assert [envelope.decode(s.files[p])["slot"] for p in landed] == ["2026-11-21..2026-11-24"]
    assert rep.landed == 1 and rep.failed == 0


def test_a_rerun_after_the_tail_landed_asks_yahoo_for_nothing(cal):
    s = stale()
    run(s, cal)
    before = dict(s.files)
    rep, sent = run(s, cal)
    assert sent == [] and rep.planned == 0 and s.files == before


def test_a_ticker_with_nothing_landed_is_not_fetched_and_is_named(cal):
    rep, sent = run(stale(), cal)
    assert "WMT" not in [t for t, _ in sent] and "XLP" not in [t for t, _ in sent]
    assert rep.absent == [
        "open-meteo-era5", "open-meteo-previous-runs", "yahoo WMT", "yahoo XLP",
    ]  # fmt: skip
    assert rep.failed == 0
