"""Counts and hit rates for one backtest run in gold.signal_backtest, read over Connect serverless.

usage: evaluate.py <run_id> [--rule THRESHOLD]
--rule rescores the stored forecast_anomaly_c with a fixed sign rule (buy above +T, sell below -T),
an exploratory reading of the same inputs, not a stored run.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from databricks.connect import DatabricksSession

SEED, DRAWS = 20261118, 10000


def load(run_id: str) -> pd.DataFrame:
    s = DatabricksSession.builder.profile("weather-signal").serverless().getOrCreate()
    sig = s.sql(
        "SELECT target_date AS d, action, input_kind, features FROM workspace.dev_gold.signal_backtest "
        f"WHERE backtest_run_id = '{run_id}' ORDER BY d"
    ).toPandas()
    px = s.sql(
        "SELECT trade_date AS d, close FROM workspace.dev_silver.prices_daily "
        "WHERE ticker = 'CDW' ORDER BY d"
    ).toPandas()
    px["r1"] = px["close"].shift(-1) / px["close"] - 1
    px["r5"] = px["close"].shift(-5) / px["close"] - 1
    return sig.merge(px, on="d", how="left")


def hits(df: pd.DataFrame, col: str) -> dict[str, object]:
    """Hit rate of the buys and sells against the move to the close `col` names, with baselines."""
    known = df[df[col].notna()]
    up = known[col] > 0
    trades = known[known["action"] != "hold"]
    right = ((trades["action"] == "buy") & (trades[col] > 0)) | (
        (trades["action"] == "sell") & (trades[col] < 0)
    )
    n, b = len(trades), int((trades["action"] == "buy").sum())
    out: dict[str, object] = {"n_days": len(known), "always_buy": round(float(up.mean()), 4)}
    out |= {"n_trades": n, "buys": b, "sells": n - b}
    if n == 0:
        return out | {"hit_rate": None}
    # Random: the same number of buys and sells on random days; the band is its 2.5 to 97.5 %.
    rng = np.random.default_rng(SEED)
    moves = known[col].to_numpy()
    sims = []
    for _ in range(DRAWS):
        pick = rng.choice(len(moves), n, replace=False)
        m = moves[pick]
        sims.append(((m[:b] > 0).sum() + (m[b:] < 0).sum()) / n)
    sims = np.array(sims)
    hit = float(right.mean())
    return out | {
        "hit_rate": round(hit, 4),
        "random_mean": round(float(sims.mean()), 4),
        "random_band": [round(float(x), 4) for x in np.percentile(sims, [2.5, 97.5])],
        "share_random_at_or_above": round(float((sims >= hit).mean()), 4),
    }


def rule(df: pd.DataFrame, t: float) -> pd.DataFrame:
    a = df["features"].map(lambda f: json.loads(f).get("forecast_anomaly_c"))
    a = pd.to_numeric(a, errors="coerce")
    act = np.where(a > t, "buy", np.where(a < -t, "sell", "hold"))
    return df.assign(action=act)


def report(df: pd.DataFrame, label: str) -> None:
    print(f"== {label}")
    df = df.assign(year=pd.to_datetime(df["d"]).dt.year)
    print(pd.crosstab(df["year"], df["action"], margins=True).to_string())
    print(pd.crosstab(df["year"], df["input_kind"], margins=True).to_string())
    for col, name in (("r1", "next close"), ("r5", "close 5 sessions on")):
        print(name, json.dumps(hits(df, col)))
        for kind, part in df.groupby("input_kind"):
            print(f"  {kind}", json.dumps(hits(part, col)))


def main() -> None:
    df = load(sys.argv[1])
    report(df, f"stored run {sys.argv[1]}")
    if "--rule" in sys.argv:
        t = float(sys.argv[sys.argv.index("--rule") + 1])
        report(rule(df, t), f"exploratory sign rule, threshold {t} C, not stored")


if __name__ == "__main__":
    main()
