-- research-1's reads of dev, 2026-11-23, warehouse 5614ef5d495acf76, profile weather-signal.
-- Read-only, run by run_sql.py; statements.json logs all 7 executions (budget 30).

-- s1_index_coverage (01f1e755-7d9d-1232-873a-0b16b42df0b0, 1 rows)
SELECT count(*) AS rows, min(date) AS first, max(date) AS last, count(DISTINCT date) AS days, sum(CASE WHEN index_c IS NULL THEN 1 ELSE 0 END) AS null_index FROM workspace.dev_signals.temp_index_daily;

-- s3_forecast6_coverage (01f1e755-850a-1e5d-8a5a-1ddcf5b96da4, 1 rows)
SELECT count(*) AS rows, min(target_date) AS first, max(target_date) AS last, sum(CASE WHEN index_c IS NULL THEN 1 ELSE 0 END) AS null_index, sum(CASE WHEN quarantined THEN 1 ELSE 0 END) AS quarantined, sum(CASE WHEN target_date BETWEEN DATE'2024-01-10' AND DATE'2024-01-23' THEN 1 ELSE 0 END) AS rows_in_gap FROM workspace.dev_signals.forecast_index WHERE lead_days = 6;

-- s4_prices_coverage (01f1e755-86b1-1938-991b-83be9398bbee, 3 rows)
SELECT ticker, count(*) AS rows, min(trade_date) AS first, max(trade_date) AS last, sum(CASE WHEN close IS NULL THEN 1 ELSE 0 END) AS null_close FROM workspace.dev_daily.prices_daily WHERE ticker IN ('WMT', 'SPY', 'XLP') GROUP BY ticker ORDER BY ticker;

-- s2_normals (01f1e755-8d65-1b57-8219-22ea95868862, 366 rows)
SELECT day_of_year, normal_c, n_years, period FROM workspace.dev_signals.normals;

-- s5_index_extract (01f1e755-8ed8-1f57-b575-b0bae703b93b, 24062 rows)
SELECT date, index_c FROM workspace.dev_signals.temp_index_daily;

-- s6_forecast6_extract (01f1e755-90a2-17bf-aab1-5ea925cb7510, 2044 rows)
SELECT target_date, index_c, quarantined, known_at FROM workspace.dev_signals.forecast_index WHERE lead_days = 6;

-- s7_prices_extract (01f1e755-91e3-161f-905e-83a0b18d3a59, 24572 rows)
SELECT ticker, trade_date, close FROM workspace.dev_daily.prices_daily WHERE ticker IN ('WMT', 'SPY', 'XLP');
