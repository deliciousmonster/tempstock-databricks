# dev health check, 2026-11-29 3:29 to 3:50 pm MST

Read-only. Nothing deployed, restarted, run or granted. The Serverless Starter Warehouse was
STOPPED and the SQL reads below woke it; verify also used Databricks Connect (serverless). The
owner's email is replaced by `<owner-email>` in the logs kept here. All times MST unless a raw
file says otherwise.

## 1. App (measured)

- `app-get.json`: compute ACTIVE ("App compute is running"), app RUNNING; active deployment
  01f1ec35... SUCCEEDED, deployed 1:43 pm.
- `url-probe.txt`: `/` answers 302 to the workspace OAuth login (expected without a browser
  session); `/healthz` 200. The front door answers `/healthz` itself, so this only shows the
  route is up.
- `app-logs.txt` (last 200 lines): the 1:43 pm redeploy shut the old process down, then
  `Application startup complete` at 1:43:22 pm; owner requests served 200 at 1:45, 3:16 and
  3:29 pm (`/api/history`, `/api/outlook`, `/api/sources`). `Security scan failed: scanner run
  failed` at 1:43:23 pm is a Databricks build-side line; the deployment still reported
  successful. `/snapshot.js` and `/favicon.ico` 404 on every page load.

## 2. Jobs (measured, `jobs-list.json`, `runs-<job_id>.json`)

| job | schedule | last run (MST) | result |
|---|---|---|---|
| dev_weather-signal-ingest | UNPAUSED, :05 hourly | 3:05 pm to 3:09 pm | SUCCESS |
| dev_weather-signal-ui-snapshot | UNPAUSED, :15 hourly | 3:15 pm to 3:19 pm | SUCCESS |
| dev_weather-signal-score | UNPAUSED, :30 hourly | 3:30 pm, RUNNING at read; 2:30 to 2:44 pm SUCCESS | see below |
| dev_weather-signal-train | UNPAUSED, `0 45 23 2-9 1 ?` UTC (Jan 2-9 only) | 11-25 10:20 am, one-time | SUCCESS |

dev_weather-signal-backtest is unscheduled (last run 11-25 10:13 am, SUCCESS). No non-success
result in the last 25 runs of any job. Every hourly job has no run between 11:15 am 11-28 and
12:05 pm 11-29: the workspace stall already in journal/2026-11-29.md, not new.

## 3. Hourly agent (measured)

- `launchctl-print.txt`: `dev.weather-signal.agent` loaded, program `.venv-connect/bin/python
  -m weather_signal.agent run`, at minute 40. `runs = 0`, `last exit code = (never exited)`, so
  it was loaded again after the 2:40 pm hour (the relay-agent notes recorded exit 0 for that
  hour); the plist's mtime is 2:25:30 pm. Not a fault, but launchd holds no exit code to read.
