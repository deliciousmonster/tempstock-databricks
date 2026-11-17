"""The temperature index and the forecast index drop any day missing a metro."""

from datetime import date

from weather_signal import transform


def test_index_drops_partial_days(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 1), 10.0) for c in codes] + [
        (c, date(2026, 11, 2), 10.0) for c in codes[:49]
    ]
    obs = spark.createDataFrame(rows, "cbsa_code string, date date, t_mean double")
    out = transform.temp_index_daily(obs, metros).collect()
    assert [r["date"] for r in out] == [date(2026, 11, 1)] and abs(out[0]["index_c"] - 10.0) < 1e-9


def test_forecast_index_drops_partial_days_and_subtracts_normals(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 20), 3, 12.0, None) for c in codes]
    rows += [(c, date(2026, 11, 21), 3, 12.0, None) for c in codes[1:]]
    daily = spark.createDataFrame(
        rows, "cbsa_code string, target_date date, lead_days int, temp_c double, known_at timestamp"
    )
    norms = spark.createDataFrame([(324, 10.0), (325, 10.0)], "day_of_year int, normal_c double")
    out = transform.forecast_index(daily, metros, norms).collect()
    assert len(out) == 1 and abs(out[0]["anomaly_c"] - 2.0) < 1e-9
