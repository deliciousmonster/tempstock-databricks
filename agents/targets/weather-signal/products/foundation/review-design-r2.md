---
slug: foundation
target: weather-signal
task: design_review
round: 2
reviewer: developer-reviewer (fresh)
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 2, 59,806 bytes)
verdict: revise
must_fix: 6
---

# Design review, round 2: weather-signal foundation

Verdict: revise. Six must-fix items. Four are measured against live services today, one is a
plan-against-plan reading, and one is the owner's decisions not yet applied. Round 1's items are
closed in the design except where noted in the table at the end; two of the closures (M1, M8)
have a new break on the same path.

Measured 2026-11-17 18:07 to 18:25 UTC from this Mac. Scripts and raw output are in
`products/foundation/scratch/review2/`: Open-Meteo, 3 calls (one ERA5 NYC, one Previous Runs NYC,
cost 1.0 each); Alpha Vantage, 1 call (`TIME_SERIES_DAILY`, CDW, key read from the file inside the
script, never in argv or output); Yahoo, 1 call (429); Databricks, schema `workspace.review_ws_r2`
(a few minutes of warehouse SQL plus a volume race), dropped at the end, verified by `schemas list`.
No second-opinion run. Nothing committed or sent.

## must_fix

### R2-1. The owner's decisions are not in the plan

- Claim: the plan rotates one Alpha Vantage call an hour over CDW, SPY and XLK, and uses Yahoo "once".
  The owner (decisions.md, last line) says CDW every hour on Alpha Vantage, SPY and XLK daily from
  Yahoo. Section "Alpha Vantage budget" (`hour mod 3`), table "Ingestion" (Yahoo "Mac, once"),
  "Yahoo, once", F6, Question 4, `test_av_ledger.py` ("`hour mod 3` picks the ticker"), the Item map
  row "owner, AV hourly", and "Alpha Vantage preferred" in `silver.prices_daily` all say otherwise.
