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

- Foundation: converged at 611616c (break r5 reproduced no must-fix; Lead rerun 300 passed, gates pass); `foundation` fast-forwarded. Follow-ups: r5 should-fix (cli exit wiring tests, flaky-head held send, --retry-held loop, README layout), integration tests to scratch tables, agent changes 10-12; do them in .worktrees/foundation-r2.
- crewkit-usage-hook: both crews on v0.15.0 and pushed (developercrew 6fdaabc, employmentcrew f76fd69); Stop hook installed for developercrew. V-int: the owner restarts Claude Code and checks the line; then commit C in each crew.
- Parity: crewkit 0.16.0 (developer-maintainer) on `agent-sdk` 258ef9b vs v0.15.0.
- Build: weather-signal agent (developer-engineer-python, build_change) in worktree ~/Developer/databricks/weather-signal-agent, branch `agent` off `foundation`; crewkit 0.16.0 by local path until tagged; no OAuth secret for the agent principal without the owner.

- History load: done for 2026-11-17 (dev pipeline + score, after-counts measured). Chain 2 carries the rest.
- UI built: `ui` 18371be (Lead rerun 377 passed, gates pass vs foundation), deployed to dev: dashboard 01f1e2e5e8231d0a98b37cb72afd4fd8, App dev-weather-signal-ui, Genie 01f1e2e753d81846b9715b9f1c1203f9. Checkout now weather-signal/.worktrees/ui. Break round 1 running; remaining build items (static export, local MCP server, sql_gate, snapshot contract test, App bundle validate tests) next.
- Agent build committed a30b69f on `agent` (now at weather-signal/.worktrees/agent; not yet verified by the Lead); needs foundation changes 10-12 and a rebase onto foundation.
- Layout (owner, 2026-11-18, "Nest checkouts in the repo"): checkouts live in `weather-signal/.worktrees/` (git-excluded). Moved: agent, ui. Now there too: foundation-r2 (break r4 fixes). Still beside it until their runs end: weather-signal-foundation (live backfill, chain 2 PID 34617); move each with `git worktree move` then rebuild its venv.

## Standing loops

- Backfill chain 2 PID 34617 (scratchpad hl-backfill2.sh, log hl-backfill2.log), started 2026-11-18 00:00Z on foundation 62e481a: ERA5 from 2013-06-27 (owner) plus Previous Runs, about 12,600 weighted, ~1.8 days at 7,000/day; then one dev pipeline update and one score run. Chain 1 (PID 11049) ended 23:21Z; dev pipeline and score ran 23:20Z (counts in evidence/2026-11-17/history-load/).

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Converged at 611616c (5 break rounds); follow-ups recorded | Agent changes 10-12; then you take it live |
| weather-signal agent + crewkit-agent-sdk-auth | crewkit v0.16.0 released (main 6a480b4, pushed); agent build running, moves its pin to the tag | Review agent build |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | v0.14.2, v0.15.0 released; both crews on v0.15.0, pushed; hook installed | V-int (you restart), then commit C |
| weather-signal UI | Design r3 written; review r3 and framing r3 running | Build |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
