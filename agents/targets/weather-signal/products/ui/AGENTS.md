# weather-signal ui

The product: the read-only API and UI over weather-signal's recommendations, history and seven-day
outlook. One Databricks App (FastAPI and a static front end), an AI/BI dashboard, a Genie space, an
hourly snapshot that serves both the App and a static fallback, and the `gold.v_ui_*` views all of
them read. Product track, slug `ui`, target `weather-signal`.

- `plan.md`: the design, round 1 (2026-11-17). No code yet.
- Evidence: `../../../../evidence/2026-11-17/ui-design/` (warehouse starts, dashboard, Genie and
  App probes, SQL reads, bundle validation).
- Code: planned on branch `ui` in a worktree of the weather-signal repository, cut from `foundation`
  once the agent's `agent_runs` columns land (plan, "Dependencies").

## State

Design round 1 written 2026-11-17; next is the design review. Every probe object (`review_ui_*`
dashboard and Genie space, `review-ui-probe` app and its source folder) was deleted the same day.