- What breaks, beyond wording: Yahoo becomes a steady feed and the plan has none of it. No writer
  (the job's serverless IP is untested against Yahoo; the Mac is the only writer measured), no
  cadence, no `known_at` (the plan has only `close(s) + 24 h` for history), no ledger or key rule for
  it, and F6 stops after eight attempts, which suits a one-off backfill and not a daily feed.
  Yahoo returned 429 again at 18:08 UTC with a browser User-Agent, a sixth block in a row counting
  round 1. Skew: if the steady Yahoo poll lands after the close, SPY/XLK bar `t` is first seen near
  `close + 15 min`, while the backtest's constant is `close + 24 h`; live decisions then carry a
  control a day fresher than the one the model was fitted on. The decision for `known_at` of a
  steady Yahoo bar (first-seen, like Alpha Vantage, polled once a day at a fixed hour) has to be
  made and `features.build` parity tested on it.
- The other two decisions fit. Normals 1991 to 2020 is the plan's recommended option and its
  backfill sizing (line 308), so only Question 3 needs deleting. The service principal: the plan
  keeps `run_as` as the owner today and asks to try one (Question 2), which fits "try, fall back";
  what it lacks is the fallback mechanics (see S7).
- Command:

      cd products/foundation; grep -n "hour mod 3\|Mac, once\|Yahoo, once\|Question\|4\. One Alpha\|AlphaVantageDaily\|Alpha Vantage preferred" plan.md
      tail -1 ~/Developer/databricks/agents/state/decisions.md

### R2-2. The lead-fill rule keeps lead-fill values; `test_lead_fill` cannot both pass and prove it (measured)

- Claim: section "Ingestion, Lead fill": keep `previous_dayN` only when `valid_time - 24N h + 6 h <=
  fetched_at`. The silver expectation "lead-fill rows absent (fail)" is the same rule, so it does
  not check it. The measured boundary does not follow the rule.
- Measured: NYC, 50-point feed shape, two fetches (17:55 and 18:07 UTC). For N = 3 the last real
  value is `2026-11-20 02:00`; from 03:00 on each `previous_day3` equals the latest run's value.
  The rule keeps through 11:00 (12:00 in the second fetch), so it keeps 9 to 10 fill hours. For N =
  4 to 7 the first fill hour is 06:00 and the rule keeps 6 to 7 fill hours each. For N = 1 and 2
  the rule is exact or one hour conservative. The real boundary sits about 13 h before the fetch
  for N >= 4 and 16 h for N = 3, against the rule's 6 h, and was identical in the two fetches. One
  location, one time of day; the shape tracks the model-run cycle, so a second phase is needed
  before a margin is chosen.
- Effect on I1: a kept fill row is labelled `known_at = valid_time - 24N h + 6 h` but holds a value
  from a run published later, by up to about 9 h. `visible` at an `as_of` inside that window
  returns information that did not exist. `test_lead_fill.py` says the recorded 2026-11-17 payload's
  "values equal to the latest run" are dropped; on the plan's own rule that assertion goes red for a
  correct build, and a test weakened to match the rule would go red only for the mutation "keep
  every non-null".
- Command:

      cd products/foundation
      python3 scratch/review2/leadfill.py scratch/review2/prev-now.json 2026-11-17T18:07
      python3 scratch/review2/leadfill.py scratch/live-prevruns-nyc.json 2026-11-17T17:55

  The column `fill-hours-kept-by-rule` is 0, 0, 9, 6, 6, 6, 6 and 1, 0, 10, 7, 7, 7, 7.
- Fix direction: drop by a margin taken from several days of first-fetch measurements per model-run
  phase (at least 12 h, probably 18 h), or keep only rows where `previous_dayN` differs from the
  lead-0 column plus a margin; make the silver check a different computation from the parser's.

### R2-3. `silver.forecast_hourly` grows by about 46,000 rows an hour, against "a few thousand new rows"

- Claim: section "Staying inside the quota" says incremental updates over "a few thousand new rows";
  the table gives `silver.forecast_hourly` as streaming append with key `(cbsa_code, valid_time,
  lead_days, fetched_at)`. Every hourly envelope repeats the 24 past hours and 8 days ahead, and a
  kept row is a new row because `fetched_at` is in the key.
- Measured: kept rows per location per fetch are 924 and 931 under the plan's rule (script above,
  "kept rows per location"); times 50 is about 46,000 an hour, 1.1 million a day, 400 million a year,
  into a table `forecast_daily` re-aggregates from. Previous Runs values are immutable once real, so
  only the first sighting of each `(cbsa, valid_time, lead)` carries information: about 350 new rows
  an hour.
- Command: `python3 scratch/review2/leadfill.py scratch/review2/prev-now.json 2026-11-17T18:07 | tail -1`
- Fix direction: key without `fetched_at`, insert only when absent, and make the fill filter right
  first (R2-2) so a fill row is never the first sighting.

### R2-4. Steady ERA5 cannot land: the validator rejects its trailing nulls (measured)

- Claim: section "Landing, validation": for Open-Meteo, "no nulls outside the known gap and the lead
  fill"; steady ERA5 asks "last 14 days". `silver.era5_first_seen` then needs a landed steady envelope.
- Measured at 18:07 UTC: the archive call for NYC, 2026-11-03 to 2026-11-17, returns
  `temperature_2m_mean` null for 11-12 to 11-17 (six days), and for 11-11 the mean is 12.3 while
  max and min are null at D + 6 d 18 h. No steady response will ever be null-free, so the validator
  lands nothing, `era5_first_seen` stays empty, and F8 ("unevaluable: fail") then fails the update
  daily. The plan names two exceptions to "no nulls" (a gap, lead fill) and ERA5's trailing nulls
  are neither. `test_validate_before_land.py` lists three cases and none is a steady ERA5 body, so
  it stays green.
- Second consequence: the lag differs by variable. "All 50 points non-null" in `era5_first_seen`
  does not say for which of the three variables; if it is the mean alone, max and min get a
  `known_at` earlier than they existed. The backfill constant of seven days has about 6 h of margin
  on the max and min of 11-11 on this one sample.
