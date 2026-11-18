# Findings

Defects found here, filed or not, each with its evidence paths under `evidence/`.

- 2026-11-18 developercrew: `developer gates fails-on-base` times out at 300 s on weather-signal (each fresh worktree resyncs its venv), so it gives no verdict; Engineers fall back to a hand run. Evidence: agents/evidence/2026-11-18/ui-build/gates-bce323e.log.

- 2026-11-18 (measured): Free Edition caps Databricks Apps per day. The dev App's compute stopped at 07:26Z "due to workspace or account status", and `bundle run ui_app` at 16:41Z refused: "you have hit your free daily limit. Please come back again tomorrow." The AI/BI dashboard is unaffected. The owner raised the limit; the App started at 16:52Z (RUNNING, deployment SUCCEEDED).
