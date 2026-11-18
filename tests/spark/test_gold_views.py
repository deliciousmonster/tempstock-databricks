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


def test_forecast_index_drops_days_under_the_metro_minimum_and_subtracts_normals(spark, metros):
    codes = [r["cbsa_code"] for r in metros.collect()]
    rows = [(c, date(2026, 11, 20), 3, 12.0, None) for c in codes]
    rows += [(c, date(2026, 11, 21), 3, 12.0, None) for c in codes[6:]]
    daily = spark.createDataFrame(
        rows, "cbsa_code string, target_date date, lead_days int, temp_c double, known_at timestamp"
    )
    norms = spark.createDataFrame([(324, 10.0), (325, 10.0)], "day_of_year int, normal_c double")
    none = spark.createDataFrame(
        [], "cbsa_code string, target_date date, lead_days int, known_at timestamp"
    )
    out = transform.forecast_index(daily, metros, norms, none).collect()
    assert len(out) == 1 and abs(out[0]["anomaly_c"] - 2.0) < 1e-9


def test_normals_count_the_years_present_and_leave_thin_days_null(spark):
    rows = [(date(y, 1, 15), 1.0) for y in [*range(1991, 2008), *range(2014, 2021)]]
    rows += [(date(y, 1, 16), 5.0) for y in range(2013, 2021)]
    df = spark.createDataFrame(rows, "date date, index_c double")
    got = {r["day_of_year"]: r for r in transform.normals(df).collect()}
    assert (got[15]["n_years"], got[15]["normal_c"]) == (24, 1.0)
    assert got[16]["n_years"] == 8 and got[16]["normal_c"] is None
