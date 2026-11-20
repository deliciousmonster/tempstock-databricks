# restructure-python, phase 1

Branch `restructure-python`, rebased on main `53378cd` (known-issues merged). Measured on darwin,
2026-11-20, unless a line says otherwise. Every figure comes from git:
`git diff --shortstat main..restructure-python` and `git show --shortstat <sha>`.

At `3da7885`: `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app
tests/process` gave 1,211 passed; `ruff check`, `ruff format --check` and `mypy` (src and
`app/ws_ui`) are clean; `developer gates all --profile python --dir . --base main` passed. The
pre-lane base `01df602`, before known-issues merged, gave 1,239 passed.

## What was removed

Across the branch: 72 files changed, 355 insertions, 2,236 deletions. In `src` and `app`: 41 files,
68 insertions, 627 deletions. In `tests`: 27 files, 236 insertions, 1,587 deletions (711 of them
the deleted `av-cdw-compact.json`).

| Commit | Files | + | - |
|---|---|---|---|
| Delete the Mac-side Open-Meteo and Yahoo send path | 19 | 197 | 1,080 |
| Delete analysis/backtest.py and production functions only tests reach | 16 | 14 | 342 |
| pyproject: one mlflow-skinny floor, an mcp extra, license and urls | 5 | 65 | 22 |
| Type-check the App in CI; fix the backtest cache's two mypy errors | 4 | 9 | 5 |
| Drop review-round and plan tags from source comments and docstrings | 25 | 34 | 34 |
| Replace the CDW price fixtures with recorded SPY payloads | 9 | 32 | 749 |
| Catch-up settling tests: patch fetch_checked by its public name | 1 | 1 | 1 |
| Drop the review tags left in bootstrap/genie.py and app/static/app.js | 2 | 3 | 3 |

Files deleted: `src/weather_signal/analysis/backtest.py`, `tests/unit/test_backfill_plan.py`,
`test_backfill_send.py`, `test_backtest.py`, `test_cli_raw_fetch_moved.py`,
`test_history_backfill.py`, `test_history_command.py` (its `attempt_for` half lives on as
`test_history_attempt.py`), `tests/fixtures/av-cdw-compact.json`, `yahoo-cdw-daily.json`.

Largest source cuts: `ingest/history.py` -166, `ingest/backfill.py` -156, `analysis/backtest.py`
-85, `check_report.py` -74, `ingest/om_ledger.py` -25, `ingest/lock.py` -24, `asof.py` -16.

### How the deletions were proved dead

- `git grep` over everything outside `agents/` for each removed name found callers only in
  `src/weather_signal/ingest/{backfill,history}.py` themselves and in tests.
- Entry points: no `[project.scripts]` target, `resources/*.yml` `entry_point`, notebook or
  pipeline import reaches them; `cli.py` had already dropped `backfill` and `history`.
- Bundle: the wheel built from the branch (`uv build --wheel`) imports cleanly through the offline
  suite, and its METADATA carries `License-Expression: MIT`, `License-File: LICENSE` and the `mcp`
  extra.
- Kept for catch-up: `Chunk`, `chunks`, `Driver`, `request`, `landing`, `check`, `SOURCES`, a
  two-field `Report`, `history.attempt_for`, `start_for`, `Busy`. `backfill._fetch_checked` is now
  `fetch_checked`. A mutation (failed counted as invalid) turned
  `tests/unit/test_validate_backfill_chunk.py` red, so the new fetch tests hold.

### Kept on purpose, though only tests call them

- `asof.lead_boundary`, `p_from_samples`, `landed_values`: their tests pin `config.P_PROVISIONAL_H`
  against recorded payloads. `known_at_era5_backfill` builds backtest fixtures.
- `sources.hourly_columns`, `daily_columns`: the payload contract tests read through them.
- `secrets.redact`, the redaction primitive.
- `transform.first_sightings`, `price_first_seen`, `split_ok`, `era5_bound_ok`, `price_bound_ok`:
  the duplicated pipeline checks belong to restructure-bundle with `pipelines/`.
- `train.Pyfunc.predict`'s unused `context`: MLflow's `PythonModel` signature.
- `bootstrap/proof.PROFILE_AGENT`, `SCORE_EVERY_S`: proof was a known-issues file when the lane
  began. Dead by grep; delete in phase 2.

### pyproject

`mlflow-skinny>=3.14` once, in dependencies. The unit and app layers passed with 3.14.0 installed
(`uv run --isolated --with mlflow-skinny==3.14.0 pytest tests/unit tests/app`: 1,035 passed, 2
skipped). Expected, not deployed: the jobs' serverless environment 4 now installs at least 3.14;
check it on the next deploy. `mcp` and `sqlglot` are the `mcp` extra; the dev group pulls in
`weather-signal[mcp]`, so CI still runs `tests/unit/mcp`. `uv lock` changed no resolved version.

### CDW fixtures

The CDW fixtures are now WMT, copied read-only from dev's raw volume with `databricks fs cp`
(profile `weather-signal`), no API call: `av-wmt-compact.json` is the Alpha Vantage body as
received 2026-11-20T14:08Z (body_sha256 `d558cd3c...`), and `yahoo-wmt-recent.json` is the last 60
sessions of the 1991 to 2026-11-19 Yahoo history fetched 2026-11-19T21:16Z (body_sha256
`134efac4...`), every array cut alike. Both envelopes' bodies match their body_sha256, and neither
envelope holds a key, token or secret (params and full text searched). The recorded 60 WMT bars
carry no dividend, so the close-not-adjclose test plants one again. An intermediate commit used
SPY; the WMT commit replaces it. `tests/integration/test_pipeline_dev.py` keeps the SPY Alpha
Vantage body: its clean case fetches at 2026-11-17 18:08, before the WMT body's newest bars, so a
WMT body there would trip the known_at bound. It needs the dev workspace and was not run.

