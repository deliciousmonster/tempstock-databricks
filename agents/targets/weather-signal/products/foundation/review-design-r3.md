---
slug: foundation
target: weather-signal
task: design_review
round: 3
reviewer: developer-reviewer (fresh)
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 3, 57,358 bytes)
verdict: revise
must_fix: 4
---

# Design review, round 3: weather-signal foundation

Verdict: revise. Round 2's six items are closed in the text, two of them with a residue that is
item R3-1 and R3-4 below. Four new must-fix items: one rests on a measured sawtooth, one on the
vendor's own privilege table, one on a measured Delta history, one on arithmetic over the plan's own
rule. None of the four needs an owner decision to fix.

Measured 2026-11-17 18:34 to 18:55 UTC from this Mac. Scripts and raw output are in
`products/foundation/scratch/review3/`. Open-Meteo: 2 calls (Previous Runs NYC; ERA5 NYC, 18 days),
cost 1.0 each. Yahoo: 1 call, 429. Alpha Vantage: none. Databricks: schema `workspace.review_ws_r3`
(one table, a few statements), dropped in a `finally`, and `databricks schemas list workspace` shows
no `review_ws_r3` afterwards. One public docs page read with `curl`. No second-opinion run (no key
file under `~/.config/developercrew/`). Nothing committed or sent.

## must_fix

### R3-1. The rule that sets `P` cannot land on 24 h, and its measurement cannot find the worst phase (measured, arithmetic)

- Claim: section "Forecast `known_at` follows the model run" says stage 3 fetches at 00:40, 06:40,
  12:40 and 18:40 UTC for three days and sets `P` to "the largest boundary plus four hours, never
  below 20 h". Section "The fitted lead and the horizon cap" and I1 then assume `P <= 24`.
- Measured: the fill boundary is a sawtooth in the fetch time. The last real value of `previous_day4`
  to `7` is `11-17 05:00` (in `valid_time - 24N h` terms) in both the 18:07 fetch and my 18:35 fetch;
  the offset to the fetch grew from 13.1 h to 13.6 h, and for N = 3 from 16.1 h to 16.6 h
  (`scratch/review3/` fetch plus the offset script below). The boundary rises one hour per hour
  until the next run is served, then drops. The four fetch times 00:40, 06:40, 12:40, 18:40 are one
  point of a six-hour cycle (all equal 0:40 mod 6 h), so four phases sample one phase.
