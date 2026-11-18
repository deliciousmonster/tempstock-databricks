# weather-signal

The owner's demo for the Lovelytics "Head of Anthropic Forward Deployed Engineering (FDE)" posting:
weather and CDW prices ingested into Databricks, an hourly Claude agent writing buy, sell or hold
calls, an API and UI over them, and the Claude Code crew that delivers it. Product track, local.

- `PLAN.md`: the plan, the crewkit evaluation, the architecture, stages and open decisions.
- `INTAKE.md`: the posting and the data sources, each with its source and the date read.
- Code: at the root of this repository (`databricks.yml`, `src/`, `tests/` beside `agents/`), folded in 2026-11-18; branches checked out under `.worktrees/`.

## State

Plan accepted 2026-11-17 with the owner's decisions. Workspace: Databricks Free Edition, profile
`weather-signal`; stage 1 done. Agent runs on the Mac via crewkit's plan backend. Stage 2 design for
the foundation slice is running into `products/foundation/plan.md`. Cost: $0 beyond the Claude plan.
