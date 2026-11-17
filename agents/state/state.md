# State

Workspace set up 2026-11-17; account deliciousmonster; local git, commits only, no push.

Goal (owner, 2026-11-17): an enterprise-grade Databricks demo for the Lovelytics FDE application, an
agentic app making buy/sell/hold calls on CDW from US temperature, with the crew harness, API, UI and
presentation, and an evaluation of crewkit as the harness. Product track, local target
`targets/weather-signal/`. The plan is `targets/weather-signal/PLAN.md`.

Recommendation recorded there: crewkit for the delivery harness (rendered `.claude/` committed so the
repo runs without the private crewkit), a Databricks-native MLflow agent on Claude with UC function
tools and managed MCP for the hourly runtime.

## Status

| Item | State | Next |
|---|---|---|
| Workspace setup | Done | — |
| Intake: posting, Open-Meteo, Yahoo, Databricks access | Done, probed | — |
| crewkit evaluation | Done, in PLAN.md | — |
| Plan | Proposed | Owner decisions |
| Owner decisions (workspace, price source, crewkit visibility, licence, LangGraph) | Asked | Record answers |
| Stage 1: workspace and access | Blocked on a Databricks workspace | Owner provisions it |
