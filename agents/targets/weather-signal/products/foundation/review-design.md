---
slug: foundation
target: weather-signal
task: design_review
reviewer: developer-reviewer
reviewed: 2026-11-17
plan: products/foundation/plan.md (no commit; folder not versioned per slug)
verdict: revise
must_fix: 8
---

# Design review: weather-signal foundation

Verdict: revise before any code. Eight must-fix items; two are contradicted by a measurement made for
this review, three by a reading of the plan against itself, three by Delta/Files/CLI behaviour that
the plan asserts and no probe backs. Nothing was created in the workspace and no job was run. Probe
outputs are in `products/foundation/scratch/review/`.

Measured here (2026-11-17 17:40 to 17:50 UTC, Mac): one ERA5 archive call, five Yahoo calls, one
credential-less `databricks bundle validate`, two documentation page reads. Everything else is read
from the plan, marked "read" below.

## must_fix

### M1. ERA5 `known_at = D + 5 days` leaks: measured availability is D + 6 or later

- Claim: plan "No lookahead" table, row "ERA5 observed day `D`: `D + 5 days, 00:00 UTC`".
- Evidence (measured): archive API, NYC, `models=era5`, `daily=temperature_2m_mean`, asked at
  2026-11-17 17:42 UTC. Last non-null day is 2026-11-11; 11-12 to 11-17 are null. By the plan's rule
  11-12 would be known at 2026-11-17 00:00, 17 hours before this call. `scratch/review/era.json`.
- One sample; the lag is documented as "5 days delay" without a definition, and it can vary.
  Backfilled history has no first-seen time, so the rule cannot be corrected after the fact.
- Command:

      curl -s 'https://archive-api.open-meteo.com/v1/archive?latitude=40.71&longitude=-74.0&start_date=2026-11-05&end_date=2026-11-17&daily=temperature_2m_mean&models=era5&timezone=GMT'

- Fix: set the lag to D + 7 days (a margin over the measured 6), and record the first `fetched_at`
  at which each day is non-null from the first live run, so the backfilled constant is replaced by
  a measurement. `test_known_at` pins the constant to itself (see Tests), so it will not catch this.

### M2. `as_of` is the top of the hour, the hour's own data has `known_at` after it, and no mechanism makes `as_of` a column

- Claim: invariant section; live forecast `known_at = fetched_at`; job cron `0 5` and Mac minute 25;
  `as_of` "UTC, top of hour"; `visible` filters `known_at <= as_of`; `score_check` reads
  `gold.signal` "for this as_of".
- Reading: the live forecast for hour `T` is fetched at `T+0:05` (or `T+0:25` from the Mac), so its
  `known_at > T`. `visible(df, T)` drops it. The signal for `T` is built from the previous hour's
  fetch, and the 3 h forecast-freshness bound (F8) hides that. If instead `as_of` is set to the fetch
  time, `key = h{HH}`, `fn_agent_inputs(as_of TIMESTAMP)` and `recommendations.as_of` are no longer
  the top of the hour.
- Also unspecified: `gold.features_daily` and `gold.signal` are materialized views keyed
  `(as_of, target_date)`, but `visible(df, as_of)` takes one scalar. Nothing says where the `as_of`
  grid comes from (hourly for live, daily close for the backtest). `current_timestamp()` in an MV
  forces full recompute; a Python model UDF does the same (read from docs, not run).
- Command (finds no definition of the grid or of the hour offset):

      grep -n -i "as_of grid\|as_of =\|top of the hour\|fetched_at" plan.md

- Fix: define `as_of` as the hour whose ingest has finished (the fetch hour, `known_at <= as_of + 59m`
  by construction is wrong; use `as_of = fetch hour + 1`), say so in the key, the table and
  the test, and give the MV an explicit `as_of` calendar table to join against.

### M3. The forged-`known_at` canary cannot make the gold expectation fail, so `test_pipeline_dev` is unsatisfiable as written

- Claim: "No lookahead" by canary: "the same feature with a forged early `known_at` must make the
  expectation in `gold.features_daily` fail the update"; `test_pipeline_dev` mechanism.
- Reading: the expectation is `max_input_known_at <= as_of`, computed from the claimed `known_at`,
  after rows pass through `visible`. A forged EARLY value satisfies it. The only silver check on
  `known_at` is `<= fetched_at` (forecast table only), which an early value also satisfies.
  Nothing checks that `known_at` is not earlier than the source's own valid time.
- Command:

      grep -n "known_at <= fetched_at\|max_input_known_at <= as_of\|forged" plan.md

- Fix: in each silver table, an expectation (action fail) that recomputes `known_at` from the source
  timestamps with the same function and compares (prices: `>= close + 15 min`; hourly bar:
  `>= bar_end`; forecast: `>= valid_hour - 24N h + margin`; ERA5: `>= D + lag`). Plant the forgery in
  an envelope, not in a gold row.

