---
slug: wmt-switch
target: weather-signal
task: design
track: products
round: 2
written: 2026-11-18
previous: scratch/plan-r1.md
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal
base: ui 9f88ad9 (read in .worktrees/wmt-switch, no commits there)
inputs:
  - review-design-r1.md (M1, S1 to S7)
  - state/decisions.md, the four owner entries of 2026-11-18 from "on O1 (the ticker-stamp survey)" to "schemas raw / daily / signals / app"
  - products/bootstrap/plan.md round 5, review-design-r5.md (R5-1 to R5-4)
  - scratch/plan-r1.md for every measurement not repeated here (Yahoo WMT probe, XNYS calendar, ledger slots, chunk costs)
  - agents/tools/backfill-then-archive.sh (PID 55737) and agents/tools/archive-bronze.py, read only
context_brief: none. No upstream API is new. Citations are `path:line` at ui 9f88ad9.
lanes:
  - {lane: wmt-fetch, slug: wmt-switch, branch: wmt-fetch off ui, carries: "ERA5 plan segments, ERA5_START, HISTORY_START 1991, per-ticker history floor, sessions seed from 1990"}
  - {lane: wmt-switch, slug: wmt-switch, branch: wmt-switch off ui after wmt-fetch merges, carries: "the WMT domain change and the neutral names"}
  - {lane: bootstrap, slug: bootstrap, branch: bootstrap off main, carries: "the schema rename, the fresh dev target, the seed path with retired tickers excluded, one Alpha Vantage caller"}
layers:
  - {name: unit, path: "tests/unit/test_*.py"}
  - {name: spark, path: "tests/spark/test_*.py"}
  - {name: contract, path: "tests/contract/test_*.py"}
  - {name: ui, path: "tests/ui/test_*.py, tests/app/test_*.py"}
  - {name: integration, path: "tests/integration/**/test_*.py (dev workspace, Mac)"}
tests:
  - {name: tests/unit/test_backfill_plan.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_validate_before_land.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_sessions.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_universe.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_retired_tickers.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_index.py, ci: [linux], lane: wmt-switch}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux], lane: wmt-switch}
  - {name: tests/contract/test_price_payloads.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_av_ledger.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_features_parity.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_signal_model.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_signal_backtest.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_champion.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_bundle_schema.py, ci: [linux], lane: wmt-switch}
  - {name: tests/spark/test_ui_views.py, ci: [linux], lane: wmt-switch}
  - {name: tests/spark/test_backtest_view.py, ci: [linux], lane: wmt-switch}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux], lane: wmt-switch}
  - {name: tests/ui/test_history_backtest.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_metro_analysis.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/bootstrap/test_seed.py, ci: [linux], lane: bootstrap}
  - {name: tests/unit/test_schema_names.py, ci: [linux], lane: bootstrap}
  - {name: tests/unit/bootstrap/test_preflight.py, ci: [linux], lane: bootstrap}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local], lane: bootstrap}
  - {name: tests/integration/test_signal_backtest_table.py, ci: [macos-local], lane: bootstrap}
---

# wmt-switch, round 2: Walmart, landed fresh from the raw archive

Round 1 migrated dev in place behind a JSON ticker stamp. The owner ruled that out on 2026-11-18:
WMT lands into a fresh set of tables re-imported from the raw envelopes, built by bootstrap, under
the schemas `raw`, `daily`, `signals` and `app`, and the old dev tables stay as they are until he
retires them. This round drops the stamp, O1, O2 and "Dev migration, in order", answers review r1,
and splits the work into three lanes so the scarce resource, Open-Meteo quota days, starts being
spent before the rest is built.

## The invariant

One stock is named once, and the fresh set holds nothing from before it. `config.PRIMARY = "WMT"`
and `config.BENCHMARKS = ("SPY", "XLP")`; every price read, feature key, model name, view, label and
prompt derives from those names. No CDW or XLK envelope enters the fresh set's raw volume, so no row
of it names either ticker. Every normal is built from ERA5 years strictly before WMT's first session
(1961 to 1990, every year present). Every Open-Meteo chunk and Yahoo history is fetched once, into
dev's existing raw volume, and reaches the fresh set only through the archive.

