# restructure-python-2: notes

Phase 2 of the Python restructure, on branch `restructure-python-2`, rebased onto `main` at
`d4bb8e2` (after the gitfolder lane merged). One commit per package move; nothing pushed or merged.

## What deploys differently

The proof runs from `main` tonight, so these are the changes a deploy sees once this merges:

- The wheel's module layout. Every console script keeps its name; seven of the nine point at new
  modules (table below). `resources/*.yml` name console scripts, so no `entry_point`, resource key
  or job changed. The only `resources/` edit is a comment in `weather_signal.pipeline.yml`.
- The pipeline source (`src/weather_signal_etl/transformations/pipeline.py`) imports
  `weather_signal.pipeline.transforms` and `weather_signal.signal.checks`, and its two price
  expectations read constants instead of literals. The graph `tests/spark/pipeline_graph.load()`
  records (every table, kind, expectation name and SQL) is byte-identical before and after.
- The proof's command is `python -m weather_signal.deploy.proof`; `weather_signal.bootstrap.proof`
  no longer exists. `docs/operations.md` has the new command.
- `weather-signal bootstrap` is unchanged in behaviour: `deploy/phases.py` differs from main's
  `bootstrap/phases.py` by its three import lines, the gitfolder phase included.
- The App (`app/`) is unchanged.

## Move map, as built

| Was | Now |
|---|---|
| `setup.py`, `setup_ddl.py` | `catalog/setup.py`, `catalog/ddl.py` |
| `index.py` | `signal/temperature_index.py` |
| `features`, `model`, `score`, `train`, `backtest_fit` | `signal/` (same names) |
| `signal_backtest.py`, `check_report.py` | `signal/backtest.py`, `signal/checks.py` |
| `transform.py` | `pipeline/transforms.py` |
| `http.py` | `ingest/fetch.py` |
| `ingest/history.py`, `ingest/job.py` | `ingest/yahoo_history.py`, `ingest/hourly.py` |
| `om_ledger.py` + `om_cost.py` | `ingest/om_budget.py` |
| `jobs.py` (score, guard, check, backtest) | `jobs/score.py`, `jobs/backtest.py`, `jobs/task.py` |
| `ingest/__main__`-style job entry, `train.main` | `jobs/ingest.py`, `jobs/train.py` |
| `ui/snapshot_job.py` | `jobs/snapshot.py` |
| `ui/` | `serving/` |
| `ui/appcode.py` | `serving/app_bridge.py` |
| `bootstrap/` | `deploy/` (the `proof_*` modules stay flat in it) |
| `ingest/lock.py` (`Busy`) | `deploy/lock.py` |
| `analysis/` | `research/` |
| `calendar.py`, `secrets.py` | `sessions.py`, `redaction.py` |
| `connect.py` (`session`) | `spark.py` (`connect_session`, `spark_session`, `pin_utc`) |

Left where they were: `guard/`, `agent/`, `seed/`, `config`, `asof`, `cli`, and
`ingest/backfill.py`, `catchup.py`, `sources.py`.

Console scripts now: `weather-signal-ingest` to `jobs.ingest:main`; `-guard`, `-score`, `-check`
to `jobs.score:guard_main`, `score_main`, `check_main`; `-backtest` to `jobs.backtest:main`;
`-train` to `jobs.train:main`; `-ui-snapshot` to `jobs.snapshot:main`; `-mcp` to
`serving.mcp_server:main`; `weather-signal` to `cli:main` (unchanged).

`signal` shadows the standard library's `signal` only as `weather_signal.signal`; nothing in the
package imports the stdlib module by that name, and the suite and the wheel imports pass.

## Item 2: the App bridge, not the wheel in the App

The brief asked for the notes' proposal: `integrity` and `measure` into the package, the App
installing the wheel. The App runs Python 3.11.18 (measured, `products/ui/plan.md` line 17) and the
wheel declares `requires-python = ">=3.12,<3.13"`, so pip in the App would refuse it. Widening
`requires-python` or building a 3.11 wheel changes what deploys the night of the proof, untested.
I took the notes' fallback: `ui/appcode.py` is `serving/app_bridge.py`, its docstring says it works
from a checkout only and why, and `integrity.py` and `measure.py` stay in `app/ws_ui`. The Lead's
call whether to lower the floor to 3.11 in a later lane.

## Item 4: the price guards, declared once

`pipeline/transforms.py` defines `SPLIT_OK` (`ret IS NULL OR abs(ret) < {SPLIT_GUARD}`) and
`PRICE_KNOWN_AT_OK` as SQL strings. The pipeline passes them to `expect_or_fail`; the spark tests
evaluate them with `F.expr`. `split_ok()` and `price_bound_ok()`, the Python copies, are gone.
`era5_bound_ok` stays: the pipeline doesn't duplicate it.

Controls:

- `pipeline_graph.load()` dumped before and after: identical JSON.
- A new test, `test_the_price_guards_the_pipeline_declares_are_the_ones_the_tests_evaluate`, fails
  when the pipeline's literal is set back to `abs(ret) < 0.5` (1 failed, 4 passed), and passes on
  the branch.

## Item 3: test names and tags

`test_proof_r2..r5` are `test_proof_archive_guards`, `test_proof_resume_after_destroy`,
`test_proof_resume_binding` and `test_proof_partial_destroy`; `test_r5_live_findings` is
`test_registry_connect_genie_probes`. The fixtures are `delta-history-maintenance.out` and
`delta-history-drop-recreate.out`. Test names lost their `M1_` and `S1_` prefixes. By the
pattern in the commit, round tags in `tests/**/*.py` went from 95 lines in 48 files on `main` to 0;
four integrity case names lost "(r4 M2)". Recorded fixture content keeps its tags.

## Verification (rebased head)

- `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/process`:
  1244 passed (the ten beyond 1234 are gitfolder's, from main). Before the rebase: 1234 passed (main at `a2052b3` had 1233; the one added is the
  price-guard test).
- `ruff check`, `ruff format --check` (327 files), `mypy` (109 files): clean.
- `developer gates all --profile python --dir . --base main`: pass (322 files).
- `databricks bundle validate -t dev --profile weather-signal --var warehouse_id=<the one
  warehouse>`, as bootstrap picks it from `warehouses list`: Validation OK, 0 warnings, before and after the rebase.
- `uv build --wheel`, installed with `[mcp]` into a clean 3.12 venv: all nine console-script
  targets import, before and after the rebase (`python -I`, cwd `/`).
- CI (`.github/workflows/ci.yml`) names test directories only; unchanged.

## Not done

- `backfill` folded into `catchup`; a `deploy/proof/` subpackage; one Spark session builder shared
  by `jobs/snapshot` and `spark`; `first_sightings`, `price_first_seen`, `weighted_index` left in
  `pipeline/transforms`.
- `tests/` keeps its layer layout; `tests/unit/ui` was not renamed to `serving`.
- `app/ws_ui` keeps its name (the App's command is `python -m ws_ui`).
- `deploy/proof.PROFILE_AGENT` and `SCORE_EVERY_S`, called dead in phase 1's notes, not checked.
