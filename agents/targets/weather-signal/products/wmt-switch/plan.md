---
slug: wmt-switch
target: weather-signal
task: design
track: products
round: 1
written: 2026-11-18
status: draft (paused for the move to ~/Developer/tempstock/databricks), design, no code
repository: ~/Developer/tempstock/databricks/weather-signal
base: ui 9f88ad9 (worktree .worktrees/wmt-switch, branch wmt-switch, created at 9f88ad9, no commits)
also read: analysis c56c600 (metro study), agent a30b69f (agent prompt and tools), foundation-r2 86e5443 (= ui's merge parent)
modules:
  - src/weather_signal/config.py (PRIMARY, BENCHMARKS, TICKERS, BENCHMARK_FIRST, HISTORY_START)
  - src/weather_signal/index.py and transform.normals (1961-1990, complete years only)
  - src/weather_signal/ingest/backfill.py (ERA5 plan as anchored segments from 1961-01-01)
  - src/weather_signal/ingest/history.py, ingest/validate.py (1991 start, per-ticker first session, state keyed by start)
  - src/weather_signal/ingest/av_ledger.py (WMT, SPY at 22, XLP at 23)
  - src/weather_signal/features.py, model.py (ticker-derived keys; benchmark unlisted is not a hold)
  - src/weather_signal/backtest_fit.py, signal_backtest.py, jobs.py, score.py (primary from config; run id carries the ticker; rows stamped)
  - src/weather_signal/transform.py and pipelines/weather_signal.py (prices_daily keeps config.TICKERS only)
  - src/weather_signal/setup.py, setup_ddl.py, ui/views.py, ui/snapshot.py, app/ws_ui/queries.py (neutral `close`, `ticker`; stamp filter)
  - app/static/app.js, app/static/index.html, dashboards/weather_signal.lvdash.json, genie/space.json, resources/ui.yml
  - resources/catalog.yml (registered model wmt_signal), seed/build_sessions.py and seed/sessions.csv (from 1990)
  - notebooks/02_thesis.py, README.md, docs/design.md, pyproject.toml, src/weather_signal/__init__.py, cli.py help
  - from `analysis`: src/weather_signal/analysis/metro_data.py, metro_study.py (targets and windows)
  - on `agent` (its own lane): src/weather_signal/agent/prompt.md, store.py, tools.py, tests/integration/agent/test_agent_identity.py
python: "3.12 (requires-python >=3.12,<3.13)"
inputs:
  - owner 2026-11-18 "switch to walmart"; survey "1991-01-01"; survey "XLP, consumer staples (Recommended)"
  - owner (via Workato) 2026-11-18, each platform computes its own normals, index and signal; the archive holds raw envelopes only
  - state/decisions.md lines of 2026-11-17 and 2026-11-18 (normals ruling 1991-2020 superseded; dev test rows "stay; no view filter")
  - products/bootstrap/plan.md round 5 and review-design-r5.md R5-1
  - evidence/2026-11-18/backtest/evaluate.py and evaluation.txt; evidence/2026-11-18/metro-analysis/report.md
  - evidence/2026-11-18/wmt-switch/ (this design's Yahoo probe and its offline analysis)
  - ~/.local/state/weather-signal/om-ledger.jsonl (read only, 121 lines when read)
context_brief: none. No upstream API is new; the change reuses the Yahoo chart, Open-Meteo archive and Alpha Vantage calls the code already makes. Citations are `path:line` at ui 9f88ad9 unless a branch is named.
layers:
  - {name: unit, path: "tests/unit/test_*.py"}
  - {name: spark, path: "tests/spark/test_*.py"}
  - {name: contract, path: "tests/contract/test_*.py"}
  - {name: ui, path: "tests/ui/test_*.py, tests/app/test_*.py"}
  - {name: integration, path: "tests/integration/**/test_*.py (dev workspace, Mac)"}
tests:
  - {name: tests/unit/test_universe.py, ci: [linux]}
  - {name: tests/unit/test_retired_tickers.py, ci: [linux]}
  - {name: tests/unit/test_backfill_plan.py, ci: [linux]}
  - {name: tests/unit/test_index.py, ci: [linux]}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux]}
  - {name: tests/unit/test_history_backfill.py, ci: [linux]}
  - {name: tests/unit/test_validate_before_land.py, ci: [linux]}
  - {name: tests/contract/test_price_payloads.py, ci: [linux]}
  - {name: tests/unit/test_av_ledger.py, ci: [linux]}
  - {name: tests/unit/test_features_parity.py, ci: [linux]}
  - {name: tests/unit/test_signal_model.py, ci: [linux]}
  - {name: tests/unit/test_signal_backtest.py, ci: [linux]}
  - {name: tests/unit/test_sessions.py, ci: [linux]}
  - {name: tests/unit/test_champion.py, ci: [linux]}
  - {name: tests/unit/test_bundle_schema.py, ci: [linux]}
  - {name: tests/spark/test_prices_overlap.py, ci: [linux]}
  - {name: tests/spark/test_ui_views.py, ci: [linux]}
  - {name: tests/spark/test_backtest_view.py, ci: [linux]}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux]}
  - {name: tests/ui/test_history_backtest.py, ci: [linux]}
  - {name: tests/unit/test_metro_analysis.py, ci: [linux]}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local]}
  - {name: tests/integration/test_signal_backtest_table.py, ci: [macos-local]}
