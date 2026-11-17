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

- Foundation: break r2 M-1..M-4 reproduced (+ S-1, S-2 before live). Engineer fixing in worktree ~/Developer/databricks/weather-signal-foundation-r2, branch `foundation-r2` off 8265e9e, so the running backfill chain is not disturbed; Lead fast-forwards `foundation` after the chain.
- crewkit-usage-hook: both crews on v0.15.0 and pushed (developercrew 6fdaabc, employmentcrew f76fd69); Stop hook installed for developercrew. V-int: the owner restarts Claude Code and checks the line; then commit C in each crew.
- Parity: crewkit 0.16.0 (developer-maintainer) on `agent-sdk` 258ef9b vs v0.15.0.
- Build: weather-signal agent (developer-engineer-python, build_change) in worktree ~/Developer/databricks/weather-signal-agent, branch `agent` off `foundation`; crewkit 0.16.0 by local path until tagged; no OAuth secret for the agent principal without the owner.

- History load (developer-devops): send path built (8b5e2cd); Open-Meteo backfill sending under 7,000/day, Yahoo history retried hourly at :20. Pipeline/score wait for the known_at fix.
- UI design: r2 review M1-M3 reproduced, framing r2 revise; Lead ruled the App goes in a bundle/target without run_as. Designer revising to round 3. Owner turning on workspace Previews "Managed MCP Servers".

## Standing loops

- Backfill chain PID 11049 (scratchpad hl-backfill.sh, Open-Meteo, today to ~6,948 weighted) (Yahoo loop PID 11050 exited: CDW, SPY and XLK history landed at 22:20Z, 0 throttles), started by the history-load DevOps 22:15Z. Resume Open-Meteo daily from 2026-11-18 00:00 UTC: `cd ~/Developer/databricks/weather-signal-foundation && .venv-connect/bin/weather-signal --schema-prefix dev_ backfill --send` (about 3 more days).

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Break r2: 4 must-fix bound; Engineer fixing on `foundation-r2` | Break round 3, then you take it live |
| weather-signal agent + crewkit-agent-sdk-auth | crewkit v0.16.0 released (main 6a480b4, pushed); agent build running, moves its pin to the tag | Review agent build |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | v0.14.2, v0.15.0 released; both crews on v0.15.0, pushed; hook installed | V-int (you restart), then commit C |
| weather-signal UI | r2: 3 must-fix bound, framing revise; revising to r3 | Review r3, then build |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
