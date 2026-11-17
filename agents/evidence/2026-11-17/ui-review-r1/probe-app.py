import json, os, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState
w = WorkspaceClient()
def sql(s):
    r = w.statement_execution.execute_statement(warehouse_id=os.environ["WH"], statement=s, wait_timeout="30s")
    if r.status.state != StatementState.SUCCEEDED:
        return {"state": str(r.status.state), "err": r.status.error.message[:300] if r.status.error else None}
    return {"state": "OK", "rows": r.result.data_array}
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        out = {}
        if self.path.startswith("/q"):
            for k, s in {
              "view": "SELECT * FROM workspace.review_ui_r1_s.review_ui_r1_v",
              "base_guard_view": "SELECT * FROM workspace.dev_gold.v_guard_hold",
              "base_table": "SELECT count(*) FROM workspace.dev_ops.guard_state",
              "write": "CREATE TABLE workspace.review_ui_r1_s.review_ui_r1_t (a INT)",
              "write_view": "INSERT INTO workspace.review_ui_r1_s.review_ui_r1_v VALUES (1,1,1)",
              "show_schema": "SHOW TABLES IN workspace.review_ui_r1_s"}.items():
                try: out[k] = sql(s)
                except Exception as e: out[k] = {"exc": str(e)[:300]}
        if self.path.startswith("/f"):
            try:
                import io
                m = w.files.get_metadata("/Volumes/workspace/review_ui_r1_s/review_ui_r1_vol/snapshot.json")
                d = w.files.download("/Volumes/workspace/review_ui_r1_s/review_ui_r1_vol/snapshot.json").contents.read()
                out["file"] = {"len": len(d), "lm": m.last_modified, "cl": m.content_length}
            except Exception as e: out["file"] = {"exc": str(e)[:300]}
        if self.path.startswith("/env"):
            import sys
            out["env"] = {k: os.environ.get(k) for k in ("DATABRICKS_HOST","DATABRICKS_APP_NAME","DATABRICKS_WORKSPACE_ID","DATABRICKS_APP_URL")}
            out["py"] = sys.version
            out["has_secret_env"] = [k for k in os.environ if "SECRET" in k or "TOKEN" in k]
        out["email"] = self.headers.get("x-forwarded-email")
        b = json.dumps(out, default=str).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b)
HTTPServer(("0.0.0.0", int(os.environ.get("DATABRICKS_APP_PORT", "8000"))), H).serve_forever()
