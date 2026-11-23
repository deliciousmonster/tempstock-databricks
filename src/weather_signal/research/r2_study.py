"""research-2: research-1's families A and B on XLU from Nasdaq, under research-1's prereg.

    python -m weather_signal.research.r2_study closes  --dir DIR
    python -m weather_signal.research.r2_study search  --dir DIR
    python -m weather_signal.research.r2_study holdout --dir DIR --r1 R1DIR

`closes` derives DIR/data/xlu_closes.csv from the raw Nasdaq body. `search` walks A and B with
month blocks below 8 development years and freezes B's pick. `holdout` walks B's pick across 2019
on once and runs Holm over research-1's 9 tests, read from R1DIR, and research-2's 13.
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from weather_signal.research import r1_study as r1

log = logging.getLogger(__name__)
RAW = Path("raw") / "nasdaq_xlu_historical.json"
FAMS = ("A", "B")


def nasdaq_closes(body: dict[str, Any]) -> pd.Series:
    """Date-sorted closes from Nasdaq's historical body ("Close/Last", as "$42.69" or "42.69")."""
    rows = body["data"]["tradesTable"]["rows"]
    s = pd.Series(
        [float(str(r["close"]).replace("$", "").replace(",", "")) for r in rows],
        index=pd.DatetimeIndex([datetime.strptime(r["date"], "%m/%d/%Y") for r in rows]),
        name="close",
    ).sort_index()
    if s.index.has_duplicates:
        raise ValueError("duplicate dates in the Nasdaq body")
    return s


def r1_tests(r1dir: Path) -> list[tuple[str, float]]:
    """research-1's 9 tests and their raw p, as its search.json and holdout.json hold them."""
    s = json.loads((r1dir / "search.json").read_text(encoding="utf-8"))
    h = json.loads((r1dir / "holdout.json").read_text(encoding="utf-8"))
    return r1.search_tests(s, h["holdout"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="r2_study")
    ap.add_argument("stage", choices=["closes", "search", "holdout"])
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--r1", type=Path)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if a.stage == "closes":
        s = nasdaq_closes(json.loads((a.dir / "data" / RAW).read_text(encoding="utf-8")))
        s.rename_axis("date").to_csv(a.dir / "data" / "xlu_closes.csv", date_format="%Y-%m-%d")
        log.info("xlu closes %d, %s to %s", len(s), s.index[0].date(), s.index[-1].date())
    elif a.stage == "search":
        out = r1.run_search(a.dir, FAMS, month_rule=True)
        log.info("blocks %s", {f: v["blocks"] for f, v in out["families"].items()})
        log.info("picks frozen, sha256 %s", out["picks_sha256"])
    elif a.r1 is None:
        ap.error("holdout needs --r1")
    else:
        log.info("verdict %s", r1.run_holdout(a.dir, r1_tests(a.r1))["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
