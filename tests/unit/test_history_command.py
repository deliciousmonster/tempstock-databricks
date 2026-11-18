"""`weather-signal history` (F7, M8): one Yahoo attempt per due ticker, landed once, summary to the ledger."""

import json
from datetime import UTC, date, datetime, time

import pytest

from tests.conftest import utc
from tests.unit.fakes import FakeStore
from weather_signal import config
from weather_signal.http import RawResponse
from weather_signal.ingest import envelope
from weather_signal.ingest import history as h

N = config.Names("workspace", "dev_")
NOW = utc(2026, 11, 18, 4, 20)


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


def full(cal):
    """Each ticker's body from its own first session, as Yahoo answers it."""
    return lambda t: (200, chart(t, cal.between(h.start_for(t), cal.latest_closed_before(NOW))))


def test_a_full_history_lands_once_under_its_span(cal):
    store, srv = FakeStore(), Yahoo(full(cal))
    got = h.attempt_for(store, N, srv, cal, NOW)("SPY")
    assert got[0] == "valid"
    (path,) = store.files
    assert path.startswith(f"{N.raw}/yahoo/1993/01/29/00/")
    env = envelope.decode(store.files[path])
    assert env["slot"].startswith("1993-01-29..") and env["source"] == "yahoo"
    assert env["request"]["params"]["period1"] == str(int(utc(1993, 1, 29).timestamp()))
    assert srv.params[0]["period1"] == env["request"]["params"]["period1"]


def test_a_benchmark_body_from_before_its_first_session_is_invalid(cal):
    early = cal.between(date(1991, 1, 2), cal.latest_closed_before(NOW))
    store = FakeStore()
    got = h.attempt_for(store, N, Yahoo(lambda t: (200, chart(t, early))), cal, NOW)("SPY")
    assert got[0] == "invalid" and "1991-01-02" in got[1] and "1993-01-29" in got[1]
    assert store.files == {}


def test_a_ticker_without_a_benchmark_date_starts_at_the_history_start(cal):
    store = FakeStore()
    assert h.attempt_for(store, N, Yahoo(full(cal)), cal, NOW)("WMT")[0] == "valid"
    (path,) = store.files
    assert path.startswith(f"{N.raw}/yahoo/1991/01/01/00/")
    assert h.start_for("XLP") == date(1998, 12, 22) and h.start_for("WMT") == h.HISTORY_START


def test_429_is_throttled_and_lands_nothing(cal):
    store = FakeStore()
    got = h.attempt_for(store, N, Yahoo(lambda t: (429, b"Too Many Requests")), cal, NOW)("WMT")
    assert got == ("throttled", "http 429") and store.files == {}


def test_a_short_history_is_invalid_not_throttled(cal):
    store = FakeStore()
    recent = cal.between(date(2026, 10, 1), cal.latest_closed_before(NOW))
    got = h.attempt_for(store, N, Yahoo(lambda t: (200, chart(t, recent))), cal, NOW)("WMT")
    assert (
        got[0] == "invalid" and "after the first session 1991-01-02" in got[1] and store.files == {}
    )


def test_an_unknown_landing_is_retried_not_marked_landed(cal):
    store = FakeStore()
    srv = Yahoo(full(cal))
    attempt = h.attempt_for(store, N, srv, cal, NOW)
    attempt("SPY")
    (path,) = store.files
    store.files.clear()
    store.unknown_puts.add(path)
    assert attempt("SPY")[0] == "throttled"


def test_command_persists_state_skips_landed_and_writes_the_summary(cal, tmp_path):
    store, state = FakeStore(), tmp_path / "history.json"
    srv = Yahoo(lambda t: full(cal)(t) if t == "SPY" else (429, b""))
    h.run_command(store, N, srv, cal, state, NOW, ("SPY", "WMT"))
    h.run_command(store, N, srv, cal, state, NOW, ("SPY", "WMT"))
    assert srv.calls == ["SPY", "WMT"]
    saved = h.load(state, N.raw)
    assert saved["SPY"].status == "landed" and saved["WMT"].throttled == 1
    summary = json.loads(store.files[f"{N.ledger}/yahoo/2026-11-18/04.json"])
    assert summary["WMT"] == {
        "status": "pending",
        "pending_days": 0.0,
        "throttled": 1,
        "invalid": 0,
    }