- Effect, both ways, from the plan's own numbers: if the one sampled point sits at the bottom of the
  sawtooth, the worst case is 16.4 + 6 = 22.4 h (the plan's own sentence) and the rule gives
  max(20, 16.4 + 4) = 20.4 h, which is 2 h too early: lookahead of up to 2 h on the central
  invariant, with a silver bound (`+12 h`) that cannot see it. If the sampling is good and finds 22.4,
  the rule gives 26.4 h, and the "visible at every `:30`" claim fails: with `P = 28` the lead-`k+2`
  value for the last hour of `t + k` is invisible from 00:30 to 02:30 UTC for every horizon (computed
  in `an.py`), so those hours score `stale_forecast`. The plan
  states neither outcome and has a test only for `P = 24`.
- Command:

      cd products/foundation/scratch/review3
      python3 an.py | tail -4        # P=24 all visible; P=28 first three hours invisible

  The offset figures (18:07 fetch: N=4..7 at 13.1 h, N=3 at 16.1 h; 18:35 fetch: 13.6 h and 16.6 h)
  come from comparing `../review2/prev-now.json` (fetched 18:07) with `prev-1840.json` (18:35): for
  each `previous_dayN` the last hour that differs from the lead-0 column is the same absolute hour
  in both files, so its distance to the fetch grows with the clock. No script for this is saved;
  the comparison is a short loop over `hourly.time`.
- Fix direction: take the boundary from the hourly job's own envelopes over three days (24 phases a
  day, free, and the cycle's maximum is in them) in place of `measure-lead-fill --phases 4`; define
  `P` as that maximum plus a margin with no floor; state what the live path does at hours where
  `P > 24` makes the lead-`k+2` value invisible (a defined `stale_forecast` hour range, or a lead
  `k+3` for those hours), and give `test_features_parity` a case at `P = 28`.

### R3-2. I2's prevention row is wrong for `SET TBLPROPERTIES`: `MODIFY` is enough (read from the vendor docs, not run as a second identity)

- Claim: section "The invariants", I2 row 4: writers hold `SELECT` and `MODIFY` only, "so `ALTER TABLE`
  is refused". `test_writer_privileges.py` asserts that as the runner `DROP CONSTRAINT` and
  `SET TBLPROPERTIES ('delta.appendOnly'='false')` are refused.
- Source: the Databricks ALTER TABLE page: "you must have MODIFY permission to: ALTER COLUMN, ADD
  COLUMN, DROP COLUMN, SET TBLPROPERTIES, UNSET TBLPROPERTIES", and "All other operations require
  ownership of the table". So `DROP CONSTRAINT` and `ADD CONSTRAINT` are refused to a `MODIFY`
  writer, and `SET TBLPROPERTIES` is not. The runner can unset `appendOnly` and then `UPDATE` (round 2
  measured both steps succeed for an owner; `UPDATE` needs only `MODIFY`).
- Effect: even when the service principal works, `appendOnly` is detection only, so the row's
  "prevented by" is false for one of the two things it names, and the test goes red on a correct
  setup (or gets weakened to the `DROP CONSTRAINT` half, which then proves less than the row says).
  Under the fallback the test is skipped, and the fallback is the likelier outcome on Free Edition,
  so the claim is never exercised.
- Command:

      curl -sL https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table \
        | python3 -c "import sys,re,html;t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',sys.stdin.read())));i=t.find('must have MODIFY');print(t[i:i+330])"

- Fix direction: row 3 becomes detection for `appendOnly` in every case; row 4 keeps prevention for
  `DROP`/`ADD CONSTRAINT` only; `test_writer_privileges` asserts the `DROP CONSTRAINT` refusal and
  records that `SET TBLPROPERTIES` succeeds for the runner, with `check` red afterwards. Stage 3
  probes this once with the service principal, if it exists.

### R3-3. The hourly `check` history allowlist rejects operations the plan itself causes (measured)

- Claim: section "The jobs", `check`: allowlist `WRITE`, `MERGE`, `CREATE TABLE`, `ADD CONSTRAINT`,
  `SET TBLPROPERTIES` at setup versions only, `OPTIMIZE`; any other operation fails the run and
  notifies. The same plan puts liquid clustering keys on time-keyed tables.
- Measured on a scratch table with `CLUSTER BY (as_of)`, `appendOnly`, one CHECK, an insert, a
  named-key insert-only `MERGE`, `OPTIMIZE`, `VACUUM`: `DESCRIBE HISTORY` reads `CREATE TABLE,
  ADD CONSTRAINT, WRITE, MERGE, OPTIMIZE, OPTIMIZE, LIQUID TAGGING, VACUUM START, VACUUM END`. After
  an unset the same history shows `SET TBLPROPERTIES, UPDATE, SET TBLPROPERTIES`, so the detection
  idea works, including for an unset that is restored before the next hour. But `LIQUID TAGGING`
  follows an `OPTIMIZE` on a clustered table and `VACUUM START` and `VACUUM END` follow any vacuum
  (manual, or by predictive optimization). None is in the allowlist, so the first maintenance on
  `gold.signal` fails `check` every hour after it, and an alarm that is always red is the one an
  owner stops reading. `test_table_guard.py` lists only the operations that must be rejected, so it
  stays green.
- Command: `cd products/foundation/scratch/review3 && uv run --with databricks-sdk python h1.py`
  (creates and drops `workspace.review_ws_r3`; the `history =>` line is the evidence).
- Fix direction: allowlist those three; keep a cursor (the last checked `version`) and state where it
  lives, since the plan says "since the last check" and names no store, and the cursor must not
  advance past a failed check or the alarm fires once. `test_table_guard` gets a recorded history of
  a clustered, optimized, vacuumed table as a must-pass fixture.

### R3-4. `test_features_parity` cannot go red for its named mutation, and its 03:30 assertion contradicts the formula

- Claim: Tests table, `test_features_parity.py`: at 03:30 and 11:30 the live path uses lead `k+2`
  "and the same values as 21:30 the previous evening's knowledge allows"; the mutation is "smallest-
  usable lead per hour".
- Reading, run: under `P = 24` the smallest usable lead for a target's last hour equals `k+2` at every
  `:30` except 23:30. At the three instants the test uses (03:30, 11:30, 21:30) the mutation and the
  fixed lead are identical for all seven horizons, so the mutation leaves the test green. It differs
  only at 23:30, which no test case names. (At `P = 20` it differs from 19:30, and 21:30 is the one
  tested instant that sees it, which is why the test looks adequate if `P` is lowered.)
- The "same values" half: features for target `T` at 03:30 on day `t` use lead `k+2`; at 21:30 on day
  `t-1` the same `T` is horizon `k+1`, so lead `k+3`. A different lead is a different forecast, so
  the equality assertion fails on a correct build, and the test has to be weakened to pass.
- Command: `cd products/foundation/scratch/review3 && python3 ul3.py` (prints the hours and horizons
  where the mutation differs, and which of 03:30, 11:30, 21:30 are among them).
- Fix direction: tested instants 23:30 and one hour in 00:30 to 02:30; assert the lead column, not
  equality across instants; add the `P = 28` case from R3-1.

## should_fix

S1. The fill-signature expectation has two readings and neither checks what the plan says. Section
"Forecast known_at": the rule is "for each `(cbsa_code, valid_time)` in an envelope", before the
`known_at <= fetched_at` filter. On the 18:35 envelope that gives 612 rows per location, so it would
fail every update; after the filter it gives 0, which is vacuous at any `P >= 12` and bites only if
`P` is set too low. The second reading is the useful one (it is the guard against a mistyped `P`),
but then lead 0 has to be reachable, and `silver.forecast_hourly` drops it. Say which, and say where
lead 0 is read. Measured: `python3 an.py` second line.

S2. First sighting by `dropDuplicatesWithinWatermark` keeps an arbitrary one of the duplicates inside
one micro-batch, so a catch-up or full refresh over many envelopes stores any `fetched_at`, not the
first, and the test's "the first `fetched_at`" passes by input order. Values are immutable (805
`P = 24` values compared between the 18:07 and 18:35 fetches: 0 differ), so the damage is the stored
`fetched_at`, which the fill signature reads. `AUTO CDC` SCD1 already used in this plan, sequenced by
negative epoch of `fetched_at`, keeps the earliest deterministically and removes the 10-day watermark
constant that is coupled to `past_days` and `forecast_days`. Read, not run; the stage 3 probe covers
whether the function exists in a streaming table.

