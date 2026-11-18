"""PreToolUse gate for `execute_sql`: an allowlist, one plain read of the `v_ui_*` views and `fn_ui_*`.

Weaker than the reader's grants: it parses the model's text. It never allows on its own; an
allowed statement still meets Claude Code's prompt.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

UI_VIEW = re.compile(r"v_ui_\w+", re.IGNORECASE)
UI_FN = re.compile(r"fn_ui_\w+", re.IGNORECASE)
GOLD = re.compile(r"(\w+_)?gold", re.IGNORECASE)


def verdict(sql: str) -> str | None:
    """None when the statement may run; otherwise why not. Anything unparsed or unlisted denies."""
    try:
        import sqlglot
        from sqlglot import exp
    except ImportError:
        return "sqlglot is not installed, so nothing can be checked"
    try:
        trees = [t for t in sqlglot.parse(sql, read="databricks") if t is not None]
    except Exception as err:  # noqa: BLE001 - a parser gap must deny, never allow
        return f"unparsable as Databricks SQL ({type(err).__name__})"
    if len(trees) != 1:
        return "only one statement may run"
    tree = trees[0]
    while isinstance(tree, exp.Subquery):
        tree = tree.this
    if not isinstance(tree, exp.Select | exp.Union | exp.Intersect | exp.Except):
        return "only a SELECT, WITH ... SELECT or set operation may run"
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    return next((why for node in tree.walk() if (why := _node(node, ctes))), None)


def _node(node: Any, ctes: set[str]) -> str | None:
    """Why one node of a read may not run, or None."""
    from sqlglot import exp

    denied = (exp.Into, exp.QueryTransform, exp.Command, exp.Insert, exp.Update, exp.Delete)
    denied += (exp.Merge, exp.Create, exp.Drop, exp.Alter, exp.TruncateTable)
    if isinstance(node, denied):
        return f"{type(node).__name__} is not a read"
    if isinstance(node, exp.Anonymous) and not UI_FN.fullmatch(node.name):
        return f"function {node.name} is not one of fn_ui_*"
    if not isinstance(node, exp.Table):
        return None
    if node.db and not GOLD.fullmatch(node.db):
        return f"schema {node.db} is not gold"
    name = node.name.lower()
    if isinstance(node.this, exp.Identifier) and not (
        UI_VIEW.fullmatch(name) or (name in ctes and not node.db)
    ):
        return f"{node.name} is not one of v_ui_*"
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
