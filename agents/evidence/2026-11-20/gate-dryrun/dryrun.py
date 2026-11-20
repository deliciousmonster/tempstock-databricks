"""Throwaway: what bootstrap's seed gives the backtest gate, from the local archive alone.

Read-only on ~/Developer/tempstock/data (manifest.json and raw/); no network. Calls the package's
own seed, train and gate functions; prints the result.
"""

from __future__ import annotations

import gzip
import json
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

from weather_signal import config
from weather_signal.deploy import seed
from weather_signal.ingest.yahoo_history import start_for
from weather_signal.sessions import load as load_calendar
from weather_signal.signal import backtest, gate, train

ROOT = Path.home() / "Developer/tempstock/data"


def price_rows(entries: list[seed.Entry]) -> pd.DataFrame:
    """Daily closes from the kept Yahoo and Alpha Vantage envelopes, per ticker and session."""
    rows = []
    for e in entries:
        source = e.path.split("/", 1)[0]
        if source not in seed.PRICE_SOURCES:
            continue
        env = json.loads(gzip.decompress((ROOT / "raw" / e.path).read_bytes()))
        body, t = json.loads(env["body_text"]), seed.ticker(env)
        if source == "yahoo":
            r = body["chart"]["result"][0]
            closes = r["indicators"]["quote"][0]["close"]
            for ts, c in zip(r["timestamp"], closes, strict=True):
                d = datetime.fromtimestamp(ts, UTC).date()
                rows.append((t, d, c, source, env["slot"]))
        else:
            for d, v in body["Time Series (Daily)"].items():
                rows.append((t, date.fromisoformat(d), float(v["4. close"]), source, env["slot"]))
    return pd.DataFrame(rows, columns=["ticker", "trade_date", "close", "source", "slot"])


def main() -> int:
    t0 = time.monotonic()
    now = datetime.now(UTC)
    print(f"now {now.isoformat()}  archive {ROOT}")
    files, notes = seed.load(ROOT)
    print("seed.load notes:", notes or "none")
    keep, skipped = seed.kept(ROOT, files)
    print("seed.kept:", seed.skipped_line(skipped))
    print("absent tickers after seed:", seed.absent_tickers(ROOT, keep, config.TICKERS))
    for line in seed.coverage(ROOT, keep):
        print("  coverage", line)
    px = price_rows(keep)
    for (t, s), g in px.groupby(["ticker", "source"]):
        print(f"  prices {t} {s}: {len(g)} sessions {g.trade_date.min()}..{g.trade_date.max()}")
    prim = px[px.ticker == config.PRIMARY]
    print(f"{config.PRIMARY} rows bootstrap's seed lands: {len(prim)}")

    cal = load_calendar()
    due = cal.latest_closed_before(now)
    for t in config.TICKERS:
        have = px[(px.ticker == t) & (px.source == "yahoo")].trade_date
        end = have.max() if len(have) else None
        need = end is None or end < due
        print(f"catchup yahoo {t}: seeded through {end}, due {due}; "
              + (f"fetches {start_for(t)}..{now.date()} from Yahoo (network)" if need else "none"))

    prices = px[["ticker", "trade_date", "close"]].assign(
        trade_date=pd.to_datetime(px["trade_date"]))
    walk = backtest.sessions(prices, now)
    print(f"backtest.sessions on seeded prices: {len(walk)}")
    g = gate.judge([])
    print(f"gate.judge over those sessions: total={g.total} p95={g.p95} n={g.n} "
          f"trades={g.trades} passed={g.passed}")
    try:
        train.require_complete(prices, cal, now)
        print("train.require_complete: passes")
    except train.TrainRefused as err:
        print(f"train.require_complete: TrainRefused: {err}")
    print(f"runtime {time.monotonic() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