S3. The plan's own volume figure: "about 400 new rows an hour (50 points x 8 leads x 1)". Leads are
1 to 7 (lead 0 is excluded, 8 is null), so 350. Measured 805 kept per location per fetch at `P = 24`,
and 7 first sightings an hour per location.

S4. Yahoo is blocked again: 429 at 18:35 UTC to the exact request shape the plan sends (SPY,
`range=5d`, browser User-Agent), the seventh in a row across the rounds. The plan's only answer is
eight attempts for history and a counted gap for the daily feed. If history never lands, the
residualization against SPY and XLK cannot run and there is no exit named, and the steady feed gives
`stale_prices` on every decision. Add a stage 3 gate (history landed, or the owner is asked) and name
the second source for SPY and XLK or say there is none. Stooq is not usable headless (PLAN.md).

S5. A steady-Yahoo gap defeats the "closes through `t-1`" claim in the one case that matters:
the gap session's bar is filled by `range=5d` at 22:20 on session `t`, which is after the 21:30
decision, so every live hour of `t` holds for `stale_prices` while the backtest sees the bar at
`close + 24 h`. Conservative, but a parity break; a test case with a gap in `test_features_parity`
makes it visible.

S6. `stale_prices` says "close `t-1`"; on Saturday, Sunday and Monday `t-1` as a calendar date is
not a session. State "previous session" in the `SignalModel` base-class text, not only in the price
section.

