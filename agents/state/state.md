# State

Workspace set up 2026-11-17; account deliciousmonster; local git, commits only, no push.

Goal (owner, 2026-11-17): an enterprise-grade Databricks demo for the Lovelytics FDE application, an
agentic app making buy/sell/hold calls on CDW from US temperature, with the crew harness, API, UI and
presentation, and an evaluation of crewkit as the harness. Product track, local target
`targets/weather-signal/`. The plan is `targets/weather-signal/PLAN.md`; owner rulings are in
`state/decisions.md` (latest: Alpha Vantage 22 CDW + SPY/XLK; probe Unity Gateway, then decide).

Agent runtime: Claude Agent SDK on the Mac under launchd, on the Claude subscription
(`CREW_LLM_BACKEND=plan` pinned), crewkit owning the subscription-or-key choice.

## Now

Each runs as the named `developer-<role>` agent type; its brief is the task's
`developer render task <task>` entry plus the product's plan.md and latest review file.

- Reproduce r4: weather-signal foundation R4-1..R4-3 (developer-reviewer, reproduce_must_fix; `targets/weather-signal/products/foundation/review-design-r4.md`).
- Review r4: crewkit-usage-hook round 4 (developer-reviewer, design_review; `plan.md`).
- Design r5: weather-signal agent + crewkit-agent-sdk-auth, gateway first with direct fallback, simplified supervisor, launchd single-instance measured (developer-engineer-python, design). Last round before the owner decides.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Round 4 (Alpha Vantage 22+2); review r4: 3 must-fix; reproduction running | Round 5 revise |
| weather-signal agent + crewkit-agent-sdk-auth | r4: 3 of 3 reproduced; round 5 being written (gateway backend) | Review round 5 |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | Round 4 written; review r4 running | Reproduce, or build if clean |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
