---
slug: agent
target: weather-signal
task: framing_review
round: 2
reviewed: 2026-11-17
plan: products/agent/plan.md, round 5 (88,595 bytes, read whole 2026-11-17)
previous: products/agent/framing.md (round 1, Verdict: revise, changes 1 to 9)
reviewer: maintainer proxy, Claude Opus 5.5; the plan's author is also Claude, same model family; no second opinion ran (nothing outbound)
scope: closure of round 1, then framing against Databricks practice for an agent's identity, Unity Gateway governance and MLflow evaluation; break-it work is the parallel design review's and is not repeated here
---

# Framing review, round 2: weather-signal agent

All nine round-1 changes are taken, and eight close without residue. Round 5's launchd and
`faulthandler` move doesn't touch framing; the design review owns whether it holds. What is new is
the Unity Gateway route, and it brings three things a Databricks field engineer would send back:
the agent's Databricks identity ignores the foundation's service-principal contract, the stage 6
proof that a run used the gateway can match calls that aren't the agent's, and the relayed mode is
used outside the path Databricks documents for it.

Verdict words follow the brief (`sound` or `revise`), as round 1 did; `maintainer-parity.md` names
`better-alternative` and `too-narrow`, and this verdict reads as `too-narrow` there. No `check.json`
exists in this folder, so `designVerdict` was not set.

## Read for this round

- `plan.md` round 5, whole; `framing.md` round 1; `state/decisions.md` through "Gateway first,
  direct fallback".
- `products/gateway-probe/findings.md` (provider service, usage table schema read from the doc, the
  Lead's measured usage rows).
- `products/foundation/plan.md`, "Unity Catalog layout and identity".
- `claude_agent_sdk` 0.2.183 installed under `scratch/.venv`: `types.py` (`client_app` field) and
  `_internal/transport/subprocess_cli.py` (`client_app` set into the child env by the SDK, lines
  775 to 780 at that version).
- Fetched 2026-11-17: `docs.databricks.com/aws/en/ai-gateway/coding-agent-claude`,
  `.../ai-gateway/claude-max-anthropic-enterprise-support`,
  `mlflow.org/docs/latest/genai/version-tracking/`.

Nothing was run that calls Claude or Databricks.

## Round 1, change by change

| # | Round-1 change | State | Plan line |
|---|---|---|---|
| 1 | Invariant as "bills the resolved backend", full note, `account` undocumented and pinned | closed, one stale sentence | A2 (lines 108 to 118) states the measured report and marks billing expected; the note and the Commercial Terms line are quoted in full (691 to 698). Line 699 still says `get_server_info()["account"]` "is undocumented"; crewkit round 5 (its lines 323 to 330) corrected that to "documented in the TypeScript reference, `apiProvider` undocumented". The two plans should say the same thing |
| 2 | One crewkit call; plist pin; README in Anthropic's terms; crewkit visibility for stage 9; secret-scope move path | closed | "The crewkit call" (220 to 251); plist pins a backend by name (443, 453); README paragraphs come from crewkit (697, 826 to 828); stage 9 dependency (717, 829 to 830); move path (686). The move path is now out of date; see G3 |
| 3 | `CLAUDE_CODE_SKIP_PROMPT_HISTORY` via `options.env`, no-transcript test | closed | crewkit sets it after the reduction (245 to 251, crewkit step 5); agent-owned `cwd` as a second wall (294 to 297); `test_isolation_live` (763) |
| 4 | `max_budget_usd`, `error_max_budget_usd` in A7, client app id | closed | 290 to 293; A7 (630); `test_fill`. `client_app` is a real `ClaudeAgentOptions` field at 0.2.183 and the SDK writes it into the child env itself, so crewkit's replacement of `options.env` does not drop it (read from source) |
| 5 | Matcherless `PreToolUse` hook, `on_failure="block"` | closed | 280 to 283; `test_hook`, `test_options` |
| 6 | Full JSON Schema, `readOnlyHint` | closed | tools table (268 to 278) |
| 7 | Structured output weighed on its clauses | closed | Alternatives (648 to 655) |
| 8 | Tracing page and floor, REST not Connect, bundle experiment, `trace_location` with a probe | closed | 474 to 490 |
| 9 | Evaluation in the slice | closed | 492 to 570: dataset, four code scorers, judge, monitoring, bar with its arithmetic, `run_eval.py` row |

## New, against Databricks practice

**G1. The agent's Databricks identity contradicts the foundation's contract.** The owner ruled "Try
a service principal, falling back to the owner's user", and the foundation turned that into a table
(foundation plan, "Unity Catalog layout and identity"): when the principal works, the agent's
Connect credential is profile `weather-signal-agent`, an M2M client id and secret, and "jobs and
agent no longer act as the owner". The agent plan never mentions the principal. Its plist sets
`DATABRICKS_CONFIG_PROFILE=weather-signal` and `CREW_GATEWAY_PROFILE=weather-signal` (443 to 446),
its environment-window argument rests on that profile's token being in the keyring (247 to 249,
false for an M2M secret in `~/.databrickscfg`), and `test_launchd_plist` pins exactly those values.
A Databricks reviewer reads the agent writing `gold.recommendations` as the owner's user as the
first thing to fix, and the foundation already agrees with them.

The gateway is the one surface where the principal may be the wrong identity. The coding-agent page
says to "use a token that belongs to the querying user", and the relayed page says the service "can
only serve requests that carry a caller's Anthropic OAuth token" and that "each caller signs in with
their own Claude subscription". A principal's Databricks token beside the owner's Anthropic token is
two identities on one request, which neither page describes. So the plan should state the identity
per surface, which is what the reviewer wants to see written down anyway:

