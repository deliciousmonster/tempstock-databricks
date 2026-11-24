# Sourcing verify on dev (2026-11-24)

The rule (decisions.md, 2026-11-24): history comes only from data/, and any new data is fetched
inside the app. Checked against two bootstraps on dev, profile `weather-signal`, from the main
checkout. Times are MST. "Measured" is CLI or Files API output read today; "read" is code.

data/'s ends, from the bootstrap preflight's archive lines (measured): ERA5 2026-11-10,
Previous Runs 2026-11-19 (with data/'s own hole 2024-01-10..2024-01-23), Yahoo 2026-11-21.

## 1. The a11c4d8 bootstrap's catch-up (measured)

Ingest job `dev_weather-signal-ingest` (633479886294723), run 518137495566012, ONE_TIME,
`catch_up=true`, 09:52:32 to 10:04:28, SUCCESS. The report, from `get-run-output` of the ingest
task 785207410193553 (the job writes no report file; the report is this log line):

- ends: ERA5 2026-11-23, Previous Runs 2026-11-23, Yahoo WMT/SPY/XLP 2026-11-24.
- holes [], planned 0, landed 0, failed 0, deferred 0, left [], settling [], absent [].
- unavailable: Previous Runs 2024-01-10..2024-01-23, twice: the 2026-11-21 null mark, and
  "not in the data folder; history comes only from there, never fetched".
- The same run's steady Previous Runs hour got HTTP 429 (`fetch_failed`); Alpha Vantage
  `not_sent`.

No fetch span at all, so none starts at or before data/'s end. The catch-up fetched nothing
because the raw volume already ran past data/'s end on every source.

Floors under `/Volumes/workspace/dev_raw/ledger/catchup/floor/` (measured, Files API mtimes):
`open-meteo-era5` = 2026-11-23, written 10:01:13; `open-meteo-previous-runs` = 2026-11-23,
written 10:01:14. Both inside run 518137495566012, so this run created them. Each is at or
after data/'s end, so `catchup.holes` can fetch nothing at or before it.

For comparison, the 09:06 catch-up (run 26974732978200, the build before a11c4d8) planned the
2024-01-10..23 hole as a chunk and skipped it only because of the null mark.

## 2. The ced5ff2 bootstrap (measured)

`pgrep -f "weather-signal bootstrap"` found none. Main at ced5ff2, clean. Bootstrap started
10:12:14, exit 1 at 10:29:26. Phases: preflight, principals, bundle (deployed paused), secret,
seed, catchup, pipeline done; `setup` stopped on `databricks auth token --profile
weather-signal --force-refresh`: "the refresh token is invalid". A rerun at 10:29:57 stopped at
10:30:00 in `real_ctx` (Files.from_sdk) on the same error. Plain CLI calls still worked
afterwards on a cached access token. Why the refresh token went bad is not known; this session
was making CLI calls to the same profile while the bootstrap ran, and a concurrent refresh is
one guess, unverified.

Its catch-up: run 745280034823285, ONE_TIME, `catch_up=true`, 10:17:11 to 10:29:09, SUCCESS,
ingest task 521353334140971. Report: ends ERA5 2026-11-23, Previous Runs 2026-11-23, Yahoo all
2026-11-24; holes [], planned 0, landed 0, failed 0; unavailable as in run 1, the 2024-01 hole
"never fetched". Steady Previous Runs hour 429 again; Alpha Vantage `claim_exists`. No fetch
span. The floors were unchanged (put_if_absent).

State after (measured, 10:30): App `dev-weather-signal-ui` RUNNING, compute ACTIVE, deployment
SUCCEEDED (deployed 09:15:44, by the earlier bootstrap). Jobs score, ingest, train, ui-snapshot
are PAUSED: bundle deployed them paused and the `live` phase never ran. backtest has no
schedule. Dev has no hourly ingest until a bootstrap finishes.

## 3. The next scheduled hourly run, and the Mac

No scheduled ingest ran after the ced5ff2 deploy: the schedules are paused (above). The last
PERIODIC runs were 08:05 and earlier; none at 09:05 or 10:05. So "the next hourly run fetched
only within the app" is not yet measured.

What the raw volume shows instead (measured, Files API listing of 2026/11 under each source):
Previous Runs has one envelope per hour landed at :08 each hour from 11-21 to 11-24 09:10, and
ERA5 one per day at 20:08 (03:08 UTC, `ERA5_HOUR`), the ingest job's cadence. Their
`fetched_at` and host match a fetch from the job.

The Mac (read): `src/weather_signal/agent/` imports no ingest, transport or source module. Its
only HTTP is `evaluate.judge`, a POST to the workspace's `/ai-gateway/anthropic/v1/messages`.
Its subprocesses are the deadline watchdog, the evaluation's own `weather_signal.agent run`,
and `launchctl` in `launchd.py`. The installed LaunchAgent (measured, `plutil -p`) is
`dev.weather-signal.agent`, running `python -m weather_signal.agent run` at minute 40; it is the
only weather-signal LaunchAgent, and the crontab holds no weather-signal entry. The ":20
weather fallback" in `jobs/ingest.py:1` is a stale docstring; nothing on the Mac runs it.

## Residue in the raw volume

The volume's Yahoo ends of 2026-11-24 come from three full histories fetched from Yahoo at
2026-11-23 20:12 (fetched_at 03:12 UTC 11-24): WMT 1991-01-01..2026-11-24, SPY
1993-01-29..2026-11-24, XLP 1998-12-22..2026-11-24, landed by the 20:05 catch-up of a pre-fix
build (the sourcing audit's break 1). They are not data/'s files and stay in raw; a11c4d8 and
ced5ff2 do not remove them. `prices_daily` keeps first-seen closes, and data/'s envelopes
landed 11-21, so earlier closes still come from data/ (read, not measured).

ERA5 2026-11-11..2026-11-14 (fetched 11-21 19:00) and the steady hours are tails after data/'s
end, fetched in the job: inside the rule.

## Not done

- Bootstrap at ced5ff2 did not finish: setup, genie, app, appread, train, refresh, agent, live,
  gitfolder did not run. Needs `databricks auth login --profile weather-signal`, then a rerun.
- The next scheduled hourly run after the deploy has not happened; check it after the rerun.
