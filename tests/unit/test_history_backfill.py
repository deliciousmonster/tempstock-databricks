"""Yahoo history: per-ticker backoff persisted across runs, no attempt limit, invalid retried at 04:20."""

import logging
import random
from datetime import timedelta

from tests.conftest import utc
from weather_signal.ingest import history as h


class Server:
    def __init__(self, script):
        self.script, self.calls = script, []

    def __call__(self, ticker):
        self.calls.append(ticker)
        return self.script(ticker, len([c for c in self.calls if c == ticker]))


def _loop(path, server, start, hours, tickers=("SPY", "XLK")):
    t = start
    for _ in range(hours * 2):
        h.run(path, tickers, t, server, random.Random(1))
        t += timedelta(minutes=30)
    return h.load(path)


def test_backoff_doubles_to_six_hours_and_never_stops(tmp_path):
    p = tmp_path / "s.json"
    srv = Server(lambda t, n: ("throttled", "429"))
    st = _loop(p, srv, utc(2026, 11, 18), 72, ("SPY",))
    assert st["SPY"].throttled > 8 and st["SPY"].status == "pending"
    assert st["SPY"].step_s == 6 * 3600


def test_backoff_is_per_ticker(tmp_path):
    p = tmp_path / "s.json"
    srv = Server(lambda t, n: ("valid", "") if t == "SPY" else ("throttled", "429"))
    st = _loop(p, srv, utc(2026, 11, 18), 4)
    assert srv.calls.count("SPY") == 1 and st["SPY"].status == "landed"
    assert srv.calls.count("XLK") > 1


def test_restart_reads_state_and_waits(tmp_path):
    p = tmp_path / "s.json"
    srv = Server(lambda t, n: ("throttled", "429"))
    now = utc(2026, 11, 18)
    h.run(p, ("SPY",), now, srv, random.Random(1))
    h.run(p, ("SPY",), now + timedelta(minutes=5), srv, random.Random(1))
    assert srv.calls == ["SPY"]


def test_invalid_logged_once_and_retried_at_0420(tmp_path, caplog):
    p = tmp_path / "s.json"
    caplog.set_level(logging.WARNING)
    srv = Server(lambda t, n: ("invalid", "short history"))
    st = _loop(p, srv, utc(2026, 11, 18, 5), 48, ("SPY",))
    assert caplog.text.count("history_invalid") == 1
    assert st["SPY"].invalid == 3 and st["SPY"].throttled == 0
    assert st["SPY"].next_at == utc(2026, 11, 21, 4, 20).isoformat()


def test_status_carries_both_counts(tmp_path):
    p = tmp_path / "s.json"
    seq = iter([("throttled", "429"), ("invalid", "short")])
    h.run(p, ("SPY",), utc(2026, 11, 18), lambda t: next(seq), random.Random(1))
    st = h.run(p, ("SPY",), utc(2026, 11, 18, 1), lambda t: next(seq), random.Random(1))
    s = h.summary(st, utc(2026, 11, 21))
    assert s["SPY"]["throttled"] == 1 and s["SPY"]["invalid"] == 1 and s["SPY"]["pending_days"] == 3


def test_the_backoff_carries_up_to_ten_percent_jitter(tmp_path):
    srv = Server(lambda t, n: ("throttled", "429"))
    waits = set()
    for seed in range(20):
        p = tmp_path / f"s{seed}.json"
        now = utc(2026, 11, 18)
        st = h.run(p, ("SPY",), now, srv, random.Random(seed))
        wait = (h.datetime.fromisoformat(st["SPY"].next_at) - now).total_seconds()
        assert 600 <= wait <= 660
        waits.add(round(wait))
    assert len(waits) > 10
