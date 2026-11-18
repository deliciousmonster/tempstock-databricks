"""The fill alert's thresholds as the pipeline and the `check` task evaluate them, on Spark rows."""

from datetime import UTC, datetime, timedelta

from tests.spark.pipeline_graph import load
from weather_signal import config, jobs


def test_fill_one_metro_passes_one_metro_and_fails_five(spark):
    cond = {n: c for _, n, c in load()["forecast_fill_summary"]}["fill_one_metro"]
    df = spark.createDataFrame([(1,), (4,), (5,), (50,)], "n_metros int")
    assert sorted(r["n_metros"] for r in df.where(cond).collect()) == [1, 4]


def test_the_check_task_reads_the_summary_spark_returns(spark, tmp_path):
    """`collect()` gives naive timestamps; `metrics` must not compare them with an aware now."""
    n = config.Names("spark_catalog", "t7_")
    silver = n.schema("silver")
    spark.sql(f"CREATE DATABASE IF NOT EXISTS {silver} LOCATION '{tmp_path}'")
    try:
        spark.sql(
            f"CREATE TABLE {silver}.prices_daily (ticker string, trade_date date, disagreements int)"
        )
        fresh = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=1)
        rows = [("p", 7, 50, 300, fresh), ("q", 3, 1, 6, fresh)]
        schema = "path string, lead_days int, n_metros int, hours int, fetched_at timestamp"
        spark.createDataFrame(rows, schema).write.saveAsTable(f"{silver}.forecast_fill_summary")
        found = jobs.metrics(spark, n, datetime.now(UTC).date())
        assert [(f.level, f.name) for f in found if f.name == "forecast_filled"] == [
            ("fail", "forecast_filled")
        ]
    finally:
        spark.sql(f"DROP DATABASE IF EXISTS {silver} CASCADE")
