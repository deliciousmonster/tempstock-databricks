"""research-3: UNG on the CPC 6-10 and 8-14 day temperature outlook tilt, one family of 24.

    python -m weather_signal.research.r3_study closes  --dir DIR
    python -m weather_signal.research.r3_study tilt    --dir DIR
    python -m weather_signal.research.r3_study search  --dir DIR
    python -m weather_signal.research.r3_study holdout --dir DIR --prior R2DIR

`closes` derives DIR/data/ung_closes.csv from the raw Nasdaq body; `tilt` derives
DIR/data/cpc_tilt.csv from the raw CPC zips. `search` walks the grid before 2019 with its 200
shuffles and freezes the best; `holdout` walks it across 2019 on once and runs Holm over this
family and over the 22 prior tests read from R2DIR/holdout.json. The plan is DIR/prereg.md.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from weather_signal.research import metro_holdout as mh
from weather_signal.research import r1_data as rd
from weather_signal.research import r1_study as r1
from weather_signal.research import r3_cpc
from weather_signal.research.r1_walk import KS, Candidate, Rows, use_months
from weather_signal.research.r2_study import nasdaq_closes
from weather_signal.signal import gate

log = logging.getLogger(__name__)
HOLDOUT = np.datetime64("2019-01-01")
COLD_BUYS = (-1.0,)
FAMILY = "UNG-CPC"
MIN_TRADES = 30
WEEK_COST = 5 * gate.COST
LEADS = (610, 814)
FEATURES = ("level", "d1", "d5")
SPLIT = 2.0
RAW_UNG = Path("raw") / "nasdaq_ung_historical.json"
METROS = Path(__file__).resolve().parents[1] / "seed" / "metros.csv"
_NAME = re.compile(r"^(610|814)temp_(\d{8})\.zip$")


def splits(c: pd.Series) -> list[pd.Timestamp]:
    """Sessions whose close is more than SPLIT times, or under 1/SPLIT of, the one before."""
    r = c / c.shift(1)
    return list(c.index[(r > SPLIT) | (r < 1 / SPLIT)])


def drop_spanning(r: Rows, days: list[pd.Timestamp]) -> Rows:
    """Rows whose return runs across any of these sessions' opening jump, removed."""
    keep = np.ones(len(r), bool)
    for d in days:
        s = np.datetime64(d.date())
        keep &= ~((r.date < s) & (r.label_end >= s))
    return r.take(keep)


def week_rows(closes: pd.Series, feat: pd.Series) -> Rows:
    """Last session t of each ISO week: x is feat on day t-1, return to the next week's last close."""
    c = closes.dropna().sort_index()
    ends = rd.week_ends(pd.DatetimeIndex(c.index))
    x = rd.calendar(feat).reindex(ends - pd.Timedelta(days=1)).to_numpy()
    cw = c.reindex(ends)
    ret = (cw.shift(-1) / cw - 1).to_numpy()
    end = ends.to_series().shift(-1).fillna(ends[-1])
    ok = ~np.isnan(ret)
    d64 = ends.to_numpy().astype("datetime64[D]")
    return Rows(d64[ok], np.asarray(x, float)[ok], ret[ok],
                pd.DatetimeIndex(end).to_numpy().astype("datetime64[D]")[ok])  # fmt: skip


def features(tilt: pd.Series) -> dict[str, pd.Series]:
    """Level, 1-day and 5-day change on the calendar of issue dates."""
    f = rd.calendar(tilt)
    return {"level": f, "d1": f.diff(1), "d5": f.diff(5)}


def candidates(tilts: dict[int, pd.Series], ung: pd.Series, spy: pd.Series) -> list[Candidate]:
    """The 24: lead x feature x hold x target, sign fixed so a cold tilt buys."""
    jumps = splits(ung)
    out = []
    for lead in LEADS:
        for fname, f in features(tilts[lead]).items():
            for hold, make, cost in (
                ("1d", lambda c, f=f: rd.daily_rows(c, f, "level"), gate.COST),
                ("5d", lambda c, f=f: week_rows(c, f), WEEK_COST),
            ):
                for tgt, rows in (("UNG", make(ung)), ("UNG-SPY", rd.excess(ung, spy, make))):
                    out.append(Candidate(f"{lead}:{fname}:{hold}:{tgt}", drop_spanning(rows, jumps),
                                         cost, MIN_TRADES, coefs=COLD_BUYS))  # fmt: skip
    return out


