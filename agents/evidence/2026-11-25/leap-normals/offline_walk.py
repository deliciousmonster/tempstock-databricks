"""Offline backtest walk on dev's extracts (research-1, 2026-11-23) with day-of-year normals (as
main) and calendar-day normals (this branch). No statements are sent anywhere.

The extracts hold no lead-2 forecast cells, so every session takes the observed path; dev's stored
run used forecast cells from 2021-03-24. Price `known_at` is the close plus 24 hours, the Yahoo rule
in `transforms._per_source`. Run from the repository root:

    uv run --extra agent python agents/evidence/2026-11-25/leap-normals/offline_walk.py \
        <research-1 data dir> agents/evidence/2026-11-21/deck-remeasure/outputs.json
"""

import json
import sys
from collections import Counter
from datetime import UTC, date, datetime, timedelta

import pandas as pd

from weather_signal import asof
from weather_signal.sessions import load as load_calendar
from weather_signal.signal import backtest, gate, temperature_index

sys.path.insert(0, "app")
from ws_ui import measure  # noqa: E402

data, dev_json = sys.argv[1], sys.argv[2]
idx = pd.read_csv(f"{data}/s5_index_extract.csv.gz", parse_dates=["date"]).sort_values("date")
dev_norm = pd.read_csv(f"{data}/s2_normals.csv.gz").set_index("day_of_year")["normal_c"]
px = pd.read_csv(f"{data}/s7_prices_extract.csv.gz", parse_dates=["trade_date"])
cal = load_calendar()
LAST = date(2026, 11, 20)
NOW = datetime(2026, 11, 21, 0, 0, tzinfo=UTC)
FORECAST_FROM = date(2021, 3, 24)

# Main's key: Spark's day of year over 1961-1990, leap years' own days in it.
window = idx[(idx.date.dt.year >= 1961) & (idx.date.dt.year <= 1990)]
old_norm = window.groupby(window.date.dt.day_of_year)["index_c"].mean()
diff = (old_norm - dev_norm.reindex(old_norm.index)).abs().max()
print("day-of-year normals rebuilt from s5 vs dev's s2: max abs diff", float(diff))

new = temperature_index.normals(idx[["date", "index_c"]])
new_norm = new.set_index(["month", "day"])["normal_c"]
print("calendar-day normals: rows", len(new), "null", int(new.normal_c.isna().sum()),
      "period", new.period.unique().tolist(),
      "Feb 29", round(float(new_norm.loc[(2, 29)]), 4),
      "(leap years' own mean", round(float(window[(window.date.dt.month == 2)
                                                  & (window.date.dt.day == 29)].index_c.mean()), 4), ")")

px = px[px.trade_date.dt.date <= LAST].copy()
px["known_at"] = [cal.close(d.date()) + timedelta(hours=24) for d in px.trade_date]
prices = px[["ticker", "trade_date", "close", "known_at"]]
fc = pd.DataFrame({"target_date": [], "lead_days": pd.Series([], dtype=int), "anomaly_c": [],
                   "quarantined": [], "known_at": []})


def observed(key: str) -> pd.DataFrame:
    o = idx[idx.date >= pd.Timestamp(backtest.START - timedelta(days=40))].copy()
    if key == "doy":
        n = old_norm.reindex(o.date.dt.day_of_year).to_numpy()
    else:
        n = new_norm.reindex(list(zip(o.date.dt.month, o.date.dt.day))).to_numpy()
    o["anomaly_c"] = o["index_c"].to_numpy() - n
    o["known_at"] = [asof.known_at_era5_backfill(d.date()) for d in o.date]
    return o[["date", "anomaly_c", "known_at"]]


dev = json.load(open(dev_json))
cols = dev["rows"]["columns"]
dev_pos = {r[cols.index("target_date")]: int(r[cols.index("pos")] or 0) for r in dev["rows"]["rows"]}

runs = {}
for key in ("doy", "calendar"):
    obs = observed(key)
    w = backtest.walk(backtest.sessions(prices, NOW), backtest.Inputs(fc, prices, obs), cal, NOW)
    runs[key] = (w, obs)
    print(f"== {key}: {len(w.rows)} sessions, {w.rows[0]['target_date']} to {w.rows[-1]['target_date']}")
    print("  summary", backtest.summary(w.rows))
    print("  gate", w.verdict)

pre = [r for r in runs["doy"][0].rows if r["target_date"] < FORECAST_FROM]
same = sum(dev_pos.get(str(r["target_date"])) == r["pos"] for r in pre)
print(f"doy walk vs dev's stored pos before {FORECAST_FROM}: {same} of {len(pre)} equal")

dd = pd.Series(runs["calendar"][1].anomaly_c.to_numpy() - runs["doy"][1].anomaly_c.to_numpy(),
               index=runs["doy"][1].date)
leap = dd.index.is_leap_year
print("observed anomaly change, calendar - doy, %d days from 1990-12-01: mean %.4f, mean abs %.4f, "
      "max abs %.4f; leap years mean abs %.4f, other years %.4f; non-null %d -> %d"
      % (len(dd), dd.mean(), dd.abs().mean(), dd.abs().max(), dd[leap].abs().mean(),
         dd[~leap].abs().mean(), runs["doy"][1].anomaly_c.notna().sum(),
         runs["calendar"][1].anomaly_c.notna().sum()))

a, b = runs["doy"][0].rows, runs["calendar"][0].rows
flip = Counter(f"{x['action']}->{y['action']}" for x, y in zip(a, b) if x["action"] != y["action"])
print("sessions whose action changes:", sum(flip.values()), dict(flip))


def fit(rows):
    out = {}
    for r in rows:
        f = json.loads(r["features"])
        out[r["target_date"].year] = (f.get("model_coef"), f.get("model_threshold_c"))
    return out


fa, fb = fit(a), fit(b)
print("yearly refits (coef, threshold) that change, doy -> calendar:",
      {y: (fa[y], fb[y]) for y in fa if fa[y] != fb[y]})


def judge(rows, keep):
    days = [gate.Day(r["target_date"], r["pos"], r["ret"]) for r in rows
            if r["ret"] is not None and keep(r)]
    g = gate.judge(days)
    return f"total {g.total:.4f} p95 {g.p95:.4f} pass {g.passed} n {g.n} trades {g.trades}"


for name, keep in {
    "whole run": lambda r: True,
    f"before {FORECAST_FROM} (where the doy walk equals dev)": lambda r: r["target_date"] < FORECAST_FROM,
    "2007 on": lambda r: r["target_date"] >= date(2007, 1, 1),
}.items():
    print(f"gate, {name}: doy {judge(a, keep)} | calendar {judge(b, keep)}")

wmt = px[px.ticker == "WMT"]
close = {t.date(): c for t, c in zip(wmt.trade_date, wmt.close)}
keys = ("n_trades", "hit_rate", "always_buy", "random_mean", "random_band", "share_random_at_or_above")
for key in ("doy", "calendar"):
    s = measure.summary([dict(r, close=close.get(r["target_date"])) for r in runs[key][0].rows])
    print(f"app measure, {key}:", {k: s[k] for k in keys})
