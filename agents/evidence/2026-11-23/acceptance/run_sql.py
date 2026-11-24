"""Read-only SELECTs on the dev warehouse for the Acceptance refresh; prints each statement's rows.

    python run_sql.py NAME [NAME ...]
"""

from __future__ import annotations

import json
import sys

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

WAREHOUSE = "5614ef5d495acf76"

STATEMENTS = {
    "normals": (
        "SELECT period, count(DISTINCT day_of_year) AS days, "
        "count(DISTINCT CASE WHEN normal_c IS NOT NULL THEN day_of_year END) AS valued "
        "FROM workspace.dev_signals.normals GROUP BY period"
    ),
    "status": (
        "SELECT DISTINCT gate_run_id, gate_pass, gate_total, gate_p95, gate_n, gate_trades "
        "FROM workspace.dev_app.v_ui_status"
    ),
    "intraday": (
        "SELECT ticker, count(*) AS bars, count(DISTINCT to_date(bar_start)) AS days, "
        "min(bar_start) AS first, max(bar_start) AS last FROM workspace.dev_daily.prices_intraday "
        "GROUP BY ticker"
    ),
    "agent_inputs_cols": (
        "SELECT count(*) AS columns, count_if(column_name LIKE 'est%') AS est_columns "
        "FROM workspace.information_schema.routine_columns "
        "WHERE specific_schema = 'dev_signals' AND specific_name = 'fn_agent_inputs'"
    ),
}


def run(w: WorkspaceClient, name: str) -> None:
    sql = STATEMENTS[name]
    r = w.statement_execution.execute_statement(statement=sql, warehouse_id=WAREHOUSE, wait_timeout="50s")
    state = r.status.state if r.status else None
    cols = [c.name for c in r.manifest.schema.columns] if r.manifest and r.manifest.schema else []
    rows = r.result.data_array if r.result and r.result.data_array else []
    print(json.dumps({"name": name, "statement_id": r.statement_id, "state": str(state), "sql": sql,
                      "columns": cols, "rows": rows,
                      "error": r.status.error.message if r.status and r.status.error else None}))
    if state != StatementState.SUCCEEDED:
        sys.exit(1)


if __name__ == "__main__":
    client = WorkspaceClient(profile="weather-signal")
    for n in sys.argv[1:]:
        run(client, n)