def window(r: Rows) -> Rows:
    """The searched rows: labels known before the holdout."""
    return r.take(~np.isnan(r.ret) & (r.label_end < HOLDOUT))


def listing_times(flat: Path) -> dict[tuple[int, str], datetime]:
    """(lead, YYYYMMDD) -> the listing's modification time (UTC) for each outlook zip."""
    out = {}
    for line in flat.read_text(encoding="utf-8").splitlines():
        p = line.split()
        m = _NAME.match(p[0]) if p else None
        if m:
            out[(int(m[1]), m[2])] = datetime.strptime(f"{p[1]} {p[2]}", "%d-%b-%Y %H:%M")
    return out


def late(issue: str, modified: datetime) -> bool:
    """Modified after 20:00 UTC on the day after issue, when the decision close may not see it."""
    return modified > datetime.strptime(issue, "%Y%m%d") + timedelta(days=1, hours=20)


def build_tilt(data: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """cpc_tilt rows (issue_date, lead, tilt) and a log of what was missing and why."""
    m = pd.read_csv(METROS)
    lon, lat, w = (m[k].to_numpy(float) for k in ("longitude", "latitude", "weight"))
    times = listing_times(data / "raw" / "listings" / "flat.txt")
    wanted = (data / "raw" / "cpc_files.txt").read_text(encoding="utf-8").split()
    rows, info = [], dict[str, Any](late=[], unreadable=[], absent=[], date_mismatch=[], ec={})
    ec_n = {lead: [0, 0] for lead in LEADS}
    for name in wanted:
        lead, issue = int(name[:3]), name[8:16]
        path = data / "raw" / "cpc" / name
        if not path.exists() or path.stat().st_size == 0:
            info["absent"].append(name)
            continue
        if late(issue, times[(lead, issue)]):
            info["late"].append(name)
            continue
        try:
            polys, dates = r3_cpc.read_zip(path)
            t, ec = r3_cpc.tilt(polys, lon, lat, w)
        except Exception as e:  # noqa: BLE001 - an unreadable file is a missing day, logged
            info["unreadable"].append(f"{name}: {e}")
            continue
        if dates != {issue}:
            info["date_mismatch"].append(f"{name}: {sorted(dates)}")
        ec_n[lead][0] += ec
        ec_n[lead][1] += len(w)
        rows.append({"issue_date": pd.Timestamp(issue).date(), "lead": lead, "tilt": round(t, 4)})
    info["ec"] = {str(k): v[0] / v[1] for k, v in ec_n.items() if v[1]}
    df = pd.DataFrame(rows).sort_values(["lead", "issue_date"])
    for lead in LEADS:
        d = pd.DatetimeIndex(df.loc[df["lead"] == lead, "issue_date"])
        span = pd.date_range(d.min(), d.max(), freq="D")
        info[f"missing_{lead}"] = [str(x.date()) for x in span.difference(d)]
        info[f"first_{lead}"], info[f"n_{lead}"] = str(d.min().date()), len(d)
    return df, info


def load(d: Path) -> tuple[dict[int, pd.Series], pd.Series, pd.Series]:
    data = d / "data"
    t = pd.read_csv(data / "cpc_tilt.csv", parse_dates=["issue_date"])
    tilts = {lead: g.set_index("issue_date")["tilt"].astype(float) for lead, g in t.groupby("lead")}
    ung = pd.read_csv(data / "ung_closes.csv", parse_dates=["date"]).set_index("date")["close"]
    px = pd.read_csv(data / "s7_prices_extract.csv.gz", parse_dates=["trade_date"])
    spy = px[px["ticker"] == "SPY"].set_index("trade_date")["close"].astype(float).sort_index()
    # pandas-stubs types a groupby key as any Scalar; "lead" is an integer column.
    return {int(cast(int, k)): v for k, v in tilts.items()}, ung.astype(float).sort_index(), spy


def run_search(d: Path) -> dict[str, Any]:
    tilts, ung, spy = load(d)
    wc = [Candidate(c.name, window(c.rows), c.cost, c.min_trades, coefs=c.coefs)
          for c in candidates(tilts, ung, spy)]  # fmt: skip
    out = r1.score(wc, use_months(wc)) | {"ung_splits": [str(x.date()) for x in splits(ung)]}
    save(d / "search.json", out)
    best = out["best"]
    pick = next(c for c in wc if c.name == best)
    out["picks_sha256"] = mh.freeze(
        [{"family": FAMILY, "name": best, "cost": pick.cost, "min_trades": pick.min_trades,
          "round_trips": False, "ks": list(KS), "coefs": list(pick.coefs)}], d / "picks.json")  # fmt: skip
    log.info("best %s net %.4f p95 %.4f pct %.1f", best, out["best_net"], out["null_max_p95"],
             out["percentile"])  # fmt: skip
    return out


def verdict(s: dict[str, Any], hold: dict[str, Any], fam_p: float, all_p: float) -> bool:
    return bool(s["passed"] and hold["passed"] and fam_p < 0.05 and all_p < 0.05)


def run_holdout(d: Path, prior: dict[str, float]) -> dict[str, Any]:
    (pk,) = mh.load_frozen(d / "picks.json")
    s = json.loads((d / "search.json").read_text(encoding="utf-8"))
    tilts, ung, spy = load(d)
    c = next(x for x in candidates(tilts, ung, spy) if x.name == pk["name"])
    hold = r1.holdout_walk(pk, c)
    mine = [(f"search:{r['name']}", r["p"]) for r in s["candidates"]]
    mine.append((f"holdout:{pk['name']}", hold["p"]))
    fam = dict(zip([t for t, _ in mine], mh.holm([p for _, p in mine]), strict=True))
    tests = list(prior.items()) + mine
    every = dict(zip([t for t, _ in tests], mh.holm([p for _, p in tests]), strict=True))
    key = f"holdout:{pk['name']}"
    out = {
        "holdout": hold, "m_family": len(mine), "m_all": len(tests),
        "holm_family": fam, "holm_all": every,
        "family_holm_p": fam[key], "all_holm_p": every[key],
        "survives": verdict(s, hold, fam[key], every[key]), "raw_p": dict(tests),
    }  # fmt: skip
    return save(d / "holdout.json", out)


def save(path: Path, out: dict[str, Any]) -> dict[str, Any]:
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="r3_study", description=__doc__)
    ap.add_argument("--prior", type=Path, help="research-2's folder, for the 22 prior tests")
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("stage", choices=["closes", "tilt", "search", "holdout"])
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    data = a.dir / "data"
    if a.stage == "closes":
        s = nasdaq_closes(json.loads((data / RAW_UNG).read_text(encoding="utf-8")))
        s.rename_axis("date").to_csv(data / "ung_closes.csv", date_format="%Y-%m-%d")
        log.info("ung closes %d, %s to %s; splits %s", len(s), s.index[0].date(),
                 s.index[-1].date(), [str(x.date()) for x in splits(s)])  # fmt: skip
    elif a.stage == "tilt":
        df, info = build_tilt(data)
        df.to_csv(data / "cpc_tilt.csv", index=False)
        (a.dir / "tilt_log.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        log.info("tilt rows %d; late %d unreadable %d absent %d mismatch %d; ec %s",
                 len(df), len(info["late"]), len(info["unreadable"]), len(info["absent"]),
                 len(info["date_mismatch"]), info["ec"])  # fmt: skip
    elif a.stage == "search":
        log.info("picks frozen, sha256 %s", run_search(a.dir)["picks_sha256"])
    elif a.prior is None:
        ap.error("holdout needs --prior")
    else:
        prior = json.loads((a.prior / "holdout.json").read_text(encoding="utf-8"))["raw_p"]
        out = run_holdout(a.dir, prior)
        log.info("survives %s; family Holm p %.4f (m %d); all Holm p %.4f (m %d)", out["survives"],
                 out["family_holm_p"], out["m_family"], out["all_holm_p"], out["m_all"])  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
