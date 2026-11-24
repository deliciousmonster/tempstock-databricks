"""A Yahoo tail split-adjusts every bar it returns, so a 2:1 split after data/'s last day shows only
as a step from data/'s last close to the tail's first. Main landed that tail and the pipeline's
split_guard then failed every update; the catch-up now refuses it and names why."""

import gzip
import json
from datetime import UTC, date, datetime, time

from tests.unit.fakes import FakeStore
from tests.unit.test_catchup import N
from weather_signal.ingest import catchup, validate
from weather_signal.ingest.envelope import landing_path
from weather_signal.ingest.fetch import RawResponse

NOW = datetime(2026, 11, 24, 1, 5, tzinfo=UTC)  # the 2026-11-23 close is past
SPY = "https://query1.finance.yahoo.com/v8/finance/chart/SPY"
LAST = date(2026, 11, 20)  # data/'s last SPY session


def chart(days, close):
    ts = [int(datetime.combine(d, time(14, 30), tzinfo=UTC).timestamp()) for d in days]
    quote = {"close": [close] * len(ts)}
    result = {"meta": {"symbol": "SPY"}, "timestamp": ts, "indicators": {"quote": [quote]}}
    return json.dumps({"chart": {"result": [result]}})


def data_folder(cal):
    """data/'s SPY history, its closes at 100 through LAST."""
    s = FakeStore()
    env = {
        "source": "yahoo",
        "slot": f"2026-11-02..{LAST}",
        "request": {"endpoint": SPY},
        "body_text": chart(cal.between(date(2026, 11, 2), LAST), 100.0),
    }
    path = landing_path(N.raw, "yahoo", datetime(2026, 11, 2, tzinfo=UTC), "SPY")
    s.files[path] = gzip.compress(json.dumps(env).encode())
    return s


def run(s, cal, close):
    """One catch-up whose Yahoo answers every session from period1 at `close`."""

    def yahoo(url, params, timeout):
        start = datetime.fromtimestamp(int(params["period1"]), UTC).date()
        days = cal.between(start, cal.latest_closed_before(NOW))
        return RawResponse(200, {}, chart(days, close).encode(), NOW)

    return catchup.run(s, N, yahoo, cal, NOW, lambda: NOW, lambda w: None)


def tails(s):
    return [p for p in s.files if "/yahoo/2026/11/20/" in p]


def test_a_tail_at_half_the_last_landed_close_is_not_landed_and_is_named(cal):
    s = data_folder(cal)
    rep = run(s, cal, 50.0)
    assert tails(s) == [] and rep.landed == 0 and rep.failed == 1
    (left,) = [x for x in rep.left if x.startswith("yahoo SPY")]
    assert validate.SPLIT_ACROSS in left and f"landed through {LAST}" in left


def test_a_tail_on_the_same_scale_lands(cal):
    s = data_folder(cal)
    rep = run(s, cal, 101.0)
    assert len(tails(s)) == 1 and rep.landed == 1 and rep.failed == 0


def test_the_history_check_compares_the_first_close_with_the_last_landed_one(cal):
    body = chart(cal.between(LAST, date(2026, 11, 23)), 50.0).encode()
    assert validate.history(body, NOW, cal, LAST).ok  # the tail alone shows no split
    got = validate.history(body, NOW, cal, LAST, prior=100.0)
    assert not got.ok and got.flag == validate.SPLIT_ACROSS
    assert validate.history(body, NOW, cal, LAST, prior=50.5).ok
