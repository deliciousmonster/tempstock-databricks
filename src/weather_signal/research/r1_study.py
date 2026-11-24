"""research-1 in two stages over the extracts in DIR/data:

    python -m weather_signal.research.r1_study {search,holdout} --dir DIR

`search` walks every candidate in its family's window (before 2019 for B, C, D) and the 200
shuffles, and freezes each family's best candidate in picks.json. `holdout` walks those picks
across 2019 on once and applies Holm over every test. The plan is DIR/prereg.md.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from weather_signal.research import metro_holdout as mh
from weather_signal.research import r1_data as rd
from weather_signal.research.r1_walk import (
    COEFS,
    KS,
    Candidate,
    Rows,
    net,
    net_per_side,
    p_value,
    search,
    share_below,
    use_months,
    walk,
)
from weather_signal.signal import gate

log = logging.getLogger(__name__)
HOLDOUT = np.datetime64("2019-01-01")
WEEK_COST = 5 * gate.COST
MIN_DAILY, MIN_EVENTS = 30, 8
STARTS = {"A": None, "B": date(1999, 1, 1), "C": date(1991, 1, 1), "D": None}


@dataclass(frozen=True)
class Inputs:
    anom: pd.Series
    surprise: pd.Series
    closes: dict[str, pd.Series]
    releases: pd.DatetimeIndex


def load(d: Path) -> Inputs:
    data = d / "data"
    idx = pd.read_csv(data / "s5_index_extract.csv.gz", parse_dates=["date"]).set_index("date")[
        "index_c"
    ]
    nm = pd.read_csv(data / "s2_normals.csv.gz").set_index("day_of_year")["normal_c"]
    fc = pd.read_csv(data / "s6_forecast6_extract.csv.gz", parse_dates=["target_date"])
    fc = fc[~fc["quarantined"].astype(str).str.lower().eq("true")]
    f6 = fc.set_index("target_date")["index_c"].astype(float)
    px = pd.read_csv(data / "s7_prices_extract.csv.gz", parse_dates=["trade_date"])
    closes = {
        str(t): g.set_index("trade_date")["close"].astype(float).sort_index()
        for t, g in px.groupby("ticker")
    }
    xlu = data / "xlu_closes.csv"
    if xlu.exists():
        x = pd.read_csv(xlu, parse_dates=["date"]).set_index("date")["close"].astype(float)
        closes["XLU"] = x.sort_index()
    rel_csv = data / "wmt_earnings_dates.csv"
    rel = pd.DatetimeIndex(
        pd.read_csv(rel_csv, parse_dates=["release_date"])["release_date"]
        if rel_csv.exists()
        else []
    )
    return Inputs(rd.anomaly(idx, nm), rd.surprise(idx, f6), closes, rel)


def _daily(f: pd.Series, kind: str) -> Callable[[pd.Series], Rows]:
    return lambda c: rd.daily_rows(c, f, kind)


def _weekly(f: pd.Series, kind: str) -> Callable[[pd.Series], Rows]:
    return lambda c: rd.weekly_rows(c, f, kind)


def families(inp: Inputs) -> dict[str, list[Candidate]]:
    """Every family's candidates over all its rows (search and holdout); A and B need XLU."""
    c = inp.closes
    out: dict[str, list[Candidate]] = {}
    if "XLU" in c:
        for fam, feats in (("A", [("surprise", inp.surprise)]),
                           ("B", [("level", inp.anom), ("change", inp.anom)])):  # fmt: skip
            cands = []
            for freq, make, cost in (("daily", _daily, gate.COST), ("weekly", _weekly, WEEK_COST)):
                for label, f in feats:
                    kind = "change" if label == "change" else "level"
                    rows = make(f, kind)
                    cands.append(
                        Candidate(f"{fam}:{freq}_{label}:XLU", rows(c["XLU"]), cost, MIN_DAILY)
                    )
                    cands.append(
                        Candidate(
                            f"{fam}:{freq}_{label}:XLU-SPY",
                            rd.excess(c["XLU"], c["SPY"], rows),
                            cost,
                            MIN_DAILY,
                        )
                    )
            out[fam] = cands
    if "WMT" not in c or not len(inp.releases):
        return out
    out["C"] = [
        Candidate(f"C:weekly_{k}:WMT", rd.weekly_rows(c["WMT"], inp.anom, k), WEEK_COST, MIN_DAILY)
        for k in ("level", "change")
    ]
    ev, seasons = rd.earnings_rows(c["WMT"], inp.anom, inp.releases)
    out["D"] = [Candidate("D:quarter_anom:pooled:WMT", ev, gate.COST, MIN_EVENTS, True)] + [
        Candidate(f"D:quarter_anom:{s}:WMT", ev.take(seasons == s), gate.COST, MIN_EVENTS, True)
        for s in rd.SEASONS.values()
    ]
    return out


