"""Yahoo daily and Alpha Vantage compact payloads parse to the same columns and the same closes.

`yahoo-spy-daily.json` is the last 60 sessions of the raw archive's SPY history, fetched
2026-11-17T22:20Z (body_sha256 8074b3d0...), every array cut to the same rows.
"""

from datetime import date

import pytest

from tests.conftest import fixture_json
from weather_signal.ingest import price_bars as pb


def test_alpha_vantage_compact():
    bars = pb.alpha_vantage("SPY", fixture_json("av-spy-compact.json"))
    assert len(bars) == 100 and {b.ticker for b in bars} == {"SPY"}
    assert str(bars[-1].trade_date) == "2026-11-16"
    assert all(b.low <= b.close <= b.high for b in bars)


def test_yahoo_unadjusted_close_matches_alpha_vantage():
    av = {
        b.trade_date: b.close for b in pb.alpha_vantage("SPY", fixture_json("av-spy-compact.json"))
    }
    ya = pb.yahoo("SPY", fixture_json("yahoo-spy-daily.json"))
    shared = [b for b in ya if b.trade_date in av]
    assert len(shared) >= 30
    assert max(abs(b.close / av[b.trade_date] - 1) for b in shared) < 1e-4


def test_yahoo_reads_close_not_adjclose():
    # SPY's September dividend makes the recorded adjclose differ from close.
    doc = fixture_json("yahoo-spy-daily.json")
    ind = doc["chart"]["result"][0]["indicators"]
    close, adj = ind["quote"][0]["close"], ind["adjclose"][0]["adjclose"]
    assert close != adj
    bars = pb.yahoo("SPY", doc)
    assert [b.close for b in bars] == [c for c in close if c is not None][: len(bars)]


def test_from_envelope_keeps_every_bar_for_the_bounds():
    from tests.conftest import fixture_bytes

    body = fixture_bytes("av-spy-compact.json").decode()
    bars = pb.from_envelope("alphavantage", "x", {"symbol": "SPY"}, body)
    assert len(bars) == 100 and str(bars[-1].trade_date) == "2026-11-16"
    ya = pb.from_envelope(
        "yahoo",
        "https://h/v8/finance/chart/SPY",
        {},
        fixture_bytes("yahoo-spy-daily.json").decode(),
    )
    assert {b.ticker for b in ya} == {"SPY"}


def test_yahoo_wmt_reads_the_unadjusted_close_from_1991():
    # Trimmed from the recorded probe (evidence/2026-11-18/wmt-switch, sha256 da50c750...).
    bars = {b.trade_date: b.close for b in pb.yahoo("WMT", fixture_json("yahoo-wmt-daily.json"))}
    assert min(bars) == date(1991, 1, 2) and bars[date(1991, 1, 2)] == pytest.approx(2.5)
    assert bars[date(2024, 2, 26)] == pytest.approx(59.60, abs=0.005)
    assert date(1999, 4, 19) in bars and len(bars) == 42