S7. Silent hiding remains when sources disagree: a disagreeing source "lends no time and warns", so
for a stretch where the sources differ by more than 0.5% the backtest loses those sessions with only
a warn. Measured the two sources agree exactly on 11-13 and 11-16 for CDW (`evidence/2026-11-17`
Yahoo sample against `review2/av-cdw.json`), so the case is rare, not absent. Make the stretch count a
`check` metric.

S8. ERA5 bounds. The steady validator is correct against today's body (measured, 18-day window:
mean null 11-12 to 11-17, max and min null 11-11 to 11-17, no null before the suffix, suffix at most
7 of the allowed 10). But the lower bound `date + 6 d 18 h` is a `fail` taken from one sample at one
hour; ERA5T documents five days, and one early day halts `weather_observed_daily`. Stage 3 measures
no ERA5 arrival lags; add two weeks of 03:05 first-seen lags to its exit and make the bound a warn
until then. An isolated mid-window null (not a suffix) lands nothing for 14 days; say so or allow a
flagged gap.

S9. Price revision: `known_at` is the first sighting but nothing says which `close` the MV keeps when
a later envelope carries a revised close for the same bar. Keep the first-seen close, or the early
`known_at` carries a later value.

S10. `test_yahoo_daily_backoff.py` runs on a fake clock in one process. The backoff crosses runs
through a state file; add a restart case and the mutation "ignore the state file". State whether the
429 backoff is per ticker or shared (one 429 after SPY landed: is SPY called again).

S11. `test_pipeline_dev` is the only test of AUTO CDC, expectations and the watermark and runs by
hand on the Mac; nothing in CI turns red if it rots. Note it as a release gate in the gates command
list, not only in prose.

## simplify

- Stage 3's `measure-lead-fill --phases 4` becomes a query over the hourly envelopes (R3-1). One
  fewer command, a better measurement.
- `silver.forecast_hourly` first sighting as SCD1 (S2); one pattern for three tables.
- The independent fill signature (S1) and the `+12 h` bound check two things that the filter makes
  empty at `P = 24`; keep the one that can fire (the signature on post-filter rows) and drop the
  other, or state what each catches.

## Round 2 items

| Item | Result | Section and evidence |
|---|---|---|
| R2-1 owner decisions | Closed | "Ingestion" table, "The price adapter" (AV every hour on CDW, Yahoo Mac daily for SPY and XLK with cadence, backoff, first-seen `known_at`), F5 to F7, Questions reduced to 2. `grep -n "hour mod 3\|Mac, once\|Yahoo, once"` finds nothing. Residue: Yahoo still 429 (S4, S5) |
| R2-2 lead fill | Closed at the measured phase | "Forecast known_at": `P = 24` keeps no fill row (measured: 805 kept values per location, 0 within the fill zone, 18:35). Residue: how `P` is set (R3-1), the signature (S1) |
| R2-3 volume | Closed | "`silver.forecast_hourly` holds first sightings": key without `fetched_at`, 350 new rows an hour (the plan says 400, S3). Dedup semantics S2 |
| R2-4 ERA5 trailing nulls | Closed | "Landing, validation": suffix at most 10 days, none before it; `first_seen` needs all three variables; `era5-now.json` must-land. Measured on a fresh body today (S8 for the bound) |
| R2-5 price `known_at` | Closed | "Price known_at, and the minimum across sources": MV, minimum over sources agreeing within 0.5%; `test_prices_overlap`. Residue S7, S9 |
| R2-6 live lead, horizon 6 | Closed in design, open in the test | "The fitted lead and the horizon cap": fixed `k+2`; `previous_day8` all null (measured r3 by the plan); horizon 6 as `hold`. Test cannot go red (R3-4); `P > 24` (R3-1) |
| S1 ledger spare | Closed | no slot 25; slots `00` to `23` |
| S2 Files API | Closed | `put_if_absent` on status alone; `test_files_put` |
| S3 append-only wording | Not closed | R3-2 (MODIFY allows `SET TBLPROPERTIES`), R3-3 (allowlist) |
| S4 in-batch duplicate | Closed | `score` asserts a unique frame; `test_score_frame` |
| S5 calendar end | Closed | measured: `get_calendar("XNYS", start="2013-01-01", end="2035-12-31")` gives `last_session` 2035-12-31, 5,780 sessions, 2035-07-04 not a session |
| S6 return window | Closed | "No lookahead": enter close `t+1`, exit close `t+2` |
| S7 service principal | Closed | table in "Unity Catalog layout and identity"; F18 |
| S8 second phase | Not closed | scheduled, but the schedule samples one phase (R3-1) |

