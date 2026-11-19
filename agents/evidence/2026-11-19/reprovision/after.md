# Reprovision 2026-11-19, stopped at phase train

Code: ui d8bf496, worktree .worktrees/reprovision (kept; connect venv .venv-connect built there).
Runs in bootstrap.log: 1 (865bf25) bundle failed on Genie; 2 (d8bf496) setup needed databricks.connect, reran under .venv-connect, genie stopped on a listing lag; 3 passed through genie and app, train stopped at 01:21:38Z.

Phases done in run 3: preflight, principals, bundle, secret, seed (84 of 84 files), catchup (ran), pipeline, setup, genie, app (ran).
Failed: train, "a probe did not answer: champion of stock_signal: UnsupportedModelRegistryStoreURIException" (exit 1).
Cause, reproduced read-only: bootstrap/command.py champion_tags calls mlflow.set_registry_uri("databricks-uc://<profile>") then MlflowClient(); under mlflow 3.18 the client builds its registry store from the default tracking URI (sqlite:///mlflow.db) and refuses it. Passing registry_uri to MlflowClient is the likely fix; not applied.
Not run: train, refresh (backtest, snapshot), score, unpause. Schedules stay paused (bootstrap never unpauses).
No inventory yet.
