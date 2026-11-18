# Decisions

The owner's rulings, newest first, each under an "Owner decisions of YYYY-MM-DD" heading, in their
words where they gave them.

## Owner decisions of 2026-11-17

- Workspace: "Start fresh". The folder was empty; nothing migrated.
- Acting account: "Yes, deliciousmonster" (gh login deliciousmonster, git author deliciousmonster).
- VCS: "git init, commit locally". The crew commits its workspace changes; no remote, no push.
- Target: "A goal in plain words"; the goal's wording to follow.
- Goal: Databricks demo for the Lovelytics FDE application; plan at targets/weather-signal/PLAN.md.
- Workspace: "Paid trial on a cloud".
- Prices: "Yahoo, behind an adapter".
- crewkit: "Make crewkit public". The visibility change waits on the owner naming that act.
- Open-Meteo: "Free Open-Meteo tier, credited".
- Agent framework: "Write the agent on LangGraph" (inside the MLflow wrapper).

## Owner decisions of 2026-11-17 (later)

- Workspace: signed up directly with Databricks ("no aws- use databricks cloud directly"), replacing the paid-trial-on-AWS choice. Workspace host https://dbc-7e43cec9-2c0f.cloud.databricks.com; CLI profile `weather-signal`.
- AWS: not used. The AWS account and its Agent Toolkit setup are dropped.
- Model: "Haiku 5.5 hourly, Sonnet on demand".
- Claude route: "Open-weight model for now". The agent reads its model endpoint from config, so moving to Claude later is a config change, not a rewrite.
- Agent runtime: on the owner's Mac (never sleeps), Claude through the Claude plan via crewkit's plan backend, data through Databricks Connect. Owner: "crew-kit is desinged to let you use the local claude subscription instead of the claude API. and this laptop doesn't ever shut down or sleep."
- crewkit: "can we extend crewkit to accommodate CrewAI OR Lang* framwworks?" Planned as slug crewkit-plan-langchain; agent stays on LangGraph.
- Workspace plan: "I've chosen the free forever databricks.com plan, so there should be no cost beyond my local claude subscription." Databricks Free Edition, same host and profile.
- Hourly agent shape: "Tools". crewkit change: "One release".
- Outlook: "7 days". Catalog: "Try once, fall back" (CREATE CATALOG weather_signal once in stage 3, else schemas under workspace). Licence: "Yes, personal demo" (README credits Open-Meteo CC-BY, labels the demo personal and non-commercial).
- Agent runtime: "Claude Agent SDK" (2026-11-17, after claude -p latency measured, agents/evidence/2026-11-17/claude-p-latency.md). The hourly agent uses Anthropic's claude-agent-sdk (one long-lived claude process, Python tools, the Claude Code sign-in). crewkit-plan-langchain is shelved after design review round 2; crewkit stays the delivery harness. Supersedes "LangGraph" and "extend crewkit" for the runtime.
- Prices: owner answered the Yahoo question with "alphavantage api key is here: /Users/jrepp/.config/alphavantage/API_KEY" (2026-11-17). Free key gives only the last 100 daily bars and no intraday (agents/evidence/2026-11-17/alphavantage-probe.md), so Lead reads it as: Alpha Vantage compact daily is the steady price feed; the 2013-onward daily backfill comes once from Yahoo; hourly prices are dropped. Key stays in that file or a secret scope, never in argv, logs or the repo.
- Alpha Vantage cadence: "alphavantage should call every hour- that's why they allow 25 calls/day" (owner, 2026-11-17). Hourly call, 24 a day, a ledger refusing a 26th. Measured the same day: the free quote is the prior close, so hourly polls catch the new daily bar as soon as it lands but add no intraday prices.
- Agent auth: "Both, subscription here" (2026-11-17). The Mac runs on the Claude sign-in; the repo documents an ANTHROPIC_API_KEY path for anyone else.
- "crewkit should manage the key or subscription choice/config" (owner, 2026-11-17). The agent takes its backend from crewkit (`crewkit.llm.backend()`: CREW_LLM_BACKEND auto|api|plan, key from env or a key file), and crewkit gains what the Agent SDK path needs: the env clearing and the subscription gate for plan, the key handoff for api. One small crewkit change, in place of the shelved crewkit-plan-langchain.
- Tickers: "CDW every hour" (Alpha Vantage spends all hourly calls on CDW; SPY and XLK daily from Yahoo). Normals: "1991-2020". Run as: "Try a service principal", falling back to the owner's user (2026-11-17).
- Public crewkit plan mode: "Ship it, opt-in, with the note" (2026-11-17). The Agent SDK subscription path runs only under an explicit CREW_LLM_BACKEND=plan; auto never picks it for the SDK path; the README quotes Anthropic's note and scopes it to your own use on your own machine.
- SPY/XLK: "Stooq daily CSV, Yahoo fallback" (2026-11-17), after Yahoo returned 429 on 7 of 7 tries. Stooq is probed before the plan relies on it.
- SPY/XLK revised: "Alpha Vantage, 22 CDW + 2" (2026-11-17), after Stooq served a proof-of-work page to both probes. Two of the 24 hourly Alpha Vantage calls fetch SPY and XLK daily (compact); history from one Yahoo backfill retried until it lands. Supersedes the Stooq line and "CDW every hour".
- Unity Gateway: "Probe it, then decide" (2026-11-17). Measured: /ai-gateway/anthropic/v1/models returns 200 with no models on this Free Edition workspace. A probe may create a Claude subscription model provider service, make one Haiku call through it and read the usage table; anything that does not work is removed. crewkit gains a gateway backend only if it works.
- Agent route to Claude: "Gateway first, direct fallback" (2026-11-17). crewkit gains a `gateway` backend (Unity Gateway, `workspace.default.claude_subscription`, relayed on the subscription); on gateway failure the hour falls back to the direct subscription and records which path it took. Measured: one Haiku call 8.4 s wall through the gateway, logged in `system.ai_gateway.usage` with relayed=true.
- Foundation after round 5: "Round 6, then build" (2026-11-17). Round 6 folds in R5-1, R5-2 and framing r2's 8 changes; one review and one framing check confirm only those, then build.
- Agent fallback: "Fall back only before the prompt" (2026-11-17). Gateway pre-checks failing (token, relayed, models) go direct; once a prompt is sent to the gateway its outcome stands, and a 5xx holds the hour with its route recorded. Supersedes the status-code fallback list.
- crewkit gateway: "Separate route setting" (2026-11-17). CREW_LLM_BACKEND stays auto|api|plan; CREW_LLM_ROUTE=direct|databricks-gateway picks the path.
- Agent identity: "Try a second principal, fall back to one" (2026-11-17). weather-signal-agent reads gold and modifies only recommendations and agent_runs; if Free Edition refuses, one principal and the README names the gap.
- crewkit 0.14.2: "Land, tag and push 0.14.2" (2026-11-17). Done by the Lead: main fast-forwarded 50bc13b..8b6837f, annotated tag v0.14.2, pushed through scripts/push.sh as deliciousmonster. crewkit commits use the noreply author 2762604+deliciousmonster@users.noreply.github.com.
- crewkit 0.15.0: "Land, tag and push 0.15.0" (2026-11-17). Done by the Lead: main fast-forwarded 8b6837f..423704f, annotated tag v0.15.0, pushed through scripts/push.sh.
- Stop hook: "Install it, I'll check the line" (2026-11-17). Lead ran `developer install`: one Stop entry added to ~/.claude/settings.json (backup settings.json.bak-20261117-144132-129723); the owner restarts Claude Code and checks the line for V-int.
- employmentcrew: "Land and push both" (2026-11-17). Lead fast-forwarded main dbddcd4..f76fd69 (A + B, pin v0.15.0), 343 OK, pushed through scripts/push.sh.
- UI and history: "yes, start the UI design and load the history" (2026-11-17). UI design (dashboard, App, fallback) started; history loads into dev with schedules paused, Open-Meteo paced across days by its free limits.
- crewkit 0.16.0: "Land, tag and push 0.16.0" (2026-11-17). Done by the Lead: main fast-forwarded 423704f..6a480b4, annotated tag v0.16.0, pushed through scripts/push.sh.
- On-demand Claude: "Claude Code + MCP on the Mac" (2026-11-17). Sonnet in Claude Code on the subscription reads the v_ui_* views through UC functions or the managed MCP server, as a live walkthrough beat; the App stays read-only and holds no Claude credential.
- Managed MCP: owner enabled it (2026-11-17); 11 system.ai services listed. Lead pick for the beat: system.ai.dbsql, optionally system.ai.genie_one_mcp; no productivity, collaboration or utility servers in the demo.
- dbsql bound: "Create the read-only principal" (2026-11-17). The crew creates service principal weather-signal-reader with SELECT on the v_ui_* views only and an OAuth secret stored in the owner's macOS keychain, never printed; Claude Code's MCP connects as it; a test proves CREATE/INSERT through dbsql are refused. If the gateway refuses its token, fall back to a PreToolUse SQL hook, named weaker.
- Weather backfill starts at the price history (owner, 2026-11-17 23:43Z: "only fetch weather from the time of the stock"). ERA5 from 2013-06-27 (plus any feature lookback); 1991-2007 chunks already landed are kept. Lead ruling: normals stay on the 1991-2020 window over the years present (1991-2007, 2013-2020), each normal recording its years. Daily resume holds until the change lands.
- Owner, 2026-11-18: "show me the dashboard when it's ready". Lead drives UI review r4 -> build -> dev deploy, then opens the dev dashboard and App in the owner's Chrome. Reader principal and the workspace.default revoke stay owner-gated and off the dashboard's path.
- UI build starts now (owner, 2026-11-18: "when are you going to build it?"). Lead ruling: review r4 M1 (v_ui_index full outer join on date) and M2 (offset/year fixture parity) are fixed in the build, with tests, not another design round. Build order: views and the AI/BI dashboard on dev first, then the App.
- Folder layout: "Nest checkouts in the repo" (2026-11-18). Top level is agents/ and weather-signal/; checkouts in weather-signal/.worktrees/. Foundation break r4 M-1 reproduced (latent on UTC serverless); Lead ruling: fixed now with the should-fix items.
- Dev test rows (2014 as_of, written 2026-11-17 by integration and agent tests) stay; no view filter. Foundation follow-up: integration tests write to scratch tables, not dev_gold. Deploy rule until ui merges into foundation: deploy dev only from the ui checkout (README 07f7ecd).