- Command: `python3 scratch/review2/om_probe.py` prints the 15 rows (`era5-now.json` holds them).
- Fix direction: validator accepts a null suffix of at most N days for steady ERA5 and requires none
  before it; `first_seen` is the first fetch where all three variables are non-null; the test gets
  `era5-now.json` as a must-land fixture.

### R2-5. Alpha Vantage's preferred row replaces the Yahoo row and its `known_at`, hiding the newest 100 sessions from the backtest (read, not run)

- Claim: section "The price adapter, Overlap" and the `silver.prices_daily` row: AUTO CDC SCD1,
  one row per `(ticker, trade_date)`, Alpha Vantage preferred; Alpha Vantage `known_at` is the first
  `fetched_at` of any Alpha Vantage envelope containing the bar.
- Reading: the first Alpha Vantage call returns the last 100 sessions, all with first-seen at the
  feed's start. Those sessions overlap the Yahoo history, whose `close + 24 h` is correct and
  early. SCD1 keeps the Alpha Vantage row, so for the 100 sessions before launch `known_at` is the
  launch hour. `visible(df, as_of)` then hides them from every `as_of` before launch: the backtest
  for the most recent five months, the one stretch that is out-of-sample for any later period, sees
  no CDW price (and `stale_prices` holds), with no error. Alpha Vantage's own bar `known_at` is a
  first-seen upper bound; it should be the minimum with Yahoo's, since the close is the same value.
  The warn at 0.5% on the overlap does not touch `known_at`.
- Command: `grep -n "Alpha Vantage preferred\|first .fetched_at. of any\|SCD1" plan.md`
- Fix direction: `known_at = min` over sources that held the same close, or key SCD1 on the bar and
  keep the earliest `known_at`; `test_silver_transforms.py` gets a case with both sources present.

### R2-6. Live `as_of` hours do not use the lead the model was fitted on, and horizon 6 has no input at some hours

- Claim: section "No lookahead": `usable_lead` is `k+1` "at a daily close"; the live grid is minute
  30 of every UTC hour and the agent decides every hour. `test_features_parity.py` compares the two
  paths "for a shared `as_of`", and the backtest grid (close + 15 min, 20:15 or 21:15 UTC, 17:15
  or 18:15 on half days) shares no instant with the `:30` grid.
- Reading from the plan's own rule, run: for `k = 6` `usable_lead` is 8 at 00:30 to 04:30 UTC, which
  has no column (the feed stops at `previous_day7`), and 7 otherwise; for `k = 0` it is 2 at those
  hours and 1 otherwise. With the measured boundary of R2-2 (13 h in place of 6 h) the 8 and the 2
  extend through 11:30, so half the day's live scores use a different lead from the one fitted. The
  plan says one `gold.signal` row per target date for horizons 0 to 6 per `as_of`; at those hours
  horizon 6 cannot be built, and nothing says whether `score` writes `hold`, skips it, or fails
  `check`. The parity test can only be red on a shared instant, so it is blind to this.
- Command: `python3 products/foundation/scratch/review2/usable_lead.py`
- Fix direction: state which hours decide, or define the live lead as the fitted `k+1` and `hold`
  with `stale_forecast` when it is not yet available; add a parity case at 03:30 and 11:30.

## should_fix

S1. Alpha Vantage ledger: "a 26th refused by construction" holds per UTC day only. The Meta Data says
`US/Eastern`; the reset time of the 25-a-day limit is not documented here and not measured (one
call would not show it). A 24-hour window starting at the provider's reset contains the UTC day's 24
hourly slots plus any spare used inside it, and two spares (one per UTC day, either side of the reset)
make 26. Fix and simplify together: drop slot 25. Every hour re-polls the same last 100 bars, so a
failed hour costs nothing the next one does not repair, and 24 calls in any 24 h window cannot exceed
25 whatever the reset. This also removes F5b's "only the spare may retry" and one test case.