def window(fam: str, r: Rows) -> Rows:
    """The searched rows: B, C, D before 2019 with the label known before 2019; A from its first
    present x (the first lead-6 row) to the last label."""
    keep = ~np.isnan(r.ret)
    if STARTS[fam]:
        keep &= r.date >= np.datetime64(STARTS[fam])
    if fam == "A" and (~np.isnan(r.x)).any():
        keep &= r.date >= r.date[~np.isnan(r.x)][0]
    if fam != "A":
        keep &= r.label_end < HOLDOUT
    return r.take(keep)


def record(c: Candidate, rows: Rows) -> dict[str, Any]:
    w = walk(rows, KS, c.min_trades, c.coefs)
    present = ~np.isnan(rows.x)
    return {
        "name": c.name, "n": int(present.sum()), "rows": len(rows),
        "first": str(rows.date[0]), "last": str(rows.date[-1]),
        "trades": int(np.count_nonzero(w.pos)), "gross": float(w.pos @ rows.ret),
        "net": net(w.pos, rows.ret, c.cost), "net_5bps_side": net_per_side(w.pos, rows.ret, round_trips=c.round_trips),
        "cost_per_row": c.cost, "min_trades": c.min_trades, "refits": w.refits,
    }  # fmt: skip


def _corr(r: Rows) -> dict[str, float | int]:
    ok = ~np.isnan(r.x)
    return {"n": int(ok.sum()), "corr": mh.corr(r.x[ok], r.ret[ok])}


