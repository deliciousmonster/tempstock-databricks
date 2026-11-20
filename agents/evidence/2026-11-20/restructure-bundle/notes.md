# restructure-bundle: the Databricks layout

Branch `restructure-bundle`, rebased onto main `e7d04ed`. Spec: the Databricks audit of 2026-11-20 and the owner's rulings in the lane brief, plus the medallion-tier ruling added mid-lane. No Databricks writes. `bundle validate` ran on every target, and one read-only `bundle plan -t dev` checked whether the changes update in place.

## Move map, as done

| Old | New | Commit |
|---|---|---|
| `resources/jobs.yml` | `resources/ingest.job.yml`, `score.job.yml`, `backtest.job.yml` | Bundle: one file per resource |
| `resources/train.yml` | `resources/train.job.yml` | same |
| `resources/ui.yml` job | `resources/ui_snapshot.job.yml` | same |
| `resources/ui.yml` volume `ui` | `resources/catalog.yml` | same |
| `resources/ui.yml` dashboard | `resources/weather_signal.dashboard.yml` | same |
| `resources/ui.yml` variables | `databricks.yml` `variables:` | same |
| `resources/pipeline.yml` | `resources/weather_signal.pipeline.yml` | same |
| `resources/app.yml` | `resources/weather_signal_ui.app.yml`, now with `prod:` | same, then Prod: run_as per job |
| `notebooks/02_thesis.py` | deleted | Delete notebooks/02_thesis.py |
| `schemas/bundle-schema.json` | `tests/fixtures/bundle-schema.json` | Move the saved bundle schema |
| `seed/metros.csv`, `seed/sessions.csv` | `src/weather_signal/seed/` (package data, no force-include) | Seed CSVs become package data |
| `seed/build_metros.py`, `seed/build_sessions.py` | `scripts/` | same |
| `genie/space.json` | `aibi/weather_signal.genie.json` | Fold dashboards/ and genie/ |
| `dashboards/weather_signal.lvdash.json` | `aibi/weather_signal.lvdash.json` | same |
| `evals/agent/run_eval.py` | `src/weather_signal/agent/evaluate.py`, run as `python -m weather_signal.agent.evaluate` | Move the agent eval |
| `pipelines/weather_signal.py` | `src/weather_signal_etl/transformations/pipeline.py` | Move the pipeline source |

Two departures from the audit's map:

- The pipeline file is `pipeline.py`, not `weather_signal.py`. Under `src/` a file of that name collides with the package for mypy ("Duplicate module named weather_signal", measured), and would shadow it on any runtime that puts the folder on sys.path. mypy excludes `src/weather_signal_etl/`, since `mypy src` in CI would otherwise check a module whose `spark` the runtime binds.
- No `weather-signal-eval` console script. `[project.scripts]` belongs to restructure-python; the module runs with `-m`.

Other bundle changes: the secret scope's duplicate `permissions` is gone; dev and scratch name the owner `CAN_MANAGE`; the `seed` volume and the `weather_signal.seed` key are gone, along with prod's `seed` lifecycle and the pipeline's default `channel` and `continuous`; `artifacts.path` is gone; `presets.tags` puts `project: weather-signal` on every job and pipeline. Prod moved `run_as` from the target onto each job and the pipeline (train stays as the owner), carries the App, and bootstrap's app phase no longer skips prod. Each schema's comment opens with its tier and carries `properties: {medallion_tier: ...}`: raw bronze, daily silver, signals and app gold; ops takes a comment and no tier. Resource keys, the bundle name and the root paths are unchanged, and `import dlt` stays.

## What ran

- `validate.txt`: `databricks bundle validate` on dev, prod and scratch (the only targets) on CLI v1.26.0. Each says "Validation OK!" with no warning and no recommendation (measured). The base gave 2 warnings and 1 recommendation on dev and scratch and 1 warning on prod.
- `bundle validate -o json` on dev and prod resolved to the same resources before and after the file split, apart from the checkout path in `artifacts` (measured).
- `bundle plan -t dev`, read-only, at the medallion commit: `update` on the five jobs, the pipeline and all five schemas; `delete` on `resources.volumes.seed` and its grants; everything else `skip`. No recreate (measured).
- `pytest.txt`: `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/process` at the head it names.
- `gates.txt`: `developer gates all --profile python --dir . --base main` passes.
- `uv build --wheel` lists `weather_signal/seed/metros.csv` and `sessions.csv` (measured).

## What the proof rerun must watch

- **The plan guard refuses an ordinary deploy to the current dev.** dev still holds the empty `dev_raw.seed` volume. `bootstrap` on dev as it stands stops at the bundle phase: `plan.changes` denies `delete resources.volumes.seed`, which is correct default-deny. The proof destroys dev first, so its fresh bootstrap never makes the volume (expected). Any deploy to the existing dev outside the proof needs the owner's one-time call on that delete.
- **Pipeline path.** The library is now `files/src/weather_signal_etl/transformations/pipeline.py` with `root_path` `src/weather_signal_etl`. The `pipeline` phase reads table names from `PIPELINE_SOURCE`, which moved in the same commit. Watch the first pipeline update for an import error: the file still uses `import dlt`, and `from weather_signal import ...` must resolve to the wheel.
- **Seed CSVs.** The pipeline reads `metros.csv` and `sessions.csv` from the wheel. If the wheel lacked them, the `metros` table would fail its 50-row check. The local wheel has them (measured); the deployed one is not yet measured.
- **Schema comments and properties.** They update in place on dev (plan, measured); the apply itself is not. Unity Catalog should show the comments and `medallion_tier` after the proof.
- **Tags.** `project: weather-signal` lands on every job and pipeline as an update.
- **Secret scope.** The plan skips it, and the resolved scope still gives the runner `READ` through the target's `CAN_VIEW` (validate JSON, measured). The ingest job's first run is the check.
- **Prod is validated only.** The per-resource `run_as`, the prod App and the prod schema properties have never been deployed. A prod bootstrap now deploys and runs the App.
- **Dashboard and Genie.** The dashboard's `file_path` and `genie.SPACE` point at `aibi/`. The plan skips the dashboard, since its content is unchanged. The genie phase reads the new path.

## Not done here

- The prose that cites the old paths (README, `docs/`, `presentation/claims.md`, the architecture page's "no App on prod") belongs to restructure-docs.
- `environment_version` stays "4", and `dlt` to `pyspark.pipelines` is left out, as the brief says.
- The plan fixture `tests/unit/bootstrap/fixtures/plan-scratch.json` was edited by hand (seed nodes and key removed, pipeline path moved), not re-recorded.
