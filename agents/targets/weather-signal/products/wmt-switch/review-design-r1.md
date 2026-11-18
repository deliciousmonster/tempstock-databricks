---
slug: wmt-switch
task: design_review
round: 1
reviewer: developer-reviewer
plan: products/wmt-switch/plan.md (status draft)
read against: ui 9f88ad9 (scratch worktree, removed), analysis c56c600 and agent a30b69f not re-read
scope: owner ruling of 2026-11-18 applied (no in-place migration, no ticker stamp): the stamp, "Dev migration, in order", the stamp rows of Failure semantics, the stamp tests and O1/O2 are not reviewed
---

# wmt-switch design review, round 1

Verdict: one must-fix; the rest of the design (config names, normals 1961-1990, the four ERA5 segments, Yahoo 1991 histories and validate, benchmark-unlisted, AV slots, backtest start) holds against the source. Measured means run here; "read" means from the source, not run. No test, fetch, ledger or workspace call was made. The ERA5 arithmetic (67 chunks, 25,773.2) is the Lead's and is not repeated.

## Must-fix

### M1. The fetch schedule has no destination and its input does not exist yet

The schedule (`plan.md:222-242`) runs `weather-signal backfill` "from the `wmt-switch` checkout" into "dev's volume, the existing ledger", and the plan's own rejection of a fresh prefix says that re-landing "is bootstrap's job and it is not built" (`plan.md:343-344`). The owner now wants a fresh structure re-imported from raw. Three facts make the schedule unrunnable under that ruling:

- Measured: `~/Developer/tempstock/data` is empty today. The archive tool writes it only after the running chain (PID 55737) ends, and that chain fetches the old plan (ERA5 from 2013-06-27), so the first archive holds none of 1961-1990, 2007-12-28..2013-06-26 or the WMT, SPY and XLP histories.
- Read: `--seed-from` and `archive export` are bootstrap's, still design only (`products/bootstrap/plan.md:96-101`, `:501-560`).
- Read: `backfill` decides "already landed" by `files.exists` on the volume (`ingest/backfill.py:246-248@9f88ad9`), so it only avoids refetching what the target volume holds; into a fresh volume all 67 chunks are sent, 25,773 weighted, about five quota days at the 7,000 cap, with the 17 chunks dev already holds counted again.

Fix: the plan names the order. Either (a) fetch the missing 36 ERA5 chunks and three Yahoo histories into dev's bronze volume now (13,891 weighted, three days as scheduled), re-archive, then seed the fresh scope from the archive, or (b) fetch into the fresh scope and refetch the 17. State which, which volume the fetch targets, and that the seed path depends on bootstrap's `--seed-from` landing first. The "Nothing runs before the build is merged" line (`plan.md:224`) and the dev-volume target both change.

## Should-fix

### S1. What a clean re-land needs that the plan does not name (the section the Lead asked for)

Rebuilds from bronze alone (read from `pipelines/weather_signal.py:30-45,180-240@9f88ad9` and `transform.py`): `raw_envelopes`, `prices_raw`, `prices_daily`, `weather_observed_daily`, `temp_index_daily`, `normals`, the forecast silver tables. `fetched_at` and slot come from the envelope body, not the file (`transform.bronze`, `transform.py:51-58`), so every `known_at` reproduces (ERA5 `date + 8 d` for slots with `..`, Yahoo `close_utc + 24 h`, Alpha Vantage `first_seen`). Not from bronze: `silver.sessions` and `silver.metros` come from the packaged seeds (`seed/sessions.csv`, regenerated from 1990 by this plan; `pipelines/weather_signal.py:25`).

