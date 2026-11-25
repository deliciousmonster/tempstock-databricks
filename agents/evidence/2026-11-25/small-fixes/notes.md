# Small should-fixes, 2026-11-25

Branch from main 1319980. Approved in state/decisions.md ("Small items", 2026-11-25). Nothing was
deployed. "Measured" means a command ran and printed it; "read" means it was read in code or a file.
Times are MST unless a log line is quoted.

## 1. Proof record left pending by a bare bootstrap

Read: neither 5b01341 nor anything after it changed this. 5b01341 made `bootstrap.json` a started
record and changed the order of the set-aside renames; b5cf18f added `--fresh-ledger`. A bare
`weather-signal bootstrap` still writes nothing to `run.json`. It frees the pointer only through
`proof_record.release`, which needs `--ledger-from` set to the run's own archive. So proof-3's
`bootstrap_rc 1` stayed, and proof-4's refusal said only "began a destroy and has not finished".

I chose the refusal over closing the record. A bare bootstrap restores no archived ledger, and the
pointer exists because only that run's folder holds it. Closing the run would drop the one recovery
that brings the ledger back. The refusal (`proof._pending_refusal`) now names the run's last
`bootstrap_rc` from its run.json and says a bare `bootstrap` does not close the run, then gives the
`proof finish` command, as before. `proof_record.bootstrap_rc_in` reads the exit code.

Test: `tests/unit/deploy/test_proof_finish.py::test_a_new_run_after_a_bare_bootstrap_names_finish_and_says_bare_does_not_count`.

## 2. App check after a start

Measured in ~/Library/Logs/weather-signal/agent.log: WARNING at 2026-11-25T06:50:28Z and
13:50:15Z, "compute was STOPPED, start sent; ACTIVE but app_status UNAVAILABLE: App has status:
App has not been deployed yet ...". The next hour's checks, 07:49Z and 14:47Z, logged "compute
ACTIVE, deployed". `databricks apps get dev-weather-signal-ui` (profile weather-signal, read only,
16:2x Z) gave app_status RUNNING, compute ACTIVE, active deployment 01f1e8d7... SUCCEEDED, created
13:50:11Z, which is the restart's own deployment.

Change: after a start, `_verdict(..., started=True)` logs at INFO "start sent; ACTIVE; app_status
<state>, the App is coming up; checked again next hour" unless a deployment is FAILED. A FAILED
deployment still warns after a start. UNAVAILABLE or CRASHED still warns when no start was just
sent, so an App that stays down warns at the next hour's check.

Test: `tests/unit/agent/test_app_check.py::test_unavailable_just_after_a_start_logs_info_that_the_app_is_coming_up`
(UNAVAILABLE and CRASHED).

Both new tests ran against main's three source files, copied over the branch's, and failed 3 of 3.
They passed once the branch's files were back.

## 3. Alpha Vantage calls a day

Code (read): the ingest job runs hourly at :05 UTC (resources/ingest.job.yml). Each run makes one
Alpha Vantage slot (`hourly.alpha_vantage_slot` -> `av_ledger.run_slot`). A slot is a
create-if-absent claim file under `<raw>/ledger/alphavantage/<UTC day>/<HH>.json`, at most one call
per slot, slots 00..23. So the ceiling is 24 calls a UTC day against the free tier's 25. A slot
sends nothing when its claim already exists or the 24 h spacing refuses it. Catch-up makes no Alpha
Vantage call. The key comes from the job's secret scope (`alphavantage-api-key`), which bootstrap
fills from `~/.config/alphavantage/API_KEY`.

Ledger (measured, `databricks fs ls` and `fs cat` of the result files in
/Volumes/workspace/dev_raw/ledger/alphavantage, profile weather-signal):

- 2026-11-24 UTC: slots 20 (SPY, carried) and 23 (XLP), both landed: 2 calls (dev rebuilt that day).
- 2026-11-25 UTC, slots 00 to 16 as of 16:2x Z: 17 claims, 17 calls sent, 17 landed. Slot 00 SPY
  carried, 01 to 16 WMT. None was a rate note, invalid or not_sent.
- A full UTC day at this rate is 24 calls (expected from the code, not yet measured for one whole day).

Workato (read only, ~/Developer/tempstock/workato): it does call Alpha Vantage. Recipe
`ws_prices_av` (app/recipes/60_ws_prices_av.json), :07 hourly, one TIME_SERIES_DAILY call a job,
at most 24 a UTC day per folder (app/DESIGN.md "Prices"; wkcli/datachecks.py counts its jobs
against 25). Its connection `ws_alphavantage` reads the key file
`~/.config/alphavantage/API_KEY_WORKATO` (app/connections/ws_alphavantage.json). Its DESIGN calls it
"Workato's own key". weather-signal reads `~/.config/alphavantage/API_KEY`. Both files exist. By
path they're separate keys. Whether the two files hold the same key was not checked: the contents
were not read or compared. If they are separate, 24 + 24 calls a day fit, each on its own 25.

The 2026-11-25 ledger agrees: 17 of 17 calls landed with no rate note while Workato's recipe runs.
That rules out a shared key at 48 a day only if Workato's recipe was running all day, which I didn't
measure.

## 4. Findings closed

Appended " Closed: ..." to ten findings in state/findings.md, text otherwise unchanged (word diff:
no deletions):

| Finding | Closed by |
|---|---|
| agent lacks USE_SCHEMA on gold | e941aa0: the agent's grants in the bundle variables |
| CREATE OR REPLACE VIEW drops the App's SELECT | e941aa0: setup regrants each view; proof-5 verify: the App served the outlook |
| servicePrincipal.user for run_as | 80a4736; the grant itself measured at e34a63b |
| 1991-2007 rows outside the backfill plan | proof-5: rebuilt from data/ alone, normals 1961-1990 on 366 of 366 days |
| runner can't read the bundle wheel | 86e5443: CAN_VIEW at bundle level |
| App stopped, candidate hourly restart | 305df5e, 264c39e; unattended restarts 11:50 pm 11-24 and 6:50 am 11-25 MST, deployment SUCCEEDED |
| app_check counts a FAILED deployment as deployed | f6af2ea (de917d8 records the merge) |
| gitfolder misreads its own Git folder | af9bca1; proof-5 logged gitfolder: done |
| sourcing audit: catch-up preloads outside data/ | 69710d8, ced5ff2 (a11c4d8 records the merge); proof-5 fetched tails only |
| Yahoo full histories left in dev's raw volume | proof-5 rebuild from data/ |

The 2026-11-21 proof-record finding stays open until this branch merges.
