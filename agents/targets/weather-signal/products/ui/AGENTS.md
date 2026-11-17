# weather-signal ui

The product: the read-only API and UI over weather-signal's recommendations, history and seven-day
outlook. A static export that opens from a file (the panel's surface), one Databricks App (FastAPI
and one classic script), an AI/BI dashboard, a Genie space, an hourly snapshot that feeds the App and
the export, a Claude Code and MCP beat on the Mac, and the `gold.v_ui_*` views and `gold.fn_ui_*`
functions all of them read. Product track, slug `ui`, target `weather-signal`.

- `plan.md`: the design, round 3 (2026-11-17). No code yet. Earlier rounds are `scratch/plan-r1.md` and `scratch/plan-r2.md`.
- Inputs to round 3: `review-design-r2.md`, `repro-design-r2.md`, `framing-r2.md`, the Lead's
  `run_as` ruling and the owner's managed MCP decision; rounds 1 and 2 answered earlier.
- Evidence: `../../../../evidence/2026-11-17/ui-design/` (round 1) and `ui-design-r2/` (managed MCP,
  UC function, local MCP server, sources query, trace summary, dashboard dataset context) and
  `ui-design-r3/` (`system.ai.dbsql`, integrity fixture in Python and JS, evidence cut model, both
  bundle validates, the measured `v_ui_sources`, the `file://` clock seam, cleanup).
- Code: planned on branch `ui` in a worktree of the weather-signal repository, cut from `foundation`
  once the agent's `agent_runs` columns land (plan, "Dependencies").

## State

Design round 3 written 2026-11-17; next is the review of round 3. It answers review r2 M1 to M3,
its should-fix list, framing r2 and the `run_as` ruling (the App moves to `app/databricks.yml`), each
in the plan's Item map. The beat reads through `system.ai.dbsql` (measured), with the local stdio
server returning the integrity state. Open: `dbsql` writes as the owner (measured), and a gateway
policy disabling writes is the owner's; a cold `dbsql` call is not measured; the trace URL form is
unverified; the agent is asked to store `span.trace_id`. Every `review-ui-r3-*` and
`review_ui_r3_*` throwaway was deleted the same day.
