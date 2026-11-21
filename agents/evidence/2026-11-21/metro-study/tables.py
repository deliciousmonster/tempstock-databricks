"""Markdown tables for report.md from the study's own output files in this folder.

    python tables.py > tables.md
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def null_table(s: dict) -> list[str]:
    out = ["| Family | Real best | Null median | Null 95th | Null max | Share of null at or above |",
           "|---|---|---|---|---|---|"]  # fmt: skip
    for k in ("screen", "size2", "size3", "combo"):
        n = np.array(s["null"][k])
        out.append(f"| {k} | {s['real'][k]:.4f} | {np.median(n):.4f} | "
                   f"{np.percentile(n, 95):.4f} | {n.max():.4f} | "
                   f"{s['share_null_at_or_above'][k]:.3f} |")  # fmt: skip
    la = s["lasso"]
    n = np.array(la["null_best_cv_r2"])
    out.append(f"| lasso CV R2 | {la['best_cv_r2']:.5f} | {np.median(n):.5f} | "
               f"{np.percentile(n, 95):.5f} | {n.max():.5f} | {la['share_null_at_or_above']:.3f} |")
    return out


def metro_table(df: pd.DataFrame) -> list[str]:
    out = ["| # | Metro | Best abs corr | Sign | Kind | Lag | Target | xs_spy_1d lag 0 | Null share | Holm |",
           "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for i, r in enumerate(df.itertuples(), 1):
        out.append(f"| {i} | {r.metro} | {r.best_abs_corr:.4f} | {'+' if r.corr > 0 else '-'} | "
                   f"{r.kind} | {r.lag} | {r.target} | {r.corr_xs_spy_1d_level_lag0:+.4f} | "
                   f"{r.null_share:.3f} | {r.holm:.2f} |")  # fmt: skip
    return out


def combo_table(df: pd.DataFrame, k: int = 10) -> list[str]:
    out = ["| Metros | Lag | Target | Corr |", "|---|---|---|---|"]
    out += [f"| {r.metros} | {r.lag} | {r.target} | {r.corr:+.4f} |" for r in df.head(k).itertuples()]
    return out


def holdout_table(h: dict) -> list[str]:
    out = ["| Pick | Family | Metros | Kind, lag | Target | Train | Hit | Always-buy | Random band "
           "| Corr | 95% CI | p (shift) | p (Holm) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in h["picks"]:
        kl = f"{r['kind']}, {r['lag']}" if r.get("kind") else ""
        head = (f"| {r['id']} | {r['family']} | {r['metros']} | {kl} | {r['target']} | "
                f"{r['train']:+.4f} |")  # fmt: skip
        if "note" in r:
            out.append(f"{head} {r['note']} | {r['always_buy']:.3f} | | | | | |")
            continue
        _, lo, hi = r["random"]  # mean, 2.5th, 97.5th
        cl, ch = r["ci"]
        out.append(f"{head} {r['hit']:.3f} | {r['always_buy']:.3f} | {lo:.3f}-{hi:.3f} | "
                   f"{r['corr']:+.4f} | {cl:+.3f} to {ch:+.3f} | {r['p_shift']:.3f} | "
                   f"{r['p_holm']:.3f} |")  # fmt: skip
    return out


def main() -> None:
    s = json.loads((HERE / "search.json").read_text(encoding="utf-8"))
    h = json.loads((HERE / "holdout.json").read_text(encoding="utf-8"))
    meta = {k: s[k] for k in ("rows", "first", "last", "normal_years", "normal_cutoff", "n_null")}
    lines = [f"search: {json.dumps(meta)}", f"lasso n_used: {s['lasso']['n_used']}",
             f"holdout: {json.dumps(h['meta'])}", ""]  # fmt: skip
    lines += null_table(s) + [""]
    lines += metro_table(pd.read_csv(HERE / "per_metro.csv", dtype={"cbsa_code": str})) + [""]
    lines += combo_table(pd.read_csv(HERE / "top_combos.csv")) + [""]
    lines += holdout_table(h)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
