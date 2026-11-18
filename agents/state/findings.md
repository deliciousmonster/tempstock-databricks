# Findings

Defects found here, filed or not, each with its evidence paths under `evidence/`.

- 2026-11-18 developercrew: `developer gates fails-on-base` times out at 300 s on weather-signal (each fresh worktree resyncs its venv), so it gives no verdict; Engineers fall back to a hand run. Evidence: agents/evidence/2026-11-18/ui-build/gates-bce323e.log.

- 2026-11-18 (measured): Free Edition caps Databricks Apps per day. The dev App's compute stopped at 07:26Z "due to workspace or account status", and `bundle run ui_app` at 16:41Z refused: "you have hit your free daily limit. Please come back again tomorrow." The AI/BI dashboard is unaffected. The owner raised the limit; the App started at 16:52Z (RUNNING, deployment SUCCEEDED).

- 2026-11-18 18:40Z (from the workato Lead, unverified here): the owner's Workato demo calls Alpha Vantage 3 times an hour since 17:38Z, possibly with the same key as ~/.config/alphavantage/API_KEY; its 18:38Z calls got a non-success body. weather-signal made no Alpha Vantage call after the dev ingest run at 2026-11-17 21:07Z (ingest PAUSED). If the key is shared, weather-signal's hourly CDW plan (24 of 25 a day) and Workato cannot both run; the owner decides.

- 2026-11-18 (measured, bootstrap repro r1): on dev, the agent principal has no USE_SCHEMA on `workspace.dev_gold`. The main bundle's `gold_grants` replaced the grant `setup` made, and only MODIFY on `recommendations` remains. The agent can't reach gold until grants move into the bundle variables. To fix in the bootstrap revision and before the agent review.

- 2026-11-18 (measured, UI Engineer): `CREATE OR REPLACE VIEW` on `dev_gold.v_ui_backtest` dropped the App principal's SELECT, which was granted again by hand. Any `setup` that replaces a view drops its grants. Sent to the bootstrap design for round 3.
- 2026-11-18 (measured, UI Engineer): two full-suite failures on `ui`. `bundle validate` fails on the CLI 1.26.0 deprecation warning for `development: true` (the test expects "Validation OK"). `test_dev_schedules_paused` fails because the backtest job has no schedule. Both are foundation-side follow-ups.
