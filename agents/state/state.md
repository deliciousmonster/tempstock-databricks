# State

Workspace set up 2026-11-17; account deliciousmonster; local git, commits only, no push.

Goal (owner, 2026-11-17): an enterprise-grade Databricks demo for the Lovelytics FDE application, an
agentic app making buy/sell/hold calls on CDW from US temperature, with the crew harness, API, UI and
presentation, and an evaluation of crewkit as the harness. Product track, local target
`targets/weather-signal/`. The plan is `targets/weather-signal/PLAN.md`.

Recommendation recorded there: crewkit for the delivery harness (rendered `.claude/` committed so the
repo runs without the private crewkit), a Databricks-native MLflow agent on Claude with UC function
tools and managed MCP for the hourly runtime.

## Now

- Reproduce r1: weather-signal agent must-fix (developer-reviewer, task reproduce_must_fix).
- Design review r2: weather-signal foundation (developer-reviewer, task design_review).
- Framing review: weather-signal agent (developer-maintainer, task framing_review).

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 in state/decisions.md | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Design r2 written (9 must-fix reproduced r1); review r2 running | Reproduce, revise or build |
| weather-signal agent | Claude Agent SDK on the Mac; design + spike measured; review: not ready; reproduction and framing running | One revision |
| crewkit auth for Agent SDK | Owner: crewkit owns subscription-or-key choice | Design after agent reviews |
| crewkit-plan-langchain | Shelved after review r2 (owner chose the Agent SDK) | — |
| Prices | Alpha Vantage CDW hourly (free key: prior close only); Yahoo once for history and SPY/XLK daily | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
