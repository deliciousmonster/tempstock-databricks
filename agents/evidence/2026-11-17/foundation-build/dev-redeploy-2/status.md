# Dev redeploy 2 and one manual score run, 2026-11-17

- Deployed 8265e9e with `databricks bundle deploy -t dev` (deploy.txt): wheel rebuilt with
  `Requires-Dist: mlflow-skinny>=2.16`; 0 resources created or changed, 21 unchanged; jobs ingest
  516317494327516 and score 108295920566839 read back PAUSED.
- Run 365185641667928, `run-now` with `only: [guard, score]`: refresh and check SKIPPED (not selected),
  so the pipeline did not run. guard: setup 125 s, execution 75 s, SUCCESS. score: setup 1 s (the
  environment was reused), execution 27 s, SUCCESS.
- The score log (task-179519823853233.log): `no champion for workspace.dev_gold.cdw_signal; scoring
  AlwaysHold`, then `scored 7 rows for 2026-11-17 22:30:00+00:00`. So mlflow-skinny installed and
  imported on serverless, the registry answered, and the missing alias was classified as absent
  (AlwaysHold), not as `no_champion`, which is reserved for an unreadable registry (review M3).
- Tables written by this run: dev_ops.guard_state (pre verification for 22:30) and 7 AlwaysHold rows in
  dev_gold.signal at as_of 2026-11-17 22:30. External calls: none.
- Not measured: the `no_champion` path on serverless (it needs a registry failure).
