# TASK-042: the 48 h soak count

Window: proof-4's verify at 2026-11-21 8:19:37 pm MST (`evidence/2026-11-21/proof-4/verify.md`) to
2026-11-23 8:19:37 pm MST, 48 h. The agent fires at :40 under launchd for the HH:30 `as_of`, so the
window holds 48 launches, `as_of` 11-21 8:30 pm to 11-23 7:30 pm MST. Counted 2026-11-23 8:26 to
8:30 pm MST, read only: profile `weather-signal`, warehouse 5614ef5d495acf76, 4 SELECTs, two
`apps` reads and five `jobs list-runs`. Times are MST; the raw files keep UTC.

## Files

- `q1-agent-runs.tsv`: every `dev_signals.agent_runs` row with `as_of` in the window.
- `q2-recommendations-hourly.tsv`, `q3-recommendations-totals.tsv`: `dev_signals.recommendations`
  rows written in the window, by `as_of` and status, joined to `dev_signals.signal` for the score's
  hold reason.
- `q4-signal-hourly.tsv`: the score's `dev_signals.signal` rows scored in the window.
- `agent-log-hourly.tsv`, `agent-log-window.txt`: `~/Library/Logs/weather-signal/agent.log` cut to
  the window and counted per launch (the SDK's profile-loading lines are counted, not copied).
- `job-runs.tsv`: `databricks jobs list-runs` for the five dev jobs (creator and run URL dropped).
- `app-state.json`, `app-deployments.tsv`: the dev App as read at 8:27 pm MST (user folder redacted).

## Agent runs: 48 expected, 48 run rows

| outcome | runs | launches (MST) |
|---|---|---|
| ok | 44 | every other hour |
| crashed | 2 | 11-22 6:40 and 7:40 am; logged 6:47 and 7:47 am |
| connect_failed | 1 | 11-22 10:40 am |
| llm_unavailable | 1 | 11-23 8:40 am |

Every launch hour has a run row, so no hour is missing. The log has no `started` or `finished` line:
the worker writes those to `~/Library/Caches/weather-signal/runs.jsonl`, which is pruned once the
table holds the row, so started and finished are counted from `agent_runs` (read in
`worker.py`, `runlog.py`). Started 48 (`started_at` set on all 48); finished 46 (`finished_at` set;
the two crashes have none); crashed 2, both `SparkConnectGrpcException` after
`[RETRIES_EXCEEDED]`, both in the log. App-check lines: 11, one per launch from 11-23 9:40 am on;
the check landed in `305df5e` at 8:45 am that day, so the 37 launches before it have none.

The four that wrote no `ok`:

- **11-22 6:40 and 7:40 am, crashed.** Spark Connect from the Mac gave up after its retries. The next
  runs reconciled each row (`reconciled 1 earlier run rows` at 7:41 and 8:40 am). The score,
  ingest and snapshot jobs all succeeded in those two hours, so the workspace was running jobs while
  the Mac's Connect session failed; `state/findings.md` ties the crashes to the morning App stop,
  which this count doesn't confirm or rule out.
- **11-22 10:40 am, connect_failed.** `TimeoutError: connect still running after 120 s`, finished at
  10:42 am. The process wrote nothing to `agent.log` that hour; the 11:40 run reconciled the row.
- **11-23 8:40 am, llm_unavailable.** The gateway connect timed out (`connect_timeout`); the run
  wrote its 7 rows as holds on route `none`. That's the same morning as the outbound network trouble
  in `state/findings.md` (9 am, gitfolder and Yahoo TLS).

## Calls: 305 recommendations rows in 45 of 48 hours

Every call is `hold`, matching a `hold` signal, with no `downgrade_reason` (the MERGE sets one only
when the signal isn't already a hold, `merge.py`). By the score's reason:

| signal reason | route | rows | hours |
|---|---|---|---|
| no_champion | databricks-gateway | 254 | 44 |
| horizon_unavailable | databricks-gateway | 44 | 44 |
| no_champion | none (the llm_unavailable run) | 6 | 1 |
| horizon_unavailable | none | 1 | 1 |

`rows_written` across the 48 run rows sums to 305, the same as the table. The three hours with no
calls are the two crashes and the connect_failed. An hour has 6 targets for `as_of` 5:30 to 9:30 pm
and 7 otherwise, one of them `horizon_unavailable`, the same split as the score's `signal` rows,
of which it wrote 326 over all 48 hours.

## Job runs on dev

| job | runs | result |
|---|---|---|
| dev_weather-signal-score (:30) | 48 | 48 SUCCESS |
| dev_weather-signal-ingest (:05) | 49 | 48 scheduled SUCCESS, 1 one-time SUCCESS (11-23 8:51 am) |
| dev_weather-signal-ui-snapshot (:15) | 48 | 48 SUCCESS |
| dev_weather-signal-train | 0 | scheduled only on January 2 to 9 |
| dev_weather-signal-backtest | 0 | no schedule |

No job run failed.

## App downtime

| stop | from | to | length | source |
|---|---|---|---|---|
| 1 | not recorded; after 11-21 8:19 pm | 11-22 8:44:47 am (deployment `01f1e68b`, SUCCEEDED) | unknown, at most 12.4 h | findings 11-22 8:42 am; `app-deployments.tsv` |
| 2 | 11-22 2:45 pm (App last updated) | 11-23 7:51:32 am (deployment `01f1e74d`, SUCCEEDED) | about 17.1 h | findings 11-23 7:49 am; `app-deployments.tsv` |
| 3 | between 11-23 1:49 pm (check ACTIVE) and 2:49 pm (check STOPPED) | not back by window end | 5.5 h at least, 6.5 h at most, in the window | `agent-log-hourly.tsv`; `app-state.json` |

Stop 3 is new. The 2:49 pm app check found the compute STOPPED and sent the start; the start made
deployment `01f1e787`, which FAILED three seconds later: "Error downloading source code ... no files
found. Please check if app Service Principal has access to the source code folder." At 8:27 pm the
compute is ACTIVE and the App is UNAVAILABLE ("App deployment failed"). The check logged "ACTIVE,
deployed" for that hour and the five after it, because `_deployed` in `app_check.py` tests only that
an active deployment exists, not that it succeeded. Two follow-ups, neither done here: the check
should read the deployment's state, and the source folder under the dev bundle needs looking at.

The agent ran through all three stops: 44 of its 48 runs were `ok`, including all 17 hours of stop 2
and the hours of stop 3.

## Hour by hour

`as_of` in MST; the run fires at :40. "log lines" counts the timestamped `agent.log` lines from that
:40 to the next. Ingest and snapshot are the :05 and :15 runs inside that hour; the first hour's fell
before the window opened.

| # | as_of (MST) | run outcome | log lines | crashed | app check | calls (no_champion / horizon_unavailable) | score | ingest | snapshot |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 11-21 20:30 | ok | 18 | - | - | 5 / 1 | SUCCESS | (before window) | (before window) |
| 2 | 11-21 21:30 | ok | 18 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 3 | 11-21 22:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 4 | 11-21 23:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 5 | 11-22 00:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 6 | 11-22 01:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 7 | 11-22 02:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 8 | 11-22 03:30 | ok | 16 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 9 | 11-22 04:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 10 | 11-22 05:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 11 | 11-22 06:30 | crashed | 2 | SparkConnectGrpcException | - | 0 | SUCCESS | SUCCESS | SUCCESS |
| 12 | 11-22 07:30 | crashed | 3 | SparkConnectGrpcException | - | 0 | SUCCESS | SUCCESS | SUCCESS |
| 13 | 11-22 08:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 14 | 11-22 09:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 15 | 11-22 10:30 | connect_failed | 0 | - | - | 0 | SUCCESS | SUCCESS | SUCCESS |
| 16 | 11-22 11:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 17 | 11-22 12:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 18 | 11-22 13:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 19 | 11-22 14:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 20 | 11-22 15:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 21 | 11-22 16:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 22 | 11-22 17:30 | ok | 17 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 23 | 11-22 18:30 | ok | 18 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 24 | 11-22 19:30 | ok | 18 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 25 | 11-22 20:30 | ok | 18 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 26 | 11-22 21:30 | ok | 17 | - | - | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 27 | 11-22 22:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 28 | 11-22 23:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 29 | 11-23 00:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 30 | 11-23 01:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 31 | 11-23 02:30 | ok | 17 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 32 | 11-23 03:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 33 | 11-23 04:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 34 | 11-23 05:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 35 | 11-23 06:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 36 | 11-23 07:30 | ok | 18 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 37 | 11-23 08:30 | llm_unavailable | 9 | - | - | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 38 | 11-23 09:30 | ok | 19 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 39 | 11-23 10:30 | ok | 20 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 40 | 11-23 11:30 | ok | 19 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 41 | 11-23 12:30 | ok | 19 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 42 | 11-23 13:30 | ok | 20 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 43 | 11-23 14:30 | ok | 20 | - | **STOPPED, start sent; ACTIVE, deployed** | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 44 | 11-23 15:30 | ok | 19 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 45 | 11-23 16:30 | ok | 20 | - | ACTIVE, deployed | 6 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 46 | 11-23 17:30 | ok | 20 | - | ACTIVE, deployed | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 47 | 11-23 18:30 | ok | 19 | - | ACTIVE, deployed | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |
| 48 | 11-23 19:30 | ok | 19 | - | ACTIVE, deployed | 5 / 1 | SUCCESS | SUCCESS | SUCCESS |

## Verdict

Pass. The agent ran in all 48 hours and the workspace ran its jobs in all 48; each of the four
non-`ok` runs is explained above, and the three hours without calls are the two crashes and the
connect_failed. The App was down for long stretches of the window (stops 1 to 3), and is down at the
window's end with a failed deployment that the agent's app check reports as deployed.
