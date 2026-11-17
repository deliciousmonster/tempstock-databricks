# History load, dev, 2026-11-17: stopped before any external call

- Baseline row counts: counts-before.json (21:52 UTC, 26 s over Connect serverless, no warehouse).
- External calls made by this lane: Open-Meteo 0, Alpha Vantage 0, Yahoo 0. Agent ledger stays at 3 of 4 Alpha Vantage.
- Finding: `weather-signal backfill` accepts only `--plan` (required=True, cli.py). `ingest.backfill.Driver.run` has no caller in src/, pipelines/ or notebooks/; no entry point sends a chunk.
  The runbook names no send step. `validate.era5_steady` (14 days) and `validate.previous_runs` (216 hours) reject the 365-day and 14-day backfill chunk shapes, and no validator or landing slot convention exists for them.
- Not run: backfill, pipeline, setup, jobs. Nothing in dev changed.