## Skipped for phase 2

- Test-file renames: `tests/unit/bootstrap/test_proof_r2.py` to `test_proof_r5.py`,
  `test_r5_live_findings.py`, fixtures `history-r33.out`, `history-r4-repro.out`.
- Review tags in tests: 107 matches in 56 test files (for example "Break r1 M2:",
  "deploy-ready-r2 item 2", "(R2-2)"), by the same grep as the source pass.
- `pipelines/weather_signal.py` tags and its duplicated checks: restructure-bundle's.
- `notebooks/02_thesis.py:34` still names `analysis.backtest`: restructure-bundle's.
- `docs/design.md` still describes the send path (lines near 56, 91 to 98, 268 to 274) and the
  `check_report` findings removed here (near 251): restructure-docs'.
- `bootstrap/seed.py`'s docstring cites `agents/tools/archive-raw.py`; `agent/launchd.py`'s help
  names "stage 5". Product text pointing at the crew record.
- The two rename-guard tests (`test_retired_tickers.py`, `test_schema_names.py`) go once the
  owner decides on a WMT fetch.

## The `ui/appcode.py` coupling, proposed

`ui/export.py` and `ui/mcp_server.py` import `ws_ui.integrity` and `ws_ui.source` by putting
`<checkout>/app` on `sys.path`, so the wheel works only inside a checkout. Proposal: move
`integrity.py` (and `measure.py`, which the App alone uses today but the export could share) into
`weather_signal/serving/`, and have the App import them from the installed package. The App gets
the package by listing the wheel in `app/requirements.txt` with the bundle building it under the
App's source path; that is expected from the Apps docs, not tried. `app/static/integrity.js`
stays, held to the Python rule by `tests/contract/test_integrity_js.py`. `appcode.py` is then
deleted. Fallback if the App cannot take the wheel: keep the shim, rename it `app_bridge.py`, and
say in its docstring that it exists for a checkout only.

## Phase 2 target layout

The audit's layout, adjusted for what phase 1 removed and what the lanes own:

```
src/weather_signal/
  config.py  sessions.py (calendar)  asof.py  spark.py (connect + jobs.spark_session
  + snapshot_job builder)  locks.py (ingest/lock.Busy + bootstrap/lock)  redaction.py (secrets)
  cli.py
  ingest/   fetch.py (http)  sources.py envelope.py validate.py files.py price_bars.py
            av_ledger.py  run.py (job.py)  catchup.py (+ backfill.py, now 130 lines)
            yahoo_history.py (history.py, now 50 lines)  om_budget.py (om_ledger + om_cost)
  pipeline/ transforms.py (transform)  expectations.py (with restructure-bundle)
  signal/   temperature_index.py (index)  features.py model.py score.py train.py
            backtest.py (signal_backtest + backtest_fit)  checks.py (check_report, now 60 lines)
  catalog/  setup.py  ddl.py (setup_ddl)  guard/
  serving/  views.py snapshot.py sources.py export.py mcp_server.py integrity.py measure.py
  jobs/     ingest.py score.py check.py guard.py backtest.py train.py snapshot.py
  agent/
  deploy/   (bootstrap minus proof)  proof/
  research/ (analysis: metro_*, stats; backtest.py already gone)
app/        weather_signal_app/ (ws_ui)  static/  requirements.txt
tests/      support/  fixtures/  unit/<package>/  spark/  process/  integration/  e2e/ (ui)
```

`analysis/backtest.py`, the send path and `test_cli_raw_fetch_moved.py` drop out of the audit's
move map. `backfill.py` and `history.py` are small enough now to fold into `catchup.py` and
`yahoo_history.py` as the audit planned.

## Move map

| Old | New |
|---|---|
| `calendar.py` | `sessions.py` |
| `secrets.py` | `redaction.py` |
| `connect.py`, `jobs.spark_session`, `ui/snapshot_job.py` builder | `spark.py` |
| `ingest/lock.py`, `bootstrap/lock.py` | `locks.py` |
| `http.py` | `ingest/fetch.py` |
| `ingest/job.py` | `ingest/run.py` + `jobs/ingest.py` |
| `ingest/backfill.py` | `ingest/catchup.py` |
| `ingest/history.py` | `ingest/yahoo_history.py` |
| `ingest/om_ledger.py`, `om_cost.py` | `ingest/om_budget.py` |
| `transform.py` | `pipeline/transforms.py` |
| `index.py` | `signal/temperature_index.py` |
| `features.py`, `model.py`, `score.py`, `train.py` | `signal/` |
| `signal_backtest.py`, `backtest_fit.py` | `signal/backtest.py` |
| `check_report.py` | `signal/checks.py` |
| `setup.py`, `setup_ddl.py`, `guard/` | `catalog/setup.py`, `catalog/ddl.py`, `catalog/guard/` |
| `ui/` | `serving/` |
| `app/ws_ui/integrity.py`, `measure.py` | `serving/` (if the App takes the wheel) |
| `ui/appcode.py` | deleted (or `app_bridge.py`) |
| `ui/snapshot_job.py`, `jobs.py` | `jobs/` |
| `bootstrap/` | `deploy/`, with `proof*.py` in `deploy/proof/` |
| `analysis/` | `research/` |
| `app/ws_ui/` | `app/weather_signal_app/` (with `resources/app.yml`) |
| `tests/contract/*`, `tests/app/*` | `tests/unit/{ingest,app,agent}/` |
| `tests/ui/*` | `tests/e2e/` |
| test helper modules | `tests/support/` |
| `tests/unit/test_validate_backfill_chunk.py`, `test_backfill_driver.py`, `test_history_attempt.py` | `tests/unit/ingest/` |
