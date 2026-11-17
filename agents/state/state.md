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

- Reproduce r5 and framing r2 in parallel: weather-signal foundation (review r5: 2 ledger must-fix). Round 5 did not converge, so after reproduction it goes to the owner.
- Revise r6: crewkit-usage-hook for framing r2 R1-R5 (developer-engineer-python, design; `framing-r2.md`), then framing r3. Foundation and agent need framing r2 after their r5 reviews.
- Review r5 and framing r2 in parallel: weather-signal agent + crewkit-agent-sdk-auth round 5 (developer-reviewer design_review; developer-maintainer framing_review).

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Review r5: 2 must-fix (ledger spacing, owed rule); guard held; reproduction and framing r2 running | Owner decides (round 5 rule) |
| weather-signal agent + crewkit-agent-sdk-auth | Round 5: launchd one-instance (measured), faulthandler deadline, gateway backend with fallback; review r5 and framing r2 running | Build if clean, else owner |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | Framing r2: revise, 5 required changes (11 of 11 r1 closed); Engineer revising | Framing r3, then build |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
