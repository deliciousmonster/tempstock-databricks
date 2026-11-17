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
| Plan | Accepted with owner decisions | Framing review once code is near |
| Owner decisions | Recorded 2026-11-17: paid trial, Yahoo adapter, crewkit public, free Open-Meteo credited, LangGraph | — |
| Stage 1: workspace and access | CLI connected; egress to Open-Meteo, Yahoo, Anthropic measured open; no Claude endpoint on the trial; owner chose open-weight for now | Stage 2: design, running |
| Cost estimate | In PLAN.md: about $150/month steady, $270-500 first month (list, estimated) | Soak replaces with billed numbers |
| Agent runtime | Mac + Claude plan via crewkit + Databricks Connect (measured working) | — |
| crewkit-plan-langchain | Design running (Engineer, python) → targets/crewkit/products/crewkit-plan-langchain/plan.md | Design review, framing review |
| weather-signal foundation (stages 3-4 design) | Design running (Engineer, python) → targets/weather-signal/products/foundation/plan.md | Design review, framing review |
| crewkit visibility | Public on owner's word | Owner names the act |

## Now

- Design: crewkit-plan-langchain (developer-engineer-python, task design; brief in this session).
- Design: weather-signal foundation (developer-engineer-python, task design).
