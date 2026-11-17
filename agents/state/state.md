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

- Build: weather-signal foundation (developer-engineer-python, build_change) in worktree ~/Developer/databricks/weather-signal-foundation, branch `foundation` of the new repo ~/Developer/databricks/weather-signal. Dev deploy with schedules paused; going live is the owner's act.
- Build: crewkit-usage-hook per plan round 8 (developer-engineer-python, build_change): 0.14.2 on `usage-report` (~/Developer/crews/crewkit-usage-report), 0.15.0 on `usage-hook` (~/Developer/crews/crewkit-usage-hook); crews uncommitted in their usage-hook worktrees. Local commits only.
- Build: crewkit-agent-sdk-auth as crewkit 0.16.0 (developer-engineer-python, build_change), worktree ~/Developer/crews/crewkit-agent-sdk, branch `agent-sdk` off 67046e1; rebases onto tagged 0.15.0 later.
- Held: weather-signal agent build, until the foundation build lands its tables and functions.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Design done (r6 review clean, framing r3 sound); build running | Gates, then you take it live |
| weather-signal agent + crewkit-agent-sdk-auth | Design done (r6 clean, framing r3 sound); crewkit 0.16.0 build running; agent build waits on foundation | Build agent |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | Framing r5: sound; build running (0.14.2, then 0.15.0) | Owner tags 0.14.2, then 0.15.0 |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
