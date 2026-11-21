"""Read-only SELECTs on the dev warehouse for the WMT metro study; one log line per statement.

    python run_sql.py OUT_DIR [STATEMENT | STATEMENT=STATEMENT_ID ...]
Writes the coverage results as JSON beside this file and the two extracts into OUT_DIR as the
files `metro_study search` and `holdout` read.
"""

from __future__ import annotations

import http.client
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import Disposition, Format, StatementState

WAREHOUSE = "5614ef5d495acf76"
CUT = pd.Timestamp("2013-01-01")  # metro_study.HOLDOUT[0]
TK = "'WMT', 'SPY', 'XLP'"
HERE = Path(__file__).resolve().parent

STATEMENTS = {
    "s1_weather_coverage": (
        "SELECT count(DISTINCT cbsa_code) AS metros, count(*) AS rows, min(date) AS first, "
        "max(date) AS last, count(DISTINCT date) AS days, "
        "sum(CASE WHEN t_mean IS NULL THEN 1 ELSE 0 END) AS null_t_mean, "
        "sum(CASE WHEN date < DATE'1991-01-01' THEN 1 ELSE 0 END) AS rows_before_1991 "
        "FROM workspace.dev_daily.weather_observed_daily"
    ),
    "s2_prices_coverage": (
        "SELECT ticker, count(*) AS rows, min(trade_date) AS first, max(trade_date) AS last, "
        "sum(CASE WHEN close IS NULL THEN 1 ELSE 0 END) AS null_close "
        f"FROM workspace.dev_daily.prices_daily WHERE ticker IN ({TK}) "
        "GROUP BY ticker ORDER BY ticker"
    ),
    "s3_normals_period": (
        "SELECT period, count(DISTINCT day_of_year) AS days, "
        "count(DISTINCT CASE WHEN normal_c IS NOT NULL THEN day_of_year END) AS valued "
        "FROM workspace.dev_signals.normals GROUP BY period"
    ),
    "s4_weather_extract": (
        "SELECT cbsa_code, date, t_mean FROM workspace.dev_daily.weather_observed_daily"
    ),
    "s5_prices_extract": (
        "SELECT ticker, trade_date, close FROM workspace.dev_daily.prices_daily "
        f"WHERE ticker IN ({TK})"
    ),
}


def execute(w: WorkspaceClient, sql: str) -> str:
    """The one call that runs a statement on the warehouse; everything else re-reads its result."""
    r = w.statement_execution.execute_statement(
        statement=sql, warehouse_id=WAREHOUSE, wait_timeout="50s",
        disposition=Disposition.EXTERNAL_LINKS, format=Format.CSV,
    )  # fmt: skip
    print(json.dumps({"executed": r.statement_id}), flush=True)
    return r.statement_id


def _download(w: WorkspaceClient, sid: str, index: int) -> tuple[bytes, int | None]:
    for attempt in range(5):
        link = w.statement_execution.get_statement_result_chunk_n(sid, index).external_links[0]
        try:
            with urllib.request.urlopen(link.external_link, timeout=120) as f:  # noqa: S310
                return f.read(), link.next_chunk_index
        except (OSError, http.client.HTTPException) as err:
            print(f"chunk {index} attempt {attempt + 1}: {err!r}", flush=True)
    raise RuntimeError(f"{sid}: chunk {index} failed five downloads")


def fetch(w: WorkspaceClient, sid: str) -> pd.DataFrame:
    """Read a finished statement's result by id; fresh links per chunk, so no statement reruns."""
    r = w.statement_execution.get_statement(sid)
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        r = w.statement_execution.get_statement(sid)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"{sid}: {r.status.state} {r.status.error}")
    cols = [c.name for c in r.manifest.schema.columns]
    frames, index = [], 0 if r.manifest.total_chunk_count else None
    while index is not None:
        # Only chunk 0 carries the CSV header row.
        first = index == 0
        body, index = _download(w, sid, index)
        if body.strip():
            frames.append(
                pd.read_csv(io.BytesIO(body), header=0 if first else None, names=cols, dtype=str)
            )
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    if len(df) != r.manifest.total_row_count:
        raise RuntimeError(f"{sid}: read {len(df)} rows, manifest says {r.manifest.total_row_count}")
    return df


def main(out: Path, only: list[str]) -> None:
    """`only` names statements to run, or `name=statement_id` to re-read one already run."""
    out.mkdir(parents=True, exist_ok=True)
    w = WorkspaceClient(profile="weather-signal")
    path = HERE / "statements.json"
    log = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    given = dict(a.split("=", 1) if "=" in a else (a, "") for a in only)
    for name, sql in STATEMENTS.items():
        if given and name not in given:
            continue
        t0 = time.time()
        sid = given.get(name) or execute(w, sql)
        df = fetch(w, sid)
        log.append({"name": name, "ok": True, "statement_id": sid, "rows": len(df),
                    "seconds": round(time.time() - t0, 1), "sql": sql})  # fmt: skip
        print(json.dumps(log[-1]), flush=True)
        if name in ("s4_weather_extract", "s5_prices_extract"):
            vcol, dcol, stem = (
                ("t_mean", "date", "weather") if name.startswith("s4") else
                ("close", "trade_date", "prices")
            )  # fmt: skip
            df[vcol] = df[vcol].astype(float)
            d = pd.to_datetime(df[dcol])
            df[d < CUT].to_csv(out / f"{stem}_train.csv.gz", index=False)
            df[d >= CUT].to_csv(out / f"{stem}_holdout.csv.gz", index=False)
        else:
            (HERE / f"{name}.json").write_text(
                df.to_json(orient="records", indent=1), encoding="utf-8"
            )
        path.write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
