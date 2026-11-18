CREATE OR REPLACE VIEW workspace.dev_gold.v_ui_backtest AS SELECT b.backtest_run_id, b.as_of, b.target_date, b.action, b.score, b.confidence, b.reasons,
       b.model_name, b.model_version, b.input_kind,
       CAST(get_json_object(b.features, '$.forecast_anomaly_c') AS DOUBLE) AS anomaly_c,
       CAST(get_json_object(b.features, '$.observed_date') AS DATE) AS observed_date,
       CAST(get_json_object(b.features, '$.model_coef') AS DOUBLE) AS model_coef,
       CAST(get_json_object(b.features, '$.model_threshold_c') AS DOUBLE) AS model_threshold_c,
       b.inputs_max_known_at, p.close AS cdw_close, b.created_at
FROM workspace.dev_gold.signal_backtest b
LEFT JOIN workspace.dev_silver.prices_daily p ON p.ticker = 'CDW' AND p.trade_date = b.target_date
