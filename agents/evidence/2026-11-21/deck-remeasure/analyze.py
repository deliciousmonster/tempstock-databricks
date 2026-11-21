"""Local only, no statements: the deck's figures from outputs.json, with the package's own measure and gate."""

import json
import pathlib
import sys
from collections import Counter
from datetime import date

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "src")]
from weather_signal.signal import gate  # noqa: E402
from ws_ui import measure  # noqa: E402

d = json.loads((HERE / "outputs.json").read_text(encoding="utf-8"))
cols = d["rows"]["columns"]
rows = [dict(zip(cols, r, strict=True)) for r in d["rows"]["rows"]]
for r in rows:
    r["close"] = float(r["close"]) if r["close"] is not None else None
    r["lag"] = int(r["lag"]) if r["lag"] is not None else None
    r["ret"] = float(r["ret"]) if r["ret"] is not None else None
    r["pos"] = int(r["pos"]) if r["pos"] is not None else 0
rows.sort(key=lambda r: r["target_date"])
print("rows", len(rows), "run", Counter(r["backtest_run_id"] for r in rows))
print("actions", Counter((r["input_kind"], r["action"]) for r in rows))
print("reasons", Counter(r["reasons"] for r in rows))
obs = [r["lag"] for r in rows if r["input_kind"] == "observed" and r["lag"] is not None]
print("observed lag histogram", sorted(Counter(obs).items()))
print("stale_input rows by kind", Counter(r["input_kind"] for r in rows if "stale_input" in r["reasons"]))
fc = [r["target_date"] for r in rows if r["input_kind"] == "forecast"]
print("forecast span", min(fc), max(fc))
fct = [r["target_date"] for r in rows if r["input_kind"] == "forecast" and r["action"] in ("buy", "sell")]
print("forecast trades span", min(fct), max(fct), len(fct))

SLICES = {
    "whole run": lambda r: True,
    "2007-on": lambda r: r["target_date"] >= "2007-01-01",
    "1991-2006": lambda r: r["target_date"] < "2007-01-01",
}


def v2_hits(rs):
    """Hit rate on the v2 label (close t+1 to t+2), the return the fit and the gate use."""
    known = [r for r in rs if r["ret"] is not None]
    tr = [r for r in known if r["pos"]]
    hits = sum(r["pos"] * r["ret"] > 0 for r in tr)
    ups = sum(r["ret"] > 0 for r in known)
    return {"n_days": len(known), "n_trades": len(tr),
            "hit_rate": round(hits / len(tr), 4) if tr else None,
            "always_buy": round(ups / len(known), 4) if known else None}


def gate_of(rs):
    days = [gate.Day(date.fromisoformat(r["target_date"]), r["pos"], r["ret"])
            for r in rs if r["ret"] is not None]
    g = gate.judge(days)
    buy_all = sum(gate.pnl(1, x.ret) for x in days)
    gross_buy_all = sum(x.ret for x in days)
    s = gate.sides(days)
    sh = gate.shuffle_totals(days)
    return {"total": round(g.total, 4), "p95": round(g.p95, 4) if g.p95 is not None else None,
            "pass": g.passed, "n": g.n, "trades": g.trades,
            "shuffles_at_or_above": sum(t >= g.total for t in sh), "shuffle_median": round(gate.percentile(sh, 50), 4),
            "gross_total": round(sum(x.pos * x.ret for x in days), 4),
            "always_buy_net": round(buy_all, 4), "always_buy_gross": round(gross_buy_all, 4),
            "sides": {k: [v.mean_gross, v.n] for k, v in s.items()}}


for name, keep in SLICES.items():
    sl = [r for r in rows if keep(r)]
    print(f"== {name}")
    print("app measure (close t to t+1):", json.dumps(measure.summary(sl)))
    print("v2 label hits:", json.dumps(v2_hits(sl)))
    for k in ("forecast", "observed"):
        print(f"  v2 label hits {k}:", json.dumps(v2_hits([r for r in sl if r["input_kind"] == k])))
    print("gate:", json.dumps(gate_of(sl)))
    fsl = [dict(r, pos=r["pos"] if r["input_kind"] == "forecast" else 0) for r in sl]
    print("  gate, forecast positions only (others flat):", json.dumps(gate_of(fsl)))
print("stored gate", {k: rows[0][k] for k in ("gate_total", "gate_p95", "gate_pass", "gate_n", "gate_trades")})
print("sum of stored pnl", round(sum(float(r["pnl"]) for r in rows if r["pnl"] is not None), 6))

# Sessions from 2021-03-25, the first forecast input (15 observed among them), shuffled within those years.
fs = [r for r in rows if r["target_date"] >= "2021-03-25"]
print("== forecast sessions 2021-03-25 on, kinds", Counter(r["input_kind"] for r in fs))
print("app measure:", json.dumps(measure.summary(fs)))
print("v2 label hits:", json.dumps(v2_hits(fs)))
print("gate:", json.dumps(gate_of(fs)))