Where the code breaks it today: `config.py:9` fixes `("CDW", "SPY", "XLK")`, and six modules spell
`'CDW'` by hand (r1, "The invariant"); `index.py:8` takes 1991-2020; `backfill.py:30` sets
`ERA5_START = HISTORY_START` and `history.py:28` sets that to 2013-06-27, so the plan neither holds
the 17 landed 1991-2007 chunks nor reaches 1961 (R5-1); `validate.py:193` refuses a history whose
first bar is after `start`, which a 1991-01-01 start always is; and the archive, once written, holds
every CDW and XLK envelope dev ever landed.

## What changed from round 1

| Round 1 | Round 2 |
|---|---|
| migrate dev in place; JSON `ticker` stamp; views filter unstamped rows | no migration; fresh set from the archive; a real `ticker` column on new tables; no filter |
| feature keys `wmt_ret_*`, model `wmt_signal` | `stock_ret_1d`, `stock_ret_5d`, `spy_ret_5d`, `xlp_ret_5d`; model `stock_signal` (S1) |
| one lane, fetch after the merge | three lanes; the fetch lane is small and starts first (M1) |
| history state key `<T>@<start>` | dropped; the one-time fetch passes `--state` a new file (S2) |
| `prices_daily` filters to `config.TICKERS` | dropped; the seed excludes retired tickers, so none can arrive (S1) |
| owner steps O1, O2 | gone with the stamp and `cdw_signal`'s migration; one new survey, the fresh prefix |

Everything in r1's "Decisions" not named above stands: Yahoo `quote.close` (split-adjusted), the
1961-1990 normals with every year present, the four anchored ERA5 segments, `BENCHMARK_FIRST` and
the `_unlisted` flags, the Alpha Vantage slots (22 SPY, 23 XLP), the backtest from 1991-01-10.

## M1: where the fetch lands, and in what order

The lead preference holds, and the evidence is the backfill's own resume rule. `backfill.send`
decides "already landed" by `files.exists(landing(root, c))` (`backfill.py:246-248`), and the
landing path is a function of source, request and slot (`_slot_time(c)`, `envelope.landing_key`), not
of the fetch time. So:

