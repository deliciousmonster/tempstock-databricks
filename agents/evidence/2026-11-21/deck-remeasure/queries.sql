-- Read-only. Run by remeasure.py against warehouse 5614ef5d495acf76, profile weather-signal.
-- Each statement is headed by a `-- name:` line; its output lands in outputs.json under that name.

-- name: normals
-- Rows 6d, 25: the normals period dev now holds.
SELECT period, count(*) AS days, count_if(normal_c IS NULL) AS null_normals,
       min(n_years) AS min_years
FROM workspace.dev_signals.normals GROUP BY 1;

-- name: runs
-- Row 3: every backtest run on dev, its size and span.
SELECT backtest_run_id, count(*) AS n, cast(min(target_date) AS string) AS first,
       cast(max(target_date) AS string) AS last, cast(max(created_at) AS string) AS created,
       count_if(action IN ('buy', 'sell')) AS trades, count_if(input_kind = 'forecast') AS forecast,
       count_if(input_kind = 'observed') AS observed
FROM workspace.dev_signals.signal_backtest GROUP BY 1 ORDER BY created;

-- name: rows
-- Rows 3 to 6i: the newest run as the App reads it, with each observed input's lag and the hold reasons.
SELECT cast(v.target_date AS string) AS target_date, v.action, v.input_kind, v.close,
       datediff(v.target_date, v.observed_date) AS lag, cast(v.reasons AS string) AS reasons,
       v.pos, v.ret, v.pnl, v.gate_total, v.gate_p95, v.gate_pass, v.gate_n, v.gate_trades,
       v.backtest_run_id, v.model_version
FROM workspace.dev_app.v_ui_backtest v;

-- name: status
-- Row 6i: the gate as app.v_ui_status serves it.
SELECT gate_run_id, gate_pass, gate_total, gate_p95, gate_n, gate_trades,
       cast(latest_signal_as_of AS string) AS latest_signal_as_of,
       cast(latest_agent_as_of AS string) AS latest_agent_as_of, last_run_outcome
FROM workspace.dev_app.v_ui_status;

-- name: era5
-- Rows 51, 25: the temperature index's span and its missing days.
SELECT cast(min(date) AS string) AS first, cast(max(date) AS string) AS last,
       count(DISTINCT date) AS days,
       datediff(max(date), min(date)) + 1 - count(DISTINCT date) AS missing_days
FROM workspace.dev_signals.temp_index_daily;

-- name: calls
-- Rows 22, 41, 50c: the signal rows by reason, and what the agent has written.
SELECT 'signal' AS t, cast(max(as_of) AS string) AS newest, count(*) AS n,
       cast(collect_set(cast(reasons AS string)) AS string) AS detail
FROM workspace.dev_signals.signal
UNION ALL
SELECT 'recommendations', cast(max(as_of) AS string), count(*),
       cast(count_if(downgrade_reason IS NOT NULL) AS string)
FROM workspace.dev_signals.recommendations
UNION ALL
SELECT 'agent_runs', cast(max(started_at) AS string), count(*),
       cast(collect_set(outcome) AS string)
FROM workspace.dev_signals.agent_runs;
