"""The PreToolUse gate: the plan's 15 cases, and the hook's JSON contract on stdin and stdout."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / ".claude" / "hooks" / "sql_gate.py"
sys.path.insert(0, str(HOOK.parent))
import sql_gate  # noqa: E402

CASES = [
    ("SELECT * FROM workspace.gold.fn_ui_status()", True),
    ("WITH c AS (SELECT * FROM workspace.gold.v_ui_calls) SELECT * FROM c", True),
    ("select 1 -- trailing comment", True),
    ("CREATE TABLE workspace.default.x (a INT)", False),
    ("INSERT INTO workspace.default.x VALUES (1)", False),
    ("SELECT 1; DROP TABLE workspace.default.x", False),
    ("/* SELECT */ DELETE FROM workspace.default.x", False),
    ("SELECT 1 /* ; */; INSERT INTO workspace.default.x VALUES (1)", False),
    ("CREATE TABLE workspace.default.y AS SELECT 1", False),
    ("MERGE INTO t USING s ON t.a = s.a WHEN MATCHED THEN DELETE", False),
    ("GRANT SELECT ON TABLE t TO `x`", False),
    ("CALL system.foo()", False),
    ("OPTIMIZE workspace.default.x", False),
    ("SET spark.x = 1", False),
    ("", False),
]


@pytest.mark.parametrize(("sql", "ok"), CASES)
def test_case(sql, ok):
    assert (sql_gate.verdict(sql) is None) is ok


def run(event) -> str:
    r = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
    )
    return r.stdout


def test_a_write_is_denied_with_a_reason():
    out = json.loads(
        run(
            {
                "tool_name": "mcp__databricks-sql__execute_sql",
                "tool_input": {"query": "DROP TABLE t"},
            }
        )
    )
    h = out["hookSpecificOutput"]
    assert h["permissionDecision"] == "deny" and h["permissionDecisionReason"].startswith(
        "sql_gate: "
    )


def test_a_read_is_left_to_claude_codes_own_prompt():
    assert run({"tool_input": {"query": "SELECT * FROM workspace.gold.v_ui_status"}}) == ""


@pytest.mark.parametrize("event", [{}, {"tool_input": {"query": 1}}, {"tool_input": None}])
def test_a_malformed_event_is_denied(event):
    assert json.loads(run(event))["hookSpecificOutput"]["permissionDecision"] == "deny"