def test_state_is_kept_per_target(cal, tmp_path):
    store, state = FakeStore(), tmp_path / "history.json"
    srv = Yahoo(full(cal))
    h.run_command(store, N, srv, cal, state, NOW, ("SPY",))
    h.run_command(store, config.Names("workspace", ""), srv, cal, state, NOW, ("SPY",))
    assert srv.calls == ["SPY", "SPY"]
    prod = config.Names("workspace", "").raw
    assert len([p for p in store.files if p.startswith(f"{prod}/yahoo/")]) == 1


def test_a_ticker_that_landed_keeps_its_state_when_a_later_one_raises(cal, tmp_path):
    store, state = FakeStore(), tmp_path / "history.json"

    def reply(t):
        if t == "WMT":
            raise RuntimeError("files api went away")
        return full(cal)(t)

    srv = Yahoo(reply)
    with pytest.raises(RuntimeError):
        h.run_command(store, N, srv, cal, state, NOW, ("SPY", "WMT"))
    assert state.exists()
    assert h.load(state, N.raw)["SPY"].status == "landed"


def test_a_second_history_pass_is_refused_while_one_runs(cal, tmp_path):
    store, state, srv = FakeStore(), tmp_path / "history.json", Yahoo(full(cal))
    with h.sender_lock(state), pytest.raises(h.Busy):
        h.run_command(store, N, srv, cal, state, NOW, ("SPY",))
    assert srv.calls == []


def test_exit_code_is_red_until_every_ticker_lands(cal, tmp_path):
    store, state = FakeStore(), tmp_path / "history.json"
    srv = Yahoo(lambda t: full(cal)(t) if t == "SPY" else (429, b""))
    st = h.run_command(store, N, srv, cal, state, NOW, ("SPY", "WMT"))
    assert h.exit_code(st, ("SPY", "WMT")) == 1
    assert h.exit_code(st, ("SPY",)) == 0


def _old_file(path, **entries):
    path.write_text(json.dumps({t: {"status": st, **kw} for t, (st, kw) in entries.items()}))


def test_migration_keeps_a_live_backoff_and_refetches_an_old_landing(cal, tmp_path):
    store, state = FakeStore(), tmp_path / "history.json"
    later = utc(2026, 11, 18, 9, 20).isoformat()
    _old_file(
        state,
        SPY=("landed", {}),
        WMT=("pending", {"next_at": later, "step_s": 21600.0, "throttled": 7}),
    )
    srv = Yahoo(full(cal))
    st = h.run_command(store, N, srv, cal, state, NOW, ("SPY", "WMT"))
    assert srv.calls == ["SPY"]
    assert st["WMT"].next_at == later and st["WMT"].step_s == 21600.0
    assert h.load(state, N.raw)["WMT"].throttled == 7


def test_a_landed_ticker_is_checked_against_the_volume(cal, tmp_path):
    store, state, srv = FakeStore(), tmp_path / "history.json", Yahoo(full(cal))
    h.run_command(store, N, srv, cal, state, NOW, ("SPY",))
    (landed,) = [p for p in store.files if "/yahoo/1993/01/29/" in p]
    store.unknown_heads.add(landed)
    h.run_command(store, N, srv, cal, state, NOW, ("SPY",))
    assert srv.calls == ["SPY"]
    store.unknown_heads.clear()
    del store.files[landed]
    h.run_command(store, N, srv, cal, state, NOW, ("SPY",))
    assert srv.calls == ["SPY", "SPY"]
