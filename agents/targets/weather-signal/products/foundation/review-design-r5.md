---
slug: foundation
target: weather-signal
task: design_review
round: 5
reviewer: developer-reviewer (fresh)
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 5, 101,598 bytes, 48 tests in the front matter and in the Tests table, same names)
verdict: revise, two must-fix, both small edits to the Alpha Vantage ledger text
must_fix: 2
---

# Design review, round 5: weather-signal foundation

Round 4's three must-fix items are closed in the text, and the guard design holds against everything I tried
except two gaps recorded as should-fix. Two new must-fix items sit in the Alpha Vantage ledger, where the round 5
slot change meets the rule that was added in round 4. Both are arithmetic over the plan's own rules, both bind
only once a skeptic reproduces them from the commands below, and neither needs an owner decision.

What ran, 2026-11-17, from this Mac. Scripts and raw output are in `products/foundation/scratch/review5/`.
Open-Meteo, Yahoo, Alpha Vantage: 0 calls. Databricks: Connect serverless only, `workspace.review_ws_r5`, session
in 16.2 s, 131 s for the probe, schema dropped in a `finally` (`SHOW SCHEMAS IN workspace` afterwards lists
`default` and `information_schema`). No SQL went to the warehouse. The probe ran as a background process I
started and it exited on its own; nothing was killed. No commits, nothing outbound, no second-opinion run (no key
file under `~/.config/developercrew/`).

## must_fix

### R5-1. The 24 h 5 min spacing rule, on the plan's own fixed `:05` schedule, refuses or delays nearly every slot every day (arithmetic from the plan's rules, `spacing.py`)

- Claim ("The ledger"): a claim "is refused unless it is at least 24 h 5 min after the same slot's claim the day
  before, and the request is not sent more than 5 minutes after its claim; a slot that cannot meet both inside its
  hour is skipped". F5 repeats it. `slots5.py` supports it with 2,000 trials whose start jitter is uniform over 0 to
  35 minutes.
