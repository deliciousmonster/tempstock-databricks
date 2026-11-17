---
slug: foundation
target: weather-signal
task: design_review
round: 4
reviewer: developer-reviewer (fresh)
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 4, 74,149 bytes)
verdict: revise
must_fix: 3
---

# Design review, round 4: weather-signal foundation

Verdict: revise. Round 3's four must-fix items are closed in the text. Three new must-fix items: one
is arithmetic over the plan's own price-slot rule and runs in normal operation; two are holes in the
tamper guard, one of which has no exit. The Databricks warehouse did not start in this round, so the
two guard items rest on Delta semantics read, not run, and bind only once a skeptic reproduces them.

What ran, 2026-11-17 from this Mac. Scripts are in `products/foundation/scratch/review4/`.
Open-Meteo: 0 calls (the boundary check below reuses stored bodies). Yahoo and Alpha Vantage: none.
Databricks: `g1.py` was started against `workspace.review_ws_r4`; the serverless starter warehouse
(`5614ef5d495acf76`) stayed in `STARTING` ("Cluster Start-up Delayed") for 12 minutes, so no statement
ran and the schema was never created. I killed the three PIDs I started (41085, 40996, 40991) and
`databricks schemas list workspace` shows only `default` and `information_schema`. Nothing committed
or sent. No second-opinion run (no key file under `~/.config/developercrew/`).

## must_fix

### R4-1. SPY and XLK once a day at slots 12 and 13 hold every decision day for `stale_prices` from 00:30 to 12:30 (arithmetic from the plan's rules; slots computed in `slots.py`)

- Claim: "The price adapter" says bars for the previous session are "expected to be served" by the
  two slots "before the US open", and stage 3 moves them to "the first hour after the latest" CDW
  first-seen "still before 21:30". "As of" and "The fitted lead" say every `as_of` in a decision day
  sees the same feature values.
- Reading: a steady AV bar's `known_at` is the first envelope containing it, and SPY and XLK are
  called once a day. The bar for session `t-1` is therefore first seen at 12:05 (SPY) and 13:05
  (XLK) on UTC day `t`. `visible` must confirm the previous session's close for every ticker, else
  `stale_prices`, which `score` writes as `hold`. So on a normal day, with no failure, every
  `as_of` from the start of decision day `t` until 13:30 holds. The 21:30 backtest instant sees the
  bar either way, so nothing in the backtest shows it.
- Effect: 13 of 24 hourly decisions hold per day at `P <= 25 h` and 8 of 24 at the provisional
  `P = 30 h`, every horizon, for the life of the demo. The agent's table is mostly `hold` before the
  UI opens, and the features of one decision day are not constant, which the plan states and
  `test_features_parity` does not check (its price case covers a missed bar only). The plan names
  the missed-slot case and not this one; the sentence "a steady bar seen an hour after the close
  cannot make live controls fresher" assumed an hourly feed, which the 22+1+1 split removed for
  these two tickers.
- Command:

      cd products/foundation/scratch/review4 && python3 slots.py
      # P=24.7: 13 of 24 hours hold (00..12 UTC); P=30: 8 of 24 (05..12 UTC)

- Fix direction (no owner decision needed; the 22+1+1 ledger is unchanged): place SPY and XLK after
  the bar's first-seen hour on the evening of session `t-1` and before 00:30, not "before 21:30".
  Stage 3 already reads CDW's first-seen hour from 22 hourly envelopes; set the two slots to the
  first hours after the latest of those, anywhere in 18 to 23 UTC. If AV publishes after 23:05, say
  so and state the hold hours that remain. Add to `test_features_parity` an `as_of` at 00:30 and one
  at 12:30 asserting `visible` for the previous session's bar, red under the current 12 and 13.

### R4-2. The guard does not see a replaced table (read from Delta semantics, not run; `g1.py` holds the probe)

- Claim: "The guard" step 2 reads `DESCRIBE HISTORY` "from the cursor's version + 1 to the latest";
  I2 promises "every change other than an append is detected within the hour".
- Reading: `DROP TABLE` then `CREATE TABLE` of the same name gives a new table whose history
  restarts at version 0 with `CREATE TABLE`, `ADD CONSTRAINT`, `SET TBLPROPERTIES`. With the cursor
  at, say, 900, "versions 901 to latest" is empty, so step 2 passes; step 1 passes if the
  replacement carries the properties and constraints; the old rows are gone and no incident is
  written. Under the service principal `DROP TABLE` is refused (needs `MANAGE`, measured in
  round 3); under the fallback the writer is the owner and can do it. The plan says fallback is the
  likelier outcome, and says the guarantee is the same in both.
