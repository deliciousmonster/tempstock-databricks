# weather-signal ui

The product: the read-only API and UI over weather-signal's recommendations, history and seven-day
outlook. A static export that opens from a file (the panel's surface), one Databricks App (FastAPI
and one classic script), an AI/BI dashboard, a Genie space, an hourly snapshot that feeds the App and
the export, a Claude Code and MCP beat on the Mac, and the `gold.v_ui_*` views and `gold.fn_ui_*`
functions all of them read. Product track, slug `ui`, target `weather-signal`.

- `plan.md`: the design, round 4 (2026-11-17). No code yet. Earlier rounds are `scratch/plan-r1.md` to `scratch/plan-r3.md`.
- Inputs to round 4: `review-design-r3.md`, `framing-r3.md` and the owner's decision to create the
  read-only principal; rounds 1 to 3 answered earlier.
- Evidence: `../../../../evidence/2026-11-17/ui-design/` (round 1) and `ui-design-r2/` (managed MCP,
  UC function, local MCP server, sources query, trace summary, dashboard dataset context) and
  `ui-design-r3/` (`system.ai.dbsql`, integrity fixture in Python and JS, evidence cut model, both
  bundle validates, the measured `v_ui_sources`, the `file://` clock seam, cleanup) and `ui-design-r4/`
  (34-case integrity fixture, effective grants, six-view App validate, the SQL gate model).
- Code: planned on branch `ui` in a worktree of the weather-signal repository, cut from `foundation`
  once the agent's `agent_runs` columns land (plan, "Dependencies").

## State

Design round 4 written 2026-11-17; next is the review of round 4. It answers review r3 M1 and its
should-fix list and framing r3's two changes, each in the plan's Item map. `weather-signal-reader`
and its keychain secret are designed with their commands but not created: the instruction came from
an agent and the decisions file, not the owner in session. Open for the owner: create the reader;
revoke the workspace `users` group's `CREATE` on `workspace.default`, which every principal inherits
(measured). The trace URL form is still unverified, and the agent is still asked to store
`span.trace_id`. Round 4 left nothing in the workspace.
