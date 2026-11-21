"""Read-only. Runs each statement in queries.sql once and saves the rows to outputs.json."""

import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
WAREHOUSE = "5614ef5d495acf76"


def api(*args: str) -> dict:
    out = subprocess.run(
        ["databricks", "--profile", "weather-signal", "api", *args],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def run(sql: str) -> dict:
    body = {"warehouse_id": WAREHOUSE, "wait_timeout": "50s", "statement": sql,
            "format": "JSON_ARRAY", "disposition": "INLINE"}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(body, f)
    d = api("post", "/api/2.0/sql/statements", "--json", f"@{f.name}")
    if d["status"]["state"] != "SUCCEEDED":
        return {"error": d["status"]}
    cols = [c["name"] for c in d["manifest"]["schema"]["columns"]]
    rows = list(d["result"].get("data_array") or [])
    link = d["result"].get("next_chunk_internal_link")
    while link:  # chunk fetches are GETs on the same statement, not new statements
        c = api("get", link)
        rows += c.get("data_array") or []
        link = c.get("next_chunk_internal_link")
    return {"statement_id": d["statement_id"], "columns": cols, "rows": rows}


def main() -> None:
    text = (HERE / "queries.sql").read_text(encoding="utf-8")
    only = set(sys.argv[1:])
    out = json.loads((HERE / "outputs.json").read_text()) if (HERE / "outputs.json").exists() else {}
    for name, sql in re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name: |\Z)", text, re.S):
        if only and name not in only:
            continue
        out[name] = run(sql.strip().rstrip(";"))
        print(name, out[name].get("error") or len(out[name]["rows"]), file=sys.stderr)
    (HERE / "outputs.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
