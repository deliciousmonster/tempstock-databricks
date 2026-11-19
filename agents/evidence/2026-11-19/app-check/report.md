# Dev App browser check, 2026-11-19 ~07:20Z (Lead, Chrome)

Sign-in: owner authorized the App's OAuth consent (survey). First callback returned "Login error" 403; a second navigation signed in.
Console errors: none on any page.

- Outlook (outlook.jpg): renders. Source chips all ok; forecast_fill_check 3 violations of 14,700 (flagged red). All h0-h6 HOLD:
  model reason `stale_prices` (UI: "prices not available in time"); h6 `horizon_unavailable`. Trigger chart empty (all holds).
  Cause (warehouse): WMT 2026-11-18 close carries known_at 2026-11-19T21:00Z (history-file convention: next day 21:00), later
  than as_of, so the point-in-time view hides it and stock_ret_1d is NaN. SPY 11-18 landed live with known_at 05:55Z and is visible.
  Expected to clear after 21:00Z today; recheck then. UI label "no normal" on the model line needs a look.
- History (history.jpg): renders WMT close 1991-2026 and temperature anomaly with the 2008-2013 ERA5 gap blank (still fetching locally).
  "No measured result is recorded for backtest run h0:threshold_wf:1": backtest metrics not recorded.
- Agent runs (agent-runs.jpg): renders 4 rows, 3 guard_hold before the fix, 1 ok via databricks-gateway (92 s); matches v_ui_agent_runs.
