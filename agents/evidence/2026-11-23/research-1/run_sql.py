"""Read-only SELECTs on the dev warehouse for research-1; one log line per statement.

    python run_sql.py [STATEMENT | STATEMENT=STATEMENT_ID ...]
Coverage results land beside this file as JSON; extracts land in data/ as gitignored .csv.gz.
Adapted from agents/evidence/2026-11-21/metro-study/run_sql.py.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

from databricks.sdk import WorkspaceClient

HERE = Path(__file__).resolve().parent
# execute() and fetch() are the metro study's, loaded from its evidence file rather than copied.
_SPEC = importlib.util.spec_from_file_location(
    "metro_run_sql", HERE.parents[1] / "2026-11-21" / "metro-study" / "run_sql.py"
)
_m = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_m)
execute, fetch = _m.execute, _m.fetch
WAREHOUSE = _m.WAREHOUSE  # 5614ef5d495acf76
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


def _save(name: str, df) -> None:  # noqa: ANN001
    if name in EXTRACTS:
        df.to_csv(HERE / "data" / f"{name}.csv.gz", index=False)
    if name not in EXTRACTS or name == "s2_normals":
        (HERE / f"{name}.json").write_text(df.to_json(orient="records", indent=1), encoding="utf-8")


def main(only: list[str]) -> None:
    """`only` names statements to run, or `name=statement_id` to re-read one by id."""
    client = WorkspaceClient(profile="weather-signal")
    log_path = HERE / "statements.json"
    entries = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    ids = {k: v for k, _, v in (a.partition("=") for a in only)}
    for name in [n for n in STATEMENTS if not ids or n in ids]:
        sql, started = STATEMENTS[name], time.time()
        sid = ids.get(name) or execute(client, sql)
        entry = {"n": len(entries) + 1, "name": name, "statement_id": sid, "sql": sql}
        entries.append(entry)
        try:
            df = fetch(client, sid)
            entry |= {"ok": True, "reread": bool(ids.get(name)), "rows": len(df),
                      "seconds": round(time.time() - started, 1)}  # fmt: skip
            _save(name, df)
        except RuntimeError as err:
            entry |= {"ok": False, "error": str(err)[:300]}
            raise
        finally:
            log_path.write_text(json.dumps(entries, indent=1), encoding="utf-8")
            print(json.dumps(entry), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