### M4. `gold.recommendations`: the second invariant is not enforced by Delta, and concurrent insert-only MERGEs can duplicate a key

- Claim: "Delta enforces both, so a bad agent run can't write around them"; F10 "append-once by
  MERGE insert-only; Delta commit is atomic".
- Reading, signal_action: `never_flip` is `action = signal_action OR action = 'hold'`, where
  `signal_action` is a column the agent itself writes. A row `signal_action='buy', action='buy'`
  passes every CHECK while `gold.signal` says `hold`. A CHECK cannot reference another table.
  `test_recommendations_table` "flip sell to buy rejected" tests only the self-contradicting row.
- Reading, concurrency: the primary key is informational (the plan says so). Two agent processes
  (launchd run still alive when the spool drain or an operator rerun starts, F9/F10 retries) can both
  commit an insert-only MERGE for one key; Delta's isolation does not serialize two inserts that read
  no common row. Read from Delta semantics, not run (no table creation allowed here).
  No test in the plan runs two writers.
- Command:

      grep -n "signal_action" plan.md      # always a value the agent supplies
      grep -n -i "concurrent\|flock\|lock" plan.md   # no writer exclusion in the agent section

- Fix: write by `INSERT ... SELECT` from `gold.fn_agent_inputs(as_of)` so `signal_action`,
  `horizon_days` and `signal_model_uri` come from the table and the agent supplies only
  `downgrade` (bool), `rationale`, `trace_id`; take a single-writer lock on the Mac (`flock` on one
  file) and add a two-process test; set the table's isolation to `Serializable` and test that the
  second commit fails (verify on `dev` before relying on it).

### M5. Landing key collisions and an unvalidated first writer

- Claim: Ingestion, "Landing, idempotency": path `{source}/{yyyy}/{mm}/{dd}/{key}.json`, `key = h{HH}`
  for hourly feeds, upload with `overwrite=False`, F1/F2 "AlreadyExists counts as done".
- Reading, collision: three Yahoo tickers and (if `source` is `yahoo`) the hourly and daily feeds
  share `yahoo/2026/11/17/h14.json`. The second ticker gets AlreadyExists, which the plan defines
  as success, and its data is never landed. `test_raw_envelope` asserts path is a function of the
  request, not that two different requests give two paths.
- Reading, poison: only HTTP 200 is landed (F4), with no check that the body parses or has the
  expected rows, and the volume is "never rewritten, never deleted by code". A 200 with an empty or
  partial body occupies the key for good; the bronze expectation then drops it (`http_status`,
  `sha2`) and the hour is a permanent gap that a retry could have filled.
- Reading, hash: the bronze expectation is `sha2(body) = body_sha256` while the envelope holds the
  "decoded `body`". Re-serialised JSON does not reproduce the response bytes, so either every row
  fails the expectation or `body` is a string; the plan does not say which.
- Command:

      grep -n "yahoo/\|{key}\|h{HH}\|body_sha256\|sha2" plan.md

- Fix: key = hash of the full request for every feed (hour in the directory, not the key); validate
  (parseable, expected row count, no nulls beyond the documented gap) before landing and land nothing
  otherwise; store `body` as the original string; add a test that 50 distinct requests give 50
  distinct paths.

### M6. `setup` is not idempotent or atomic: `ALTER TABLE ADD CONSTRAINT` after `CREATE TABLE IF NOT EXISTS`

- Claim: setup creates `gold.recommendations` with `CREATE TABLE IF NOT EXISTS` followed by four
  `ALTER TABLE ... ADD CONSTRAINT`.
- Reading: `ADD CONSTRAINT` fails when the constraint exists. A run stopped between statements
  (the quota shutdown F13, a network drop) leaves a table with some or none of the CHECKs, and the
  rerun errors on the first constraint that exists and never adds the rest. The agent then writes to a
  table that does not enforce what the design says it does, and nothing at agent start checks.
- Command:

      grep -n "ADD CONSTRAINT\|IF NOT EXISTS" plan.md

- Fix: declare all four CHECKs inline in the `CREATE TABLE` (supported in Databricks SQL, to be
  confirmed on `dev`), and have the agent read `DESCRIBE DETAIL` / `information_schema.table_constraints`
  at start and refuse to run if any is missing.

### M7. `test_bundle_validate` cannot pass on the linux leg: `bundle validate` needs credentials (measured)

- Claim: Tests section: "`bundle validate` needs no credentials beyond a host and runs in both";
  the test is listed `ci: [linux, macos-local]`.