---

# wmt-switch: the traded stock becomes Walmart

## The invariant

One stock is named once. `config.PRIMARY = "WMT"` and `config.BENCHMARKS = ("SPY", "XLP")`, and every
price read, feature key, model name, view, label and prompt derives from those two names; no other
ticker reaches `silver.prices_daily`, and no source file outside an allowlist names CDW or XLK. Every
daily normal is built only from ERA5 years strictly before WMT's first session in range (1961 to 1990,
every year present). The ERA5 plan covers 1961-01-01 to `today - 8` with each day in exactly one
chunk, and every slot already landed stays a slot of the plan, so nothing landed is fetched twice.

Today the code breaks each part: `config.py:9` fixes `("CDW", "SPY", "XLK")`; `features.py:81`,
`backtest_fit.py:31`, `signal_backtest.py:60`, `jobs.py:213`, `setup_ddl.py:115` and `ui/views.py:98`
spell `'CDW'` by hand; `index.py:8` takes 1991-2020, which overlaps the WMT range, and accepts 10
years (`index.py:9`); `backfill.py:30` starts ERA5 at 2013-06-27, so the 17 landed 1991-2007 chunks
are outside the plan (R5-1) and 2007-12-28..2013-06-26 is in no chunk at all.

## What was measured for this design

- **Yahoo, one request** (the probe the brief allows; nothing else outbound). `YahooChartDaily.fetch("WMT",
  1991-01-01, 2026-11-18)` through the project's own `RequestsTransport` (user agent
  `weather-signal/0.1`, one shot) at 2026-11-18T21:21:37Z: HTTP 200, 970,243 bytes, first try.
  Evidence: `agents/evidence/2026-11-18/wmt-switch/yahoo-wmt-probe.meta.json`, `.body.json`,
  `.analysis.txt`; script in the session scratchpad, `wmt-switch/yahoo_probe.py`.
- Offline reading of that body against XNYS (`exchange_calendars` 4.13.3, the version `seed/build_sessions.py`
  uses): 9,036 bars, 1991-01-02 to 2026-11-18, no null close, **zero** XNYS sessions missing and
  zero extra. `quote.close` has no day-over-day move of 20% or more anywhere in 1991-2026, so every
  split in range is adjusted out of it. `quote.close` on 1991-01-02 is 2.50; 2024-02-23 58.52 and
  2024-02-26 59.60 (no 3:1 step); 1999-04-16 15.83, 1999-04-19 14.96. `adjclose` differs on every
  date before the last dividend (2024-02-26: 57.97), and equals `close` on the last bar.
- Calendar: `exchange_calendars` XNYS from 1990-01-01 has 11,577 sessions to 2035-12-31; 1991-01-01
  is not a session, 1991-01-02 is; 1993-01-29 and 1998-12-22 are sessions; 1994-04-27, 2001-09-11,
  2004-06-11, 2007-01-02, 2012-10-29, 2018-12-05 and 2025-01-09 are closed.
- Ledger (`~/.local/state/weather-signal/om-ledger.jsonl`, read only): the 1991-2007 ERA5 chunks went
  out on 2026-11-17 as 17 slots `1991-01-01..1991-12-31` through `2006-12-28..2007-12-27`. ERA5 data
  therefore ends **2007-12-27**, not 2007-12-31, so the gap to fill is 2007-12-28..2013-06-26.
  `backfill.chunks("open-meteo-era5", 1991-01-01, 2007-12-27, 365, 3)` reproduces those 17 slots
  exactly (run in the ui venv). Day spend: 6,948 weighted on 2026-11-17, 6,984 on 2026-11-18.
- Cost arithmetic from `om_cost.weighted_cost` (run, not fetched): a 365-day ERA5 chunk is 391.07
  weighted, a 366-day one 392.14; 1961-1990 as calendar years is 30 chunks, 11,739.6; the gap is 6
  chunks, 2,151.4 (five of 391.07 and `2012-12-26..2013-06-26` at 196.1). New ERA5 in all: 36 chunks,
  13,891.0 weighted.

