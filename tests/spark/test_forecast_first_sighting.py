"""Three hourly envelopes repeating values, in one batch in reverse order: one row per key, earliest fetch."""

from tests.conftest import fixture_json
from tests.spark.conftest import ts
from tests.spark.helpers import envelopes
from weather_signal import transform


def test_first_sighting_per_key(spark, metros):
    body = fixture_json("prevruns-1807.json")
    times = [ts(2026, 11, 17, h, 7) for h in (20, 19, 18)]
    env = envelopes(spark, [(f"e{i}", t, body) for i, t in enumerate(times)])
    landed = transform.landed_forecast(transform.forecast_points(env, metros), 30)
    kept = transform.first_sightings(landed)
    keys = kept.select(*transform.FORECAST_KEY)
    assert keys.count() == keys.distinct().count()
    assert landed.select(*transform.FORECAST_KEY).distinct().count() == kept.count()
    first = (
        landed.groupBy(*transform.FORECAST_KEY)
        .agg({"fetched_at": "min"})
        .withColumnRenamed("min(fetched_at)", "first")
    )
    j = kept.join(first, transform.FORECAST_KEY)
    assert j.where("fetched_at != first").count() == 0
    assert kept.where("fetched_at = timestamp'2026-11-17 18:07:00'").count() > 0
