"""PreToolUse gate for `execute_sql`: deny anything but one read-only statement (plan, U1 fallback).

Weaker than the reader's grants: it parses the model's text, so a SELECT calling a function with side
effects passes. It never allows; an allowed statement still meets Claude Code's own prompt.
"""

from __future__ import annotations

import json
import sys
from typing import Any

READ_ONLY = "one SELECT, WITH ... SELECT or set operation"


def verdict(sql: str) -> str | None:
    """None when the statement may run; otherwise why not. Any parse failure denies."""
    try:
        import sqlglot
        from sqlglot import exp
    except ImportError:
        return "sqlglot is not installed, so nothing can be checked"
    read = (exp.Select, exp.Union, exp.Intersect, exp.Except)
    write = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Merge,
        exp.Create,
        exp.Drop,
        exp.Alter,
        exp.Command,
        exp.TruncateTable,
    )
    try:
        trees = [t for t in sqlglot.parse(sql, read="databricks") if t is not None]
    except Exception as err:  # noqa: BLE001 - a parser gap must deny, never allow
        return f"unparsable as Databricks SQL ({type(err).__name__})"
    if len(trees) != 1 or not isinstance(trees[0], read):
        return f"only {READ_ONLY} may run"
    if any(isinstance(n, write) for n in trees[0].walk()):
        return "the statement contains a write"
    return None


def decide(event: dict[str, Any]) -> dict[str, Any] | None:
    sql = (event.get("tool_input") or {}).get("query")
    why = verdict(sql) if isinstance(sql, str) else "no query string"
    if why is None:
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"sql_gate: {why}",
        }
    }


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    out = decide(event)
    if out is not None:
        json.dump(out, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