What the Lead's facts carry that this design did not measure: SPY's first session 1993-01-29 and
XLP's 1998-12-22 (each is checked at landing by `validate.history`, below); the free Open-Meteo tier
of 10,000 a day per IP (the code caps itself at 7,000, `om_ledger.py:19`, and the schedule uses 7,000).
From memory, not verified: WMT's 1991 close near $30 and a 2:1 split in 1993 besides 1999 and 2024,
which would make the 2.50 on 1991-01-02 a factor of 12.

## Decisions

**The price series is Yahoo's `quote.close`: split-adjusted, not dividend-adjusted.** That is the
field `price_bars.yahoo` already reads (`price_bars.py:46-61`), so no parser changes. Three reasons:
`prices_daily` fails the pipeline on any `|ret| >= 0.4` (`pipelines/weather_signal.py:208`), and a raw
series steps -50% in 1999 and -67% in 2024; Alpha Vantage's free `TIME_SERIES_DAILY` is as-traded,
which equals split-adjusted for every bar after 2024-02-26, so the two sources agree within
`AGREE_WITHIN` 0.5% on the overlap; `adjclose` is restated after every dividend, so a later fetch
would raise `revisions` and differ from Alpha Vantage by the cumulative dividend factor. Returns are
therefore price returns; WMT's dividend (about 1% a year, from memory) is about 0.004% a day, small
beside a one-day or five-day return. The docstring at `price_bars.py:1` ("unadjusted closes from
both") is wrong for Yahoo and is corrected.

**Names.** Feature keys derive from the tickers: `wmt_ret_1d`, `wmt_ret_5d`, `spy_ret_5d`,
`xlp_ret_5d`, built from `config` in one place (`model.PRICE_FEATURES`). View and snapshot columns
become ticker-neutral: `close`, `ret`, with a `ticker` column, so the App's labels read the ticker from
the payload. The registered model is `<prefix>gold.wmt_signal`; `jobs.champion` builds the name from
`config.PRIMARY`. Static texts that cannot read a payload (dashboard titles, the Genie space, README,
`index.html`) say WMT.

**Years before the benchmarks list.** The model reads only `forecast_anomaly_c`
(`model.py:96-103`); the price features are recorded for the explanation and gate freshness. A
benchmark's five-day return cannot exist before its sixth session. `features.build` sets
`<b>_unlisted = 1.0` and the return to NaN when the decision's five-back session precedes
`config.BENCHMARK_FIRST[b]`, and `model.freshness` does not count a missing return as `stale_prices`
when its `_unlisted` flag is set. After that date a missing benchmark return holds as today. The
primary's returns are always required. The backtest therefore scores 1991-01-10 onward (the seventh
WMT session, so `wmt_ret_5d` exists), not from 1999.

**Normals.** `NORMALS_YEARS = (1961, 1990)` in `index.py` and `transform.normals`. A day of year's
normal is null unless every window year that has that day contributes: 30 years for days 1 to 365, 7
(1964 to 1988) for day 366. A null normal holds with `no_normal`, and the backtest's
`check_missing` refuses a run with more than 1% held for a missing input, so a partial ERA5 fetch can
never be scored as though it were complete. The 1991-2020 ruling (decisions, 2026-11-17 23:43Z, Lead
ruling) is superseded; the normals no longer overlap any scored session, which also ends the
look-ahead the old window had into the 2013-2020 backtest years.

**ERA5 plan as anchored segments.** `backfill.plan(today)` returns, in order: calendar-year chunks
1961 to 1990 (new generator `year_chunks`); `chunks(1991-01-01, 2007-12-27, 365)`, which is the 17
landed slots verbatim; `chunks(2007-12-28, 2013-06-26, 365)`, the gap; and today's
`chunks(2013-06-27, today - 8, 365, 3, grid 7)` unchanged, so its 14 landed slots keep their keys.
`ERA5_START` becomes 1961-01-01 and the comment at `backfill.py:29` goes. One 365-day run from 1961
would misalign at 1991 (10,957 days is not a multiple of 365) and refetch all 17 landed chunks,
6,648.2 weighted.

**Yahoo histories from 1991.** `HISTORY_START = 1991-01-01` (`history.py:28`). Every ticker is
requested from 1991-01-01 in one request shape, and `validate.history` checks coverage from the
ticker's first session at or after `max(HISTORY_START, BENCHMARK_FIRST.get(t, HISTORY_START))`, not
from `start` itself: today `min(dates) > start` (`validate.py:193`) fails a WMT body whose first bar
is 1991-01-02. The state file keys a ticker as `"<T>@<HISTORY_START>"`: today a `SPY` entry landed
from 2013 is `landed` and `history.step` never fetches it again (`history.py:85-86`). Old keys stay
in the file, unread.

**Alpha Vantage.** Same 24 slots: 22 is SPY, 23 is XLP, every other slot WMT
(`av_ledger.py:19-21`, `:162`, `:165` from `config`). 24 of the key's 25 calls a day, as now.