Not reproducible from raw, and the plan should say so in a "what a fresh start loses" paragraph:
- `gold.signal` live rows. They are an append-only record of calls made; `score --as-of` recomputes them with today's model and a new `scored_at`, so a rebuilt row is not the call that was made. State whether the fresh start re-scores or starts empty.
- `gold.recommendations` and `agent_runs`: agent output, not a function of the archive.
- Forecast-at-decision before 2021-03-24: the Previous Runs archive starts there (`backfill.py:27`, `PREVIOUS_RUNS_START`), so 1991-2021 sessions score on an observed anomaly (`signal_backtest.use_observed`, `signal_backtest.py:78-87@9f88ad9`), not a forecast.
- The model: `wmt_signal` and `@champion` come from a fit over the backtest, not from raw (the plan leaves it to bootstrap's train phase, `plan.md:357`).
- Local state outside the volume: `history.json`, the Open-Meteo ledger and the Alpha Vantage ledger. The Open-Meteo ledger counts quota per IP and survives a fresh scope; a fresh scope's Alpha Vantage ledger restarts at zero while dev still polls on the same key, which can pass 25 calls a day (read, `bootstrap/plan.md:564`; not measured).

Gaps in the raw archive itself: it carries CDW and XLK Alpha Vantage and Yahoo envelopes for as long as the old chain ran. A fresh scope either excludes them at seed (then `prices_daily`'s `ticker IN config.TICKERS` filter, `plan.md:188`, is only a guard) or parses them into `prices_raw` for ever. Pick one; excluding at seed is the cleaner structure and the allowlist in `test_retired_tickers` shrinks to the AV shape fixture.

Names, now that nothing old coexists: the rejection of ticker-neutral feature keys (`plan.md:347-348`) rested on rows needing to say which stock they describe. With the stamp gone and tables created fresh, a real `ticker STRING` column on `gold.signal`, `gold.signal_backtest` and the views says it, and DDL on new tables meets no guard rule (the `ADD COLUMNS` objection, `plan.md:179-180`, was about existing guarded tables). Recommend: `ticker` column at creation; primary-side keys neutral (`stock_ret_1d`, `stock_ret_5d`) so a later ticker change touches `config` only; benchmark keys keep their tickers (`spy_ret_5d`, `xlp_ret_5d`); registered model `<gold>.stock_signal` in place of `wmt_signal`. That removes four places that spell the ticker lower case. The owner's call; the plan should present it.

### S2. History state key `<T>@<start>` does not earn its place, and half its call sites are unlisted

The key exists so an old `SPY` entry landed from 2013 is refetched (`plan.md:167-169`, `test_history_backfill`). A fresh scope has no such entry. Also, `history.py` reads state by bare ticker in `run` (`history.py:121@9f88ad9`), `exit_code` (`:132`), `summary` and `_in` (`:196`); the change list names only `step` and `attempt_for`, so changing the key in one place leaves `exit_code` returning 1 for ever. Drop the key and the test.

### S3. SPY and XLP Yahoo bodies are unmeasured; both gates can stall the pipeline

Only WMT was probed (`plan.md:88-101`). `validate.history` rejects on any missing session (`ingest/validate.py:196-199@9f88ad9`), retried daily with no cap and logged once (`history.py:100-103`), and `prices_daily` fails the whole update on `|ret| >= 0.4` and on `close_utc IS NULL` (`pipelines/weather_signal.py:208-212`). A single bad old Yahoo bar for SPY or XLP blocks landing or the pipeline. The probe is one more Yahoo call per ticker, allowed once the chain has exited; or state that the first landing is the measurement and add an invalid-attempt cap with a named exit.

### S4. 1961-1990 normals against a warming series: no stationarity check

The look-ahead fix is right. A 1961-1990 base puts the 2000s-2020s anomaly above zero on average, and the backtest thresholds are fixed at 0.5 to 3.0 °C (`backtest_fit.py:16@9f88ad9`), so a mean offset moves trades toward buy in later years. Expected, not measured. The re-run report should add the mean and spread of `anomaly_c` per era and per year.

### S5. The walk-forward fit pools observed-era and forecast-era examples

`rows` appends every example into one `seen` list whatever its `input_kind` (`signal_backtest.py:165-190@9f88ad9`). The observed anomaly is the latest day known at `as_of`, at least 8 days stale (`asof.py:12,49`), while a forecast is a lead-2 value. Under the CDW run that mixed 8 years; WMT's 1991-2021 observed examples now set the coefficient applied to 2021+ forecasts. Reporting eras apart (`plan.md:281-284`) does not stop the fit being dominated by the other input. Fit on forecast-kind examples only, or report a fit on each era.

### S6. Quota tails starve for two days

`plan` sends in plan order with the Previous Runs and ERA5 tails last (`backfill.py:74-76`). Days 1 and 2 of the schedule spend 6,652 of 7,000, so the tails wait until day 3 (`plan.md:232-236`). Say whether a three-day gap in Previous Runs slots matters for the live hourly agent, or interleave the tails first.

### S7. Numbers in the plan that do not match the source

- `plan.md:381`: "169 lines in 56 files". Measured, `git grep -n -i -E 'cdw|xlk' -- src app resources dashboards genie notebooks seed README.md docs pyproject.toml` at 9f88ad9: 62 lines in 23 files (pyproject adds one). `tests/` holds about 110 more, 12 files unnamed in the plan (`test_history_command.py` 15 lines, `test_av_landing.py`, `test_landing_key.py`, `test_price_bars.py`, `test_secrets_redaction.py`, `test_silver_known_at_bounds.py`, `test_first_seen.py`, `test_backfill_known_at.py`, `test_export_renders.py`, `test_ui_views_dev.py`, `test_snapshot_builder.py`, `test_dashboard_file.py`). Name them or confine the grep test's claim to what it scans.
- `plan.md:413`: expected `25773.1`; the Lead measured 25,773.2. A pinned test with `.1` fails on its first run.
- `plan.md:69-84` cites `backfill.py:30` as the 2013 start; the line is `ERA5_START = HISTORY_START` (imported from `history.py:28`), so moving `HISTORY_START` to config changes ERA5's start too unless `ERA5_START` is set on its own, as the plan says; keep that line in the change list explicitly.

## Checked and held

- `features.build` for 1991-01-10: `prev` Jan 9, five back Jan 2, the first WMT bar; Jan 9 reaches 1990-12-31 and holds `stale_prices`. `START = 1991-01-10` is the seventh session (read, `features.py:60-80@9f88ad9`; calendar from the plan's own 1990 seed).
- Normals: day 366 has the seven leap years 1964-1988; 1-365 have 30. Spark and pandas both group by `dayofyear`, so the parity test the plan asks for is meaningful (`index.py:25-34`, `transform.py:355-366@9f88ad9`). The leap-year shift is the old flaw, left as the plan says.
- ERA5 segments: segment 2 reproduces the landed slots (Lead measured); `known_at` for backfill slots is `date + 8 d`, so 1961-1990 rows never become visible to a session before 2026 by accident (`transform.era5_known`).
- Yahoo `quote.close` split-adjusted, not dividend-adjusted: read at `price_bars.py:46-61`; the plan's WMT probe numbers are in `evidence/2026-11-18/wmt-switch/` and were not re-measured.
- `prices_daily` prefers Alpha Vantage over Yahoo per bar (`transform.py:304-311`); the two agree after 2024-02-26 only, and Alpha Vantage's 100 bars all fall after it.

Footer: written by developer-reviewer, round 1, read at ui 9f88ad9; scratch worktree `.worktrees/review-wmt-r1` removed.
