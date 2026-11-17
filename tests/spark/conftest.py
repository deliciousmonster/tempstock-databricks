from __future__ import annotations

import json
import os
import time
from datetime import datetime

import pytest

# Collected timestamps come back naive in the driver's zone; pin it to UTC and compare naive.
os.environ["TZ"] = "UTC"
time.tzset()

pyspark = pytest.importorskip("pyspark")


@pytest.fixture(scope="session")
def spark():
    from pyspark.sql import SparkSession

    s = (
        SparkSession.builder.master("local[2]")
        .appName("weather-signal-tests")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    yield s
    s.stop()


@pytest.fixture(scope="session")
def metros(spark):
    import pandas as pd

    from tests.conftest import SEED

    m = pd.read_csv(SEED / "metros.csv", dtype={"cbsa_code": str})[["rank", "cbsa_code", "weight"]]
    return spark.createDataFrame(m)


def ts(*a: int) -> datetime:
    return datetime(*a)


def body(locations: list[dict]) -> str:
    return json.dumps(locations if len(locations) > 1 else locations[0])