- Evidence (measured): a scratch bundle with only `workspace.host` set, `HOME` and env cleared:

      cd scratch/review/b && env -i PATH="$PATH" HOME="$PWD/../home" ~/.local/bin/databricks bundle validate -t dev

  Output: `Error: failed during request visitor: default auth: cannot configure default credentials`,
  `Found 1 error`. CLI v1.26.0.
- Fix: put the test on `macos-local` only and run `databricks bundle schema` plus a YAML-schema check
  on linux, or give CI a token (Free Edition has no service principal; a personal token in a secret
  is an owner decision).

### M8. Yahoo 429 is not cured by a browser User-Agent, and the retry budget is shorter than the block (measured)

- Claim: Yahoo adapter: "sends a browser User-Agent, because the measured call without one returned
  429"; Retries: 3 attempts, backoff 2 s, 8 s, 30 s.
- Evidence (measured): with a browser User-Agent, `interval=1d&range=5d` for CDW returned 429 at
  17:43, 17:44, 17:46 and 17:47 UTC, and `interval=1h&range=5d` returned 429 at 17:46, after a 200
  for the hourly call at 17:32. No `Retry-After` header; body `Too Many Requests`.
  `scratch/review/yd2.h`.
- Reading: the three attempts span about 40 s, so they cannot outlast a block of minutes. The daily
  feeds run "once a day after 22:00 UTC"; if that hour's fetch fails and no later hour retries, the
  day's close is missing and prices go stale for the next session. The plan does not say the daily
  feeds are retried every hour until landed.
- Command:

      UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
      curl -s -o /dev/null -w '%{http_code}\n' -A "$UA" 'https://query1.finance.yahoo.com/v8/finance/chart/CDW?interval=1d&range=5d'

- Fix: daily feeds are "land if missing for the latest completed session", attempted every hour from
  22:00 on both the job and the Mac; 429 backs off per feed for 10 minutes across runs (a state file),
  not inside one call; F4 states that a missing day is a counted gap, and the owner is told Yahoo
  blocks without a published reset.

## should_fix

1. Spool contradiction (F2/F3). When the other writer wins, the local envelope has a different
   `fetched_at`, so F3's hash comparison always says "differ", logs `spool_conflict` and keeps it
   forever while F2 says "retry next hour". The spool grows and retries without bound, against the
   plan's own rule that every wait is bounded. Drop the spool (see simplify) or define "other writer
   won" as terminal: delete the local copy without comparing.
