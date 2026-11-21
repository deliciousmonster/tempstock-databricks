-- The WMT metro study's reads of dev, 2026-11-21, warehouse 5614ef5d495acf76, profile weather-signal.
-- Read-only. Run by run_sql.py; statements.json lists the six executions (s4 ran twice).

-- s1: the observed weather's span and completeness.
SELECT count(DISTINCT cbsa_code) AS metros, count(*) AS rows, min(date) AS first,
       max(date) AS last, count(DISTINCT date) AS days,
       sum(CASE WHEN t_mean IS NULL THEN 1 ELSE 0 END) AS null_t_mean,
       sum(CASE WHEN date < DATE'1991-01-01' THEN 1 ELSE 0 END) AS rows_before_1991
FROM workspace.dev_daily.weather_observed_daily;

-- s2: each ticker's span.
SELECT ticker, count(*) AS rows, min(trade_date) AS first, max(trade_date) AS last,
       sum(CASE WHEN close IS NULL THEN 1 ELSE 0 END) AS null_close
FROM workspace.dev_daily.prices_daily WHERE ticker IN ('WMT', 'SPY', 'XLP')
GROUP BY ticker ORDER BY ticker;

-- s3: the normals period dev holds (the study builds its own per-metro normals from the same
-- 1961-1990 rows; this checks the pipeline's window agrees).
SELECT period, count(DISTINCT day_of_year) AS days,
       count(DISTINCT CASE WHEN normal_c IS NOT NULL THEN day_of_year END) AS valued
FROM workspace.dev_signals.normals GROUP BY period;

-- s4: the weather extract (metro_study.extract's first SELECT).
SELECT cbsa_code, date, t_mean FROM workspace.dev_daily.weather_observed_daily;

-- s5: the price extract (metro_study.extract's second SELECT).
SELECT ticker, trade_date, close FROM workspace.dev_daily.prices_daily
WHERE ticker IN ('WMT', 'SPY', 'XLP');
