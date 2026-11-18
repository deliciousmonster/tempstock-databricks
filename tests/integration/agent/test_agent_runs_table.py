"""`dev.gold.agent_runs`: a second MERGE of a run id is a no-op; unknown outcomes and routes are refused; no UPDATE.

The CHECK legs fail on the foundation's table as it stands (foundation change 10).
"""

import uuid

import pytest

from tests.integration.conftest import sql_error
from weather_signal.agent.store import SparkStore


def test_merge_once(spark, n):
    store = SparkStore(spark, n)
    rid = f"it-{uuid.uuid4().hex}"
    row = {
        "run_id": rid,
        "as_of": "2014-01-01T00:30:00",
        "outcome": "ok",
        "route": "databricks-gateway",
        "rows_written": 7,
    }
    store.insert_run(row)
    store.insert_run({**row, "outcome": "crashed"})
    got = spark.sql(
        f"SELECT outcome FROM {n.table('gold', 'agent_runs')} WHERE run_id = :r", args={"r": rid}
    ).collect()
    assert [g["outcome"] for g in got] == ["ok"]


@pytest.mark.parametrize(("col", "value"), [("outcome", "exploded"), ("route", "gateway")])
def test_unknown_values_refused(spark, n, col, value):
    t = n.table("gold", "agent_runs")
    err = sql_error(
        spark, f"INSERT INTO {t} (run_id, {col}) VALUES ('it-{uuid.uuid4().hex}', '{value}')"
    )
    assert "CHECK" in err.upper() or "CONSTRAINT" in err.upper()


def test_update_refused(spark, n):
    assert "DELTA_CANNOT_MODIFY_APPEND_ONLY" in sql_error(
        spark, f"UPDATE {n.table('gold', 'agent_runs')} SET outcome = 'ok'"
    )