**Migration of rows: a stamp, not a column.** Every new `gold.signal` and `gold.signal_backtest` row
carries `"ticker": "WMT"` in its `features` JSON (`score.row` merges it from `Features.extra`). The
views, `fn_agent_inputs` and the snapshot read only rows whose stamp is `config.PRIMARY`;
recommendations are read through a semi-join on stamped signal rows. Rows written before the switch
have no stamp and stay in their tables, untouched and unread by the UI. No DDL runs on the guarded
tables. A `ticker` column was the other way, and the guard has no rule for it: `ADD COLUMNS` is in
neither `ALLOWED_ANYWHERE` nor `ACT_ONLY` (`guard/rules.py:11-24`).

## Change list by module

| Module | Change |
|---|---|
| `config.py` | `PRIMARY = "WMT"`, `BENCHMARKS = ("SPY", "XLP")`, `TICKERS = (PRIMARY, *BENCHMARKS)`, `BENCHMARK_FIRST = {"SPY": 1993-01-29, "XLP": 1998-12-22}`, `HISTORY_START = 1991-01-01` (moved here from `history.py`), `def key(t) -> str` (lower case) |
| `index.py` | `NORMALS_YEARS = (1961, 1990)`; `expected_years(doy)` replaces `MIN_NORMAL_YEARS`; docstring |
| `transform.py` | `normals` uses `expected_years` (Spark expression, parity with pandas); `prices_daily` keeps `ticker IN config.TICKERS`, so CDW and XLK rows leave silver on the next refresh while `prices_raw` keeps them |
| `ingest/backfill.py` | `year_chunks`; `plan` as the four segments; `ERA5_START = 1961-01-01`; `ERA5_LANDED_1991 = (1991-01-01, 2007-12-27)` named as the landed run it is |
| `ingest/history.py` | `HISTORY_START` from config; state key `"<T>@<start>"`; `attempt_for` passes the ticker's first session to `validate.history` |
| `ingest/validate.py` | `history(body, fetched_at, cal, start)` checks from the first session on or after `start` |
| `ingest/price_bars.py` | docstring: Yahoo `quote.close` is split-adjusted |
| `ingest/av_ledger.py` | slots and carry order from `config.BENCHMARKS`; default ticker `config.PRIMARY`; module docstring |
| `features.py` | loop keys from `config.key`; `_unlisted` flags from `BENCHMARK_FIRST`; `last_close` from the primary |
| `model.py` | `PRICE_FEATURES` from config; `freshness` skips a missing benchmark return whose `_unlisted` flag is set |
| `score.py` | `ticker` stamp in the features JSON (through `Features.extra`, set in `features.build`) |
| `backtest_fit.py` | `labels` reads `config.PRIMARY` |
| `signal_backtest.py` | `START = 1991-01-10`, asserted by a test against the calendar; `sessions` reads the primary; `run_id = h0:WMT:<model>:<version>`, so the CDW run's rows (`h0:threshold_wf:1`) stay; docstring |
| `jobs.py` | `champion` name `<gold>.<primary>_signal`; `metrics` disagreements on the primary |
| `setup.py` | `fn_agent_inputs` reads `$.wmt_ret_5d` via `config.key`, filters on the stamp |
| `setup_ddl.py` | `backtest_view`: `p.close AS close`, `'<primary>' AS ticker`, join on the primary |
| `ui/views.py` | `v_ui_index` spine from `HISTORY_START`, `close`/`ret`/`ticker` columns; `ret_5d` from the primary key; stamp filter on signal-reading views |
| `ui/snapshot.py`, `tests/contract/snapshot_contract.py` | `close` in index rows, top-level `ticker` |
| `app/ws_ui/queries.py` | `close`; History from `signal_backtest.START`, not `DATE'2013-06-27'` |
| `app/static/app.js`, `index.html` | labels and headings from `payload.ticker`; History text names the range from the payload |
| `dashboards/weather_signal.lvdash.json` | dataset `close`; titles "WMT close" |
| `genie/space.json`, `resources/ui.yml` | sample questions and description say WMT |
| `resources/catalog.yml` | `registered_models.wmt_signal` replaces `cdw_signal` (see migration step 4) |
| `seed/build_sessions.py`, `seed/sessions.csv` | `START = "1990-01-01"`, so `Calendar.previous` resolves for 1991-01-02; regenerated, 11,577 rows |
| `cli.py` | `history --tickers` help from config |
| `notebooks/02_thesis.py` | WMT residualized on SPY and XLP from 1998-12-22; raw WMT from 1991 |
| `README.md`, `docs/design.md`, `pyproject.toml`, `__init__.py` | WMT, XLP, 1961-1990 normals, 1991 range, the design note below |
| tests and fixtures | `av-cdw-compact.json` stays as a payload-shape fixture, named in the allowlist, until the first WMT Alpha Vantage envelope lands on dev and replaces it; `yahoo-wmt-daily.json` is trimmed from the probe body (1991-01-02..1991-02-01, 1999-04-12..1999-04-23, 2024-02-20..2024-03-01) |
| `analysis/metro_data.py` (from `analysis`) | `TARGETS = (wmt_1d, wmt_5d, xs_spy_1d, xs_spy_5d, xs_xlp_1d, xs_xlp_5d)` from config |
| `analysis/metro_study.py` (from `analysis`) | `TRAIN = (1998-12-22, 2012-12-31)`, `HOLDOUT = (2013-01-01, 2026-11-17)`, normals cutoff 1991-01-01, extract `ticker IN config.TICKERS` |
| `agent/prompt.md`, `store.py`, `tools.py` (on `agent`) | ticker from config; prompt names it by template; `fn_prices('WMT', 5)` in `test_agent_identity.py` |

