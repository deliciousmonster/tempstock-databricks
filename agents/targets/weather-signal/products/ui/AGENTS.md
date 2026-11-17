# weather-signal ui

The product: the read-only API and UI over weather-signal's recommendations, history and seven-day
outlook. A static export that opens from a file (the panel's surface), one Databricks App (FastAPI
and one classic script), an AI/BI dashboard, a Genie space, an hourly snapshot that feeds the App and
the export, a Claude Code and MCP beat on the Mac, and the `gold.v_ui_*` views and `gold.fn_ui_*`
functions all of them read. Product track, slug `ui`, target `weather-signal`.

- `plan.md`: the design, round 2 (2026-11-17). No code yet. Round 1 is `scratch/plan-r1.md`.
- Inputs to round 2: `review-design-r1.md`, `repro-design-r1.md`, `framing.md`, and the owner's
  decision of 2026-11-17 on on-demand Claude.
- Evidence: `../../../../evidence/2026-11-17/ui-design/` (round 1) and `ui-design-r2/` (managed MCP,
  UC function, local MCP server, sources query, trace summary, dashboard dataset context, cleanup).
- Code: planned on branch `ui` in a worktree of the weather-signal repository, cut from `foundation`
  once the agent's `agent_runs` columns land (plan, "Dependencies").

## State

Design round 2 written 2026-11-17; next is the review of round 2. It answers M1 to M5, S1 to S9 and
framing changes 1 to 7, each in the plan's Item map. Open: the managed MCP server is not enabled on
the workspace (a Public Preview toggle, the owner's), so the beat uses the local stdio server; the
trace URL form is unverified until someone opens one in a browser; the agent is asked to store
`span.trace_id`. Every `review-ui-r2-*` throwaway was deleted the same day.
