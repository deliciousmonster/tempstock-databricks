"""The fill checks count; they never halt or drop (the dev update failed on one, 2026-11-18)."""

from tests.spark.pipeline_graph import load


def test_the_fill_expectations_are_counted_and_none_halts_the_pipeline(spark):
    tables = load()
    fill = {
        n: kind
        for t in ("forecast_fill_check", "forecast_fill_summary")
        for kind, n, _ in tables[t]
    }
    assert fill == {"lead_not_filled": "expect", "fill_one_metro": "expect"}
    for t in ("forecast_fill_quarantine", "forecast_quarantined_days", "forecast_daily"):
        assert tables[t] == []


def test_the_recorder_sees_the_halting_checks_the_pipeline_does_keep(spark):
    kinds = {n: kind for exps in load().values() for kind, n, _ in exps}
    assert kinds["split_guard"] == "expect_or_fail" and kinds["fifty"] == "expect_all_or_fail"
