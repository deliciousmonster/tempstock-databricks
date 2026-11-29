"""Owner, 2026-11-29: History's first view covers the whole period, sampled to a bound; a range
shows every day in it, up to a cap that says to narrow it."""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pytest

FIRST = date(1991, 1, 10)
N_DAYS = 13105  # dev's index_full on 2026-11-29


def _series(n: int = N_DAYS, gap_at: int | None = 5000) -> list[dict]:
    rnd = random.Random(7)
    close, out, d = 2.4, [], FIRST
    for i in range(n):
        if gap_at is not None and i == gap_at:
            d += timedelta(days=20)  # a real hole in the data
        close = max(0.5, close * math.exp(rnd.gauss(0.0003, 0.012)))
        a = rnd.gauss(0, 1.5)
        out.append({"date": d.isoformat(), "close": round(close, 4), "anomaly_c": round(a, 3)})
        d += timedelta(days=1)
    return out


def _trades(index: list[dict]) -> list[dict]:
    rnd = random.Random(11)
    acts = ["buy"] * 3 + ["sell"] + ["hold"] * 5
    return [
        {
            "target_date": r["date"],
            "action": rnd.choice(acts),
            "anomaly_c": r["anomaly_c"],
            "backtest_run_id": "h0:threshold_wf:1",
            "ticker": "WMT",
        }
        for r in index
    ]


@pytest.fixture
def hist(client):
    from ws_ui import history

    return history


def test_the_whole_period_is_sampled_to_the_bound(hist):
    index = _series()
    out = hist.build(index, _trades(index), [], None, None)
    assert out["sampled"] and not out["full"]
    assert 0 < len(out["index"]) <= hist.MAX_POINTS
    assert out["n_days"] == N_DAYS
    assert out["index"][0]["date"] == index[0]["date"]
    assert out["index"][-1]["date"] == index[-1]["date"]


def test_the_sample_keeps_every_extreme(hist):
    index = _series()
    index[3333]["close"] = 1e6  # a one-day spike must survive
    index[8000]["anomaly_c"] = -40.0
    kept = {r["date"] for r in hist.build(index, None, [], None, None)["index"]}
    for key in ("close", "anomaly_c"):
        assert max(index, key=lambda r: r[key])["date"] in kept
        assert min(index, key=lambda r: r[key])["date"] in kept
    # And each stretch's own high and low, not only the period's.
    size = -(-len(index) // ((hist.MAX_POINTS - 2) // hist.PER_BUCKET))
    for i in range(0, len(index), size):
        part = index[i : i + size]
        assert max(part, key=lambda r: r["close"])["date"] in kept
        assert min(part, key=lambda r: r["anomaly_c"])["date"] in kept


def test_every_trigger_day_is_kept_and_holds_are_not_forced(hist):
    index = _series()
    calls = [
        {"target_date": index[100]["date"], "shown_action": "buy", "signal_action": "buy"},
        {"target_date": index[200]["date"], "shown_action": None, "signal_action": "sell"},
        {"target_date": index[300]["date"], "shown_action": "hold", "signal_action": "buy"},
    ]
    out = hist.build(index, None, calls, None, None)
    kept = {r["date"] for r in out["index"]}
    assert {index[100]["date"], index[200]["date"]} <= kept
    assert out["calls"] == calls, "the calls themselves are all sent"


def test_each_stretch_with_a_buy_or_sell_keeps_one(hist):
    index = _series(gap_at=None)
    trades = [{"target_date": r["date"], "action": "hold", "anomaly_c": 0.0} for r in index]
    trades[4321] |= {"action": "sell", "anomaly_c": 0.1}  # one sell in a quiet run of holds
    trades[9000] |= {"action": "buy", "anomaly_c": 0.2}
    trades[9001] |= {"action": "buy", "anomaly_c": 3.0}  # the stronger of two close buys
    out = hist.build(index, trades, [], None, None)
    drawn = {b["target_date"]: b["action"] for b in out["backtest"]}
    kept = {r["date"] for r in out["index"]}
    assert drawn[index[4321]["date"]] == "sell" and index[4321]["date"] in kept
    assert drawn[index[9001]["date"]] == "buy" and index[9000]["date"] not in drawn
    assert all(b["action"] in ("buy", "sell") for b in out["backtest"]), "holds are not drawn"


def test_a_real_gap_is_marked_and_sampling_spacing_is_not(hist):
    index = _series()
    rows = hist.build(index, None, [], None, None)["index"]
    gaps = [r["date"] for r in rows if r["gap"]]
    assert gaps == [index[5000]["date"]]
    assert index[4999]["date"] in {r["date"] for r in rows}


def test_a_short_series_is_drawn_whole(hist):
    index = _series(n=400, gap_at=None)
    out = hist.build(index, None, [], None, None)
    assert not out["sampled"] and len(out["index"]) == 400


def test_a_range_returns_every_day_in_it(hist):
    index = _series()
    trades = _trades(index)
    lo, hi = date(2000, 1, 1), date(2009, 12, 31)
    out = hist.build(index, trades, [], lo, hi)
    want = [r["date"] for r in index if lo.isoformat() <= r["date"] <= hi.isoformat()]
    assert out["full"] and not out["sampled"]
    assert [r["date"] for r in out["index"]] == want and len(want) > hist.MAX_POINTS
    assert {b["target_date"] for b in out["backtest"]} == {
        b["target_date"]
        for b in trades
        if b["action"] != "hold" and lo.isoformat() <= b["target_date"] <= hi.isoformat()
    }


def test_a_range_past_the_cap_says_to_narrow_it(hist):
    index = _series()
    with pytest.raises(hist.TooMany, match="narrow the range"):
        hist.build(index, None, [], date(1995, 1, 1), date(2010, 1, 1))


def _live(main, monkeypatch, index, trades):
    monkeypatch.setattr(
        main.source,
        "live",
        lambda key, params: {"backtest": trades, "index_full": index}[key],
    )
    main._backtest.clear()


def test_the_route_samples_and_drills_in(client, monkeypatch):
    c, main, _ = client
    index = _series()
    _live(main, monkeypatch, index, _trades(index))
    whole = c.get("/api/history").json()
    assert whole["source"] == "live" and whole["data"]["sampled"]
    assert len(whole["data"]["index"]) <= main.hist.MAX_POINTS
    part = c.get("/api/history", params={"from": "2001-03-01", "to": "2001-06-30"}).json()["data"]
    assert len(part["index"]) == 122 and part["full"]


def test_the_route_refuses_a_range_past_the_cap_with_the_reason(client, monkeypatch):
    c, main, _ = client
    index = _series()
    _live(main, monkeypatch, index, _trades(index))
    r = c.get("/api/history", params={"from": "1991-01-10", "to": "2026-11-27"})
    assert r.status_code == 422 and "narrow the range" in r.json()["detail"]
    back = c.get("/api/history", params={"from": "2001-06-30", "to": "2001-03-01"})
    assert back.status_code == 422


def test_without_the_live_backtest_the_route_serves_the_snapshot_days(client):
    c, main, _ = client
    main._backtest.clear()
    r = c.get("/api/history")
    assert r.status_code == 200 and r.json()["source"] == "snapshot"
    d = r.json()["data"]
    assert d["backtest"] is None and [x["date"] for x in d["index"]] == ["2026-11-17"]