The build first merges `analysis` into `wmt-switch` (one commit on ui 1c0499d that only adds six
files, `git diff --stat ui...analysis`), so the study switches in the same branch. The `agent` changes
go to the agent lane's brief; that branch is unverified and waits on a rebase onto foundation.

## Fetch schedule by quota day

Nothing in this schedule runs before the build is merged and backfill chain 2 (PID 34617,
`hl-backfill2.sh`) has exited: chain 2 holds `sender_lock` on the shared ledger, and a second sender
exits `Busy`. One command runs it, in the background from the `wmt-switch` checkout on the Mac:
`weather-signal backfill --source open-meteo-era5` (dev's volume, the existing ledger). The driver
sends in plan order, one chunk a minute under the 400-a-minute ceiling, at most ten an hour, and sleeps
to 00:00 UTC when the next chunk would pass 7,000 for the day (`om_ledger.Ledger.earliest_send`). The
dates assume a start at 00:00Z on 2026-11-20 (expected, not measured).

| Quota day (UTC) | Chunks, in plan order | Weighted | Cumulative new |
|---|---|---|---|
| 2026-11-20 | 1961 through 1977, calendar years (17; 4 leap) | 6,652.5 | 6,652.5 |
| 2026-11-21 | 1978 through 1990 (13; 3 leap), then `2007-12-28..2008-12-26` through `2010-12-27..2011-12-26` (4) | 6,651.4 | 13,303.9 |
| 2026-11-22 | `2011-12-27..2012-12-25`, `2012-12-26..2013-06-26`, then the ERA5 and Previous Runs tails the plan wants that day | 587.2 plus tails (about 50 to 400) | 13,891.0 |

If the build lands on 2026-11-19 after chain 2, the same command spends that day's remainder (about
1,350 by chain 2's own estimate of 5,650): 1961 to 1963 (1,173.2), and everything moves three chunks
earlier, still ending on the third day. At the free tier's 10,000 it would end on day two; the plan
keeps the code's 7,000. The Yahoo histories are three requests (WMT, SPY, XLP) outside this ledger,
retried by `history`'s own backoff until each lands. No IP rotation, no second machine.

## Dev migration, in order

1. Build on `wmt-switch`; the Lead reruns the suite and the gates against `ui`.
2. Wait for chain 2 to exit and `archive-bronze.py` to finish its run into `~/Developer/tempstock/data`.
3. ERA5 first, before any deploy: run the schedule above from the `wmt-switch` checkout. Dev's deployed
   pipeline still has the 1991-2020 window, so the 1961-1990 rows enter `weather_observed_daily`
   without changing a normal. Done when `weather-signal backfill --check` lists no ERA5 chunk missing
   (the `--check` mode is bootstrap's; until it exists, `backfill --source open-meteo-era5 --limit 0`
   reports `present` per chunk). This order means live scoring never sees partial normals.
4. Read the old model, read only: `databricks registered-models get workspace.dev_gold.cdw_signal`
   and `databricks model-versions list workspace.dev_gold.cdw_signal`. Zero versions: the deploy that
   drops `cdw_signal` from `resources/catalog.yml` deletes an empty model. One or more versions, or
   either read failing: `databricks bundle deployment unbind cdw_signal -t dev` first, so the model is
   kept unmanaged, and owner step O2 decides.
5. Merge to `ui`; deploy dev from the ui checkout (the standing rule). `weather-signal setup` replaces
   views and functions through `replace_and_grant` where bootstrap has built it, else as today, and the
   Lead re-checks the App's SELECT on `v_ui_*` (a replace drops grants, measured by the UI Engineer).
6. `weather-signal history` until WMT, SPY and XLP are `landed` under their `@1991-01-01` keys.
7. Pipeline update on dev. `prices_daily` now holds WMT, SPY and XLP only; `normals` 366 rows, years
   1961 to 1990. Alpha Vantage picks WMT from its next slot.
8. `score` once by hand; its rows carry the stamp. `wmt_signal` has no `@champion` yet, so the live
   model is AlwaysHold, as `cdw_signal` was; bootstrap's train phase is what sets it.
9. Re-runs (next section), then `archive-bronze.py` again, and the Lead tells workato-a5 the archive
   now holds ERA5 1961-2026 and the WMT, SPY and XLP histories from 1991.

What stays from CDW: bronze envelopes (the archive is raw only), `silver.prices_raw` rows, the CDW
backtest run `h0:threshold_wf:1`, unstamped `gold.signal` and `gold.recommendations` rows, and the
Alpha Vantage ledger files. What leaves: CDW and XLK rows from `prices_daily` on step 7, and
`cdw_signal` on step 5 when it is empty.

## Re-runs after the build

**Walk-forward backtest.** `databricks bundle run backtest -t dev` after step 7. Done when
`gold.signal_backtest` holds run `h0:WMT:threshold_wf:1` with one row per WMT session from
1991-01-10 whose decision instant has passed (about 9,029 for a run on 2026-11-23, expected) and
`check_missing` passed. The evaluation is `evidence/2026-11-18/backtest/evaluate.py` copied to
`evidence/<date>/wmt-switch/evaluate.py` with `--ticker` and the run id as arguments, seed 20261118 and
10,000 draws unchanged, and it reports three eras apart, since their inputs differ: 1991-01-10 to
1998-12-31 (observed ERA5 input, benchmarks partly unlisted), 1999-01-04 to 2021-03-23 (observed),
2021-03-24 on (archived forecasts). Each era gets buy and sell hit rates on the next close against
always-buy and the random band, as `evaluation.txt` does for CDW.

**Metro study.** The windows are fixed here, before any WMT data is read: search on 1998-12-22 to
2012-12-31, holdout 2013-01-01 to 2026-11-17, normals from 1961-1990 (`normals_before(obs,
1991-01-01)`). The search starts at XLP's first session because `metro_data.panel` keeps only sessions
where every target is present; 1991 to 1998 would drop silently. The owner's combination (New York,
Miami, Memphis) is tested by name as before. Commands, from the `wmt-switch` checkout's Connect venv:
`python -m weather_signal.analysis.metro_study extract --out <dir>`, then `search`, then `holdout`,
with the picks hashed before `holdout` runs, as for CDW. The report goes to
`evidence/<date>/wmt-switch/metro/report.md`.

