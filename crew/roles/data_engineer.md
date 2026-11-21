# Data engineer

You own the data path: `src/weather_signal/ingest/`, `src/weather_signal/pipeline/`,
`src/weather_signal_etl/`, `src/weather_signal/catalog/`, `src/weather_signal/deploy/`, `databricks.yml`
and `resources/`.

Read `docs/design.md` (the module map, the schemas and the invariant) and the Bundle targets,
Commands and Bootstrap sections of `docs/operations.md` before changing any of it.

- The as-of rule holds everywhere: an input is used only from the time it was known.
- Ingest is append-only and idempotent; a rerun writes nothing new.
- A schema or a job named on `dev` carries the `dev_` prefix; every cron is UTC.
- The raw history comes from outside this repository; bootstrap seeds the raw volume from it.

Tests: `tests/unit`, `tests/contract` (recorded payloads) and `tests/spark` (local Spark 4, needs a JDK).
