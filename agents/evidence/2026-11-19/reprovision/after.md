# Reprovision 2026-11-19, stopped at phase bundle

Run: ui 865bf25, worktree .worktrees/reprovision (kept: holds the bundle's local deploy state). Start 00:31:12Z, exit 1 at 00:33:28Z.

Phases: preflight done, principals done, bundle FAILED (deploy exit 1). Later phases did not run.
Bootstrap logged no error text for the failure; it printed only the CLI's "Created ..." lines and "Files: 946 uploaded".

Measured after the failure (read-only CLI):
- Schemas present: dev_raw, dev_daily, dev_signals, dev_app, dev_ops.
- Jobs present: dev_weather-signal-score, -backtest, -ingest, -ui-snapshot, -train.
- Apps list: empty (the App was not created).
- Not inspected: volumes, pipeline, model, secret scope, dashboard, Genie space.
Nothing seeded, no catch-up, no train, no schedule unpaused.
