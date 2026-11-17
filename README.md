# weather-signal

Buy/sell/hold calls on CDW from US temperature, on Databricks. Personal, non-commercial demo.

Raw responses land once, validated, as received. Each value carries the moment it became knowable,
one function decides what a decision may see, and the signal is deterministic, versioned per row and
append-only. The design, and what it does not cover, is in [docs/design.md](docs/design.md).

## Layout

- `src/weather_signal/`: the wheel. `ingest/` lands envelopes; `transform` is the pipeline's PySpark;
  `asof`, `features`, `model` and `score` make the signal; `guard/` checks the job-owned tables;
  `setup` creates them; `analysis/` holds every number the notebook shows.
- `pipelines/weather_signal.py`: the declarative pipeline, wiring only.
- `resources/`, `databricks.yml`: the bundle. `dev` prefixes every schema and job with `dev_` and
  pauses every schedule.
- `tests/`: `unit`, `contract` (recorded payloads), `spark` (local Spark 4) and `integration`
  (the `dev` target over Databricks Connect serverless).

## Commands

    uv sync
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit tests/contract tests/spark
    databricks bundle validate -t dev            # profile weather-signal
    databricks bundle deploy -t dev
    UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration
    uv run weather-signal backfill --plan        # prints chunks and weighted cost, sends nothing
    uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>
    uv run weather-signal guard status

On a fresh target, run the pipeline once before `setup`: the SQL functions `setup` creates read the
pipeline's tables.

Going live (`prod` deploy, unpausing schedules) is the owner's act.