S2. Files API: measured raw, 60 keys, 3 writers behind a barrier, three runs: exactly one 204 per
key, the content is the winner's, 120 losers got 409. So compare-and-set holds on this volume, and
the "expected, unmeasured" wording (section "Landing", framing 9) can be replaced. But 97 of the 120
409s had a plain-text `409 Conflict` body, not `ALREADY_EXISTS` JSON, and `databricks-sdk`
`files.upload` raised `TypeError` from its error parser on some losers (`race.out`). The plan's
"AlreadyExists" test must be on status 409, or a loser is classified "unknown", which for the ledger
means "no call" and is safe, and for an envelope means a pointless refetch. `race2.py`, `race2.out`.

S3. I2 row 3 understates what the append-only table does not stop. Measured on a scratch table with
the plan's `appendOnly` and `never_flip`: `ALTER TABLE ... DROP CONSTRAINT never_flip` succeeded and
a flipped row then inserted; `SET TBLPROPERTIES ('delta.appendOnly'='false')` succeeded and `UPDATE`
rewrote a row (`t1.out`). The agent's identity is the owner's today, so "a table drop by an owner" is
too narrow. F10 reads the properties only at start. Have `check` assert the five properties every
hour and compare `DESCRIBE HISTORY` against an allowlist of operations; say so in the I2 table.
Measured good: NULL in `action`, `signal_action` or `confidence` is rejected by the CHECKs (they do
not pass on unknown), and `SHOW TBLPROPERTIES` lists `delta.constraints.<name>` and `delta.appendOnly`
as the reconcile loop reads them. Inline CHECK in `CREATE TABLE` is not supported ("Only PRIMARY KEY
and FOREIGN KEY constraints are currently supported"), so the stage 3 probe can be closed and the
reconcile loop is the only route.

S4. An insert-only `MERGE` does not de-duplicate its own source: a two-row source with one key
inserted both (`t2.out`). `gold.signal` is written by `score` through such a merge; a frame with
two rows for one `(as_of, target_date)` produces a duplicate that "second score is a no-op" does not
catch. Add `dropDuplicates` on the key and a mutation test. The agent's `MERGE` with named markers
(boolean, double, timestamp, date) ran as written through the statement API and was a no-op on
repeat; Connect's `args=` path is still unrun.

S5. `sessions.csv` comes from `exchange_calendars`, whose default calendar ends 2027-11-17 (measured:
`last_session` 2027-11-17). `trade_date in silver.sessions` is a `fail` expectation, so the pipeline
halts a year from now with no warning. Generate to a fixed far end date and warn, not fail, on a
date past the calendar.

S6. The backtest's return window and fill price are not stated. A decision at close + 15 min cannot
trade the close it has just observed, and CDW's close for the session is itself not known until the
next day (Alpha Vantage, measured: top bar 2026-11-16 at 18:08 UTC on 11-17, market open). Say which
price the position is entered and exited at.

S7. Service principal: add the outcome record the catalog attempt has, and the fallback mechanics (a
bundle variable for `run_as`, the secret-scope ACL, the grants, the agent's Connect credential).

S8. A first-fetch measurement (R2-2) needs at least two model-run phases; schedule it in stage 3
before the margin constant is fixed, not after the first week.

## simplify

- Drop slot 25 (S1) and the Mac `:20` fallback for Alpha Vantage. With all 24 hourly calls on CDW,
  a missed hour repairs itself the next hour, and the fallback can only fire if the job failed before
  claiming.
- `silver.era5_first_seen` and `silver.price_first_seen` are both "first fetch containing X" views;
  one parameterised view reads the same.

## What held

- Delta's `overwrite=false` upload as compare-and-set (S2); CHECKs reject NULL; `SHOW TBLPROPERTIES`
  keys match the reconcile loop; named-marker `MERGE` works; the cost formula and the 77 KB envelope
  (gzip 8.3x in the plan's own measure; not re-measured).
- Alpha Vantage `TIME_SERIES_DAILY` compact: 100 sessions, newest 2026-11-16 while the market was
  open on 11-17, no intraday bar; the plan's `stale_prices` and "prior close" statements match.

## Round 1 closed table

| Item | Round-1 claim | Plan section | State |
|---|---|---|---|
| M1 | ERA5 `D + 5 d` leaks | "known_at bound" table, ERA5 rows | Closed (constants 7 d / bound 6 d / first-seen). New: R2-4 (landing, per-variable lag, 6 h margin) |
| M2 | `as_of` undefined | "`as_of`" | Closed (minute 30 / close + 15 min). New: R2-6 |
| M3 | forged `known_at` passes | "known_at bound", `test_silver_known_at_bounds` | Closed for forged `known_at` and prices. The forecast bound is 6 h under the rule and not independent of it (R2-2) |
| M4 signal_action | CHECK cannot see `gold.signal` | I2, "contract" MERGE | Closed (measured MERGE; see S3 for what it does not stop) |
| M4 concurrency | duplicate key | I2 row 4 | Not reproduced in round 1; stays closed (S4 is the in-batch case) |
| M5 | key collision, unvalidated first writer | "Landing", F1 to F3 | Closed, except the steady ERA5 validator (R2-4) |
| M6 | setup not idempotent | "The contract", F10 | Closed (reconcile; inline form measured unsupported) |
| M7 | `bundle validate` needs credentials | "Tests" | Closed |
| M8 | Yahoo 429 | F6, "Yahoo, once" | Not closed under the owner's decision: Yahoo is steady again (R2-1); 429 measured again |
| framing 1 | sha2 vs parsed body | "Landing", bronze row | Closed |
| framing 2 | append-once | I2 | Closed (S3 wording) |
| framing 3, 5 | streaming/MV split, scoring job | pipeline table, "The jobs" | Closed on read; forecast_hourly volume is R2-3 |
| framing 4, 10 | bitemporal, file trigger | "Alternatives" | Closed (statements) |
| framing 6, 7, 8 | modes, validate, health | "Unity Catalog layout", "The jobs" | Closed on read |
| framing 9 | Files API CAS marked expected | "Landing" | Closed by S2 (now measured; replace the wording) |
| SF1, SF2, SF3 | spool, gap rule, Files API in shutdown | F2, gap rule, "does not do" | Closed |
| SF4 | live lead vs fitted lead | "Ingestion", "No lookahead" | Not closed: R2-2 and R2-6 |
| SF5 | MV scoring | "signal model" | Closed |
| SF6 | daily completeness | "price adapter" | Closed (calendar end, S5) |
| SF7, SF8 | ledger, monthly cap | "Backfill sizes" | Closed |
| SF9 | test weaknesses | "Tests" | Mostly closed; `test_lead_fill`, `test_validate_before_land`, `test_features_parity` can still stay green on a wrong build |
| SF10, SF11 | normals overlap, storage | notes | Closed (statements, 77 KB measured) |
| simplify | hourly prices, spool, `agent_runs` | various | Closed |
| owner, AV hourly | one call an hour | "Alpha Vantage budget" | Superseded by the later owner decision (R2-1) |

## Whether each test can go red

Go red for the stated mutation and the stated reason: `test_om_cost`, `test_ledger`, `test_landing_key`,
`test_no_lookahead`, `test_as_of_grid`, `test_setup_ddl`, `test_silver_known_at_bounds`,
`test_recommendations_table`, `test_signal_table`, `test_volume_landing` (the race can be red; one
passed here on the raw API).

Can stay green on a wrong build, or red on a right one: `test_lead_fill` (R2-2), `test_validate_before_land`
(no steady ERA5 case, R2-4), `test_features_parity` (no shared instant, R2-6), `test_av_ledger` (still
specifies `hour mod 3`, R2-1), `test_price_first_seen` (no Yahoo overlap, R2-5), `test_signal_table`
(no in-batch duplicate, S4).