- 2026-11-18, owner: "the ui charts have no labels on the axis." UI Engineer adds titled, unit-bearing axes to every App chart and the dashboard's widgets, folds in the `signal.reasons` display, redeploys the dev App and rechecks it in headless Chrome.
- 2026-11-18, owner: "the top chart should have the historical stock price AND the historical temperature anomoly, with trigger points as dots. the bottom chart should have the 7 day forecast with recommended trigger points as dots. for both charts, date is the x-axis, temperature is the left y axis, and stock price is the right y axis". Supersedes the axis-label brief; sent to the UI Engineer.
- 2026-11-18, owner (survey): "Backtest, full range (Recommended)". Score every trading day since 2013 at horizon 0 into `gold.signal_backtest`, with no look-ahead and `input_kind` forecast or observed. The App's top chart shows 2013-2026 with zoom and a dot for each backtest buy and sell. This is the first step of the analysis stage.
- 2026-11-18, owner via the workato Lead: Workato gets its own Alpha Vantage key, so ~/.config/alphavantage/API_KEY stays weather-signal's (24 of 25 a day). The workato Lead adopted the Lead's hardening list and reads `.worktrees/ui` static files read-only to match the chart spec.
- 2026-11-18, owner: "Once complete and verified, will the local folder have everything it needs to fully, mechanically (no agent reasoning) recreate the databricks project from scratch? If not, add that to the brief, and determine how we can update the project structure to support that goal." Answer: not yet. Added to brief.md (Mechanical recreation) as a project goal; a new product `bootstrap` gets a design.
- 2026-11-18, owner (survey): "Prefixes now, 2nd later (Recommended)". Bootstrap iterates on throwaway schema prefixes in this workspace with `bootstrap --destroy` between runs. The final acceptance runs on a second Free Edition workspace the owner signs up for and logs into via its own CLI profile, from install.md alone. The crew creates no account or workspace.
- 2026-11-18, owner (survey): "Train and register it (Recommended)". Bootstrap fits the signal model deterministically, registers it and sets @champion; the acceptance test compares calls.
- 2026-11-18, owner: "examine stock price for any patterns against each of the 50 locations- we've been using all 50 at once. there is likely a combination of locations- new york, miami, and arkansas (for example) that would result in a meaningful pattern match". Analysis lane `.worktrees/analysis` (branch `analysis` off `ui` 1c0499d). The search runs on 2013-2020 against a circular-shift placebo null of the whole procedure. The picks are frozen and hashed, then tested once on the 2021-2026 holdout with a multiple-test correction. The owner's example combo is tested by name.