def search_family(
    fam: str, cands: list[Candidate], months: bool = False
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """One family's windowed search and shuffle bar, and its frozen pick (none for A)."""
    wc = [
        Candidate(c.name, window(fam, c.rows), c.cost, c.min_trades, c.round_trips) for c in cands
    ]
    res = score(wc, months)
    best = res["best"]
    if fam == "D":
        res["season_corr"] = {c.name: _corr(c.rows) for c in wc}  # descriptive, outside the tests
    pick = None
    if fam != "A":
        c = next(x for x in cands if x.name == best)
        pick = {"family": fam, "name": best, "cost": c.cost, "min_trades": c.min_trades,
                "round_trips": c.round_trips, "ks": list(KS)}  # fmt: skip
    log.info("%s best %s net %.4f p95 %.4f", fam, best, res["best_net"], res["null_max_p95"])
    return res, pick


def score(wc: list[Candidate], months: bool) -> dict[str, Any]:
    """Every candidate's record and own null, and the grid's best against the shuffle maxima."""
    s = search(wc, months=months)
    recs = []
    for c in wc:
        rec = record(c, c.rows)
        rec["null_median"] = float(np.median(s.null[c.name]))
        rec["null_p95"] = gate.percentile(s.null[c.name].tolist(), gate.PERCENTILE)
        rec["p"] = p_value(s.real[c.name], s.null[c.name])
        recs.append(rec)
    best = s.best
    p95 = gate.percentile(s.null_max.tolist(), gate.PERCENTILE)
    res = {
        "candidates": recs, "best": best, "best_net": s.real[best], "null_max_p95": p95,
        "null_max_median": float(np.median(s.null_max)), "percentile": share_below(s.real[best], s.null_max),
        "p_family": p_value(s.real[best], s.null_max), "passed": bool(s.real[best] > p95 and s.real[best] > 0),
        "blocks": "month" if months else "year", "null_max": s.null_max.tolist(),
    }  # fmt: skip
    return res


def run_search(
    d: Path, only: tuple[str, ...] | None = None, month_rule: bool = False
) -> dict[str, Any]:
    """Search `only` these families (all by default); with `month_rule`, month blocks for a
    family whose searched rows span fewer than 8 calendar years."""
    fams = families(load(d))
    out: dict[str, Any] = {"families": {}, "missing": sorted({"A", "B"} - set(fams))}
    picks = []
    for fam in only or tuple(fams):
        cands = fams[fam]
        wc = [replace(c, rows=window(fam, c.rows)) for c in cands]
        out["families"][fam], pick = search_family(fam, cands, month_rule and use_months(wc))
        if pick:
            picks.append(pick)
    (d / "search.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    out["picks_sha256"] = mh.freeze(picks, d / "picks.json")
    return out


def _holdout(pk: dict[str, Any], cands: list[Candidate]) -> dict[str, Any]:
    return holdout_walk(pk, next(x for x in cands if x.name == pk["name"]))


def holdout_walk(pk: dict[str, Any], c: Candidate) -> dict[str, Any]:
    """The frozen pick walked on every row with a label, judged on the rows from 2019-01-01."""
    r = c.rows.take(~np.isnan(c.rows.ret))
    w = walk(r, pk["ks"], pk["min_trades"], tuple(pk.get("coefs", COEFS)))
    h = r.date >= HOLDOUT
    pos, ret, dates = w.pos[h], r.ret[h], r.date[h]
    days = [
        gate.Day(pd.Timestamp(t).date(), int(p), float(x))
        for t, p, x in zip(dates, pos, ret, strict=True)
    ]
    g = gate.judge(days, cost=pk["cost"])
    null = np.array(gate.shuffle_totals(days, cost=pk["cost"]))
    traded = pos != 0
    out = {
        "family": pk["family"], "name": pk["name"], "rows": int(h.sum()), "n": int((~np.isnan(r.x[h])).sum()),
        "first": str(dates[0]), "last": str(dates[-1]), "trades": int(traded.sum()),
        "gross": float(pos @ ret), "net": g.total, "p95": g.p95, "passed": g.passed,
        "percentile": share_below(g.total, null), "p": p_value(g.total, null),
        "net_5bps_side": net_per_side(pos, ret, round_trips=pk["round_trips"]),
        "refits": [f for f in w.refits if f["year"] >= 2019],
    }  # fmt: skip
    if traded.any():
        y, p = ret[traded], pos[traded]
        out |= {"hit": mh.hit_rate(p, y), "always_buy": float((y > 0).mean()),
                "random_band": mh.random_band(y, float((p > 0).mean()))}  # fmt: skip
    return out


def search_tests(s: dict[str, Any], hold: dict[str, Any]) -> list[tuple[str, float]]:
    """(test, raw p): every searched candidate, then every holdout."""
    tests = [
        (f"search:{c['name']}", c["p"]) for f in s["families"].values() for c in f["candidates"]
    ]
    return tests + [(f"holdout:{h['name']}", h["p"]) for h in hold.values()]


def verdicts(
    search: dict[str, Any], hold: dict[str, Any], adj: dict[str, float]
) -> dict[str, dict[str, Any]]:
    """A survives on its search bar and smallest Holm p; the rest on search, holdout and Holm p."""
    out = {}
    for fam, f in search.items():
        if fam == "A":
            hp = min(adj[f"search:{c['name']}"] for c in f["candidates"])
            ok = f["passed"] and hp < 0.05
        else:
            hp = adj[f"holdout:{hold[fam]['name']}"]
            ok = f["passed"] and hold[fam]["passed"] and hp < 0.05
        out[fam] = {"holm_p": hp, "survives": bool(ok)}
    return out


def run_holdout(d: Path, prior: list[tuple[str, float]] | None = None) -> dict[str, Any]:
    """Walk the frozen picks across the holdout once; Holm over `prior` tests and these."""
    picks = mh.load_frozen(d / "picks.json")
    s = json.loads((d / "search.json").read_text(encoding="utf-8"))
    fams = families(load(d))
    hold = {pk["family"]: _holdout(pk, fams[pk["family"]]) for pk in picks}
    tests = (prior or []) + search_tests(s, hold)
    adj = dict(zip([t for t, _ in tests], mh.holm([p for _, p in tests]), strict=True))
    out = {
        "holdout": hold,
        "holm": adj,
        "m": len(tests),
        "verdict": verdicts(s["families"], hold, adj),
        "missing": s["missing"],
        "raw_p": dict(tests),
    }
    (d / "holdout.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="r1_study")
    ap.add_argument("stage", choices=["search", "holdout"])
    ap.add_argument("--dir", type=Path, required=True)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if a.stage == "search":
        log.info("picks frozen, sha256 %s", run_search(a.dir)["picks_sha256"])
    else:
        log.info("verdict %s", run_holdout(a.dir)["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