| Surface | Identity | Profile |
|---|---|---|
| Connect reads and the two `MERGE`s | `${var.runner}`: the principal if stage 3's attempt worked, else the owner | `weather-signal-agent` or `weather-signal` |
| MLflow traces | the same as the writer | same |
| Gateway token | the owner's user, whose Claude sign-in is relayed | `weather-signal` |

The principal also needs `MODIFY` on `gold.agent_runs`, which the foundation's grant list can't name
because the table is defined here; that belongs in "What changes" beside change 10. The plist test
pins whichever pair the stage 3 record chose.

**G2. The soak's proof that a run used the gateway can match calls that aren't the agent's.** The
stage 6 query (795 to 799) joins `agent_runs` to `system.ai_gateway.usage` on `service_name` and a
time window. `workspace.default.claude_subscription` is the owner's general-purpose service: the
gateway probe, `test_route_live`, the 36-turn evaluation and any interactive `ug claude` session the
owner runs through it all land on the same `service_name` under the same `requester` (the Lead's
two measured rows both read USER/OAUTH). A `gateway` run whose child silently ignored the base URL
would still find a row if anything else used the service in that window, and the soak would pass.
The usage schema carries `user_agent` and `request_tags` (findings step 4, read from the doc, not
queried), and the agent already sets `client_app`, which the SDK puts in the User-Agent. Two fixes,
either sufficient:

- a provider service for the agent alone (`<cat>.<schema>.weather_signal_agent`), so `service_name`
  discriminates and its Unity Catalog grants name the agent's caller only; this is also the
  governance shape a reviewer expects, one service per workload;
- or a join on `user_agent` containing `weather-signal/`, after a stage 5 probe shows the CLI's
  User-Agent reaches that column (expected, not measured).

The first needs nothing unproven and should be the design.

**G3. The relayed mode is used off its documented path, and the move path predates it.** Databricks
documents the Claude subscription mode for an interactive developer: "`--provider` for a Claude
Max/Enterprise model provider service is only supported with `ug claude`", and the REST field the
service rests on, `config.anthropic.relayed`, came from the API's error messages (findings step 1).
The agent drives an SDK child with `ANTHROPIC_BASE_URL` and `ANTHROPIC_CUSTOM_HEADERS`, unattended,
every hour. It works (measured: one `claude -p` call with a relayed usage row, two SDK turns), but a
Databricks reviewer will ask whether it is supported, and the plan's Risks item (835 to 837) names
only the undocumented field. "What this does not do" should say both, beside Anthropic's note: the
gateway logs the subscription's use, and it doesn't change the terms reading the note sets.

The move path is then stale. "A Lakeflow job with a secret-scope key" (686, 820) was round 1's
answer when there was no gateway. With one, the governed production shape is a job running as the
principal against a provider service in API-key mode (`config.anthropic.direct`), where Unity
Catalog holds the key and the job holds none. crewkit's `gateway` backend refuses `direct` by design
(crewkit K9), so that path needs a crewkit change; the plan should name it as the move path and say
so, not build it.

**G4. MLflow doesn't know which agent version a trace or an evaluation belongs to.** The rows carry
`agent_version` and `prompt_sha` (595), which Delta can join, but the MLflow side has no version.
MLflow 3's version tracking links "all subsequent traces" to an application version through
`mlflow.set_active_model(name=...)`, with a git commit in the name as its own example
(`mlflow.org/docs/latest/genai/version-tracking/`). One call at worker start and in `run_eval.py`,
named `weather-signal-agent-<sha8>-<prompt_sha8>`, lets a reviewer open the experiment and compare
the evaluation and the soak by version, which is the screen a Databricks reviewer opens. Whether
`mlflow.genai.evaluate` results attach to that version is not stated on the page; the traces are.
Recommended, not required.

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1 context.md | not met: none written; this review and round 1 read the docs directly in its place | plan front matter |
| 2 invariant and its test | met: A1 by `test_merge_params`, `test_merge_source`; A2 by crewkit's gate tests and `test_refusal_writes_run`; A3 by `test_launchd_job` | plan, Tests |
| 3 unknown authorizes nothing | met: unknown buys no fallback and no second Claude call | Route and fallback; A2b |
| 4 upstream primitive weighed | met for the SDK, launchd and `faulthandler`; for Databricks, the principal the foundation chose is not used (G1) | foundation plan |
| 5 layers fit | met; the gateway proof's layer is the soak query, whose join is too loose (G2) | stage 6 query |
| 6 legs named | met: linux CI and macos-local, each row placed | Tests |
| 7 design note | present; should carry G3's sentence | Design note |
| 8 alternatives and limits | met, less G3's two limits | What this does not do |

Verdict: revise

1. Take the foundation's identity table: Connect and MLflow as `${var.runner}` (profile
   `weather-signal-agent` when the principal works), the gateway token as the owner's user, written
   as a per-surface table; add `MODIFY` on `gold.agent_runs` for the principal to "What changes";
   correct the keyring sentence for an M2M profile; pin the chosen pair in `test_launchd_plist` (G1).
2. Give the agent its own provider service and join the soak on it, or join on `user_agent` after a
   stage 5 probe shows the column carries `weather-signal/`; run the evaluation and live tests
   outside the soak window either way (G2).
3. Under "What this does not do" and Risks, state that the relayed mode is documented for `ug claude`
   by an interactive user and that this use is measured, not documented; replace the secret-scope
   move path with a principal-run job on an API-key-mode provider service, naming the crewkit change
   it needs (G3).
4. Bring line 699 in line with crewkit round 5: `account` documented in the TypeScript reference,
   `apiProvider` undocumented (round 1, change 1).

Recommended, not required: `mlflow.set_active_model` keyed on the git sha and `prompt_sha`, at worker
start and in the evaluation (G4).
