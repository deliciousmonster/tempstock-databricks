"""The App's backtest read and `v_ui_backtest` agree: every column it selects is one the view
has, and it selects `ret`, close t+1 to close t+2, which the hit rate scores (owner, 2026-11-25)."""

from __future__ import annotations

import importlib.util
import re

from tests.unit.ui.test_integrity import ROOT
from weather_signal.catalog.ddl import backtest_view
from weather_signal.config import Names

_spec = importlib.util.spec_from_file_location("ws_queries", ROOT / "app/ws_ui/queries.py")
assert _spec and _spec.loader
queries = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(queries)


def _view_columns() -> set[str]:
    sql = backtest_view(Names("workspace", "dev_"))
    head = sql[sql.index("SELECT") + 6 : sql.index("FROM")]
    # A column is either its alias after AS or the bare name after the table's `b.`/`p.`.
    out = set()
    for part in re.split(r",\s*(?![^()]*\))", head):
        m = re.search(r"\bAS\s+(\w+)\s*$", part.strip()) or re.search(r"(\w+)\s*$", part.strip())
        out.add(m.group(1))
    return out


def _query_columns() -> list[str]:
    sql = queries.SQL["backtest"]
    head = sql[sql.index("SELECT") + 6 : sql.index("FROM")]
    return [c.strip() for c in head.split(",")]


def test_the_view_carries_ret():
    assert {"ret", "pos", "close", "action", "input_kind"} <= _view_columns()


def test_the_app_selects_ret_and_only_view_columns():
    cols = _query_columns()
    assert "ret" in cols
    assert set(cols) <= _view_columns()