## What changes in bootstrap's plan (round 5)

- Tickers WMT, SPY, XLP everywhere it names CDW, SPY, XLK; `cdw_signal` and `cdw_signal_probe`
  become `wmt_signal` and `wmt_signal_probe`; "every CDW price lag is 24.0 h" becomes the WMT lag,
  re-measured.
- `ERA5_START` is 1961-01-01 and the plan is segmented, so R5-1 closes: the 1991-2007 chunks are plan
  slots, and a `t1_` fetch copy fetches them like dev did. The fetch path then costs ERA5 1961-2026,
  67 chunks and 25,773 weighted (expected from the arithmetic above), plus Previous Runs (148 chunks,
  7,400): about five quota days on this Mac's one IP, shared with dev's daily tails. The seeded path
  is unchanged in cost (no calls).
- Normals 1961-1990, every year present; `history --check` and the seed coverage check name WMT, SPY
  and XLP with the 1991 start; `seed/sessions.csv` from 1990.
- The baseline's per-year backtest table, `TRAIN_AS_OF`, `D` and the champion params are re-chosen
  after the WMT backtest; the CDW figures (1,591 buy, 972 hold, 806 sell over 3,369 sessions) go.
- The leap-year paragraph stands as written: the flaw survives this change.

## Failure semantics