## The brief's list, each point

- Forecast `known_at = (v - 24N h) + P`, `P = 24 h`: correct at the measured phase; the setting rule is R3-1.
- Dropped lead fill: measured 0 fill rows kept at `P = 24` on the 18:35 body; signature S1.
- First-sighting `forecast_hourly`: key and volume right; dedup S2; lead of `k+2` for `k = 5` needs the 00:05 or 23:05 fetch (a double miss of both gives `stale_forecast`, one fetch of slack).
- ERA5 trailing-null validator: closed; bound S8.
- `prices_daily` minimum across agreeing sources: closed; S7, S9.
- Yahoo daily backoff window: the window (10 min doubling to 2 h, to 13:00 next day) is bounded and the test can go red for both mutations; S4, S5, S10.
- Fixed `k + 2` and horizon 6 held: holds while `P <= 24` (R3-1); parity test R3-4.
- 21:30 UTC shared instant: after the close in both regimes (20:00 or 21:00 UTC) and after half-day closes (17:00 or 18:00 UTC), and a `:30` grid point. Holds. Live hours before the prior bar is visible differ from the backtest; S5, S6.
- Privileges plus hourly `check`: R3-2, R3-3.
- Tests: 43 listed, 43 counted in the front matter.

## Whether each of the 43 tests can go red

Can go red for the stated mutation, by reading the mechanism: `test_om_cost`, `test_ledger`,
`test_av_ledger`, `test_backfill_driver`, `test_http_retry`, `test_files_put`, `test_landing_key`,
`test_validate_before_land`, `test_secrets_redaction`, `test_price_bars`, `test_sessions`,
`test_run_known_at`, `test_known_at`, `test_no_lookahead`, `test_as_of_grid`, `test_index`,
`test_signal_model`, `test_score_frame`, `test_analysis_stats`, `test_backtest`, `test_metros_seed`,
`test_setup_ddl`, `test_bundle_schema`, `test_open_meteo_payloads`, `test_price_payloads`,
`test_bronze_envelope`, `test_first_seen`, `test_prices_overlap`, `test_silver_transforms`,
`test_gold_views`, `test_bundle_validate`, `test_volume_landing`, `test_setup_rerun`,
`test_signal_table`, `test_recommendations_table`, `test_agent_contract` (36; read, not run: no code
exists).

Cannot, or can stay green on a wrong build, or red on a right one:

- `test_features_parity`: R3-4 (mutation equivalent at the tested instants; equality across leads).
- `test_writer_privileges`: R3-2 (asserts a refusal the vendor docs say will not happen; skipped under the fallback).
- `test_table_guard`: R3-3 (lists rejections only; the allowlist's false positives are invisible).
- `test_silver_known_at_bounds`: S1 (the fill-signature case is vacuous or always red by reading).
- `test_forecast_first_sighting`: S2 (passes by input order in one batch).
- `test_yahoo_daily_backoff`: S10 (no restart case; no state-file mutation).
- `test_pipeline_dev`: runs only by hand (S11); can go red, but nothing gates on it.

## What held

- `put_if_absent` status-only classification, the 24-slot ledger, calendar to 2035, `score` frame
  assertion, and the removal of the 46,000-rows-an-hour key.
- Previous Runs values are immutable once real: 805 values compared across two fetches 28 minutes
  apart, none differ (one pair of fetches; not a proof over days).
- CHECKs reject a flip and a NULL signal action with a real `action` (re-measured; `never_flip` fired
  with `signal_action` NULL), `MERGE` insert-only runs, `DESCRIBE HISTORY` records the unset, the
  `UPDATE` and the restore, which is what the detection design needs.