2. Quota shutdown (F13) contradicts "Staying inside the quota". The first says the agent writes
   nothing to UC; the second says the agent writes `hold` with `stale`. Databricks Connect serverless
   needs the same compute that the quota shuts, so the second is impossible. The docs page says the
   shutdown lasts "the rest of the day" and, "in extreme cases", the rest of the month; the plan
   assumes a day. State the gap rule (a missing `recommendations` row means no decision, and the UI
   shows the gap), and what `agent_runs` records when it cannot be written (the Mac's local log).
   F9's "write a spool record" does not say what the record holds or how the catch-up uses it.
3. "Files API is control plane" (F13) is asserted. Whether Files API volume writes count against the
   daily quota is unmeasured; the plan's fallback path rests on it. Probe on `dev`.
4. Live and backtest features are not the same distribution. The backtest uses forecasts at least
   `k+1` days old (previous_day(k+1)); live uses the freshest forecast (lead `k` days). The design
   note's "same model, so live features come from the distribution the model was fitted on" is true of
   the model and false of the lead. A live-fresh forecast is more accurate than the one the model was
   fitted on. Either feed live features through `previous_day(k+1)`-equivalent values (the live
   forecast fetched 24(k+1) h earlier) or state the shift. Also, after the backfill the Previous
   Runs feed is never refreshed, so no new out-of-sample forecast days accrue except from live data.
5. `gold.signal` as a materialized view over all history, scored by `cdw_signal@champion`, rewrites
   every historical signal when the alias moves, and an MV does not refresh on an alias change (read
   from docs). `recommendations.signal_model_uri` then disagrees with the table it was derived from.
   Keep live signals in an append-only table with `model_version` as a column; keep the backtest
   separate.
6. Yahoo daily partial-bar rule is undefined. The rule `bar_start + interval > fetched_at` applied to
   `1d` with a bar timestamp at the 13:30 UTC open drops today's bar even after the close, so the
   close lands one day late, and `known_at = close + 15 min` is never the operative value. The
   hourly rule has a related edge: the last half-hour bar (15:30 to 16:00 ET) has
   `bar_start + 1h` at 21:30 UTC, after the close, so it is dropped until 21:30. Both are safe, not
   leaks; define completeness from the session calendar.
7. `X-RateLimit-Remaining` and `Reset` are a 60 s window (measured: `X-RateLimit-Limit: 600.0`,
   `X-RateLimit-Window: 60`). F6's "sleep to `Reset`" holds the per-minute budget only; the hourly
   (4,000) and daily (8,000) ceilings need a ledger the plan does not name. Reconstruct it from
   envelopes' `fetched_at` and `ratelimit_cost` at start, and count the Mac fallback's calls (same IP)
   and failed calls (not recorded as envelopes). The daily margin is thin: 8,000 backfill plus about
   1,300 live on the Mac's IP is 9,300 of 10,000.
8. Open-Meteo's free tier also has 300,000 calls a month (pricing page, read 2026-11-17); the plan
   lists three limits. The ~20,000 weighted calls fit; the figure checks: 50 x 13,100/14 x 0.3 =
   14,036 and 50 x 2,065/14 x 0.8 = 5,900 (formula measured against three headers in the plan, and one
   more here: archive 13 days x 1 var cost 1.0). The free tier is non-commercial; question 1 is
   correctly raised and should block the demo's public showing, not only a payment method.
9. Tests that pass or go red for the wrong reason:
   - `test_known_at` pins each constant to itself; a mutation turns it red, a wrong `known_at` such
     as M1 does not. It needs the measured first-seen lag as a fixture.
   - `test_analysis_stats` ("<= 7% over 200 seeds"): at a true 5% rate the count over 200 trials has
     sd about 1.5 points, so the 7% bar sits 1.3 sd out and a correct build fails roughly one run in
     ten (read, computed, not run) unless seeds are fixed. Fix the seeds or widen to 10%.
   - `test_volume_landing`: a two-thread race passes on a non-atomic store most of the time. Use a
     barrier and 50 keys, and run it three times in the control.
   - `test_silver_transforms` exercises a plain function; the pipeline uses `create_auto_cdc_flow`,
     which only `test_pipeline_dev` (macos-local, not in the release gates) runs.
   - `test_backfill_plan` tests the planner, not the pacing loop; add a fake clock test for the
     driver (sleep, ledger, resume).
   - "Every test fails on an empty `main`" is an ImportError; it satisfies fails-on-base without
     showing the test checks anything. The mutation column is the real evidence; run it.
10. Observed-anomaly analysis (2013 to 2020) uses normals from 1991 to 2020, which include the
    window's own future. Benign for a correlation study; state it. ERA5T values are revised after
    about two months, so backfilled (final) values are labelled as known at D + lag; small, state it.
11. Free Edition storage is not quantified in the docs page and the plan does not estimate it. The
    hourly 50-point, 16-day envelope is on the order of 100 to 200 KB (estimated, not measured), about
    1 to 2 GB a year. Measure one and decide retention before the first deploy.

## simplify

- Drop hourly Yahoo bars. They are "not in the analysis" and "not in the model", exist for agent
  context, and are the source of the partial-bar, live-tick, grid and 429 surface (and three calls an
  hour). Daily bars carry the decision. This removes `silver.prices_hourly`, its expectation and half
  of `test_yahoo_bars`.
- Drop the spool. Envelope keys are deterministic and a refetch is cheap; on upload failure, the next
  hour's `--if-missing` simply fetches again. That removes F3 and should-fix 1.
- Normals from 2001 to 2020 instead of 1991 to 2020 cut about 5,000 of the 20,000 weighted calls and
  a day of backfill (arithmetic from the measured formula). The owner should choose; it costs a
  shorter climatology.
- `gold.fn_forecast_index` and `gold.fn_prices` can be one function until stage 7 needs a second
  consumer.
- Fold `agent_runs` into the local log until a UI reads it.

## What held

- The cost formula against the four headers, the backfill arithmetic, and the "three UTC days" figure.
- Previous Runs horizon: the usable lead of `k+1` days at a daily close follows from the plan's own
  table (day `t+k` at lead `N` is known at `(t+k) 23:00 - 24N + 6 h`; `N = k+1` gives `(t-1) 05:00`,
  `N = k` gives `(t+1) 05:00`, after the close). Whether `previous_dayN` means a run initialised
  exactly `24N` h before is unverified; the 6 h margin covers a 6-hourly run cycle but is "expected,
  not measured" in the plan and stays so here.
- DST handling of the daily-close `known_at` (20:00/21:00 UTC); half-days close earlier, so the rule is
  late there, not early.
- Adjusted close used only for returns: ratios between two dates before a later dividend are
  unchanged, so no leak from a rewritten level.
- Unknown never authorizes a delete in F1 to F3: the spool deletion needs an exact hash match.

## Not done

- No second-opinion run (no key file checked for this brief).
- Files API `overwrite=False` atomicity, Delta concurrent MERGE behaviour, CHECK inline creation, and
  MV refresh behaviour are unprobed; no object was created.
