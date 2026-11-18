# ui-backtest: History from 2013-06-27 with the walk-forward backtest

Owner's ruling 2026-11-18, "Backtest, full range". Commits on `ui`: e430a4d (route, view columns,
chart, caption), 610e551 (lines join across a weekend, break across more than a week).

- `dev-history-full.png`, `dev-history-2020.png`, `dev-outlook.png`: the dev App at 610e551 through
  the local auth proxy, headless Chrome. The 2020 view is `setScale` to 2020-01-01..2020-12-31.
  `dev-history-*.html` hold the DOM and the probe; `probe-summary.txt` reads it: x from 2013-06-27
  to 2026-11-17, year ticks at full range and month ticks in 2020; 4,882 anomaly points, 3,369
  closes, 1,591 backtest buys and 806 sells at size 5 against size 10 for live calls; 0 live-call
  dots (dev's horizon-0 calls are holds).
- `api-backtest-summary.txt`: /api/backtest on dev, 3,369 rows of h0:threshold_wf:1 and 4,890 index
  rows; the first, uncached read took 10 s.
- `view-ddl.sql`: CREATE OR REPLACE VIEW workspace.dev_gold.v_ui_backtest with model_coef and
  model_threshold_c, run on warehouse 5614ef5d495acf76. It dropped the App principal's SELECT;
  re-granted the same SELECT, `view-grants-before.json` and `view-grants-after.json` are identical.
  `view-fit-by-year.txt`: the fit per year from the view (2013 coef 0, no fit yet).
- `fails-on-1c0499d.log` (12 failed), `fails-on-e430a4d.log` (1 failed), `gates.log` (pass vs
  foundation-r2), `deploy-app.log`.
