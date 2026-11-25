"""Envelope frames for the transforms, built from recorded payloads, and jobs' SQL run locally."""

from __future__ import annotations

import json
import re
from datetime import datetime

from pyspark.sql import DataFrame, SparkSession


def local(sql: str) -> str:
    """Dev's `workspace.dev_<schema>.<table>` names as temp views `<schema>__<table>`."""
    return re.sub(r"workspace\.dev_(\w+)\.(\w+)", r"\1__\2", sql)


class Local:
    """The job's SQL against temp views named `<schema>__<table>`."""

    def __init__(self, spark: SparkSession) -> None:
        self.spark = spark

    def sql(self, q: str) -> DataFrame:
        return self.spark.sql(local(q))


def envelopes(
    spark: SparkSession, items: list[tuple[str, datetime, object]], slot: str | None = None
) -> DataFrame:
    """One frame of envelopes; `slot` is the landing slot, a span `a..b` for a backfill chunk."""
    rows = [(p, t, json.dumps(b), slot) for p, t, b in items]
    return spark.createDataFrame(
        rows, "path string, fetched_at timestamp, body_text string, slot string"
    )