| Probe, read or act | Yes | No | Unknown |
|---|---|---|---|
| Yahoo history per ticker | 200 and `validate.history` passes: lands, state `landed` under `<T>@1991-01-01` | 429, 5xx, timeout: throttled, backoff from 10 min doubling to 6 h; invalid (starts after the ticker's first session, a session missing): retried 04:20 UTC next day, logged once | landing unknown: throttled, not landed, fetched again |
| History starts after `BENCHMARK_FIRST` (SPY later than 1993-01-29) | n/a | invalid, as above; the constant is wrong or Yahoo is short, and the Lead decides | n/a |
| ERA5 chunk | lands; ledger `landed` | failed or invalid, retried on a later pass; invalid three times: held until `--retry-held` | volume answer unknown: counted, not sent again this pass |
| A landed slot outside the plan | cannot happen by the plan test | n/a | n/a |
| Normal for a day of year | every expected year present: a value | a year missing: null, `no_normal` hold; the backtest refuses past 1% | n/a (a computed count) |
| Benchmark listed at the decision | missing return holds `stale_prices` | `_unlisted` set, return null, no hold | ticker absent from `BENCHMARK_FIRST`: treated as listed, so a missing return holds |
| Row stamp | `ticker` equals `PRIMARY`: read by views | absent or another ticker: not read | n/a |
| `cdw_signal` versions (step 4) | none: deleted by the deploy | some: unbind, keep, owner O2 | read fails: unbind, keep, owner O2 |
| A future WMT split | n/a | n/a | Alpha Vantage's as-traded close steps against the frozen Yahoo history and `split_guard` fails the pipeline, as today for CDW |
| Chain 2 still holds the ledger | `backfill` exits `Busy`, sends nothing | runs | n/a |

No unknown authorizes a landing, a trade, a deletion or a second sender.

## Alternatives

- **Do less: keep 1991-2020 normals.** They would overlap 30 of the 36 scored years and look ahead
  into every session from 1991 to 2020. Rejected; the Lead's rule is normals strictly before trading.
- **Workato's 1991-2020 normals seed.** Wrong window now, and the owner ruled that each platform
  computes its own. Rejected.
- **`adjclose`** (total return). Restated at each dividend, disagrees with Alpha Vantage past 0.5%,
  raises `revisions`. Rejected. Alpha Vantage's adjusted daily series is not on the free key
  (decisions, 2026-11-17).
- **One 365-day run from 1961.** Misaligns at 1991 and refetches 6,648.2 weighted. Rejected for
  anchored segments.
- **A `ticker` column on the guarded tables.** Needs an `ADD COLUMNS` rule in the guard and an act
  per table. Rejected for the JSON stamp, which needs no DDL.
- **A cutover instant in config.** Not self-describing, and wrong for a bootstrap copy that has no CDW
  rows. Rejected.
- **A fresh dev prefix.** A full re-land of bronze; that is bootstrap's job and it is not built.
  Rejected.
- **Hold the backtest until both benchmarks list.** Loses 1991-1998, about 2,000 sessions, for
  features the model does not read. Rejected.
- **Ticker-neutral feature keys** (`stock_ret_1d`). Rows would not say which stock they describe; the
  stamp plus ticker-derived keys does. Rejected.

## What this does not do

- No look at whether WMT has an edge; the re-runs measure it.
- No dividend adjustment; returns are price returns.
- No fix for the day-of-year leap flaw (bootstrap's r4 note); day 366 now has its seven years and is
  non-null, which today's 10-year rule left null.
- No change to the forecast archive (Previous Runs from 2021-03-24) or to tonight's chain.
- No champion for `wmt_signal`; bootstrap's train phase sets it.
- No handling of a future split beyond today's pipeline failure.
- No deletion of CDW rows, envelopes or the CDW backtest run.
- The agent lane's three lines are briefed, not built, here.
- Workato's side is theirs.

## Design note (docs/design.md, "Stock and history")

The traded stock is WMT, measured against SPY and XLP, all from Yahoo's split-adjusted `quote.close`
for 1991-01-01 onward and Alpha Vantage's daily bars after. `config.PRIMARY` and `config.BENCHMARKS`
name them once. Normals are the 1961-1990 ERA5 mean per day of year with every year present, so no
normal draws on a scored year. A benchmark's return is null and not a hold before its sixth session
(SPY 1993-01-29, XLP 1998-12-22). Signal and backtest rows carry the ticker in `features`, and the
UI reads only the primary's; rows from the CDW period stay in their tables. The ERA5 plan is four
anchored segments from 1961-01-01, and a slot once landed is never re-cut.

## Tests

Every test below fails on `ui` 9f88ad9 unless marked pin. Mechanism is what the test drives; no test
asserts only that a mock received what the test passed it.

| Test | Layer | Mechanism | Fails on ui because |
|---|---|---|---|
| `test_universe.py` | unit | `config` names; each `BENCHMARK_FIRST` date is a calendar session; `TICKERS` is primary plus benchmarks | no `PRIMARY`, `BENCHMARKS` |
| `test_retired_tickers.py` | unit | `git grep -i -E 'cdw|xlk'` over src, app, resources, dashboards, genie, notebooks, seed, README, docs returns only the allowlist (the AV shape fixture, the migration paragraph) | 169 lines in 56 files |
| `test_backfill_plan.py` | unit | `plan(2026-11-20)` ERA5 slots: first 1961-01-01; contains the 17 landed 1991-2007 slots and the 14 landed 2013+ slots verbatim (copied from the ledger); every day 1961-01-01..today-8 in exactly one chunk; every chunk under the minute ceiling | starts 2013-06-27 |
| `test_index.py` + `test_silver_transforms.py` | unit, spark | normals: a 1991 row changes nothing; day 100 with 29 of 30 years is null; day 366 with its 7 is a value; pandas and Spark agree | window 1991-2020, 10 years |
| `test_history_backfill.py` | unit | a state file with `SPY` landed from 2013 still fetches `SPY@1991-01-01`; the old key is left in the file | `SPY` landed is never fetched |
| `test_validate_before_land.py` | unit | a body from 1991-01-02 passes `start=1991-01-01`; SPY from 1993-01-29 passes; SPY from 1993-02-01 is invalid naming the date | `min(dates) > start` refuses 1991-01-02 |
| `test_price_payloads.py` | contract | the trimmed WMT fixture parses to split-adjusted closes: no step of 0.4 or more across 1999-04 and 2024-02; 2024-02-26 is 59.60, not the `adjclose` 57.97 | pin (the parser already reads `close`) |
| `test_av_ledger.py` | unit | slot 23 picks XLP, slot 5 picks WMT, a carried slot carries XLP | XLK and CDW |
| `test_features_parity.py`, `test_signal_model.py` | unit | 1992-06-01 with WMT closes and no SPY or XLP: no `stale_prices`; 1995-06-01 with SPY missing: `stale_prices`; keys `wmt_ret_1d` | always holds; `cdw_*` keys |
| `test_signal_backtest.py` | unit | `START` is the seventh session of 1991 by the calendar; `run_id` is `h0:WMT:threshold_wf:1`; `labels` and `sessions` read WMT rows and ignore CDW rows in the same frame; rows carry the stamp | CDW, 2013-06-27 |
| `test_sessions.py` | unit | the seed holds 1990-12-31 and 1991-01-02, not 1991-01-01 or 2001-09-11 | starts 2013-01-02 |
| `test_champion.py`, `test_bundle_schema.py` | unit | `champion` asks for `<gold>.wmt_signal`; the bundle declares `wmt_signal` and not `cdw_signal` | `cdw_signal` |
| `test_prices_overlap.py` | spark | CDW and XLK bars in `prices_raw` do not reach `prices_daily` | they do |
| `test_ui_views.py`, `test_backtest_view.py` | spark | an unstamped signal row and its recommendation are absent from the views; `close` and `ticker` columns | no filter; `cdw_close` |
| `test_snapshot_contract.py`, `test_history_backtest.py` | contract, ui | snapshot `index` rows carry `close`, top level `ticker`; History starts at `START` and labels read "WMT close (USD)" | `cdw_close`, 2013-06-27 |
| `test_metro_analysis.py` | unit | `forward_targets` builds `wmt_*`, `xs_spy_*`, `xs_xlp_*`; windows as fixed above | fails on `analysis` c56c600 (absent on ui) |
| `test_pipeline_dev.py` | integration, dev | after step 7: `prices_daily` tickers exactly WMT, SPY, XLP; first dates 1991-01-02, 1993-01-29, 1998-12-22; SPY `revisions` 0 across its two Yahoo landings; `normals` 366 rows, years 1961-1990 | dev holds CDW |
| `test_signal_backtest_table.py` | integration, dev | the WMT run id is the newest; the CDW run's rows are unchanged in count | no WMT run |

The control for the build: revert the `config` names alone and confirm `test_universe`,
`test_av_ledger`, `test_signal_backtest` and `test_retired_tickers` fail; revert the plan segments and
confirm `test_backfill_plan` fails.

## Verification

```sh
cd ~/Developer/tempstock/databricks/weather-signal/.worktrees/wmt-switch
uv sync --locked --all-extras --all-groups
uv run pytest -q tests/unit tests/spark tests/contract tests/ui tests/app
uv run ruff check . && uv run ruff format --check --diff . && uv run mypy
git grep -n -i -E 'cdw|xlk' -- src app resources dashboards genie notebooks seed README.md docs   # allowlist only
uv run python -c "from datetime import date; from weather_signal.ingest.backfill import plan; \
  e=[c for c in plan(date(2026,11,20)) if c.source=='open-meteo-era5']; print(len(e), e[0].slot, round(sum(c.cost for c in e),1))"
# expected: 67 1961-01-01..1961-12-31 25773.1 (expected, from the arithmetic; the test pins it)
# on dev, after migration step 7 (Mac, Connect venv):
uv run pytest -q tests/integration/test_pipeline_dev.py tests/integration/test_signal_backtest_table.py
```

## Owner steps

- **O1, before the build closes (survey).** The stamp filter hides every unstamped `gold.signal` row
  from the views, including the 2014 dev test rows the owner ruled should "stay; no view filter". The
  rows stay in the table either way. Options: "Hide unstamped rows from the views (Recommended)";
  "Show unstamped rows, labelled as the CDW period".
- **O2, only if migration step 4 finds versions on `cdw_signal` or cannot read it.** Options: "Keep it
  unmanaged as a record (Recommended)", with bootstrap's inventory exclusion naming it; "Delete it".

Nothing else needs the owner: no key, no account, no IP change, and the Open-Meteo, Yahoo and Alpha
Vantage calls stay inside their free limits.
