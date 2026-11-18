# Break review r1: wmt-switch lane 2 at c00ab98 (vs ui)

Reviewer: developer-reviewer. Scratch worktree .worktrees/rv-wmt-switch (detached at c00ab98, removed after). No vendor calls, no Databricks writes.

## Must-fix

None reproduced.

## What ran (measured unless marked read)

- Full suite at c00ab98, fresh venv: 595 passed, 40 failed on the first run. All 40 are tests/spark with `PYTHON_VERSION_MISMATCH` (worker 3.15, driver 3.12) from the box's PySpark env, not the change. With PYSPARK_PYTHON and PYSPARK_DRIVER_PYTHON set to the venv python, tests/spark gives 54 passed. Together 635 passed, which matches the Engineer's lead-rerun.txt. tests/ui/test_export_renders.py did not flake in my run.
- Normals parity: pandas `index.normals` and Spark `transform.normals` over a synthetic 1961-1995 grid with one missing year at day 100 and at day 366 gave identical keep and drop sets. Window excludes 1991 on; day 366 needs 7 leap years.
- End-to-end backtest probe (`signal_backtest.rows`, WMT-only prices from 1991-01-02, SPY from 1993-01-29, XLP absent, observed ERA5 input): first row 1991-01-10; 1991-01-09 is `hold [stale_prices]` and 1991-01-10 is not; 542 rows to 1993-03-01, 0 `no_input`, 0 `no_normal`. Around 1993-01-28 to 02-08 `spy_unlisted` is 1.0 then 0.0 on 02-08 and no `stale_prices` hold comes from the unlisted benchmarks.
- Control: the 27 changed or new test files against `ui`'s src (git archive, PYTHONPATH): 44 failed, 152 passed. The failures sit in test_universe, test_index, test_signal_backtest, test_signal_model, test_benchmark_unlisted, test_features_parity, test_champion, test_av_ledger, test_backtest_view, test_gold_views, test_ui_views, test_export_renders, so the changed behaviour is covered. 13 files pass on base src: the retired-ticker test (scans the tree, not src), and the contract, history and bundle tests that exercise app and test fixtures rather than src (read). The 7 test_export_renders failures on base are the rename to WMT in the page, not load.
- Ticker path (read): `score.row` and `signal_backtest.rows` set `ticker`; DDL has `ticker STRING NOT NULL` on both tables; BACKTEST_VIEW joins on `b.ticker`; `_index` filters `ticker = PRIMARY`; snapshot `payload.ticker`; App `tickerOf`; app/ws_ui/queries.py selects `ticker, close`. No remaining `cdw_close` in src, app, pipelines or resources (grep).
- Gates: ruff check and format on src, tests, app pass; mypy clean (Engineer's evidence, matches mine). `node --check app/static/app.js` passes.
- Analysis merge: c56c600 is an ancestor of wmt-switch; the analysis tip is not (ancestry check).
- UPSTREAM-PRACTICE.md: none exists for this target, so no extra checks.

## Should-fix (none blocks)

1. pyproject.toml: add `extend-exclude = ["agents"]` under `[tool.ruff]`. Bare `ruff check .` fails with 249 errors, all under agents/; with the exclude, check passes and format reports 185 files clean. README line 24 documents the bare command, so it fails as written. Without the exclude, `ruff format --check .` also lists 32 files, all in agents/.
2. Run id `h0:threshold_wf:1` is reused for WMT rows, so it carries no ticker. The App caption is now blank ("No measured result is recorded") and a test pins that; the old CDW figures can no longer attach to it. Bump the model version or put the ticker in the run id on the next refit, so an old CDW run and a WMT run cannot share an id.
3. tests/unit/test_retired_tickers.py: `ALLOWED` is a whole-file set, so a new CDW mention in an allowed file passes. Per-line or per-pattern entries would hold.
4. tests/unit/test_signal_backtest.py asserts START is 1991-01-10 but not that 1991-01-09 is a `stale_prices` hold; I measured it holds (probe above). One assertion would pin it.
5. Observation, not a defect: Dec 1990 days contribute to their own year's index normals only where the window includes that year; scored rows start 1991 so no scored year is in its own normal. No change needed.
