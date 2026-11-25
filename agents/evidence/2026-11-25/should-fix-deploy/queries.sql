-- Read-only. Run by remeasure.py against warehouse 5614ef5d495acf76, profile weather-signal.
-- Each statement is headed by a `-- name:` line; its output lands in outputs.json under that name.

-- name: normals
-- Rows 6d, 25: the normals period and calendar days dev now holds.
SELECT period, count(*) AS days, count(DISTINCT month, day) AS calendar_days,
       count_if(normal_c IS NULL) AS null_normals, min(n_years) AS min_years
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

-- name: feb29
-- Row 6d: Feb 29's normal against the mean of Feb 28 and Mar 1.
SELECT n29.normal_c AS feb29, (n28.normal_c + m1.normal_c) / 2 AS neighbours_mean
FROM workspace.dev_signals.normals n29
JOIN workspace.dev_signals.normals n28 ON n28.month = 2 AND n28.day = 28
JOIN workspace.dev_signals.normals m1 ON m1.month = 3 AND m1.day = 1
WHERE n29.month = 2 AND n29.day = 29;
