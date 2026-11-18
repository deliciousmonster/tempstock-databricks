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
- `resources/`, `databricks.yml`: the bundle. `dev` prefixes every schema and job with `dev_`,
  pauses every schedule and runs the pipeline with `development: true`, so a failed update stops
  after one attempt; `prod` keeps production mode and its retries.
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
    uv run weather-signal --schema-prefix dev_ backfill --send [--source S] [--limit N]
    uv run weather-signal --schema-prefix dev_ history   # one pass of the Yahoo histories
    uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>
    uv run weather-signal guard status

`backfill --send` is resumable: rerun it and it skips every chunk already in the volume, holds each
send under the minute, hour and day ceilings read from `~/.local/state/weather-signal/om-ledger.jsonl`,
and writes each call there before sending it. Each call is one attempt; a chunk that failed or came
back invalid is recorded there and tried again after the fresh ones; after three invalid bodies in a
row a chunk is held until `--retry-held` sends it again, once per run. Exit codes: 0 when nothing is
outstanding; 1 when a call failed, a body was invalid or a presence was unknown, which a later run
may clear; 65 when only held chunks remain, which no rerun clears, so a loop should stop there and
not pass `--retry-held` each time; 75 while another run holds the lock. A held chunk found on the
volume is no longer held. ERA5's last chunk
ends on a whole week, so its key changes weekly; Previous Runs' last chunk ends two days back and
changes daily (50 weighted). `history` keeps its backoff per target in
`~/.local/state/weather-signal/history.json` and checks each landed ticker's file is still in the
volume; a file from before targets lends its backoffs to every target with no state of its own yet,
and its landings, which carry no path, are fetched again. Run it at :20 until it exits 0, which it does once every ticker has landed. Both commands
take a lock beside their file and exit 75 with one line while another run holds it.

On a fresh target, run the pipeline once before `setup`: the SQL functions `setup` creates read the
pipeline's tables.

Going live (`prod` deploy, unpausing schedules) is the owner's act.