- Reading: the ingest job fires on a cron at `:05` every day (`0 5 * * * ?`), so a slot's claims are 24 h apart
  plus the day-to-day difference in start latency, which is seconds, not minutes. A gap of 24 h 5 min is met only
  when a day's latency exceeds the previous day's by 5 minutes. So the rule fires every day: under a refuse reading
  a slot is refused on alternate days, and under a wait reading the claim time ratchets 5 minutes later each day
  until the hour (or the ingest task's `timeout_seconds` of 600) runs out and the slot is skipped. All 24 slots
  share the schedule, so they fail together.
- Effect (60 days, start latency 10 to 60 s, the same at 20 to 120 s): refuse reading, 30 calls per slot in 60
  days, no Alpha Vantage call at all on every other day; wait up to the 600 s timeout, 40 calls, a whole day lost
  every third day; wait to the end of the hour, 55 calls, a day lost every 12. The plan's 24 calls a day, SPY at
  `22` and XLK at `23` once a day, are not met in any of them, and a lost day leaves the previous session's SPY and
  XLK bars unseen until the next evening, which is the `stale_prices` hold R4-1 removed. The window arithmetic in
  `slots5.py` does not show this because its jitter is wide enough for the rule to bind only now and then;
  `test_av_ledger` has the same blind spot (it delays one run to `:50` and checks the next day's `:00` is refused,
  which passes on both a right and a wrong build).
- Command:

      cd products/foundation/scratch/review5 && python3 spacing.py
      # refuse: 30 of 60 calls/slot; wait<=600 s: 40; wait<=hour: 55 (plan: 60)

- Fix direction: the 5 minutes is slack between claim and send, and it should not be part of the spacing. Write
  `sent_at` into the `{HH}.result.json` the slot already writes, and require a claim to be at least the previous
  day's `sent_at` + 24 h, falling back to previous claim + 24 h 5 min only when that result is missing; the job
  waits the difference. `spacing_fix.py` (same jitter): 365 of 365 calls, mean wait 105 s after a year, max 215 s,
  offset ratcheting about half a second a day. Or accept 25 in a window, which is the provider's limit, and drop
  the rule. Either way, give `test_av_ledger` a case of seven days at a fixed `:05:30 ± 30 s` start that expects
  seven calls, red under the current rule.

### R5-2. The owed rule fires on every summer day and every half day, so "SPY and XLK once a day, CDW 22" is not what runs (arithmetic from the plan's rules, `owed.py`)

- Claim ("Owed tickers"): a ticker is owed when no landed envelope holds the latest session whose close plus 15
  minutes has passed, by the calendar; a CDW slot then calls the owed ticker. The table says one call each for SPY
  and XLK, 22 for CDW, and `test_av_ledger` asserts "a day: SPY at `22`, XLK at `23`, CDW elsewhere".
- Reading: the rule measures from the close, not from the ticker's own slot. In summer the close is 20:00 UTC, so
  from 20:15 both are owed, and slot `21` (21:05) carries one of them. Slot `22` then calls SPY again, because the
  slot table is fixed. On a winter half day (close 18:00 UTC) slots `19` and `20` both carry. Nothing in the text
  stops the base slot from calling a ticker already landed.
- Effect (`owed.py`, no failures, serving lag 15 min): winter Wednesday CDW 22, SPY 1, XLK 1; summer Wednesday CDW
  21, SPY 2, XLK 1; winter half day CDW 20, SPY 2, XLK 2. Summer runs from March to November, so for about eight
  months the owner's 22 + 1 + 1 is 21 + 2 + 1, by design and not by failure, and the test's normal day cannot be a
  summer day.
- Command:

      cd products/foundation/scratch/review5 && python3 owed.py

- Fix direction: a ticker is owed only after its own slot has passed since the session's close and its result file
  for that slot shows no bar for the session; a base slot whose ticker is already landed for the due session calls
  CDW. Add a summer day and a half day to `test_av_ledger` expecting 22 + 1 + 1, red under the current rule.

## should_fix

S1. Act matching is too strict and too loose. "Exactly those operations" means a `score` `MERGE` or the agent's
`WRITE` landing inside a hand-run `setup`'s window (writers commit near `:31` and `:40`) leaves the act unmatched,
so the guard's own `ADD CONSTRAINT` is judged outside an act and opens an incident. Ignore the operations step 3
allows anywhere when matching, and require the planned sequence as a subsequence. The matching is also by name only,
and in the fallback the writer is the owner: after a crash between the write-ahead row and the first `ALTER`, an
identical sequence of names committed by anyone else in the window completes the act. Compare `operationParameters`
(the restored version, the constraint name and text). `DESCRIBE HISTORY` carries them (measured, `probe.out`).

S2. Unknown at `check` sets no hold. F12 says a failed read fails and notifies with the cursor staying and no
incident row, so `open_incident` stays clear and the agent's :40 `MERGE` writes into a table the guard could not
verify, against the rule that unknown never authorizes a second write. A rename of the table away makes
`DESCRIBE DETAIL <old name>` raise `TABLE_OR_VIEW_NOT_FOUND` (measured), which takes this path. Have the guard write
`verified_as_of` and have the agent refuse unless it equals its `as_of`; treat not-found as a `replaced`-style
incident.

S3. `open_incident` is a field of `gold.guard_state`, which holds a row per table, and the text does not say which
rows each writer reads. A tampered `gold.signal` with a clean `gold.recommendations` lets the agent write
recommendations sourced from the tampered signal. Name one flag, or have both writers read both rows.

S4. `guard repair` is bounded by file retention for a non-`replaced` incident. `RESTORE` to `V_good` needs the old
files, and the tables are vacuumed (the allowlist expects `VACUUM`). The plan names the seven-day `UNDROP` window and
not this one. I could not measure it: serverless refuses `retentionDurationCheck` (`CONFIG_NOT_AVAILABLE`) and
`VACUUM RETAIN 0 HOURS` (`DELTA_VACUUM_RETENTION_PERIOD_TOO_SHORT`), so `RESTORE` after `VACUUM` is read, not run.
State the window in the README, and have a failed `RESTORE` fall back to re-inserting the incident row's stored
preimage rows rather than leaving the R4-3 lock.

S5. `replaced` repair: rows written into the replacement before detection stay in `T_replaced_<version>` and never
reach the original, so one hour's `as_of` can be missing from `gold.signal` for good. Run step 2's candidate test
over the renamed table after `UNDROP`. `guard ack` on a `replaced` incident cannot update `table_id`, so a
deliberate recreate has no exit short of editing `gold.guard_state`; say what the operator does.

S6. F12e takes "properties unchanged" from nowhere readable: `SHOW TBLPROPERTIES ... VERSION AS OF` is a syntax
error (measured), and current properties say nothing about one old version. `UNSET TBLPROPERTIES` is its own
operation name (measured, version 3 of table `a`), on neither list, with `{'properties': '["delta.appendOnly"]'}` in
its parameters. Read the key list from `operationParameters`, make an `UNSET` or `SET` naming a guarded property an
incident, and add the `UNSET` case to `test_table_guard`.

## What held, with how I tried it

- The slot 22/23 placement. `slots5.py` reruns to the same output as `slots5.out` (diff empty). My own arithmetic
  agrees on the claim that matters: at `P <= 25 h` a bar first seen at 22:05 or 23:05 is visible at 00:30, and one
  retry on slot `00` is visible at 00:30 too, so a single failure holds nothing; two failures at once hold 01:30
  at most (one carry per slot, turns). The Monday result (zero hold hours under both tables, since Saturday's
  12:05 call already saw Friday's bar) is right and the reproduction's Monday expectation did not follow from the
  rules, as the plan says. The serving lag is still unmeasured; the plan says so and stage 3 measures it.
- The retry into CDW slots: starvation is bounded at three carried calls per ticker per session and six hours, and
  a missing or unreadable result file costs one extra call on a CDW slot, never a 25th (read from the text; the
  claim files are named `00` to `23`).
- `guard repair` on the case the plan measured (`probe.out` of `design5`, read, not rerun): from the locked state
  `RESTORE ... TO VERSION AS OF 2` ran under `appendOnly = true` and returned constraint, properties and rows of
  version 2; a valid row re-appended from the pre-restore version ran under the constraint. Last good version =
  `first_bad_version - 1` is the right choice, and a candidate must be absent at `V_good` and valid, so a changed
  pre-existing row is dropped. Appends made after the tamper survive.
- The table-id rule. A same-name drop and create gives a new `id` and history from 0 (measured twice by earlier
  rounds); `CREATE OR REPLACE` on an append-only table is refused outright and leaves the `id` unchanged
  (`DELTA_CANNOT_MODIFY_APPEND_ONLY`, measured, table `b`), as is `INSERT OVERWRITE` (same run). `UNDROP` after a
  rename returns the original `id` and rows (plan's probe, owner only).
- `open_incident` is the only hold in the text that stops writers, and the text says why (Delta does not). The
  tamper itself always needs an operation on the plan's lists (`SET TBLPROPERTIES`, `DROP CONSTRAINT`, `UPDATE`,
  `DELETE`) or leaves a property missing for step 2, so a tamper made only of allowed operation names is not
  possible against an append-only table: with `appendOnly` unset by `UNSET TBLPROPERTIES`, my `MERGE ... UPDATE` was
  stopped by the CHECK, and any update that passes the CHECK needs the property restored by a flagged `SET`.
- No job uses the warehouse. Read through "Compute backends": ingest is Python over REST, score and check are
  Python tasks on serverless jobs compute, refresh is a pipeline task, setup, repair, ack, the agent and every
  integration test run on Connect. The only warehouse mentions are the ad hoc and dashboard row and the r2
  measurement of the statement API. Not run end to end; nothing exists yet.

## Round 4 items

| Item | Result | Where |
|---|---|---|
| R4-1 slots 12/13 | Closed in text, subject to R5-1 and R5-2 | slots `22`/`23`, carry rule, `slots5.py`, Monday case; `test_features_parity` has 00:30 and 12:30 on a Wednesday and a Monday at 1 h and 2.5 h lag |
| R4-2 replaced table | Closed | table `id` and `checked_version` in step 1; case B in `test_tamper_detection`; repair by rename and `UNDROP`; residue S5 |
| R4-3 violating rows | Closed | `guard repair`; measured `RESTORE` under `appendOnly`; residue S4 |
| S1 cursor | Closed | step 4, fresh-latest mutation in `test_table_guard` |
| S2 own-restore bookkeeping | Closed with a different mechanism; residue S1 | write-ahead acts, since `userMetadata` is refused (`CONFIG_NOT_AVAILABLE`, measured round 5) |
| S3 feed off | Closed | snapshot diff from `VERSION AS OF`; measured `DELTA_MISSING_CHANGE_DATA` with the diff intact |
| S4 wrong-text constraint | Closed | reconcile drops and re-adds; `test_setup_ddl` |
| S5 order and noise | Closed; residue S2 | `guard` before `score`, one row per `(table_id, first_bad_version)`, one notification and a daily reminder, `ack` bounds |
| S6 unknown operation | Closed; residue S6 | F12e |
| S7 `P` rounding | Closed | rounded up to the hour, case in `test_decision_day` |
| S8 horizon 0 | Closed | `asof.horizons(as_of, P)` |
| S9 retry, window wording | Retry closed; the window sentence is true only with a spacing rule that cannot run, R5-1 | carry on the next CDW slot |
| S10 Yahoo invalid body | Closed | `history_invalid`, daily at 04:20, warn at 3 days, fail at 14 |
| S11 fill signature | Closed | `v_forecast_fill_runs` and `forecast_fill_check` |
| S12 slip | Closed | `check` warns above 1 h |

## The six weak tests

- `test_features_parity`: now red under slots `12`/`13` (00:30 and 12:30 cases at 1 h lag). Still green on R5-2,
  because no case runs a summer day.
- `test_table_guard`: now has the replaced table, fresh-latest cursor and wrong text. It lacks the `UNSET`
  operation (S6) and an unknown-read case (S2).
- `test_tamper_detection`: now has the violating `UPDATE`, the feed off, a second `guard` before repair and the
  replaced table. Case A does not run `check` between the tamper and the agent's write with `check` unreadable (S2).
- `test_setup_ddl`: closed; the mutation "add only missing constraints" is now a failing case.
- `test_av_ledger`: green on R5-1 and R5-2. Its spacing case is one delayed run, and its normal day is read as
  winter.
- `test_silver_known_at_bounds`: closed; the view is exercised.

## simplify

- The spacing rule and the owed rule are the two pieces of ledger logic that need a calendar and a clock; the
  smaller change that keeps the 24-call margin is R5-1's `sent_at` rule, which needs no new file.
- `gold.guard_acts` could carry the observed operation list it matched, so `guard status` shows pending acts from
  one table (the command already lists them).
