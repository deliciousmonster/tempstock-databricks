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
- Reproduce r3: crewkit-usage-hook R3-M1, R3-M2 (developer-reviewer, reproduce_must_fix; `targets/crewkit/products/crewkit-usage-hook/review-design-r3.md`).
- Probe: Unity Gateway for Claude on Free Edition (developer-devops; writes `targets/weather-signal/products/gateway-probe/findings.md`).
- Held: round 5 of weather-signal agent + crewkit-agent-sdk-auth (r4: 3 of 3 reproduced, `repro-round4.md`), waiting on the gateway probe. Round 5 is the last before the owner decides. Candidate: drop the supervisor for launchd single-instance + `signal.alarm` + CLI child exiting with its parent; launchd single-instance still unmeasured.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Round 4 (Alpha Vantage 22+2); review r4: 3 must-fix; reproduction running | Round 5 revise |
| weather-signal agent + crewkit-agent-sdk-auth | r4: 3 of 3 reproduced; simpler design partly measured | Round 5 after the gateway probe |
| Unity Gateway | `/ai-gateway/anthropic` live with no models (measured); probe running | Decide on a crewkit `gateway` backend |
| crewkit-usage-hook | Round 3 (settings route, byte prefilter); review r3: 2 must-fix; reproduction running | Round 4 revise |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
