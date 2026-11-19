"""agent review r1 S1: setup creates `signals.recommendations_eval`, and run_eval checks that schema."""

import re
from pathlib import Path

from tests.unit.guard_world import N, world
from weather_signal import setup
from weather_signal.agent.merge import merge_sql

EVAL = N.table("signals", "recommendations_eval")
RUN_EVAL = Path(__file__).parents[2] / "evals/agent/run_eval.py"


def test_setup_creates_the_eval_table_with_every_column_the_eval_merge_inserts():
    cat = world()
    assert EVAL in cat.tables
    create = next(s for s in cat.log if s.startswith("CREATE TABLE") and EVAL in s)
    cols = {c.strip().split()[0] for c in create[create.index("(") + 1 :].split(", ")}
    q = merge_sql(EVAL, N.table("signals", "signal"), llm_route=True, eval_run=True)
    src = {"as_of", "target_date", "horizon_days", *re.findall(r"AS (\w+)", q)}
    assert src <= cols, src - cols


def test_the_eval_table_keeps_the_never_flip_check_and_a_rerun_adds_nothing():
    cat = world()
    assert cat.properties(EVAL)["delta.constraints.never_flip"] == (
        "action IN (signal_action, 'hold')"
    )
    v = cat.latest_version(EVAL)
    setup.run(cat, N)
    assert cat.latest_version(EVAL) == v


def test_run_eval_checks_the_signals_schema_not_gold():
    text = RUN_EVAL.read_text(encoding="utf-8")
    assert "'gold'" not in text and '"gold"' not in text and "dev_gold" not in text
    assert 'n.table("signals", "recommendations_eval")' in text
