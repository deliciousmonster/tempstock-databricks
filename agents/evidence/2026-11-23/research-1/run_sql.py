"""Read-only SELECTs on the dev warehouse for research-1; one log line per statement.

    python run_sql.py [STATEMENT | STATEMENT=STATEMENT_ID ...]
Coverage results land beside this file as JSON; extracts land in data/ as gitignored .csv.gz.
Adapted from agents/evidence/2026-11-21/metro-study/run_sql.py.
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
HERE = Path(__file__).resolve().parent
S, D = "workspace.dev_signals", "workspace.dev_daily"

STATEMENTS = {
    "s1_index_coverage": (
        f"SELECT count(*) AS rows, min(date) AS first, max(date) AS last, "
        f"count(DISTINCT date) AS days, sum(CASE WHEN index_c IS NULL THEN 1 ELSE 0 END) AS null_index "
        f"FROM {S}.temp_index_daily"
    ),
    "s2_normals": f"SELECT day_of_year, normal_c, n_years, period FROM {S}.normals",
    "s3_forecast6_coverage": (
        "SELECT count(*) AS rows, min(target_date) AS first, max(target_date) AS last, "
        "sum(CASE WHEN index_c IS NULL THEN 1 ELSE 0 END) AS null_index, "
        "sum(CASE WHEN quarantined THEN 1 ELSE 0 END) AS quarantined, "
        "sum(CASE WHEN target_date BETWEEN DATE'2024-01-10' AND DATE'2024-01-23' THEN 1 ELSE 0 END) "
        f"AS rows_in_gap FROM {S}.forecast_index WHERE lead_days = 6"
    ),
    "s4_prices_coverage": (
        "SELECT ticker, count(*) AS rows, min(trade_date) AS first, max(trade_date) AS last, "
        "sum(CASE WHEN close IS NULL THEN 1 ELSE 0 END) AS null_close "
        f"FROM {D}.prices_daily WHERE ticker IN ('WMT', 'SPY', 'XLP') GROUP BY ticker ORDER BY ticker"
    ),
    "s5_index_extract": f"SELECT date, index_c FROM {S}.temp_index_daily",
    "s6_forecast6_extract": (
        f"SELECT target_date, index_c, quarantined, known_at FROM {S}.forecast_index "
        "WHERE lead_days = 6"
    ),
    "s7_prices_extract": (
        f"SELECT ticker, trade_date, close FROM {D}.prices_daily "
        "WHERE ticker IN ('WMT', 'SPY', 'XLP')"
    ),
}
EXTRACTS = {"s2_normals", "s5_index_extract", "s6_forecast6_extract", "s7_prices_extract"}


def execute(w: WorkspaceClient, sql: str) -> str:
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
    r = w.statement_execution.get_statement(sid)
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        r = w.statement_execution.get_statement(sid)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"{sid}: {r.status.state} {r.status.error}")
    cols = [c.name for c in r.manifest.schema.columns]
    frames, index = [], 0 if r.manifest.total_chunk_count else None
    while index is not None:
        first = index == 0  # only chunk 0 carries the CSV header row
        body, index = _download(w, sid, index)
        if body.strip():
            frames.append(
                pd.read_csv(io.BytesIO(body), header=0 if first else None, names=cols, dtype=str)
            )
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    if len(df) != r.manifest.total_row_count:
        raise RuntimeError(f"{sid}: read {len(df)} rows, manifest says {r.manifest.total_row_count}")
    return df


def main(only: list[str]) -> None:
    w = WorkspaceClient(profile="weather-signal")
    path = HERE / "statements.json"
    log = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    given = dict(a.split("=", 1) if "=" in a else (a, "") for a in only)
    for name, sql in STATEMENTS.items():
        if given and name not in given:
            continue
        t0 = time.time()
        sid = given.get(name) or execute(w, sql)
        try:
            df = fetch(w, sid)
        except RuntimeError as err:
            log.append({"n": len(log) + 1, "name": name, "ok": False, "statement_id": sid,
                        "error": str(err)[:300], "sql": sql})  # fmt: skip
            path.write_text(json.dumps(log, indent=1), encoding="utf-8")
            raise
        log.append({"n": len(log) + 1, "name": name, "ok": True, "statement_id": sid,
                    "reread": bool(given.get(name)), "rows": len(df),
                    "seconds": round(time.time() - t0, 1), "sql": sql})  # fmt: skip
        print(json.dumps(log[-1]), flush=True)
        if name in EXTRACTS:
            df.to_csv(HERE / "data" / f"{name}.csv.gz", index=False)
        if name not in EXTRACTS or name == "s2_normals":
            (HERE / f"{name}.json").write_text(
                df.to_json(orient="records", indent=1), encoding="utf-8"
            )
        path.write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