- Command: `cd products/foundation && uv run --with databricks-sdk python scratch/review4/g1.py`
  (the `hist-d` and `detail id after` lines; creates and drops `workspace.review_ws_r4`). Not
  reproduced by me: the warehouse did not start. A skeptic needs a running warehouse.
- Fix direction: store `DESCRIBE DETAIL` `id` in `gold.guard_state` at `setup`; `check` fails
  as an incident when the id differs or the latest version is below `checked_version`. Add both to
  `test_table_guard` and to `test_tamper_detection` (drop and recreate on the `dev` copy).

### R4-3. A tamper whose rows violate the constraint locks the pipeline with no defined exit (read from Delta semantics, not run; same probe)

- Claim: F12: on an incident `check` restores property and constraints; "restoring row contents is
  an operator act"; writers refuse while `open_incident` is set or a constraint is missing.
- Reading: with `appendOnly` unset and `never_flip` dropped, a writer can `UPDATE` `action` to a
  value outside `(signal_action, 'hold')`. `ALTER TABLE ... ADD CONSTRAINT` validates existing rows
  and fails on that table, so the reconcile cannot re-add the constraint, `score` and the agent
  refuse a table missing it, and `guard ack` cannot clear the state (it moves a cursor; the
  constraint is still absent). The operator must unset `appendOnly`, rewrite the rows from the
  change data feed, re-add the constraint, set `appendOnly`, and ack twice, since each of those
  steps is a `SET TBLPROPERTIES` or `ADD CONSTRAINT` version outside `setup_versions`. The plan
  names no command for this and the F12 row's "restore not attempted" cell covers only the unknown
  case. `test_tamper_detection` updates "a row" with no word on whether the row violates a CHECK,
  so the path is untested.
- Command: `g1.py`, lines `update` then `re-add constraint with violating rows` (expected `ERR`).
  Not reproduced by me.
- Fix direction: a `weather-signal guard repair --table T --to-version V` that does the whole
  sequence from `table_changes` or `VERSION AS OF`, records its versions in `setup_versions` as
  one act, and ends with an ack; state it in the README. `test_tamper_detection` gets the violating
  `UPDATE` case and asserts the repair ends with `check` passing.

## should_fix

S1. Cursor definition. Say the cursor is the maximum `version` among the history rows evaluated,
not a second `SELECT max(version)` after the evaluation, or a tamper landing between the read and
the write is skipped. Add the mutation "cursor = fresh latest" to `test_table_guard`.

S2. Own-restore bookkeeping has the same shape. "The versions its own restore creates are added to
`setup_versions`" needs the commit version each `ALTER` returned, not "versions after the read", or
a tamper interleaved with the restore is recorded as setup. A crash between the `ALTER` and the
`guard_state` write makes the next hour flag the restore itself, which needs an ack. State both.

S3. The change data feed does not survive a tamper that turns it off first. With
`delta.enableChangeDataFeed = false` set in the same sequence as the unset, the `UPDATE` writes no
`_change_data`, so "the `update_preimage` and `delete` rows from `table_changes`" are empty while the
history still names the version. Not measured (warehouse down). Take the preimage from
`VERSION AS OF checked_version` as well and diff, and have `test_tamper_detection` turn the feed off.

S4. Constraint present with the wrong text. Step 1 compares text, but `setup`'s reconcile "adds
only missing constraints" and `test_setup_ddl` mutates "add every constraint unconditionally", so a
`never_flip` replaced by `CHECK (1=1)` is detected and never put back. Reconcile drops and re-adds a
constraint whose text differs; a test case for it.

S5. Order and noise. `check` follows `score`, so the write the tamper makes possible happens before
the refusal; the refusal only protects the next hour. Run the guard before `score` as well. The first
hour of an incident fires once, then every hour, 24 notifications a day plus a new
`gold.guard_incidents` row per hour: key incidents on `(table, version)` and notify once, with a
daily reminder. `check` also exits on "no signal rows for the `as_of`" first, which is what an open
incident causes, so say which of the two the notification names. `guard ack --through V` should
reject `V` above the latest version or below the incident's last version.

S6. An unknown operation name is an incident, so a Databricks maintenance change not in the measured
list stops `score` and the agent until a human acknowledges it. The lockout is by design; the
allowlist's measured set is one table on one day. Add a `check` mode that records an unknown
operation whose `table_changes` is empty and whose properties are unchanged as a warning, and keep
the incident for any operation with changed rows or properties.

