# Should-fix deploy on dev, 2026-11-25

Main at `dc0e7d5`, profile `weather-signal`, target dev only. Times are MST (UTC-7); the files carry UTC.
The workspace user is written `<user>` in every log here.

## What ran, in order

1. 9:39 am. `databricks bundle plan`, then `bundle deploy`, with bootstrap's own vars (`schema_prefix=dev_`,
   `app_prefix=dev-`, `warehouse_id=5614ef5d495acf76`, `catalog=workspace`, `schedule_pause=UNPAUSED`,
   `wheel_tag=6e6718ca0c0e` from `wheel.tag`). Plan: 6 updates (5 jobs and the pipeline, the wheel path), 0
   adds, 0 deletes. Deploy exit 0; the plan after it was empty. `deploy.log`.
2. 9:40 am. `bundle run weather_signal` refused: an ingest-triggered update (started 9:34 am, on the old
   code) was active. It completed at 9:42; the update I started then ran 9:42 to 9:44, exit 0. `normals`
   and `forecast_index` recomputed. `pipeline.log`.
3. Normals measured before bootstrap: `month, day` columns, 366 rows, 366 distinct calendar days, 366
   valued, period `1961-1990`, `n_years` 30. Feb 29 7.280438 equals the mean of Feb 28 (7.276153) and
   Mar 1 (7.284724), difference 0.0. `normals.txt`; again in `outputs.json` (`normals`, `feb29`).
4. Before bootstrap I read `@champion`'s tags the way the train phase does: none, the newest version
   recorded `gate_pass=false`, `fit=threshold_wf v2`, so bootstrap would count train done and could
   not promote. The stored gate then: -4.4550 against p95 -1.9092, n 9,032, trades 4,878.
5. 9:45 to 10:12 am. `weather-signal bootstrap --profile weather-signal --target dev --seed-from
   ~/Developer/tempstock/data`, exit 0, no other profile calls while it ran. `bootstrap.log`. Phases:
   principals created `weather-signal-reader`; bundle, secret, seed done; catchup ran; pipeline done;
   setup ran; genie done; app redeployed (app/ differed from the stamp); appread, train, refresh done;
   reader ran (grants added, a secret created into the login keychain); agent done; live ran after
   `bundle: update resources.schemas.app.grants`; gitfolder done. `bootstrap.json` is written by hand
   from the shell's timestamps, so the proof verify could read it; it was not a `proof run`.
6. 10:13 to 10:19 am. `bundle run backtest`, SUCCESS: 9,034 rows, gate -2.4373 against p95 -1.4060,
   fails, n 9,032, trades 4,188. `backtest-run.txt`. The gate failed, so train could not promote.
7. 10:20 to 10:26 am. `bundle run train`, SUCCESS: version 2 of `workspace.dev_signals.stock_signal`,
   refit 2026-01-02T21:30Z, "no champion: the gate failed". `train-run.log`.
8. `remeasure.py` ran `queries.sql` (read-only) into `outputs.json`; `analyze.py` gave `analysis.txt`
   and `next_close.py` gave `next_close.txt`, both local.

## Reader: the probes did not give the expected results

Both ran as `weather-signal-reader` through `python -m weather_signal.deploy.reader sql` (`reader-probes.txt`):

- `CREATE TABLE workspace.dev_app.reader_write_probe AS SELECT 1 AS x`: FAILED, `INSUFFICIENT_PERMISSIONS`,
  "does not have USE SCHEMA on Schema 'workspace.dev_app'". Refused, but by the missing USE SCHEMA
  rather than a missing CREATE TABLE, and not the `PERMISSION_DENIED` asked for.
- `SELECT count(*) FROM workspace.dev_app.v_ui_outlook`: FAILED, the same message. Expected SUCCEEDED.
- The `workspace.default` probe was not run.

Cause, measured: `grants get schema workspace.dev_app` after bootstrap lists the runner, the agent and
the App's principal and no reader (`dev_app-grants-after.txt`); the reader holds SELECT on
`v_ui_outlook`. Cause, read: `dev_app`'s grants are bundle-managed (`app_grants` in
`resources/weather_signal_ui.app.yml`), and a deploy replaces every grant the list lacks. The reader
phase added USE_SCHEMA, the live phase after it saw `update resources.schemas.app.grants` and deployed,
and that removed it. Every bootstrap will repeat this, and so will any ordinary deploy. The reader
phase's check runs before live, so bootstrap exits 0. A fix (the reader in dev's `app_grants`, or the
reader phase after live) is a code change; not made in this lane. I did not grant anything by hand.