- `plist-summary.txt`: env holds WEATHER_SIGNAL_PROFILE and CREW_DATABRICKS_PROFILE (values
  not printed here; verify's `launch agent` check passed on profile `weather-signal-agent`).
- `sql-agent-runs.tsv`: last row as_of 2:30 pm (21:30Z), started 2:40:05 pm, finished
  2:46:47 pm, outcome ok, route databricks-gateway, writer 1d4f74a4 (weather-signal-agent's
  application id), 7 rows. The 1:40 pm hour was ok too. Earlier today: 12:40 pm `crashed` (no
  finish), 11:43 am `connect_failed` (DENY_NEW_AND_EXISTING_RESOURCES, the stall).
- `sql-recommendations.tsv`: 7 recommendations for as_of 2:30 pm, all hold (`no_champion`, and
  `horizon_unavailable` at 6 days), matching `signal`.
- `sql-signal.tsv`: signal rows for as_of 12:30, 1:30 and 2:30 pm, 7 each; 2:30 pm scored at
  2:43:47 pm.
- `sql-gateway-usage.tsv`: `system.ai_gateway.usage` from noon. 12:46 and 1:46 pm hours relayed as
  USER (the owner, before the change); 2:25 pm (the direct proof) and 2:45 to 2:46 pm as
  SERVICE_PRINCIPAL 1d4f74a4, weather-signal-agent, 4 calls, all 200. 1:16 to 1:17 pm calls are
  from 3a05c6c9, weather-signal-reader (the MCP reader), not the hourly agent.
- `agent-log-tail.txt`: the 2:40 pm hour loads only the `weather-signal-agent` profile and logs
  `connected route=databricks-gateway` and `app check: ... compute ACTIVE, deployed`. The 1:40 pm
  hour also loaded the owner's `weather-signal` profile at connect. `tracing off for this run:
  TimeoutError` at 2:45 pm, already listed as open in relay-agent/notes.md.
- 3:40 pm hour: see the section at the end.

## 4. Data freshness (measured)

`sql-raw-latest.tsv` (raw_envelopes since 11-24), `sql-prices-latest.tsv`, `sql-weather-latest.tsv`,
`sql-ui-sources.tsv`:

- Forecast (open-meteo-previous-runs): last fetched 2:08 pm today; forecast_hourly to 2 pm.
- Observed weather (open-meteo-era5): last fetched 11-27 8:08 pm; weather_observed_daily ends
  2026-11-22, 50 metros. The daily ERA5 fetch lands around 8 pm, so the 11-28 one fell in the
  stall; the next is expected tonight about 8:05 pm (expected from the pattern, not verified).
  `temp_index_daily` freshness also reads 11-22.
- WMT: Alpha Vantage last fetched 2:08 pm today (85 envelopes since 11-24); prices_daily ends
  trade date 11-27, known 11-27 5:12 pm.
- SPY: Alpha Vantage last 11-27 3:13 pm, Yahoo 11-27 8:12 pm; prices_daily ends 11-27.
- XLP: Alpha Vantage last 11-27 4:12 pm, Yahoo 11-27 8:12 pm; prices_daily ends 11-27.
- Yahoo intraday (WMT, display only): last 11-27 11:08 am.

11-27 was the last session (Friday); 11-28 and 11-29 are a weekend, so the prices are current.
Pipeline last update 2:40 pm, COMPLETED; expectations: prices_daily 2 bad of 24584,
forecast_fill_check 18 of 78050, forecast_fill_quarantine 1 (the known 2024-01 gap, read, not
traced here).

## 5. Verify (measured)

`proof verify` is read-only (reads tables, jobs, the App, its log, the plist and launchctl; writes
only verify.md and verify.json under `--out`). It needs a bootstrap record, so proof-5's
`bootstrap.json` and `bootstrap.log` were copied into `verify/` and the run pointed there, which
leaves proof-5's own verify.md untouched. Run 3:32 to 3:34 pm with `--wait-min 5`; exit 1.

Result: 36 of 38 (`verify/verify.md`, `verify/verify.json`, `verify/verify-stdout.log`). Both
failures are the checker, not dev:

- `bootstrap phases`: "exit 0; no line for reader, readercheck". The `reader` and `readercheck`
  phases were added after proof-5's bootstrap ran, so its 11-24 log can't hold them.
- `app serving`: "deployment 01f1ec35... shut down (20:43:19Z)". `app_log_check`
  (src/weather_signal/deploy/proof_checks.py) counts every `Application shutdown` after the
  `Starting deployment` line, and in a redeploy the old process logs its shutdown after that
  line and before the new `Application startup complete` (1:43:19 vs 1:43:22 pm). The App was
  serving 200s after it. A check bug: the shutdown should count only after the last startup.

Every other check passed: the tables' counts, normals, jobs once each and UNPAUSED, App
RUNNING/ACTIVE/SUCCEEDED, the agent profile signs in as weather-signal-agent, the LaunchAgent,
the first scheduled score run, the dashboard, forecast, today's calls and the App's
`/api/outlook`.

## 3:40 pm hour (measured, read 3:48 to 3:50 pm)

- `launchctl-print-after.txt`: runs 1, last exit code 0.
- `agent-log-1540.txt`: `connected route=databricks-gateway` at 3:47:05 pm, app check ACTIVE at
  3:48:13 pm; no load of the owner's `weather-signal` profile in the hour (0 lines).
- `sql-agent-runs-1540.tsv`: as_of 3:30 pm, started 3:40:03, finished 3:48:05 pm, outcome ok, no
  fallback, writer 1d4f74a4 (weather-signal-agent), 7 rows. `sql-recs-1540.tsv`: 7
  recommendations, last written 3:47:56 pm. signal for as_of 3:30 pm: 7 rows, scored 3:45:22 pm.
- `sql-gateway-usage-1540.tsv`: no rows yet for the hour. `system.ai_gateway.usage` lags (the
  2:45 pm calls were read at 3:20 pm), so the relay identity for this hour is unconfirmed by the
  usage table; the profile evidence and the 2:45 pm SERVICE_PRINCIPAL rows are what support it.

## Verdict

Healthy. No dev fault found; two verify failures are checker artifacts (section 5); ERA5
observed weather ends 11-22 because the 11-28 daily fetch fell in the stall.