- Fetching the 36 missing chunks into dev's `dev_bronze/raw` reuses the 17 landed 1991-2007 and 14
  landed 2013+ chunks: 13,891.1 weighted (summed from `om_cost.weighted_cost` over the 36 chunks,
  run in the worktree's venv; r1 printed 13,891.0 from rounded parts).
- Fetching into a fresh volume would send all 67, 25,773.2 weighted (Lead's figure), about two more
  quota days, and would fetch the 31 dev already holds a second time.
- A seeded volume holds the archive's files at the same relative paths, so `backfill --check` on the
  fresh set finds every chunk present without a send (bootstrap, phase 5a).

The fresh set cannot be the destination anyway: its schemas exist only once bootstrap's rename and
target land (lane 3), which is the largest of the three lanes.

**Order.**

1. PID 55737 finishes on its own: it holds `sender_lock`, sends the remaining Previous Runs chunks
   after 00:00Z on 2026-11-19, runs one dev pipeline update and one score run, then
   `archive-bronze.py` writes the first archive to `~/Developer/tempstock/data`. Nothing below sends
   while it runs; a second sender exits `Busy` (75). Its script calls no `ingest`, so it makes no
   Alpha Vantage call (read from the script).
2. Lane `wmt-fetch` merges into `ui` (it is small; next section).
3. From `.worktrees/wmt-fetch`'s Connect venv, in the background, the chain's own loop shape:
   `weather-signal --schema-prefix dev_ backfill --send`, passes until exit 0, 75 stops it.
4. Once, by hand: `weather-signal --schema-prefix dev_ history --tickers WMT,SPY,XLP --state
   <lane scratch>/history-1991.json`. A fresh state file means the untargeted `history.json` (read
   only: three entries, CDW, SPY, XLK, none with `landed_path`) is never consulted. Repeat the one
   pass until all three are `landed` or one is `invalid` (S3).
5. No dev pipeline update and no score run after step 3. The old dev tables stay as the chain left
   them; the new envelopes sit in dev's volume unread by dev's pipeline.
6. `archive-bronze.py ~/Developer/tempstock/data` again. The Lead tells workato-a5 the archive holds
   ERA5 1961-2026 and the WMT, SPY and XLP histories from 1991 (decisions, "weather-signal is the
   single fetcher").
7. Bootstrap's first dev run seeds the fresh set from that archive (lane 3).

**Quota days** (computed from the chunk costs at the code's 7,000 cap; dates expected, not
measured):

| Start | Day 1 | Day 2 | Day 3 |
|---|---|---|---|
| lane merged on 2026-11-19 after the chain exits, about 1,350 left that day (the chain's own estimate) | 1961-1963, 3 chunks, 1,173.2 | 1964-1980, 17 chunks, 6,653.6 | 1981-1990 and the six gap chunks to 2013-06-26, 16 chunks, 6,064.3, then the tails |
| lane merged later; first full day 2026-11-20 | 1961-1977, 17 chunks, 6,652.5 | 1978-1990 and four gap chunks, 17, 6,651.4 | two gap chunks, 587.1, then the tails |

Either way the ERA5 work ends on day 3. The plan sends in plan order with the ERA5 and Previous Runs
tails last (S6, below).

## The lanes

| Lane | Slug | Branch | Carries | Can start |
|---|---|---|---|---|
| 1 `wmt-fetch` | wmt-switch | `wmt-fetch` off `ui` | the fetch code only | now |
| 2 `wmt-switch` | wmt-switch | `wmt-switch` off `ui` once lane 1 merges | the WMT domain change, neutral names | after lane 1 |
| 3 `bootstrap` | bootstrap | `bootstrap` off `main` (its Branches step 3) | bootstrap r5, the amendments below: the rename, the fresh dev target, the seed exclusion | its new modules now; the rename commit after lane 2 merges |

**Who carries what.** The WMT config lives in lane 2, since it is the domain change and every one
of its tests is about the stock. The rename goes to bootstrap: the new schemas exist only in the set
bootstrap creates; the baseline's inventory, the path rule, the destroy residue list and the seed
target all spell schema names; and a rename on its own in `ui` would point every module at schemas
dev does not have. The seed path is bootstrap's, as designed in r5. Lanes 2 and 3 touch the same
files (`views.py`, `setup.py`, `setup_ddl.py`, the pipeline), lane 2 at columns and keys and lane 3
at schema names, so bootstrap's rename is one commit made after lane 2 merges, rebased once.

### Lane 1, `wmt-fetch`

| Module | Change |
|---|---|
| `ingest/backfill.py` | `ERA5_START = date(1961, 1, 1)`, its own constant, no longer `HISTORY_START` (S7); `year_chunks`; `plan(today)` as four segments: calendar years 1961-1990, `chunks(1991-01-01, 2007-12-27, 365)`, `chunks(2007-12-28, 2013-06-26, 365)`, today's `chunks(2013-06-27, today - 8, 365, 3, grid 7)`; the comment at `:29` goes |
| `config.py` | `HISTORY_START = date(1991, 1, 1)`, `BENCHMARK_FIRST = {"SPY": 1993-01-29, "XLP": 1998-12-22}` |
| `ingest/history.py` | `HISTORY_START` from config; `attempt_for` passes `max(HISTORY_START, BENCHMARK_FIRST.get(t, HISTORY_START))` |
| `ingest/validate.py` | `history` checks every session from the first session on or after `start`; and refuses a day-over-day close move of 40% or more, the pipeline's own gate (`pipelines/weather_signal.py:208`), so a bad body is refused at landing, not at the next pipeline update (S3) |
| `seed/build_sessions.py`, `seed/sessions.csv` | `START = "1990-01-01"`, regenerated, 11,577 rows (r1, measured): `history`'s calendar must hold 1991 |

About 80 changed non-test lines, expected. Nothing else in lane 1 names a ticker: the fetch passes
`--tickers`.

### Lane 2, `wmt-switch`

r1's change list by module stands, with these differences:

- Names (S1, the Lead's "cleanest naming"): `config.PRIMARY_KEY = "stock"`; primary-side feature
  keys `stock_ret_1d`, `stock_ret_5d`; benchmark keys from the ticker, `spy_ret_5d`, `xlp_ret_5d`;
  `last_close` from the primary. A later stock change touches `config` only.
- A `ticker STRING NOT NULL` column on `signal` and `signal_backtest`, set from `config.PRIMARY` by
  `score.row` and `signal_backtest.rows`. These are new tables in a new schema, so the guard's
  missing `ADD COLUMNS` rule (`guard/rules.py:11-24`) does not apply. `recommendations` gets none; it
  joins `signal`.
- Views and snapshot: `close`, `ret`, `ticker` read from the rows, no filter. The App reads the label
  from `payload.ticker`.
- Registered model `stock_signal`, built in `jobs.champion` from config; `resources/catalog.yml`
  declares it (and bootstrap's `stock_signal_probe`). `cdw_signal` is not touched; it lives in the
  old dev set.
- `signal_backtest.run_id = h0:<model>:<version>`. The ticker is a column now.
- Dropped from r1: the stamp, `transform.prices_daily`'s ticker filter and `test_prices_overlap`, the
  `history.py` state key and its test, the old-dev migration.

### Lane 3, bootstrap, and its amendments

These are the changes to `products/bootstrap/plan.md` round 5, as its Lead brief should carry them.
The bootstrap plan file itself is not edited here.

**B1. Tickers and models.** WMT, SPY, XLP wherever it names CDW, SPY, XLK. `cdw_signal` and
`cdw_signal_probe` become `stock_signal` and `stock_signal_probe`. "Every CDW price lag is 24.0 h" is
re-measured on WMT at the first dev run.

**B2. Schemas.** `config.Names` and every `fq`, `n.schema`, `n.table` and bundle key move to:

| Schema | Holds |
|---|---|
| `<prefix>raw` | `raw_envelopes`; volumes `raw`, `ledger`, `seed` |
| `<prefix>daily` | `weather_observed_daily`, `era5_first_seen`, `forecast_hourly`, `forecast_daily`, `forecast_fill_check`, `forecast_fill_quarantine`, `forecast_fill_summary`, `forecast_quarantined_days`, `prices_raw`, `prices_daily`, `sessions`, `metros`; the pipeline's default schema |
| `<prefix>signals` | `temp_index_daily`, `normals`, `forecast_index`, `signal`, `signal_backtest`, `recommendations`, `agent_runs`; `v_guard_hold`, `v_recommendation_audit`; `fn_forecast_index`, `fn_prices`, `fn_agent_inputs`; the models; the provider service `claude_agent`; volume `ui` |
| `<prefix>app` | `v_ui_*` views, `v_ui_backtest` included; `fn_ui_*` functions |
| `<prefix>ops` | `guard_state`, `guard_acts`, `guard_incidents`, `fill_alerts`, `pipeline_events` |

The owner's list names four schemas; `ops` is not a medallion name and says what it holds, so it
stays. The agent's functions sit in `signals` beside the tables they read; the `ui` volume holds the
snapshot the App reads, which is beside the signals rather than in `app` so the App's grants stay one
volume and one warehouse. Size: `git grep -n -i -P '(bronze|silver|gold)'` at 9f88ad9 finds 348
lines in 52 files, 137 of them in tests (measured; includes prose and the `agent` branch is not
counted). `test_schema_names.py` asserts no tracked file outside `docs/` history names the three
words.

**B3. The fresh dev target.** `-t dev` from the new code must never read the old deployment state:
with today's `root_path` (`.bundle/weather-signal/${bundle.target}`), its plan would delete
`dev_bronze`, `dev_silver`, `dev_gold` and `dev_ops` with their tables, and phase 4's default-deny
would stop it, so the run could never pass. So target `dev` gets:

- `root_path: .../.bundle/weather-signal/<new prefix without _>`, so the old `dev` state is never
  read; the old set stays reachable from `.worktrees/ui` for the owner's retirement;
- `schema_prefix` the new prefix (survey Q1), and scope `weather-signal-<new prefix>`, because
  `weather-signal-dev` exists and a create would fail;
- `app_prefix: dev-`, set apart from the schema prefix, so adopt binds the existing App
  `dev-weather-signal-ui` and the owner keeps its URL. `Scope` takes `app_prefix` from the target
  for `dev`, from the prefix for `scratch` and `accept`, a `test_scope.py` case.

Old dev's jobs and pipeline keep their names and ids and their paused schedules; nothing in the new
code addresses them. The agent's guard (`hour.py:74` on `agent`) refuses a real hour off the new
prefix, not off `dev_`; that line goes to the agent lane's brief.

**B4. Seed excludes retired tickers.** Phase 5a uploads the manifest's `raw/` paths except
`yahoo` and `alphavantage` envelopes whose request ticker is not in `config.TICKERS`. The ticker is
read from the envelope's recorded request (the path's key is a hash, so the name alone cannot tell);
the seed already opens these envelopes for its price coverage check. An envelope it cannot read or
classify is Unknown: exit 1, nothing uploaded. Phase 5a's done compares the volume with the filtered
set. The archive keeps every file; Workato reads it whole.

**B5. The archive the seed reads is the tool's.** `archive-bronze.py` writes `raw/`, `manifest.json`
and `README.md` only (decisions, "tables/ retired"), and its manifest has `generated_at`, `catalog`,
`prefix`, `sources`, `per_source` and `files`, but no `schema_version` and no `last_forecast_at`
(read, `archive-bronze.py:148-150`). Phase 5a accepts that manifest: `last_forecast_at` is the newest
`fetched_at` among the forecast sources' envelopes, read from the files, and `tables/` is never
expected. `archive export` stays in scope for later archives, keeps the tool's layout, and adds both
fields.

**B6. One Alpha Vantage caller per key per UTC day.** Each scope keeps its own Alpha Vantage ledger
in its own `ledger` volume, so two scopes on one key could each spend 24 (S1, review r1). The rule:
only the fresh dev set calls Alpha Vantage. Old dev's `ingest` is paused (`databricks.yml`
`trigger_pause_status: PAUSED`) and the running chain does not call it. Preflight and phase 12 list
runs of every `*weather-signal-ingest` job on the profile (`jobs list`, `jobs list-runs`) and, when
one other than the scope's own ran in the current UTC day, skip `ingest` for that day with a logged
reason; an unanswered listing skips it too. Seeded runs skip `ingest` already, so the first dev run
never calls. Workato's own key is separate (decisions, 2026-11-18).

**B7. The baseline is written from the fresh dev set.** "Dev must first be brought to the design"
becomes: the first `bootstrap --target dev --seed-from ~/Developer/tempstock/data` builds the fresh
set; the backtest and train run there; the baseline is written from it. R5-1 closes: the baseline
holds ERA5 from 1961 and the plan is segmented, so a `t1_` fetch copy wants the same 67 slots. Its
inventory, grants and path rule name the new schemas: `normalize_path` strips
`/Volumes/<catalog>/<prefix>raw/`, and `t1_raw` cannot collide with `t10_raw` because the strip
includes the trailing `_raw/`.

**B8. The `t1_` fetch run costs five quota days now.** ERA5 1961-2026 is 67 chunks, 25,773.2, plus
Previous Runs; about five days on this Mac's one IP, shared with the fresh dev set's tails. The
cheaper shape: seed `t1_` with every file but the newest ERA5 chunk, the newest Previous Runs chunk
and the three Yahoo histories, so the fetch path runs each source once for about 400 weighted and
three Yahoo calls. The Lead decides; it is a test-scope choice inside bootstrap's rules, not the
owner's.

**B9. Normals, sessions, history.** Normals 1961-1990, every year present; `history --check` and the
seed coverage check name WMT, SPY and XLP with each ticker's floor; `seed/sessions.csv` from 1990
(lane 1). The per-year backtest table, `TRAIN_AS_OF`, `D` and the champion's params are chosen after
the WMT backtest on the fresh set; the CDW figures go. The leap-year paragraph stands.

**B10. R5-2 to R5-4 stand** as review r5 states them; none is changed by the rename except that
`read_files` paths are compared after stripping `dbfs:/Volumes/<catalog>/<prefix>raw/raw/`.

## What a fresh start loses (S1)

Rebuilt from the archive by the pipeline: `raw_envelopes`, every `daily` table, `temp_index_daily`,
`normals`, `forecast_index`. `known_at` reproduces, since `fetched_at` and the slot come from the
envelope body (`transform.bronze`, `transform.py:51-58`). `sessions` and `metros` come from the
packaged seeds.

Not in the fresh set:

| What | In the old dev set | In the fresh set |
|---|---|---|
| live `signal` rows (CDW, and the 2014 test rows) | stay until retired | empty until the first live score; phase 12's one seeded `score --as-of` writes the first row |
| `recommendations`, `agent_runs` | stay | empty until the reinstalled dev agent's first hour |
| CDW backtest `h0:threshold_wf:1`, 3,369 rows | stays; `evidence/2026-11-18/backtest/evaluation.txt` keeps its result | not rebuilt; the WMT backtest from 1991-01-10 replaces it |
| `cdw_signal` (no `@champion` alias on dev, Lead measured) | stays | `stock_signal`, trained by phase 11 |
| CDW and XLK envelopes | stay in `dev_bronze/raw` and in the archive | excluded at seed (B4) |
| forecasts at decision before 2021-03-24 | never existed | never exist; 1991-2021 sessions score on the observed anomaly, as r1 said |
| Alpha Vantage ledger | stays in `dev_bronze/ledger` | starts empty under B6 |

The fresh set does not re-score past live hours. `score --as-of` would recompute them with today's
model and a new `scored_at`, so a rebuilt row is not the call that was made; the backtest is the
history, and it is rebuilt.

## Review r1, answered

- **M1.** "M1" above: dev's volume, 36 chunks and three histories, then the archive, then the seed.
- **S1.** "What a fresh start loses", B4, B6, the lane 2 names. The neutral-names choice is the
  Lead's per the brief, not surveyed.
- **S2.** Taken, by a different route. The key change and `test_history_backfill`'s new case are
  dropped. The one-time fetch passes `--state` a new file (`cli.py:201`), so no old entry can mark a
  ticker landed; the fresh set's history phase is replaced by `--check` under the seed. Measured that
  the old file has no `landed_path`, so `_in` (`history.py:196`) would have refetched anyway; the new
  file removes the dependence on that.
- **S3.** The first landing is the measurement, run once by hand on dev (order, step 4), and
  `validate.history` now refuses a 40% move at landing as well as a missing session. An `invalid`
  answer stops the lane-1 run and goes to the Lead with the reason the summary carries; there is no
  loop to retry it daily. No extra probe call. From memory, not verified: neither SPY nor XLP has
  split since listing.
- **S4.** Taken into the re-run report: mean and spread of `anomaly_c` per era and per year. The
  thresholds are unchanged; whether a 1961-1990 base shifts later years toward buy is measured there,
  not assumed.
- **S5.** Taken as a measurement, not a model change: the evaluation reports, beside the pooled
  walk-forward run, the same fit restricted to forecast-kind examples from 2021-03-24. Changing what
  `backtest_fit.fit` pools changes the champion and belongs to the analysis stage, which changes
  `TRAIN_AS_OF` or the fit by commit (bootstrap, "The champion").
- **S6.** Declined. The tails wait at most two days, and in that window nothing reads dev's Previous
  Runs: dev's schedules are paused, no launchd agent is installed (measured: `launchctl list` has no
  `dev.weather-signal.agent`), and dev's pipeline is not run after lane 1's fetch. The archive is
  taken after the tails land on day 3.
- **S7.** Counts corrected, measured at 9f88ad9: `git grep -n -i -E 'cdw|xlk' -- src app resources
  dashboards genie notebooks seed README.md docs pyproject.toml` is 63 lines in 24 files; `tests/` is
  106 lines in 32 files; the whole tree 169 in 56, which is where r1's figure came from.
  `test_retired_tickers` claims only the scanned paths, plus `pipelines/` (0 lines today), with an
  empty allowlist. `test_backfill_plan` asserts the ERA5 total with `pytest.approx(25773.2,
  abs=0.5)`, since summing rounded parts gave .0, .1 and .2 in three readings. `ERA5_START` is its own
  line in lane 1's change list.

## Failure semantics

| Probe, read or act | Yes | No | Unknown |
|---|---|---|---|
| PID 55737 alive (`ps -p 55737`) | lane 1 sends nothing; `backfill` would exit 75 | proceed | treat as alive |
| `sender_lock` held | exit 75, nothing sent | send in plan order | n/a (flock answers) |
| ERA5 chunk | lands; ledger `landed` | failed or invalid: a later pass; three invalid: held until `--retry-held` | volume answer unknown: counted, not sent again this pass |
| Yahoo history (one pass) | `landed` in the lane's state file | invalid (late start, missing session, 40% move): stop, the Lead reads the reason; throttled: next pass after backoff | not landed; next pass fetches again |
| archive after lane 1 | the tool's own volume check passes; announce | the tool swaps nothing in; rerun | same as no |
| seed: envelope ticker | in `TICKERS`: upload | not: skip, logged | unreadable: exit 1, nothing uploaded |
| seed: archive covers 1961-2026 ERA5 and the three histories | continue | exit 2 naming the gap | exit 1 |
| another scope's ingest ran today (B6) | skip `ingest`, logged | run `ingest` | skip `ingest` |
| `-t dev` plan deletes or recreates a schema | exit 1, no deploy (phase 4) | deploy | exit 1 |
| normal for a day of year | every expected year: a value | a year missing: null, `no_normal`; the backtest refuses past 1% | n/a |
| benchmark listed at the decision | a missing return holds `stale_prices` | `_unlisted`, no hold | absent from `BENCHMARK_FIRST`: treated as listed |

No unknown authorizes a send, an upload, a deploy, a deletion or a second sender.

## Alternatives

- **Fetch into the fresh set.** Refetches 31 landed chunks, about two more quota days, and waits on
  the largest lane. Rejected (M1).
- **Fetch into a staging volume of its own.** A new schema dev does not have, created by hand
  outside the bundle; dev's volume and the archive tool already do the job. Rejected.
- **Rename in lane 2.** The renamed code points at schemas no deployment has until bootstrap creates
  them, and bootstrap's baseline, path rule and destroy list would be rewritten twice. Rejected.
- **Keep the `dev_` prefix** and rely on the new schema names not colliding. `dev_ops` collides,
  `weather-signal-dev` collides, and the pipeline name collides unless `allow_duplicate_names` is
  set; two jobs of one name sit side by side until retirement. Offered to the owner as Q1's second
  option, since it gives the cleanest end state.
- **Parse CDW and XLK into the fresh set and filter in `prices_daily`.** Keeps retired rows for ever
  in `prices_raw`. Rejected for B4.
- **Re-score live history in the fresh set.** Not the calls that were made. Rejected.
- **A second Alpha Vantage key for the fresh set.** Needs an owner act for a case B6 removes.
  Rejected.

## What this does not do

- No retirement of the old dev set, its App bundle state beyond bootstrap's adopt, or `cdw_signal`;
  the owner retires them.
- No change to PID 55737, its log or the first archive.
- No fix for the leap-year flaw, the pooled fit (S5) or a future WMT split beyond the pipeline's
  existing failure.
- No look at whether WMT has an edge; the re-runs on the fresh set measure it.
- No dividend adjustment.
- The agent lane's lines (ticker from config, the guard's prefix) are briefed, not built here.
- Workato's side is theirs.

## Re-runs on the fresh set

As r1 "Re-runs after the build", against the new names, after bootstrap's first dev run: the
walk-forward backtest (run `h0:threshold_wf:1`, ticker WMT, about 9,029 rows for a run on
2026-11-23, expected), reported in three eras with S4's anomaly table and S5's forecast-only fit; and
the metro study with r1's windows, fixed before any WMT data is read.

## Design note (docs/design.md, "Stock and history")

The traded stock is WMT, measured against SPY and XLP, from Yahoo's split-adjusted `quote.close` from
1991 and Alpha Vantage's daily bars after; `config` names them once, and the primary's features are
`stock_*` so a change of stock touches `config` alone. Signal and backtest rows carry a `ticker`
column. Normals are the 1961-1990 ERA5 mean per day of year with every year present, so no normal
draws on a scored year. A benchmark's return is null and not a hold before its sixth session. The
ERA5 plan is four anchored segments from 1961-01-01, so a slot once landed is never re-cut. Tables
live in `raw`, `daily`, `signals`, `app` and `ops` under a prefix; a set is rebuilt from the raw
archive, never migrated in place, and a retired ticker's envelopes stay in the archive but never
enter a set.

## Tests

Every test fails on `ui` 9f88ad9 unless marked pin. No test asserts only that a mock got what the
test passed it.

| Test | Lane | Layer | Mechanism | Fails on ui because |
|---|---|---|---|---|
| `test_backfill_plan.py` | 1 | unit | `plan(2026-11-20)` ERA5: first slot 1961-01-01..1961-12-31; contains the 17 landed 1991-2007 and the 14 landed 2013+ slots verbatim (copied from the ledger); every day 1961-01-01..today-8 in exactly one chunk; total `approx(25773.2, abs=0.5)` | starts 2013-06-27 |
| `test_validate_before_land.py` | 1 | unit | a WMT body from 1991-01-02 passes `start` 1991-01-01; SPY from 1993-01-29 passes; SPY from 1993-02-01 is invalid naming the date; a body with a 45% step is invalid | `min(dates) > start` refuses 1991-01-02 |
| `test_sessions.py` | 1 | unit | the seed holds 1990-12-31 and 1991-01-02, not 1991-01-01 or 2001-09-11 | starts 2013-01-02 |
| `test_universe.py` | 2 | unit | `PRIMARY`, `BENCHMARKS`, `TICKERS`; each `BENCHMARK_FIRST` date a session | no `PRIMARY` |
| `test_retired_tickers.py` | 2 | unit | the grep over the scanned paths returns nothing | 63 lines in 24 files |
| `test_index.py`, `test_silver_transforms.py` | 2 | unit, spark | a 1991 row changes no normal; day 100 with 29 of 30 years is null; day 366 with its 7 is a value; pandas and Spark agree | 1991-2020, 10 years |
| `test_price_payloads.py` | 2 | contract | the trimmed WMT fixture parses to split-adjusted closes; 2024-02-26 is 59.60, not 57.97 | pin |
| `test_av_ledger.py` | 2 | unit | slot 23 picks XLP, slot 5 WMT, a carried slot carries XLP | XLK, CDW |
| `test_features_parity.py`, `test_signal_model.py` | 2 | unit | 1992-06-01 with no SPY or XLP: no `stale_prices`; 1995-06-01 SPY missing: `stale_prices`; keys `stock_ret_1d`, `spy_ret_5d` | always holds; `cdw_*` |
| `test_signal_backtest.py` | 2 | unit | `START` is the seventh session of 1991; rows carry `ticker = 'WMT'`; `labels` read the primary | CDW, 2013-06-27 |
| `test_champion.py`, `test_bundle_schema.py` | 2 | unit | `champion` asks for `<signals>.stock_signal`; the bundle declares `stock_signal`, not `cdw_signal` | `cdw_signal` |
| `test_ui_views.py`, `test_backtest_view.py` | 2 | spark | `close`, `ret`, `ticker` columns, the ticker read from the row | `cdw_close` |
| `test_snapshot_contract.py`, `test_history_backtest.py` | 2 | contract, ui | snapshot `index` rows carry `close`, top-level `ticker`; History starts at `START`, label "WMT close (USD)" | `cdw_close`, 2013-06-27 |
| `test_metro_analysis.py` | 2 | unit | targets `stock_*`, `xs_spy_*`, `xs_xlp_*`; r1's windows | absent on ui |
| `test_seed.py` (new cases) | 3 | unit | a CDW Yahoo envelope and an XLK Alpha Vantage envelope in a fixture archive are not uploaded; an unreadable envelope is exit 1 with zero uploads; `last_forecast_at` is read from a manifest without it | no seed |
| `test_schema_names.py` | 3 | unit | no tracked file outside `docs/` history names bronze, silver or gold; `Names` yields the five schemas | 348 lines |
| `test_preflight.py` (new case) | 3 | unit | another scope's ingest run today skips `ingest`; an unanswered listing skips it | no rule |
| `test_pipeline_dev.py` | 3 | integration | on the fresh set after the first seeded run: `prices_daily` tickers exactly WMT, SPY, XLP, first dates 1991-01-02, 1993-01-29, 1998-12-22; `prices_raw` has no CDW or XLK row; `normals` 366 rows from 1961-1990 | no fresh set |
| `test_signal_backtest_table.py` | 3 | integration | one run, every row `ticker = 'WMT'`, first session 1991-01-10 | no fresh set |

Controls: lane 1, revert the plan segments and `test_backfill_plan` fails; lane 2, revert the
`config` names and `test_universe`, `test_av_ledger`, `test_signal_backtest`, `test_retired_tickers`
fail; lane 3, drop the seed filter and `test_seed`'s CDW case fails.

## Verification

```sh
# lane 1
cd ~/Developer/tempstock/databricks/weather-signal/.worktrees/wmt-fetch
uv sync --locked --all-extras --all-groups
uv run pytest -q tests/unit/test_backfill_plan.py tests/unit/test_validate_before_land.py tests/unit/test_sessions.py
uv run ruff check . && uv run ruff format --check --diff . && uv run mypy
uv run weather-signal --schema-prefix dev_ backfill --plan --source open-meteo-era5   # 36 chunks absent, 31 present (expected)
# lane 2
cd ../wmt-switch && uv run pytest -q tests/unit tests/spark tests/contract tests/ui tests/app
git grep -n -i -E 'cdw|xlk' -- src app resources dashboards genie notebooks pipelines seed README.md docs pyproject.toml   # nothing
# lane 3, after the first seeded dev run (Connect venv)
uv run pytest -q tests/integration/test_pipeline_dev.py tests/integration/test_signal_backtest_table.py
```

## Owner decision

**Q1, before lane 3's rename commit (survey).** The fresh dev set's schema prefix. Options:
- "`dev2_` (Recommended)": `dev2_raw`, `dev2_daily`, `dev2_signals`, `dev2_app`, `dev2_ops`; nothing
  collides with the old set, and the App keeps `dev-weather-signal-ui`. A rename back to `dev_` after
  retirement is one more seeded run.
- "`dev_`, with `ops` renamed": the end state reads best, but until retirement two pipelines and two
  sets of jobs share names, `ops` needs a new name (`guard`), and the pipeline needs
  `allow_duplicate_names`.

Nothing else needs the owner: B6 keeps Alpha Vantage at one caller on the one key, and no account,
key or IP change is asked.