S7. `P` has no rounding rule and the landing filter makes that matter. Each boundary sample is
`fetched_at - (v_last - 24N h)` with `fetched_at` at `:05:xx`, so `P = max + 2 h` carries seconds,
`known_at` falls at `hh:05:17`, and a value whose `known_at` is `hh:05:17` lands only at the next
hour's fetch, while the backtest and `visible` treat it as known at `hh:30`. One hour of
live/backtest disagreement at the boundary hour of every target (expected, not measured). Round `P`
up to a whole hour, and add a case with a fractional `P` to `test_decision_day`.

S8. Decision day with `P > 25 h`: "horizon 0 is yesterday's date, which is not scored", while the
`score` job writes horizons 0 to 6 for every `as_of`. Name the row written for that horizon (a
`hold` reason beyond the three listed) or say it is omitted, and test it in `test_decision_day`.

S9. A failed SPY or XLK slot costs a day for nothing the ledger needs. The reason given for no retry
is the unpublished reset, which bounds calls, not tickers. The next CDW slot can carry the missed
ticker: still 24 claims a day, and a missed CDW hour is already "repaired by the next". Without it, one
failed call (a rate note, a timeout, a skipped job run, an unknown PUT that lands) holds the previous
session for the rest of the day and the whole next morning, and `test_av_ledger` mutates "retry a
failed SPY slot" as a defect. Also reword "any 24-hour window holds at most 24 calls whatever the
reset": a call delayed to the end of its hour and the next day's call early in the hour put 25 in one
24-hour window. That is the limit, not above it, but it is zero margin and the sentence says
otherwise.

S10. Yahoo history with no exit has no alarm either. `check` "reports the days each has been
pending" as a figure and nothing acts on it. A validation failure (a short history, a missing
session) is backed off like a 429 forever, every six hours, with the same silent block on stage 4.
Separate the two outcomes in `test_history_backfill`: throttle backs off, a body that fails validation
is logged once as a different failure and does not retry on the throttle schedule. `check` warns
at 3 days pending and fails at 14, which asks the owner; the owner's "until it lands" stays.

S11. `silver.forecast_hourly`'s fill signature is a row-level `expect ... fail` in the table, but "six
consecutive hours" needs a window over the envelope. Put the run-length in the source view and let the
expectation test its flag column; `test_silver_known_at_bounds` then exercises that view.

S12. The `P` measurement does not report arrival slip once `P` is fixed. Add `fetched_at - known_at`
of each first sighting to `check` as a warn above 1 h. It is the signal that `P` has drifted after the
72-hour window, and the backtest would otherwise see values earlier than the live path did.

## Boundary check (zero calls)

`lead_boundary` takes the maximum over `N` because the offset is not monotone in `N`. From the stored
bodies (`../review2/prev-now.json` at 18:07, `../review3/prev-1840.json`, `../repro3/prev-1841.json`),
the last hour whose `previous_dayN` differs from lead 0, in `v - 24N h`: N=1 11-17 11:00 (7.1 h before
the 18:07 fetch), N=2 12:00 (6.1 h), N=3 02:00 (16.1 h), N=4 to 7 05:00 (13.1 h). Only N=3 sets the
maximum, so the plan's "16.7 + 6 = 22.7 h expected peak" rests on one lead; `lead_boundary` over all N
covers it, and the 72-hour window will show whether N=1 or 2 peak higher at another phase (not
measured). Same result in all three bodies, as in round 3.

## Round 3 items

| Item | Result | Where |
|---|---|---|
| R3-1 `P` rule and measurement | Closed in design | "Forecast `known_at`": 72 hourly envelopes, no floor, `P = 30 h` provisional, both outcomes stated, decision day; residue S7, S8 |
| R3-2 `SET TBLPROPERTIES` and prevention | Closed | I2 table and "The guard": detection and restore only, `test_writer_privileges` removed; measured as the principal in round 3 |
| R3-3 allowlist, cursor | Closed in text | allowlist has the three operations, cursor in `gold.guard_state`; residue R4-2, S1 |
| R3-4 parity test | Closed | 23:30 at `P = 24`, 01:30 at `P = 28`, lead column asserted; residue R4-1 (no pre-slot hour) |
| S1 fill signature | Closed; residue S11 | post-filter run of six against lead 0 from bronze |
| S2 first sighting | Closed | AUTO CDC sequenced by negated `fetched_at`; reverse-order test |
| S3 volume | Closed | 350 |
| S4 Yahoo blocked | Closed by owner decision; residue S10 | no exit named, now an owner choice |
| S5 gap parity break | Closed | stated, tested |
| S6 previous session | Closed | base-class text |
| S7 disagreement | Closed | metric, fail above five |
| S8 ERA5 bound | Closed | warn until two weeks, interior null lands flagged |
| S9 revised close | Closed | first-seen close kept |
| S10 backoff restart | Closed | state file, per ticker, restart case and mutation |
| S11 integration gate | Closed | release checklist's first command; still by hand on the Mac |

