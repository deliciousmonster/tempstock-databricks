# History load, dev, 2026-11-17: stopped before any external call

- Baseline row counts: counts-before.json (21:52 UTC, 26 s over Connect serverless, no warehouse).
- External calls made by this lane: Open-Meteo 0, Alpha Vantage 0, Yahoo 0. Agent ledger stays at 3 of 4 Alpha Vantage.
- Finding: `weather-signal backfill` accepts only `--plan` (required=True, cli.py). `ingest.backfill.Driver.run` has no caller in src/, pipelines/ or notebooks/; no entry point sends a chunk.
  The runbook names no send step. `validate.era5_steady` (14 days) and `validate.previous_runs` (216 hours) reject the 365-day and 14-day backfill chunk shapes, and no validator or landing slot convention exists for them.
- Not run: backfill, pipeline, setup, jobs. Nothing in dev changed.

## Update 23:35Z
- Backfill chain done: era5 15 landed (+2 present), previous-runs 4 landed (+1 present); ledger 6948.2 weighted on 2026-11-17 (23 entries, local ledger only). Yahoo: CDW, SPY, XLK landed at 22:20Z pass; loop exited. Alpha Vantage 0 calls.
- Pipeline update 2030ed8f (mine, 23:21-23:23Z) COMPLETED; the Lead also ran 21f2b3f1. `setup` not rerun (README requires it only on a fresh target; setup ran in the build).
- Score run 308593697909581 (Lead's, 22:59-23:14Z approx; refresh 443 s, guard 67 s, score 32 s, check 33 s) SUCCESS. My own run-now was skipped (concurrency); none started after.
- After-counts: counts-after.json (23:34Z).
- Resume: cd ~/Developer/databricks/weather-signal-foundation && .venv-connect/bin/weather-signal --schema-prefix dev_ backfill --send   (from 2026-11-18 00:00 UTC)