## Gate and backtest under the calendar-day key

| | day of year, dev 2026-11-24 | calendar day, dev 2026-11-25 | calendar day, offline estimate |
|---|---|---|---|
| sessions with a return | 9,032 (to 2026-11-20) | 9,032 (to 2026-11-24) | 9,030 |
| trades | 4,878 | 4,188 | 4,213 |
| net P&L | -4.4550 | -2.4373 | -2.6127 |
| shuffle p95 | -1.9092 | -1.4060 | -1.4193 |
| shuffle median | n/a here | -2.7935 (69 of 200 at or above) | n/a |
| gate | fails | fails | fails |
| App hit rate / always-buy | 50.00% / 50.23% (2026-11-21 rows) | 51.10% / 50.24% | 51.04% / 50.24% |
| shuffled band, share at or above | 48.1% to 50.7%, 0.20 | 48.14% to 50.93%, 0.0148 | 48.07% to 50.88%, 0.0149 |

The 2026-11-24 column's net, p95, n and trades are `v_ui_status` before this deploy. Its hit rate is
the 2026-11-21 remeasure (claims row 4), not rerun. The dev run lands where the offline walk said it
would. Net P&L is 2.0 better and still under p95 and under 0, so the gate fails under both keys. The
whole run's hit rate is now above the shuffled band's top (share 0.015); the gate pays costs and
fails, so that is not an edge. Forecast-input calls (1,005) hit 52.7% against always-buy 54.0%, inside
their band. Recomputing the gate with `gate.judge` over the served rows gives the stored -2.4373 and
-1.4060, and the stored `pnl` sums to -2.437303.

## App

- RUNNING, compute ACTIVE, active deployment SUCCEEDED (`state.txt`).
- `GET /api/backtest` with the profile's auth: 200, 9,034 rows, every row has a `ret` key, 9,032 a number.
  The newest two sessions have no return yet. `measured`: run `h0:threshold_wf:2`, 9,032 days, 4,188
  trades, hit rate 0.511, always-buy 0.5024, band 0.4814 to 0.5093, share 0.0148. `app-checks.txt`.
- Hit rate against the gate: `measured.n_days` 9,032 = `v_ui_status.gate_n` 9,032, and `measured.n_trades`
  4,188 = `gate_trades` 4,188.
- Caption: the served `/static/app.js` holds "close t+1 to close t+2" in `caption()`. That is read from the
  served code; the History page was not rendered in a browser.

## State

- Jobs: ingest, score, ui-snapshot and train UNPAUSED; backtest has no schedule. Plan empty after the
  backtest and train runs.
- Mac agent `dev.weather-signal.agent` loaded (`launchctl print` answers, last exit 0).
- Score's 10:30 am scheduled run after bootstrap: SUCCESS.

## Verify

`python -m weather_signal.deploy.proof verify --profile weather-signal --seed-from ~/Developer/tempstock/data
--out <this folder>` from the main checkout's `.venv-connect`, reading the hand-written `bootstrap.json`
and this run's `bootstrap.log`; no destroy. Result: FAIL, 36 of 38 checks pass, 10:15 to 11:20 am
by the clock it waited on (it polled for the 10:30 score run and the 11:15 snapshot). `verify.md`, `verify.json`.

Both fails come from checks written for a dev built from empty, not from dev's state:

- `app serving`: the log after "Starting deployment 01f1e8f2..." (10:07:11) holds the old process [144]
  shutting down in that same second, then process [214] at "Application startup complete" (10:07:15)
  with nothing after it. The check fails on any shutdown after the deployment's start line, and a
  from-empty proof has no old process to stop. Measured otherwise: the App served `/api/backtest` 200
  and the outlook check passed (HTTP 200, 7 calls, `v_ui_outlook` 7).
- `forecast for the current targets`: index rows for 6 of 6 targets, but the newest
  `open-meteo-previous-runs` envelope was fetched 8:08 am, before this bootstrap began (9:45). Forecast
  envelopes land every 3 to 4 hours (1:08, 4:08, 8:08 am in `raw_envelopes`); the check requires one
  since the bootstrap began, which a from-empty bootstrap's catch-up always fetches.

Neither check is changed in this lane.
