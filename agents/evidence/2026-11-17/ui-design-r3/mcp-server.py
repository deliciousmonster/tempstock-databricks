"""Throwaway local MCP server: tools return the integrity state computed at call time."""
import json, os, sys
from datetime import datetime, UTC
sys.path.insert(0, os.path.dirname(__file__))
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementParameterListItem as P, ExecuteStatementRequestOnWaitTimeout as T
from mcp.server.fastmcp import FastMCP
from rulemod import state

w = WorkspaceClient(profile="weather-signal")
mcp = FastMCP("weather-signal")
FN = "workspace.review_ui_r3_s"

def run(sql, params=()):
    r = w.statement_execution.execute_statement(warehouse_id="5614ef5d495acf76", statement=sql,
        parameters=list(params), wait_timeout="15s", on_wait_timeout=T.CANCEL)
    if r.status.state.value != "SUCCEEDED":
        return None, r.status.state.value
    cols = [c.name for c in r.manifest.schema.columns]
    return [dict(zip(cols, v)) for v in (r.result.data_array or [])], "SUCCEEDED"

def now():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")

@mcp.tool()
def status() -> str:
    """The guard inputs and when they were read."""
    rows, st = run(f"SELECT * FROM {FN}.fn_ui_status()")
    return json.dumps({"state": st, "rows": rows})

@mcp.tool()
def calls(target_date: str) -> str:
    """Every call for one date (YYYY-MM-DD), each with its integrity state at this moment."""
    g, st = run(f"SELECT * FROM {FN}.fn_ui_status()")
    rows, st2 = run(f"SELECT * FROM {FN}.fn_ui_calls(:t)", [P(name="t", value=target_date, type="DATE")])
    if g is None or rows is None:
        return json.dumps({"error": st if g is None else st2})
    t = now()
    for r in rows:
        r.update({k: g[0][k] for k in ("open_incident", "post_verified_as_of", "guarded_tables", "read_at")})
        r["open_incident"] = {"true": True, "false": False}.get(r["open_incident"])
        r["guarded_tables"] = int(r["guarded_tables"]) if r["guarded_tables"] else None
        r["integrity"] = state(r, t)
    return json.dumps({"computed_at": t, "rows": rows})

if __name__ == "__main__":
    mcp.run()