## The brief's list, each point

- Cursor, change data feed, restore, refusal: can miss a change (R4-2, S1, S2, S3, S4), can loop
  (S5: same incident rewritten and notified hourly until ack, bounded by the ack), can lock out
  (R4-3; and S6 for a false positive, which an ack clears).
- `P = 30 h` and the decision-day rule: the arithmetic holds. `D(as_of) = date(as_of - max(0, P - 25 h))`
  gives the last hour of `D + k` at lead `k + 2` a `known_at` of `D + (P - 25 h)`, so visible at every
  `as_of` of `D`; `D(21:30) = t` for `P <= 46.5 h`. Held. Residue S7, S8, and R4-1 for prices.
- 22+1+1 ledger: slots `00` to `23` and one claim per slot hold at one call per slot (S9 for the
  window sentence); the SPY and XLK slot placement is R4-1; no retry is S9.
- Uncapped Yahoo backoff: 10 min doubling to 6 h is bounded per step and costs about 12 calls a day
  at the cap; the gap is S10, not the cap.
- Tests: 46 in the front matter, 46 in the Tests table, same names.

## Whether each of the 46 tests can go red

Can go red for the stated mutation, by reading the mechanism (no code exists, so none run): all of
`test_om_cost`, `test_ledger`, `test_backfill_driver`, `test_http_retry`, `test_history_backfill`,
`test_files_put`, `test_landing_key`, `test_validate_before_land`, `test_secrets_redaction`,
`test_price_bars`, `test_sessions`, `test_lead_boundary` (every fixture sits at one phase, so the
22.4 h case is synthetic), `test_decision_day`, `test_run_known_at` (it passes at any `P >= 16.4 h`
and goes red at 6 h), `test_known_at`, `test_no_lookahead`, `test_as_of_grid`, `test_index`,
`test_signal_model`, `test_score_frame`, `test_analysis_stats`, `test_backtest`, `test_metros_seed`,
`test_bundle_schema`, `test_open_meteo_payloads`, `test_price_payloads`, `test_bronze_envelope`,
`test_forecast_first_sighting`, `test_first_seen`, `test_prices_overlap`, `test_silver_transforms`,
`test_gold_views`, `test_bundle_validate`, `test_volume_landing`, `test_signal_table`,
`test_recommendations_table`, `test_agent_contract`, `test_setup_rerun`. `test_pipeline_dev` can go red
and only by hand.

Can stay green on a wrong build:

- `test_features_parity`: no `as_of` before the SPY and XLK slots, so R4-1 passes it.
- `test_table_guard`: no replaced table, no cursor-from-fresh-latest, no wrong-text constraint (R4-2, S1, S4).
- `test_tamper_detection`: the tampered row is not said to violate the CHECK (R4-3), the feed is not
  turned off (S3), no second `check` before the ack is asserted in the row (the cursor mutation is
  caught by "leaves the cursor", the hourly repeat is not).
- `test_setup_ddl`: "adds only missing constraints" is the S4 defect written as a requirement.
- `test_av_ledger`: no run delayed across an hour boundary, no unknown claim on a SPY slot.
- `test_silver_known_at_bounds`: the fill signature as an expectation (S11).
- `test_guard_maintenance`: can go red; it is the only test that sees `LIQUID TAGGING` on a real table
  and runs by hand.

## simplify

- Drop the `setup_versions` list: a `setup` or restore that records the one commit version it wrote
  (S2) and a `guard_state` row of `(table_id, checked_version, last_setup_version)` need no list.
- `guard repair` (R4-3) replaces the runbook paragraph, not adds to it.

## What held

- The decision-day formula and its three-value test; `D(21:30) = t`.
- Slots `00` to `23` with one claim per slot; the Yahoo backoff is per ticker and crosses restarts.
- The tamper path through history catches an unset restored inside the hour (round 3 measurement).
