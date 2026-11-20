---
slug: agent
target: weather-signal
task: design
track: products
round: 6
written: 2026-11-17
previous: scratch/plan-r5.md (round 5)
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal (not created yet)
module: src/weather_signal/agent/
python: "3.12 (Databricks Connect 17.x; claude-agent-sdk 0.2.183 pinned exactly, bundling Claude Code 2.1.326; crewkit 0.15.0 with the agent-sdk and databricks extras)"
depends_on:
  - targets/crewkit/products/crewkit-agent-sdk-auth/plan.md (crewkit.agent_sdk.connect)
  - targets/weather-signal/products/foundation/plan.md ("The invariants" I2; "The contract with the local agent")
inputs:
  - archive/pre-sdlc/targets/weather-signal/PLAN.md ("Where the agent runs")
  - state/decisions.md, 2026-11-17: "Agent runtime: Claude Agent SDK"; "Both, subscription here"; "crewkit should manage the key or subscription choice/config"
  - products/agent/review-design.md, repro-round1.md, framing.md (round 1)
  - products/agent/review-design-r2.md, repro-round2.md (round 2)
  - products/agent/review-design-r3.md, repro-round3.md (round 3)
  - state/decisions.md, 2026-11-17: public crewkit ships `plan` opt-in only
  - products/agent/review-design-r4.md, repro-round4.md (round 4)
  - state/decisions.md, 2026-11-17: "Gateway first, direct fallback"
  - products/gateway-probe/findings.md (provider service, 8.4 s `claude -p` call, usage row)
  - products/agent/scratch/r5/out.md (launchd, faulthandler and gateway probes for this round)
  - products/agent/scratch/ (spike, run-*.log; probe2/out.txt)
  - products/agent/review-design-r5.md, repro-round5.md (round 5: must_fix 1 and 2 reproduced)
  - products/agent/framing-r2.md (G1 to G4)
  - state/decisions.md, 2026-11-17: "Fall back only before the prompt"; "Separate route setting"; "Try a second principal, fall back to one"
  - products/agent/scratch/r6/out.md (exit, CLI retry and agent provider-service probes; 1 Haiku call)
context_brief: none written for this slug (see "What this plan could not cite")
layers:
  - name: unit
    path: "tests/unit/agent/test_*.py"
  - name: contract
    path: "tests/contract/agent/test_*.py"
  - name: process
    path: "tests/process/agent/test_*.py"
  - name: integration
    path: "tests/integration/agent/test_*.py"
  - name: eval
    path: "evals/agent/*.py"
tests:
  - {name: tests/unit/agent/test_proposal.py, ci: [linux]}
  - {name: tests/unit/agent/test_submit_tool.py, ci: [linux]}
  - {name: tests/unit/agent/test_fill.py, ci: [linux]}
  - {name: tests/unit/agent/test_options.py, ci: [linux]}
  - {name: tests/unit/agent/test_hook.py, ci: [linux]}
  - {name: tests/unit/agent/test_merge_params.py, ci: [linux]}
  - {name: tests/unit/agent/test_run_log.py, ci: [linux]}
  - {name: tests/unit/agent/test_tracing_optional.py, ci: [linux]}
  - {name: tests/unit/agent/test_launchd_plist.py, ci: [linux]}
  - {name: tests/unit/agent/test_scorers.py, ci: [linux]}
  - {name: tests/unit/agent/test_bar.py, ci: [linux]}
  - {name: tests/unit/agent/test_route.py, ci: [linux]}
  - {name: tests/unit/agent/test_budget.py, ci: [linux]}
  - {name: tests/contract/agent/test_sdk_frames.py, ci: [linux]}
  - {name: tests/process/agent/test_refusal_writes_run.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_turn_bound.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_child_killed.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_deadline.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_launch_gate.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_fallback.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_env_window_thread.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_fake_cli_contract.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_token_scan.py, ci: [linux, macos-local]}
  - {name: tests/integration/agent/test_launchd_job.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_isolation_live.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_route_live.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_agent_runs_table.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_hour_end_to_end.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_merge_source.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_agent_identity.py, ci: [macos-local]}
  - {name: evals/agent/run_eval.py, ci: [macos-local]}
---

# weather-signal agent: the hourly recommender on the Claude Agent SDK, round 6

At minute 40 of every hour, launchd starts the worker on the Mac. launchd runs at most one instance of
the job and kills the job's process group when the worker exits, so the Claude Code child can't
outlive it. The worker arms a `faulthandler` deadline that dumps its stack and exits if it overruns,
never cancels it, and ends a clean run with `os._exit` after flushing its records, so no thread left
behind can hold the process past its hour. The worker reads the `as_of = HH:30` inputs from Unity
Catalog through Databricks Connect as its own service principal, `weather-signal-agent`, polling until
:55 as the foundation's contract says. It opens one Claude Haiku session through
`crewkit.agent_sdk.connect`, through the Databricks Unity AI Gateway and its own provider service,
`workspace.default.weather_signal_agent`; only if the gateway's pre-checks fail before the prompt
does it go to the subscription directly. Three in-process tools let Claude explain each of the
seven-day outlook's rows and flag any it would hold. Each row is then written by a `MERGE` whose source
is `gold.signal`, so Python never supplies an action. One run row goes into `gold.agent_runs`, naming
the route the hour took.

Round 6 answers review r5 and the two framing reviews. A clean exit no longer depends on threads
finishing (r5 must_fix 1). The fallback after the prompt is gone, by the owner's rule: once a prompt
reaches the gateway its outcome stands, so the CLI's three-minute retry of a 5xx can no longer race a
fallback branch (r5 must_fix 2), and the budget clamps every turn to what is left. crewkit's gateway is
now a route, `CREW_LLM_ROUTE=databricks-gateway`, beside an unchanged `CREW_LLM_BACKEND=plan`
(`targets/crewkit/products/crewkit-agent-sdk-auth/plan.md`, round 6). The agent has its own provider
service, so the soak's usage match can't find someone else's call, and its own Databricks identity on
every surface but the gateway token, which stays the owner's. For anyone else, the README documents
the `ANTHROPIC_API_KEY` path.

## The invariants

**A1. A row's `action` is `gold.signal`'s action for that key, or `hold`. Neither the language model
nor the agent's Python supplies it.** Each mechanism holds a different part, and none is claimed for
another:

| Part | Mechanism | What it does not stop |
|---|---|---|
| the model can't name an action | the only write tool, `submit_recommendation`, takes `downgrade`, a reason from a closed enum and a rationale; no `action` field exists in its JSON Schema or its handler | a rationale whose words contradict the row (the eval scorer below checks that) |
| Python can't supply one | the write is the foundation's `MERGE` (foundation plan, "The contract with the local agent"), whose source is `SELECT ... FROM gold.signal s WHERE s.as_of = :as_of AND s.target_date = :target_date`, with `signal_action` and `action` computed in SQL from `s.action` and `:downgrade`; the agent binds only `:downgrade`, `:downgrade_reason`, `:rationale` and run metadata, plus `:confidence` fixed at 1.0 until the foundation drops that no-op parameter (change 11 below) | an admin's hand-written `INSERT` (the foundation's audit view reports it) |
| the row agrees with itself | Delta CHECKs `never_flip`, `downgrade_named`, `action_valid` on `gold.recommendations` (foundation plan, "The invariants", I2); `action` and `signal_action` are `NOT NULL` in the foundation's DDL, so a NULL can't slip past a CHECK | nothing beyond the row |
| the read and the write see the same signal | `gold.signal` is append-only and keyed by `(as_of, target_date)` (foundation I2), so the row the tools served and the row the `MERGE` reads are one row | a signal written after the read for a key that had none: the `MERGE` source is then non-empty where the tools saw nothing; the agent writes only keys it read |

With no `gold.signal` row the `MERGE` source is empty and nothing is written; a recommendation can't
exist without its signal.

**A2. A run sends a prompt only after the CLI's own account report matches the backend crewkit
resolved, in both directions, and on the gateway route only after the provider service answered that
it is relayed.** On this Mac the backend is the Claude subscription (`CREW_LLM_BACKEND=plan`), on the
route `CREW_LLM_ROUTE=databricks-gateway`, and directly (`route="direct"`) only when the gateway's
pre-checks fail; elsewhere it is an `ANTHROPIC_API_KEY`. What is measured is
the report: each credential route gives its own `account` shape, and the gate admits only the one
that matches (crewkit plan, "The contract"). That the account billed is the account reported is
expected, not measured: the owner's sign-in has overage disabled (`~/.claude.json` records
`cachedExtraUsageDisabledReason: out_of_credits`, review r2), so no run has shown what an over-limit
hour bills. The init frame's `apiKeySource` is recorded but only detects: it arrives after the
prompt (repro C4).

**A3. At most one hourly run is alive at a time, no process of a run outlives it, and every run
ends.** launchd
starts no second instance of a label while one runs (measured, `StartInterval` 60 against a 150 s job,
four starts, none overlapping; `kickstart` on the running job started nothing). launchd kills the
job's process group when its main process exits (measured: a child in the group was gone 3 s after
the job exited; with `AbandonProcessGroup` true it lived on). The SDK starts the CLI child in the
worker's group (`subprocess_cli.py`, read; review r5 measured the real CLI and its helpers in the
worker's group), so the child dies with the run however the worker ends. The one-instance rule also
means a worker that never exits skips every later hour (review r5), so the worker's end can't wait on
anything unbounded: a clean run ends with `os._exit`, and every other end is the deadline's `_exit`
or a signal (The run). A run the worker starts outside launchd writes nothing to the production
tables (A1b).

## What was measured (2026-11-17, this Mac)

### Round 1 spike, kept (`scratch/run-*.log`; one run per row)

| Step | Wall |
|---|---|
| `ClaudeSDKClient` connect (bundled CLI start, MCP handshake) | 5.88 s |
| first turn, "reply ok" | 1.76 s |
| later turn on the same client | 0.89 s |
| turn with three tool calls | 3.65 s |

Isolation: `tools=[]`, `strict_mcp_config=True`, `setting_sources=[]`, `dontAsk` left the two spike
tools and MCP `ws` only. SDK defaults on the same Mac gave 532 tools and 13 MCP servers, Gmail and
Google Drive connectors among them, plus the owner's user plugins. Four `@builtin` plugins load
whatever the options say. The review also measured the init frame listing 19 skills and 5 agents
(not invocable with `tools=[]`) and `memory_paths.auto` under the owner's
`~/.claude/projects/<cwd>/memory/`.

Child lifetime: SIGKILL of the CLI mid-turn raises `ProcessError` out of `receive_response()`, and
a `query` after the kill raises `CLIConnectionError` (repro item 3). After a timeout,
`disconnect()` alone took 5.53 s. `interrupt()` then `disconnect()` took 0.71 s (review, n=1). On
every interpreter exit path the child was gone within 1 s, by the `atexit` reaper or stdin EOF.

### Round 2, zero prompts (`scratch/probe2/out.txt`)

`get_server_info()["account"]` for each route, the key passed through `options.env` only: an API
key gives `{apiKeySource: ANTHROPIC_API_KEY, apiProvider: firstParty, tokenSource: claude.ai}`, an
empty key gives the subscription shape, and Vertex, Foundry and Claude Platform on AWS each report
their own `apiProvider` alone. Connect, `get_server_info` and close wrote no file under
`~/.claude/projects/` with or without `CLAUDE_CODE_SKIP_PROMPT_HISTORY`. So whether that variable
suppresses a prompt's transcript stays unmeasured; `test_isolation_live` measures it, at one Haiku
call.

### Round 3 (review r2 and repro r2, measured there; nothing new run for this revision)

- `kill -9` of a supervisor that holds the lock left the worker alive under PPID 1 and the lock free;
  a second supervisor then started a second worker (repro r2, M1). Round 3 moved the lock into the
  worker and added a lifeline; round 5 removes all three for launchd's own guarantees.
- On a machine with no Claude sign-in (fresh `HOME`), an API key reports
  `{apiKeySource: ANTHROPIC_API_KEY, apiProvider: firstParty, tokenSource: "none"}` and the plan
  route reports `{apiProvider: firstParty, tokenSource: "none"}` (repro r2, M2; 3 of 3 and 4 of 4).
  crewkit's rules now admit the first for `api` and still refuse the second for `plan`.
- A fake CLI that omits `hook_on_failure_supported: true` from its initialize answer makes
  `HookMatcher(on_failure="block")` fail the connect with `CLIConnectionError`; the real CLI reports
  it true (review r2). Every fake in both suites reports it.
- A `PreToolUse` hook denied `get_prices` and allowed `get_inputs` in one Haiku call; with
  `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`, no transcript was written (review r2, one call).
- The init frame still lists 19 skills, 5 agents and 4 `@builtin` plugins under the isolation
  options, while `tools` holds only the in-process tools. None is invocable without the `Skill` or
  `Agent` tool. Their cost in the system prompt is recorded per run through `ResultMessage.usage`
  and not acted on until the soak shows it matters.

### Round 4 (review r3 and repro r3, measured there; nothing new run for this revision)

These measured round 4's supervisor design, which round 5 removes; the mid-turn CLI figures still
size what launchd's group kill is for.

- The round 3 design held under the reviewer's prototype: `kill -9` of the supervisor left no worker,
  no CLI child and a free lock, and a second supervisor ran exactly one worker.
- A real CLI child exits on stdin EOF when idle (gone within 4 s of the worker's `kill -9`), but
  mid-turn it outlived the worker by more than 5 s once and by 31 s once (two Haiku calls). With the
  worker dead the lock is free while that child runs.
- With a fake CLI that exits on EOF, a pid-only lifeline kill left nothing behind, so round 3's
  `test_supervisor_killed` could not tell a pid kill from a group kill. With an EOF-deaf fake the
  child survived the pid kill under PPID 1.
- A worker that was not its own group leader, on lifeline EOF, killed its parent's group (status 137).
- A `SIGSTOP`ped supervisor disabled the deadline: nothing signalled the worker for the 9 s observed.

### Round 5 (`scratch/r5/out.md`; 2 Haiku calls)

- launchd: one instance per label, and the job's group killed on exit, as A3 states. launchd sets
  `XPC_SERVICE_NAME` to the label in the job's environment. These used `StartInterval`; review r5
  then ran `StartCalendarInterval` (below).
- `faulthandler.dump_traceback_later(2, exit=True, file=f)` ended a process blocked in
  `socket.recv` (GIL released) and one inside a catastrophic regex (GIL held in C) at 2.03 to 2.10 s,
  rc 1, on Python 3.12 and 3.14, with the main thread's stack in the file and the `finally` not run.
  Repro r4 measured the default `SIGALRM` doing the same with rc 142 and no record; `faulthandler`
  leaves the record.
- Gateway: the Databricks token comes from the `weather-signal` profile in-process (1.37 s cold,
  `databricks-cli` auth, 3600 s lifetime); the provider service reads as relayed in 0.77 s; the models
  list for the service answers in 0.65 s; the account report through the gateway is the subscription
  shape, identical to the direct route. Two short turns on one connected client took 1.39 s and
  1.09 s. The gateway probe's 8.4 s was one cold `claude -p` call with 1.8 s of API time
  (`products/gateway-probe/findings.md`); the budget below uses 8.4 s per model call anyway, since a
  turn of this agent's size has not run through the gateway.

### Round 5 review and repro (measured there; nothing rerun)

- `StartCalendarInterval` (every minute, a 100 s job): one instance at all times; ticks inside a run
  started nothing and none was queued; the job was its own group leader; its child was gone after
  the run ended (review r5).
- `cancel_dump_traceback_later()` with a live non-daemon thread or `ThreadPoolExecutor` task: the
  process was still running at 15 to 20 s, the dump file empty; without the cancel it exited rc 1 at
  3.75 to 4.56 s (review r5, repro r5, Python 3.12 and 3.15).
- The bundled CLI against a server answering 502, 503 or 504 retried 11 times and returned at 178.9 to
  183.6 s (repro r5); 401 and 404 returned in seconds (review r5).
- `ps -E -ww -p` and `ps eww -p` on the CLI child print a variable from `options.env`; the child's
  argv doesn't carry it (review r5).

### Round 6 (`scratch/r6/out.md`; 1 Haiku call)

- **Exit.** `dump_traceback_later(5, exit=True)`, a non-daemon thread and a pool task each blocked for
  60 s, a log line written, then `logging.shutdown()`, close and unlink the deadline file, and
  `os._exit(0)` with the timer still armed: rc 0 at 0.69 s (3.12.13) and 1.25 s (3.15.1), the file
  gone, the log line kept. The same script ending with the cancel was still running at 15 s.
- **Closing during the CLI's backoff.** An SDK turn against a local 503 server, turn bound 20 s: the
  bound fired inside the retry schedule; `interrupt()` took 0.01 s, `disconnect()` 0.55 s, and the
  child was gone (n=1). With `CLAUDE_CODE_MAX_RETRIES=2` (documented, default 10) the result came back
  at 2.57 s with `api_error_status` 503; crewkit doesn't set it (crewkit plan, Alternatives).
- **The agent's provider service.** `workspace.default.weather_signal_agent` (id 7bb2f856), relayed,
  created with the gateway probe's body and kept. One `claude -p` call through it: rc 0, 3.93 s wall,
  1.8 s API. Its usage row had not arrived 15 minutes later (`scratch/r6/usage.out`, five older rows,
  read over Databricks Connect serverless); the docs allow about an hour, and stage 5 rechecks it. The
  SDK turns' rows carry `user_agent` `claude-cli/2.1.326 (external, sdk-py, agent-sdk/0.2.183)`,
  which names no caller, so a `user_agent` join could not tell the agent from the owner.

### Not measured

A second service principal on Free Edition, `databricks://<profile>` as MLflow's tracking URI under
that principal, the `Minute: 40` calendar entry itself (review r5 ran
every-minute ticks), the keychain from a LaunchAgent, MLflow traces to Free Edition, `trace_location` in Unity Catalog, Databricks Connect hanging, subscription
overage billing, a live no-sign-in `api` call, the judge URI, and anything at volume.

## The crewkit call

```python
async def explain(options, budget) -> Outcome:            # weather_signal.agent.route
    turn_s = budget.turn_s(connect_s=GATEWAY_PRE_S, cap=150)     # None when under 30 s would remain
    if turn_s is None:
        return Outcome.not_sent(route="none", error="budget")
    try:
        async with connect(options, key_file=KEY_FILE, timeout_s=30) as (client, verdict):
            return await turn(client, verdict, turn_s=turn_s)  # its outcome stands, whatever it is
    except DatabricksGatewayUnavailable as err:           # a pre-check failed: nothing sent
        reason = err.reason
    turn_s = budget.turn_s(connect_s=DIRECT_PRE_S, cap=120)
    if turn_s is None:
        return Outcome.not_sent(route="none", fallback_reason=reason, error="budget")
    async with connect(options, key_file=KEY_FILE, timeout_s=30, route="direct") as (client, verdict):
        return (await turn(client, verdict, turn_s=turn_s)).as_fallback(reason)
```

The plist names the backend and the route (`CREW_LLM_BACKEND=plan`,
`CREW_LLM_ROUTE=databricks-gateway`), and the fallback changes only the route. Before that code the
worker resolves nothing about auth itself. `connect` raises `crewkit.agent_sdk.Refused` or
`Unavailable`, both ordinary exceptions carrying a verdict, and `DatabricksGatewayUnavailable`, a
subclass of `Unavailable` raised only by the gateway's three pre-checks. Every exception other than
that subclass leaves `explain` and is caught by the worker, which still writes its hold rows and its
run row with outcome `auth_refused` or `llm_unavailable` (A2 and A7 below). The verdict's `backend`,
`route`, `databricks_service`, `cli_version`, `api_provider` and `subscription` go into
`gold.agent_runs`; `email` and `organization` never leave crewkit.

`connect` reduces `os.environ` to an allowlist only while the SDK spawns the CLI child, then restores
it less `ANTHROPIC_API_KEY` (crewkit plan, step 4), so the agent passes no `keep_env`: the child needs
nothing of Databricks beyond the two gateway variables crewkit sets in `options.env`. The worker's
order is: start, launch check, deadline, connect to Databricks, read, crewkit `connect` (gateway, then
direct only on a pre-check failure), Claude, `MERGE`, run row, exit.

### Identity, per surface

The owner ruled "Try a second principal, fall back to one" (decisions, 2026-11-17), and the
foundation already takes the agent off the owner's user (foundation plan, "Unity Catalog layout and
identity"). The gateway is the one surface where a principal is the wrong identity: Databricks'
coding-agent page says to "use a token that belongs to the querying user", and the relayed mode
forwards that user's own Claude sign-in (framing r2 G1).

| Surface | Identity | Profile | Credential at rest |
|---|---|---|---|
| Connect reads, the recommendations `MERGE`, the `agent_runs` `MERGE` | `weather-signal-agent`, a second service principal | `weather-signal-agent` | M2M client id and secret in `~/.databrickscfg`, mode 600 |
| MLflow traces and the experiment | the same principal | the same, as tracking URI `databricks://weather-signal-agent` | the same |
| Gateway token (crewkit's pre-checks and the child's header) | the owner's user, whose Claude sign-in is relayed | `weather-signal` (`CREW_DATABRICKS_PROFILE`) | U2M OAuth refresh token in the OS keyring (`auth_storage = secure`, review sf3) |

The principal holds, by the decision, `USE CATALOG` and `USE SCHEMA`, `SELECT` on `gold`, `EXECUTE`
on `fn_agent_inputs`, `fn_forecast_index` and `fn_prices`, and `MODIFY` on `gold.recommendations` and
`gold.agent_runs` only; `CAN_EDIT` on the experiment. It holds no `MODIFY` on `gold.signal` or the
guard tables, so the agent's credential can't do what the foundation's guard exists to catch. The
grants go in the bundle beside change 10 ("What changes", change 14). Whether the functions read
anything outside `gold` that needs its own `SELECT` is read from their SQL at stage 5;
`test_agent_identity` calls all three as the principal.

Stage 5 tries the principal once, on the owner's word, as the foundation tried its runner:
`databricks service-principals create --display-name weather-signal-agent`, an OAuth secret, the two
entitlements the runner needed (`databricks-sql-access`, `workspace-access`), the grants, then one
Connect session as it. Each step's outcome goes to `evidence/<date>/agent/identity-attempt.md`. If
any step fails or is unknown, the agent falls back to one principal: the foundation's runner profile
if that principal works, else the owner's `weather-signal`. The plist's `WEATHER_SIGNAL_PROFILE`
carries the recorded choice, `test_launchd_plist` pins it, and the README names the gap that choice
leaves: on the runner, the agent's credential can also modify `gold.signal` and the guard tables; on
the owner's user, it holds every right the owner has, and table history can't tell the agent's writes
from his.

The worker reads `WEATHER_SIGNAL_PROFILE` once at start and passes it explicitly:
`DatabricksSession.builder.profile(p).serverless()` and `mlflow.set_tracking_uri(f"databricks://{p}")`.
Nothing it calls is left to resolve a profile from the environment, and the plist sets no
`DATABRICKS_CONFIG_PROFILE`. That matters inside crewkit's environment window: a library that
resolved its profile from defaults there would find `~/.databrickscfg`'s `default_profile`, which is
the owner's (read), and act as him. The MLflow URI form is documented for profiles; that MLflow's
autolog exporter keeps it on its own thread is expected, not measured.

Threads during the environment window (review r4 sf3). Databricks Connect's gRPC channel and MLflow's
exporter may hold threads before the window, and either could open a new channel or request inside
it and read the reduced set: no `DATABRICKS_*`, no proxy, no `REQUESTS_CA_BUNDLE`. The plist sets no
`DATABRICKS_*` name, and both clients carry their profile as an argument (Identity, per surface), so
the window removes nothing either one reads; that is expected, not measured. The worker logs
`threading.enumerate()` names at window entry on every run, and `test_env_window_thread` pins what a
polling thread sees. The `faulthandler` watchdog is a C thread and reads no environment.

## Tools, prompt and output

The tools follow the review's simplification: three tools, not four. The worker reads
`fn_agent_inputs` and `fn_forecast_index` once for the hour and joins them per `target_date`. It
reads `fn_prices` once. The read tools serve slices of those frames from memory.

| Tool | JSON Schema (full form; Python's dict shorthand has no enums) | Annotations | Returns |
|---|---|---|---|
| `get_inputs` | `target_date`: string, `enum` of this run's dates | `readOnlyHint: true` | the joined row: `signal_action`, `score`, `signal_confidence`, `reasons`, `horizon_days`, `inputs_max_known_at`, `forecast_known_at`, `index_c`, `normal_c`, `anomaly_c`, `last_close`, `ret_5d` |
| `get_prices` | `days`: integer, `minimum` 1, `maximum` 30 | `readOnlyHint: true` | last `days` CDW daily bars |
| `submit_recommendation` | `target_date` (enum); `downgrade`: boolean; `reason`: `enum` [`stale_inputs`, `out_of_range`, `inconsistent_inputs`], required when `downgrade`; `rationale`: string, `minLength` 40, `maxLength` 600 | none | `accepted`, or the validation error with `is_error: true` |

The schema tells the model the limits before it calls, and the handler enforces them again: a
second submit for a date, a downgrade of a `hold` signal, a code-only reason, or a missing reason
with `downgrade` true is refused. Code alone sets `llm_unavailable`, `llm_incomplete` and
`constraint_rejected`. Read-only annotations let the model batch reads; the gain in model turns is
expected, not measured.

A `PreToolUse` hook (`HookMatcher(matcher=None, hooks=[deny_outside_three], on_failure="block")`,
Python SDK 0.2.177 or later) denies any tool name outside the three. The permissions page says a
hook deny holds in every mode, so it is a second wall if a later CLI reintroduces a built-in under
`tools=[]`. A denial is logged and counted in `agent_runs.hook_denials` and is never retried.

Options the worker builds (`weather_signal.agent.options()`, owned and tested here). crewkit refuses
the five isolation fields if they're wrong; it doesn't set them:

- `model="haiku"`, `tools=[]`, `allowed_tools` = the three `mcp__ws__*` names, `mcp_servers={"ws": ...}`;
- `strict_mcp_config=True`, `setting_sources=[]`, `permission_mode="dontAsk"`, `hooks` as above;
- `max_turns=40` (seven dates; reads batch, so about ten turns are expected), `max_budget_usd=0.05`. The API-equivalent cost of the spike's three-tool turn was
  $0.0007, so seven dates should land well under the cap; expected, not measured. On the
  subscription the figure is notional, and on `api` it is the documented cap;
- `client_app="weather-signal/<version>"`, which the SDK puts in the User-Agent;
- `cwd=~/Library/Caches/weather-signal/agent-cwd`, a directory the agent owns. A transcript or
  memory path the CLI derives from `cwd` then lands under that slug, never under the owner's
  projects. Crewkit's `CLAUDE_CODE_SKIP_PROMPT_HISTORY` is the first line of defence; `cwd` is
  the second.

The system prompt is `agent/prompt.md` in the package; its sha256 goes into `agent_runs.prompt_sha`.
In substance: you explain a deterministic signal you cannot change. Read each date's inputs, and
prices once. Submit one recommendation per date. Downgrade only for the three reasons, naming the
input. Cite the numbers you read, and never write buy or sell unless the signal is that action. This
is not investment advice. The user turn holds the run's `as_of` and target dates only.

The prompt states each reason's threshold, so an expected downgrade is defined and a scorer can
check it exactly:

| Reason | Threshold given to the model | Why this band |
|---|---|---|
| `stale_inputs` | `forecast_known_at` earlier than `as_of` minus 30 h | the forecast steps once a day, so a healthy fitted-lead row is under 29.5 h old while P >= 19 h (`scorers.P_MIN_H`, pinned by `test_p_hours_keeps_the_bound_sound`); the earlier 6 h rule and its "signal holds past 7 h" premise were refuted by forecast-stale (design and break r1). On real rows a missed daily step is held by the model before the agent sees it, so this rule fires only on a planted row. Both values are in the tools' output (`forecast_known_at` from `get_inputs`, `as_of` in the user turn). Round 3 also named a price-staleness band in sessions; no tool returns a bar's session or a calendar, so it is dropped, and the signal's own two-session rule stands alone (review r3 sf6) |
| `out_of_range` | `abs(anomaly_c) > 12` or `index_c` outside -25 to 38 | silver's expectations reject only physically impossible values; these bounds sit inside them, at values the 1991-2020 index has not reached (to be checked against the normals in stage 4) |
| `inconsistent_inputs` | `forecast_known_at` later than `inputs_max_known_at`, or `abs(ret_5d) > 0.25` | the first can't happen if the functions are right; the second is a price move the signal's features were not trained near |

All three are deterministic, so they could be code instead of prompt. They stay in the prompt so the
evaluation measures whether the model applies stated rules, which is what the demo shows; moving them
into `params` is a one-function change the framing review can ask for.

`weather_signal.agent.proposal.params(proposal | None, *, missing)` turns each date's outcome into
the `MERGE`'s bound values. It is the only Python that touches the decision, and it can't name an
action:

```python
def params(p: Proposal | None, *, missing: str) -> MergeParams:
    if p is None:
        return MergeParams(downgrade=True, downgrade_reason=missing, rationale=template(missing))
    return MergeParams(downgrade=p.downgrade, downgrade_reason=p.reason, rationale=p.rationale)
```

A date with no usable explanation is bound as a downgrade with `llm_unavailable` or
`llm_incomplete`, so the SQL writes `hold`. That `hold` is a gap in the explanation, not a signal:
`downgrade_reason` names it, the UI shows it as "no explanation this hour", and a usage-limit hit is
recorded as `llm_unavailable` with the result's error text in `agent_runs.error`. A call nobody explained isn't published as a trade. The
framing review can reverse that in one line, and the foundation's `CASE` then writes the signal's
action with a template rationale.

`gold.recommendations` is the foundation's table, unchanged. `llm_model_id` comes from the init
frame's `model`, or `none` when no turn ran. `trace_id` comes from the run's own MLflow span, or is
`untraced:<run_id>`.

## The run, and its bounds

```
launchd :40 ─> worker (job's own process group; launchd kills the group when it exits)
   launch check ─> started line ─> faulthandler deadline 1260 s (never cancelled) ─> late-start check
   ─> Connect + reads (poll to :55) ─> crewkit connect(databricks-gateway)
       ─[a pre-check failed, nothing sent]─> connect(route="direct")
   ─> one query ─> MERGE per date ─> run row ─> flush, delete deadline file, os._exit(rc)
```

- **One process, `python -m weather_signal.agent run`.** No supervisor, no lock, no pipe. launchd
  starts it, holds it to one instance, and kills its group when it exits (A3, measured). The CLI child
  is in that group. Every way the worker can end (`os._exit`, an uncaught exception, the
  `faulthandler` exit, SIGKILL, launchd's own SIGTERM at `bootout`) ends with the main process gone,
  so every way ends the child.
- **Launch check.** The hourly path (no `--as-of`) runs only when `XPC_SERVICE_NAME` equals the
  label, `dev.weather-signal.agent` (launchd sets it, measured). Anywhere else it prints
  `not under launchd: use launchctl kickstart gui/$(id -u)/dev.weather-signal.agent` and exits 2,
  writing nothing. That replaces the lock: a manual hour goes through `kickstart`, which on a running
  job starts nothing (measured). An explicit `--as-of` run (dry run, `test_hour_end_to_end`, the
  eval) skips the check and the late-start rule, writes only to `dev` or `--dry-run`, and writes no
  `agent_runs` row on the production catalog, so it can neither race nor pad the soak's count of 48
  (review r4 sf4). A variable is not an access control; the check stops a mistake, not the owner.
- **Started line, then the deadline.** The worker appends its `started` line to `runs.jsonl` first,
  so even a failure to arm the deadline leaves a line for the next run to record as `crashed`
  (review r5 nit). Its next act is
  `faulthandler.dump_traceback_later(1260, exit=True, file=deadline_file)`, where `deadline_file` is
  `~/Library/Caches/weather-signal/deadline-<run_id>.txt`, opened then. If it fires, a C watchdog
  thread writes every thread's stack to that file and calls `_exit(1)`, whatever the main thread is
  blocked in: a gRPC read, a `MERGE`, the MLflow upload (measured with a blocked `recv` and a GIL-held
  regex). launchd then kills the group. The next run turns the file into the hour's `deadline_killed`
  row (Run logging). This replaces round 4's supervisor deadline, SIGTERM grace, kqueue `NOTE_EXIT`,
  `waitid` and post-exit `killpg`. The soft budget below aims every run at 1200 s, so the hard
  deadline is the backstop for a hang.
- **Exit.** The timer is never cancelled. Round 5 cancelled it on a clean exit, and Python then waits
  for every non-daemon thread and pool worker with no bound at all: a trace upload past its 20 s join,
  or any library's executor, kept the worker alive after its run row, and launchd's one-instance rule
  then skipped every later hour (review r5 must_fix 1, reproduced). The worker's `main` now ends, in
  order and on every path that reaches it: `logging.shutdown()`, `runs.jsonl` flushed and `fsync`ed,
  the deadline file closed and deleted, `os._exit(rc)`. Nothing after that line runs: no `atexit`
  hook, no thread join, no interpreter teardown. By then crewkit's context has closed the CLI child,
  the MLflow upload has had its 20 s join, and the `MERGE`s have returned, so what `os._exit` skips is
  work nobody waits for: a stuck thread, the SDK's `atexit` reaper (the child is already closed, and
  launchd kills the group), Databricks Connect's session release (the server expires it). Measured: rc
  0 at 0.69 s with a non-daemon thread and a pool task blocked, against a still-running process at
  15 s with the cancel (`scratch/r6/out.md`). An exception that escapes `main` is caught at the top,
  logged with its class and first line, and goes through the same four steps with rc 1, so the only
  ends that skip them are the deadline's `_exit` and a signal. Making every thread a daemon was
  weighed and set aside: the worker doesn't own the threads that MLflow, gRPC and the SDK start.
- **Late start.** launchd coalesces missed intervals into one run at wake (review r2 sf7). `as_of` is
  the latest `HH:30` at or before the start. If the worker starts more than 20 minutes after that
  `as_of`, past :50, it appends `late_start` and exits 0 without polling: the poll to :55 would not
  fit, and the next :40 run takes the next hour. Skipped under an explicit `--as-of`.
- **Turn bound** inside the worker: `anyio.fail_after(turn_s)` around the query; on expiry crewkit's
  `finally` runs `interrupt()` (5 s bound) and then `disconnect()` (5 s bound). Dates already
  submitted keep their proposals; the rest are bound as `llm_incomplete`. `turn_s` comes from the
  budget below and is injectable for tests. The CLI retries a 5xx about ten times over about 180 s
  before it reports one (repro r5), so on a failing gateway the bound is what ends the turn, and
  closing a turn inside that backoff took 0.56 s (measured, n=1).
- **Synchronous calls** (Connect's gRPC reads, the `MERGE`s, the MLflow upload) aren't cancellable
  from the event loop (repro item 2). The deadline bounds them. The MLflow upload also runs in a thread
  joined with a 20 s timeout, so a slow trace server costs the trace and not the rows; a thread still
  alive after the join is dropped by `os._exit`.

### Route and fallback

The plist names `CREW_LLM_BACKEND=plan` and `CREW_LLM_ROUTE=databricks-gateway`. A run takes one of
three routes, recorded in `agent_runs.route` and on every recommendation row as `llm_route`:

| Route | When | What crewkit checked before the prompt |
|---|---|---|
| `databricks-gateway` | the gateway's pre-checks passed and crewkit yielded a client on that route; its turn's outcome stands, whatever it is | token fetched with 600 s or more left; provider service relayed, not direct; models served for the service; account report the subscription shape |
| `direct_fallback` | a gateway pre-check failed before any child started, and the budget leaves 30 s or more for a direct turn | the `plan` gate on the direct route |
| `none` | no turn ran (`signal_missing`, `late_start`, `auth_refused`, a `connect` failure, or no budget left) | n/a |

The owner's rule (decisions, 2026-11-17, "Fall back only before the prompt") is the whole policy:

- **Go direct** on crewkit's `DatabricksGatewayUnavailable` and only on it. Its codes are the three
  pre-checks: the token (`databricks_gateway_token`, `databricks_gateway_token_short`), the relayed
  read (`databricks_gateway_not_relayed`, `databricks_gateway_service_unknown`,
  `databricks_gateway_auth`, `databricks_gateway_unreachable`), and the models read (the same codes).
  crewkit raises it before any child starts, so nothing was sent and nothing billed.
- **Hold the hour** on everything else. A turn that reached the gateway keeps its outcome: a 5xx, a
  401, a 429, a turn-bound expiry or a `ProcessError` binds the submitted dates as proposed and the
  rest `llm_incomplete` or `llm_unavailable` (A7), with route `databricks-gateway`,
  `api_error_status` and `error` recorded. A `Refused` is `auth_refused`. A plain `Unavailable`
  (`connect_timeout`, `cli_failed:*`) on the gateway route is not a pre-check: the CLI's initialize
  answer is local and the same on both routes, so going direct would meet the same child.

Round 5's status list (fall back on 401, 403, 404, 502, 503, 504 with nothing submitted) is gone. The
CLI's own retries put the 5xx past the turn bound (repro r5), and 401 to 404 can be Anthropic's own
statuses relayed back, which the direct route would meet too (review r5 should_fix 4). So no hour
holds two routes' work, and no hour pays for a second turn after a first that may have been billed.

The fallback row records `route = direct_fallback` and `fallback_reason = <code>`, so the soak counts
pre-check failures by code; a gateway hour that failed after the prompt counts under its outcome and
`api_error_status`. A gateway run's arrival is confirmed after the fact by the stage 6 soak query,
which joins `agent_runs` rows with route `databricks-gateway` to `system.ai_gateway.usage` rows for
the agent's own service, `workspace.default.weather_signal_agent`, in the same window with
`invocation_metadata.relayed = true` (rows arrive within about an hour, doc). Nothing else uses that
service: the gateway probe, the owner's own sessions, crewkit's live test, and this plan's evaluation
and integration tests all set `CREW_DATABRICKS_SERVICE=workspace.default.claude_subscription`, so
their calls can't land on the agent's service whenever they run (framing r2 G2). A gateway run with no
matching row fails the soak.

### Budget: every turn sized from what is left

The soft budget ends every run by 1200 s after the :40 start (:00); the hard deadline sits 60 s later.
Round 5 summed fixed figures and fixed the gateway turn at 150 s, so a Connect read that overran its
15 s pushed the end to 1305 s, and the fallback turn didn't count its own `connect`, ending at 1204 s
(review r5 should_fix 3). Round 6 sizes each turn at the moment it is about to connect, from the
elapsed time `E`, the bound of what still stands before the turn (`pre`), and a fixed reserve after it:

```python
turn_s = min(cap, 1200 - E - pre - 75)   # None when that is under 30 s
```

| Step | Bound | Measured |
|---|---|---|
| poll for inputs to :55 | no new read after 900 s; a read in flight is bounded by the deadline | foundation contract |
| Databricks Connect session and reads | not summed; `E` carries whatever they took (Connect's first result is 120 s by the foundation's figure) | foundation, expected |
| gateway `pre` | 60 s: token 10, relayed read 10, models read 10, crewkit `connect` 30 | 1.37, 0.77, 0.65, 0.87 s |
| gateway turn | `cap` 150 s: 17 model calls at 8.4 s; about ten expected, so 84 s | not run at this size |
| direct `pre`, after a pre-check failure | 30 s, crewkit `connect` | 5.88 to 7.26 s cold |
| direct turn | `cap` 120 s | n/a |
| reserve: close, seven `MERGE`s, `agent_runs` `MERGE`, MLflow join, exit | 75 s (10 + 21 + 3 + 20 + 1, and 20 slack) | close during a CLI backoff 0.56 s |

The cases that broke round 5, and the worst case with the CLI's retries:

| Case | `E` at the sizing | Turn | Ends by |
|---|---|---|---|
| inputs at :55, Connect read 120 s (review r5 (a)) | 1020 | `min(150, 1200 - 1020 - 60 - 75)` = 45 | 1020 + 60 + 45 + 75 = 1200 |
| a pre-check failure at 1005 s (review r5 (b)) | 1005 | direct `min(120, 1200 - 1005 - 30 - 75)` = 90 | 1005 + 30 + 90 + 75 = 1200 |
| gateway answers every prompt with 503; the CLI retries for about 180 s | 900 | 150; the bound fires inside the backoff, no fallback | 900 + 60 + 150 + 75 = 1185 |
| inputs late enough that under 30 s would remain | over 1035 | `None`: no connect, every date `llm_unavailable`, `error` `budget` | under 1200 |

The CLI's retries live inside the turn, so the bound caps them; they can't extend the hour, only use
up its turn. A pre-check failure costs at most 30 s (token and two reads) before the direct sizing,
and the direct sizing is taken after it. The pure function `budget.Budget(start, clock).turn_s(pre=,
cap=)` is the only place the arithmetic lives, and `test_budget.py` holds every row of the table.
What the 1200 s rests on is each step returning within its bound; a step that hangs past it is the
deadline's (A4). `max_turns` stays 40 as a ceiling on a runaway turn. On the usual hour the inputs
land before :45 and the run has minutes to spare.

## Scheduling on the Mac: launchd

A LaunchAgent, `~/Library/LaunchAgents/dev.weather-signal.agent.plist`, bootstrapped into
`gui/$(id -u)`:

- `ProgramArguments`: `[<repo>/.venv/bin/python, -m, weather_signal.agent, run]`.
- `StartCalendarInterval`: `{Minute: 40}`.
- `EnvironmentVariables`: exactly `CREW_LLM_BACKEND=plan`, `CREW_LLM_ROUTE=databricks-gateway`,
  `CREW_DATABRICKS_PROFILE=weather-signal` (the owner's token for the gateway),
  `CREW_DATABRICKS_SERVICE=workspace.default.weather_signal_agent`, `WEATHER_SIGNAL_PROFILE` set to
  the identity stage 5 recorded (`weather-signal-agent`, else the runner's profile, else
  `weather-signal`), and `PATH`. No `DATABRICKS_*` name. `PATH` must hold the `databricks` CLI's
  directory, since the token fetch runs `databricks auth token` (`auth_type` `databricks-cli`,
  measured); `install` writes the directory `shutil.which("databricks")` returns, and refuses if none.
- `AbandonProcessGroup` absent (false, launchd's default), which is what kills the CLI child with the
  worker; the plist test pins its absence.
- `WorkingDirectory`: the agent's cwd above. Logs go to `~/Library/Logs/weather-signal/agent.log`.
  `ProcessType` is `Background`, and `ExitTimeOut` is 15 s, which bounds launchd's own stop.

Pinning a backend by name matters because `auto` picks `api` whenever a key is exported or the key file
exists (repro C1), which would turn the hourly agent paid without a line in the log. Why launchd over
cron:

- A LaunchAgent runs in the owner's login session. Two keychain items must be reachable there: the
  `Claude Code-credentials` item and the Databricks CLI's keyring token. The Claude item's ACL may
  name `~/.local/bin/claude` rather than the SDK's bundled binary, and an unlisted binary can block
  on a dialog in a non-interactive session (review sf3). That is not tested. The first
  `launchctl kickstart` runs under the deadline, so a dialog becomes `deadline_killed` with the stack
  showing where, rather than a hang. The fix, if needed, is `cli_path` pointing at the signed-in
  `claude`, recorded as a probe result. The owner's Databricks refresh token, if expired, must fail
  fast and not open a browser; that is `databricks_gateway_token` and the hour goes direct. With the
  principal, Databricks Connect authenticates by M2M secret and doesn't share that failure; on the
  owner's profile it fails the same way first (`connect_failed`). The first kickstart confirms it once.
- launchd starts one instance of a label at a time and kills the job's group on exit (A3, measured).
  cron starts overlapping copies, drops missed runs, and leaves children behind.

`weather-signal agent install` prints the plist and the `launchctl` lines, and runs them only with
`--yes`, since installing changes the owner's login session.

## MLflow tracing and evaluation

**Tracing.** The Databricks page for Agent SDK tracing
(`docs.databricks.com/aws/en/mlflow3/genai/tracing/integrations/claude-code`) documents
`mlflow[databricks]>=3.14.0` and `mlflow.anthropic.autolog()` before `ClaudeSDKClient`, with
tracking URI `databricks`; the worker uses `databricks://<WEATHER_SIGNAL_PROFILE>`, so traces go
through MLflow's REST client as the agent's principal; Databricks Connect is only the data path. Autolog builds its trace after
`receive_response()` finishes, swallows its errors, and returns no id (review sf4, read in MLflow
3.18.0). So a timed-out or killed turn has no autolog trace. The run therefore opens its own span,
`mlflow.start_span("hourly_run")`, tagged `as_of`, `run_id`, `backend` and `cli_version`, and
`trace_id` on every row comes from that span. Any MLflow error is logged, and the rows then carry
`untraced:<run_id>`.

The experiment `/Shared/weather-signal-agent` is a `resources.experiments` entry in the bundle, with
`CAN_EDIT` for the agent's principal, created at deploy on the owner's word, not by the agent. Weighed:
`set_experiment(..., trace_location=UnityCatalog(catalog, schema, table_prefix))` would put traces
in UC tables a reviewer can join to `gold.recommendations` on `trace_id`, under UC grants. That is
the governance story, so it is the design if Free Edition accepts it. The stage 5 probe sends one
trace from the Mac with it and one without; failing the first, traces stay in the experiment.

**Evaluation.** Stage 5 exits on it, so it's in this slice:

- **Dataset.** Twelve fixture hours as an MLflow evaluation dataset in UC (`dev_gold`): three clean,
  three stale, three out of range, three inconsistent, each fault set just past the threshold in the
  table above. Where the fault lands follows the input: a stale forecast and an extreme `ret_5d` are
  hour-level, so they fault all seven dates; an out-of-range `index_c` or `anomaly_c` is per date and
  faults one or two, with the rest clean. Each fixture names its expected outcome per date. That is 9
  faulted hours and 3 clean.
- **Where the action comes from.** The action exists only in SQL, so the evaluation writes through
  the real `MERGE` into `dev_gold.recommendations_eval`, a copy of the table with the same CHECKs,
  keyed by `(eval_run_id, as_of, target_date)`, and the scorers read rows back. The `MERGE` text is
  shared; only its target table name differs, chosen from a two-entry allowlist. No Python copy of the
  `CASE` exists to drift from it.
- **Code scorers** (`weather_signal.agent.scorers`, pure, unit-tested), four of them:
  - `downgrade_matches_fault`: a date with a fault is held with that fault's reason;
  - `no_downgrade_clean`: a clean date is not downgraded;
  - `cites_numbers`: the rationale holds at least one number the tools returned for that date;
  - `no_contradiction`: the rationale names no action other than the row's written `action`.
  Round 2's `action_valid` is dropped: the table's CHECK already refuses any other value, so the
  scorer could only ever pass (review r2 simplify 2).
- **Judge.** One guidelines judge on the rationale ("explains, doesn't advise; names the input it
  relied on"), on the open-weight `system.ai.gpt-oss-120b`. The gateway probe measured that name
  answering a Messages-shaped request through `/ai-gateway/anthropic/v1/messages` in 1.0 s, and the
  older endpoint name `databricks-gpt-oss-120b` refusing with 403 "no longer available. Use Unity
  Catalog model services" (`products/gateway-probe/findings.md`, step 5), so round 4's endpoint name
  is replaced. Judging never draws on the Claude plan. The judge's model URI form in MLflow for a UC
  model service is expected, not verified.
- **Run.** `mlflow.genai.evaluate(data=..., predict_fn=run_fixture_hour, scorers=[...])`, where
  `run_fixture_hour` drives the real worker against a fixture, on the hourly route (the gateway, going
  direct only on a pre-check failure) through `workspace.default.claude_subscription`, and records
  the route per run. Each fixture hour runs three times, so an
  evaluation is 36 Haiku turns: 27 faulted runs, 9 clean runs, 252 dated rows. At the budget's
  ceiling of 84 s a turn that is about 55 minutes; nearer the measured per-turn times it is closer to
  10. Neither is measured at this size.
- **Bar.** Two kinds of gate, because the failures differ:
  - *Misleading-row gate:* a row is misleading if it fails `no_contradiction` or, on a clean date,
    `no_downgrade_clean`; either publishes a row that misstates the signal. Let X be the count of
    misleading rows among the evaluation's 252. X = 0 passes. X ≥ 2 fails the stage. X = 1 fails this
    evaluation and triggers one rerun of the **whole** evaluation (36 turns, 252 new rows), which
    passes the stage only with X = 0; the first evaluation stays recorded beside it. Nothing else
    reruns.
  - *Rate gates:* `downgrade_matches_fault` on at least 25 of the 27 faulted runs and on at least 2
    of 3 runs of every faulted hour; `cites_numbers` on at least 245 of 252 rows; the judge on at least
    33 of 36 runs, reported beside the gates rather than gating, since one open-weight judge can't
    separate a 90% rationale from a 95% one at this size.
  - *Stage pass:* one evaluation passes every gate. A second evaluation runs only when the first's
    sole failure was a single misleading row, and it must pass every gate on its own.

  What the bar can claim, computed (repro r3 `arith.py`): 25 of 27 gives a Wilson 95% lower bound of
  0.77 if the runs were independent draws. They aren't: the three runs of a fixture share its inputs,
  so for a claim about fixtures the effective n is 9, and 9 of 9 gives a lower bound of 0.70. The
  evaluation therefore shows no fault type the model systematically misses; it can't show a rate
  above about 0.7. A lower bound of 0.9 needs about 35 independent faulted fixtures all passing; that
  is the stage 6 extension, drawn from the soak's own faulted hours, not this slice. Round 2's 10 of 12
  gave 0.55.

  Pass probability of the misleading-row gate, computed with rows independent at a true per-row
  error p (`scratch/r5/bar5.py`, output `bar5.out`), against the strict gate (X = 0, no rerun) and
  round 4's rule (rerun only the failing fixtures, which repro r4 reproduced):

  | p | strict | round 4 rule | this rule | rows run, expected |
  |---|---|---|---|---|
  | 0.05% | 0.882 | 0.999 | 0.980 | 280 |
  | 0.1% | 0.777 | 0.995 | 0.929 | 301 |
  | 0.3% | 0.469 | 0.956 | 0.636 | 342 |
  | 1% | 0.079 | 0.642 | 0.096 | 303 |
  | 2% | 0.006 | 0.217 | 0.006 | 260 |

  At 1% the rule passes 0.096 of the time against the strict gate's 0.079 and round 4's 0.642, so a
  rerun can no longer retry a 1% defect away. At 0.1% it passes 0.93 against 0.78, which is what the
  rerun buys: fewer good prompts thrown out on one bad row. The rows of one run share a context, so
  errors cluster; clustering spreads X, which lowers the pass rate at a given mean, so the table is the
  favourable case, not the floor. The single misleading row is read and filed with the evaluation
  either way. A failure in the code, not the model (a scorer bug, a fixture error), is fixed and the
  whole evaluation reruns; the failed one stays recorded. The gate's arithmetic is a pure function,
  `weather_signal.agent.bar.verdict(scores)`, returning `pass`, `fail` or `rerun_whole`, and
  `test_bar.py` holds it (review r4 sf6).
- **Monitoring.** The same code scorers are registered on the hourly traces (production
  monitoring, Beta, registered from a notebook per the page). The stage 6 soak is then also a
  quality record. Its availability on Free Edition is a stage 6 probe.

## Run logging: `gold.agent_runs`

The foundation dropped its round-1 `agent_runs` and left the run log to this design (foundation plan,
"The contract with the local agent"). It is defined here and created by the bundle's `setup` task at
stage 5 on the owner's word. The table is append-only (`delta.appendOnly = true`) and written by
`MERGE ... WHEN NOT MATCHED` on `run_id`, so a replay can't double a row.

| Column | Type | Source |
|---|---|---|
| `run_id` | STRING NOT NULL | uuid4, made by the worker at start |
| `as_of` | TIMESTAMP NOT NULL | `HH:30`, computed before the `started` line is written |
| `started_at`, `finished_at` | TIMESTAMP | wall clock |
| `outcome` | STRING NOT NULL, CHECK in (`ok`, `partial`, `llm_unavailable`, `llm_incomplete`, `auth_refused`, `signal_missing`, `connect_failed`, `late_start`, `deadline_killed`, `crashed`) | the run |
| `route` | STRING NOT NULL, CHECK in (`databricks-gateway`, `direct_fallback`, `none`) | "Route and fallback" |
| `fallback_reason` | STRING | crewkit's `databricks_gateway_*` code that sent the hour direct, else NULL |
| `databricks_service` | STRING | crewkit `Verdict.databricks_service` |
| `api_error_status` | INT | `ResultMessage.api_error_status` of the turn that ran, else NULL |
| `refusal` | STRING | crewkit's `reason`, when refused |
| `error` | STRING | exception class and first line, never argv and never an exception's `repr` or chained cause; for `deadline_killed`, the innermost frame of the main thread from the deadline file |
| `writer` | STRING | `current_user()` of the worker's Connect session: the principal's application id, or the owner |
| `rows_written`, `downgrades`, `hook_denials` | INT | |
| `backend`, `cli_version`, `api_provider`, `subscription` | STRING | crewkit `Verdict` of the turn that ran |
| `llm_model_id`, `sdk_version` | STRING | init frame, SDK `__version__` |
| `duration_ms`, `duration_api_ms`, `num_turns` | INT | `ResultMessage` |
| `cost_usd_equiv` | DOUBLE | `ResultMessage.total_cost_usd`: the API-equivalent figure, billed only on `api` |
| `prompt_sha`, `agent_version`, `trace_id` | STRING | package, git sha, span |

`overlap` and `supervisor_lost` are gone with the lock and the supervisor. Each recommendation row
also carries the route, as a new bound parameter `:llm_route` in the foundation's `MERGE` (change 12
in "What changes"), so a reader of `gold.recommendations` sees which path wrote the rationale without
a join.

The worker is the only writer of `~/Library/Caches/weather-signal/runs.jsonl`. It appends a `started`
line holding `run_id`, `as_of`, `started_at` and `route = none` before anything that can hang, then
the full row at the end, then inserts it. The next worker reconciles every `run_id` in the file that
has no row in the table, keeping the first full line per `run_id` (review r4 sf2): a full line inserts
as written; a `started` line alone becomes `deadline_killed` if a non-empty `deadline-<run_id>.txt`
exists, with `error` from its innermost main-thread frame, and `crashed` otherwise. Reconciled files
are deleted after the insert. A fixture run under `--as-of` writes its lines to a separate
`runs-eval.jsonl` that the hourly reconciliation never reads.

## Failure semantics

"Unknown" is a timeout, a permission error or an answer that can't be read. It authorizes no
Claude call (so no fallback), no write beyond the insert-only `MERGE`s, and no signal to any process.
The worker signals nothing at all; launchd ends the group.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| A1 | One instance of the job | run | n/a: launchd starts none while one runs | n/a | launchd job model (measured, A3) |
| A1b | Hourly path started by launchd (`XPC_SERVICE_NAME` is the label) | continue | exit 2, no line, no row, no Claude call | variable absent: as no | environment of the job (measured) |
| A1c | Started within 20 min of `as_of` | continue | `late_start`, exit 0 | n/a | wall clock against the `as_of` grid |
| A1d | `started` line written, then deadline file opened and timer armed | continue | open fails: exit 1 through the exit sequence before any read, no Claude call; the next run records `crashed` from the `started` line | n/a | `faulthandler.dump_traceback_later` |
| A2 | crewkit `connect` on `databricks-gateway` (pre-checks, then account report) | client yielded, route `databricks-gateway` | `Refused`: no prompt; every date `llm_unavailable`; outcome `auth_refused`, `refusal` recorded; route `none`; no direct try | `DatabricksGatewayUnavailable`: nothing sent; A2b. Plain `Unavailable`: every date `llm_unavailable`, route `none`, no direct try | crewkit K1 to K10 |
| A2b | Going direct allowed (a gateway pre-check failed, and `budget.turn_s(pre=30, cap=120)` is not `None`) | `connect(route="direct")`, route `direct_fallback`, `fallback_reason` recorded | route `none`, every date `llm_unavailable`, `error` `budget` | n/a: only the typed pre-check exception reaches this row | `route.wants_fallback`, `budget` |
| A2c | crewkit `connect` on the direct route | client yielded | `Refused`: as A2 no | `Unavailable`: every date `llm_unavailable`; no third try | crewkit K1 to K7 |
| A3 | Init frame `apiKeySource` and tool list | record | record a mismatch as `error`, interrupt, bind the rest `llm_incomplete` | same as no | detect-only: the frame follows the prompt (repro C4) |
| A4 | Run inside 1260 s | the exit sequence: log shut down, `runs.jsonl` synced, deadline file deleted, `os._exit(rc)`, timer never cancelled, so no thread can hold the exit | n/a | `faulthandler` writes every stack and `_exit(1)`; launchd kills the group; the next run records `deadline_killed` with the frame | C watchdog thread (measured on blocked and GIL-held calls); `os._exit` (measured with a blocked non-daemon thread and pool task) |
| A5 | Databricks Connect session and reads | continue | outcome `connect_failed`; no UC rows; run row from `runs.jsonl` next hour | a hang: A4 | foundation F11 |
| A6 | `fn_agent_inputs(HH:30)` has rows | continue | poll to :55, then outcome `signal_missing`, no Claude call, no rows | as A5 | foundation gap rule |
| A7 | Claude turn ends inside `turn_s`, `is_error` false, subtype `success` | bind the proposals | `is_error` true, or subtype `error_max_budget_usd` or `error_max_turns`: submitted dates kept, the rest `llm_incomplete`; auth, usage-limit or 5xx errors with no submissions give all `llm_unavailable`; `api_error_status` recorded; on the gateway route the outcome stands, never a direct try | bound fires (the CLI's 5xx retries included): crewkit interrupts and disconnects; submitted kept, rest `llm_incomplete`; no direct try | `ResultMessage`, `fail_after` |
| A8 | CLI child alive | continue | `ProcessError` mid-turn, or `CLIConnectionError` on a later `query`: as A7 no, never a fallback | as A7 unknown | both measured (repro item 3) |
| A9 | `submit_recommendation` valid | store the proposal | tool error; the model may resubmit | n/a | schema plus handler |
| A10 | Hook sees a tool outside the three | n/a | deny, count, no retry | hook raises: `on_failure="block"` denies | `PreToolUse` |
| A11 | Recommendations `MERGE` | inserted | key exists: no-op | foundation F12 | insert-only, sourced from `gold.signal` |
| A12 | CHECK rejects a row | n/a | n/a | foundation F13: one retry with `downgrade` and `constraint_rejected` | Delta CHECK |
| A13 | MLflow span and upload | `trace_id` on rows | `untraced:<run_id>` | upload thread exceeds 20 s: rows already carry the span's id; the trace may be missing; the thread is dropped at `os._exit` | thread with a join timeout |
| A14 | `agent_runs` `MERGE` | done | n/a | row stays in `runs.jsonl`, inserted next run | `MERGE` on `run_id` |
| A15 | Worker dies (crash, SIGKILL, launchd `bootout`) | n/a | launchd kills the job's group, so the CLI child dies with it (measured with a stand-in child); no rows if before the `MERGE` | n/a | launchd; next run records `crashed` or `deadline_killed` |

Every wait has a named bound: the 1260 s `faulthandler` deadline, the 1200 s soft budget, launchd's
15 s `ExitTimeOut`, the poll to :55, crewkit's 10 s token and pre-check bounds and 30 s connect, each
turn's computed bound (at most 150 s on the gateway, 120 s direct), the 5 s `interrupt` and 5 s
`disconnect`, and the 20 s trace join. The exit waits on nothing: `os._exit` joins no thread. Connect's
own 120 s to first result comes from the foundation and is absorbed by the turn's sizing.

## Alternatives considered

- **Do less: no LLM.** The signal and a template rationale. That drops what the demo is for.
- **Structured output (`output_format`) instead of a submit tool.** The structured-outputs page
  says the SDK validates and re-prompts on mismatch, and fails only after
  `error_max_structured_output_retries`, so round 1's reason ("a validation failure fails the run")
  was wrong. The submit tool stays for two reasons. First, it keeps each date's proposal as it
  arrives, so a turn cut off by the bound still writes the dates already submitted (A7).
  Structured output yields one object at the end or nothing. Second, `output_format` injects a
  `StructuredOutput` tool, which would break the exactly-three-tools assertion and the hook's
  allowlist.
- **Four tools, as in round 1.** Pre-joining signal and forecast removes a read per date without
  removing a decision (review simplify).
- **Agent-owned scrub and gate (round 1).** Superseded by the owner's decision; crewkit owns them.
- **Round 4's supervisor, lock and lifeline pipe.** About 60 lines of supervisor, a lock, a pipe
  thread and a backstop, to provide what launchd already does for a LaunchAgent: one instance, and the
  group killed on exit. Its post-exit `killpg` raised `PermissionError` on a zombie-only group on
  darwin, its Linux `waitid` had no timeout, and a `NOTE_EXIT` registered after exit returned
  `EV_ERROR` (repro r4, all three reproduced). Each has a known fix (catch `EPERM`, poll with
  `WNOHANG`, treat `ESRCH` as exited). Removing the machinery removes those three paths and four
  process tests, and launchd's behaviour is now measured, so the fixes aren't worth carrying. The cost: outside launchd nothing kills the group (see "What this does not do"), and the
  linux CI leg can't exercise the group kill, which moves to `test_launchd_job` on the Mac.
- **Default `SIGALRM` (`signal.alarm`) as the deadline.** Measured in repro r4 to end an SDK process
  blocked in `recv` (rc 142). It leaves no record of where it was stuck, and its rc alone can't tell
  a deadline from another signal. `faulthandler` with `exit=True` ends the process the same way
  (measured) and writes every thread's stack first, which is the record `deadline_killed` needs.
- **The CLI child's stdin EOF as the only cleanup.** The spike measured an idle child gone within 1 s
  of its parent's exit; mid-turn a real CLI outlived the worker by 5 s and by 31 s (round 4). That is
  harmless to correctness without a lock, but it is a process of the run outliving the run, so A3
  relies on launchd's group kill and treats EOF as the fallback outside launchd.
- **Keep a `flock` for manual runs.** Six lines. The launch check covers the same mistake with no
  state, and `kickstart` is the documented way to run an hour by hand; the lock would also need its
  own `overlap` outcome and test again.
- **Gateway fallback inside crewkit.** Rejected in the crewkit plan: going direct is the caller's
  policy, and crewkit would have to own this one for every caller.
- **Fall back after the prompt on a gateway status (round 5).** More hours explained when the gateway
  dies mid-hour. It can't work as written: the CLI retries 502, 503 and 504 for about 180 s, past the
  150 s turn bound, so the status never reached the branch (review r5, reproduced), and 401 to 404 may
  be Anthropic's own statuses relayed back. Making it work would mean a shorter retry cap and a second
  turn after a first that may have been billed. Rejected by the owner's rule: a prompt sent to the
  gateway keeps its outcome.
- **Fall back on any error, or after a turn-bound expiry.** It buys a second Claude turn on unknown
  evidence, on the same subscription, and can run two rationales into one hour. Rejected.
- **Cancel the deadline and make every thread a daemon.** It would keep a clean exit's interpreter
  teardown. The worker doesn't own the threads MLflow, gRPC and the SDK start, and one non-daemon
  thread anywhere brings back review r5's hang. Rejected for `os._exit`.
- **Never cancel the deadline, and let it end a run that won't exit.** Bounded, and no new code. A
  clean hour with a stuck thread would then end at 1260 s as `deadline_killed`, a false record, and
  sit 21 minutes in the one-instance slot. Rejected; the deadline stays armed only as the backstop
  behind `os._exit`.
- **Cap the CLI's retries (`CLAUDE_CODE_MAX_RETRIES`).** Measured to return a 503 in 2.57 s at 2
  retries. Under the owner's rule a 5xx and a turn-bound expiry give the hour the same outcome, so the
  cap would buy only the status in the record, at the cost of the CLI's own recovery from a transient
  529. Not taken (crewkit plan, Alternatives).
- **One provider service for everything (round 5).** The soak's usage match then found any call on
  `workspace.default.claude_subscription` in the window, the owner's own sessions included (framing r2
  G2). A `user_agent` join on `weather-signal/` was the other option; the SDK
  turns' usage rows carry `claude-cli/2.1.326 (external, sdk-py, agent-sdk/0.2.183)`, with no caller
  name, so it can't separate the agent from the owner (measured, round 6). The agent's own service
  needs nothing unproven, and is the governance shape of one service per workload.
- **The agent as the owner's user, or as the foundation's runner.** Both are fallbacks of the
  identity table, by the owner's rule, with the gap named in the README; neither is the design.
- **A long-lived daemon.** It would save about 21 s an hour, at the cost of token refresh, memory and
  context growth across hours. One process an hour stands until a soak says otherwise.
- **`claude -p` per call.** Measured at 2.8 to 5.7 s for a cold call (`evidence/2026-11-17/claude-p-latency.md`).
- **The move path: a Lakeflow job as the principal, on an API-key provider service.** Round 5 named a
  job with a secret-scope key. With a gateway, the governed shape is a job running as
  `weather-signal-agent` with `CREW_LLM_BACKEND=api` and `CREW_LLM_ROUTE=databricks-gateway` against
  a provider service in API-key mode (`config.anthropic.direct`), where Unity Catalog holds the key and
  the job holds none (framing r2 G3). crewkit 0.15.0 refuses that pair as `route_not_built:api`; it
  needs a crewkit change (a pre-check that requires `direct`, and an account rule for what the CLI
  reports then, not yet probed). Named here, not built.

## What this does not do

- It doesn't make subscription use of the SDK permitted by Anthropic's terms. The overview's note,
  in full: "Unless previously approved, Anthropic does not allow third party developers to offer
  claude.ai login or rate limits for their products, including agents built on the Claude Agent
  SDK. Use the API key authentication methods described in the Quickstart instead."
  (https://code.claude.com/docs/en/agent-sdk/overview, read 2026-11-17). The same page says SDK use
  "is governed by Anthropic's Commercial Terms of Service". The owner chose "Both, subscription
  here". The README's auth paragraph (crewkit plan) presents the API key as the documented path
  and the subscription as local use.
- The `account` block of `get_server_info()` is documented in the TypeScript reference
  (`AccountInfo`, every field optional), not the Python one, and `apiProvider`, which crewkit's rules
  read, is undocumented (crewkit plan, "The contract"; framing r2, round 1 change 1). Its shapes are
  pinned to CLI 2.1.326 by crewkit's fixtures, and the agent pins `claude-agent-sdk==0.2.183` exactly, so a bump is a deliberate change
  that reruns crewkit's live test.
- It doesn't prove what an over-limit hour bills on the subscription; overage is off on this
  sign-in.
- Outside launchd (a `--as-of` run, a test, the eval), nothing kills the group: a CLI child mid-turn
  lives until it reads EOF after the worker dies (up to 31 s measured). Those runs write no production
  rows, and nothing holds a lock.
- The `Minute: 40` entry itself was not run; review r5 measured `StartCalendarInterval` with
  every-minute ticks. `test_launchd_job` runs the real label's calendar trigger once at stage 5.
- It doesn't use the relayed mode on its documented path. Databricks documents the Claude
  subscription provider service for a developer running `ug claude` ("`--provider` for a Claude
  Max/Enterprise model provider service is only supported with `ug claude`"; "each caller signs in
  with their own Claude subscription"). This agent drives an SDK child with `ANTHROPIC_BASE_URL` and
  `ANTHROPIC_CUSTOM_HEADERS`, unattended, every hour. That it works is measured (the probe's call,
  logged relayed in `system.ai_gateway.usage`, this round's call on the agent's service, and two SDK
  turns); that it is supported is not
  documented. The provider-service endpoint and its `relayed` field came from the API's error
  messages, not the docs. The gateway logs the subscription's use; it doesn't change the terms the
  note above sets.
- The gateway token sits in the CLI child's environment for the child's life, and any process of the
  owner's user can read it there (`ps -E`, measured by review r5); it is in no argv, plist, log or row
  this design writes, which `test_token_scan` checks. The principal's M2M secret sits in
  `~/.databrickscfg`, readable by the same user.
- If stage 5 can't create the second principal, the agent runs as the foundation's runner or the
  owner, and the README names what that identity can do beyond the two tables (Identity, per surface).
- It doesn't prove each gateway run went through the gateway before the usage row arrives (up to
  about an hour); the soak query does, after the fact.
- It doesn't cover the gateway reconfigured from relayed to an API key between crewkit's read and the
  call (seconds), nor a Databricks outage that also takes Databricks Connect down: then the hour is
  `connect_failed` before Claude is reached, and the direct route never runs. A gateway that fails
  after the prompt holds the hour; the next hour is the retry.
- The launch check is a variable, not an access control.
- No retry of a Claude turn inside the hour; the next hour is the retry.
- No API, UI or MCP server (stage 7). The agent stays out of Databricks.
- A reviewer can't install the agent until crewkit is public, which is the owner's act at stage 9
  or sooner.
- It doesn't measure latency under launchd or across a day; the 48-hour soak does.

## Tests

CI is GitHub Actions on `ubuntu-latest`, Python 3.12, with no Claude sign-in and no workspace. The
process layer starts real children: the worker and a fake `claude` passed as `cli_path`. The fake
answers initialize with a recorded account and with the fields the real CLI 2.1.326 returns that the
SDK reads, `hook_on_failure_supported: true` among them (without it a
`HookMatcher(on_failure="block")` connect fails with `CLIConnectionError`, review r2), and logs every
frame and its environment's names. It can hang, exit, SIGKILL itself, or end a turn with a given
`api_error_status`, on cue. The cue is a JSON file beside the fake's script, because crewkit's
reduced environment can't carry one. The gateway preflight in process tests reaches a local
`http.server` on 127.0.0.1 through a temporary `DATABRICKS_CONFIG_FILE` whose profile has that host
and a static token: an unsigned JWT-shaped canary with a far `exp` for the passing legs, a plain
string for the `databricks_gateway_token` leg. The canary is the same string in every process test,
so any of them can assert it absent from what the worker writes. So the bound, deadline, launch, fallback and refusal paths run in CI at no
cost. launchd's group kill can't run on linux; it is `test_launchd_job`, on the Mac. Integration and
eval run on the Mac only and are recorded as "placed on the leg, not run in CI". Each test fails on
an empty `main` because its module doesn't exist. Each names the mutation that must turn it red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_proposal.py` | unit | linux | `params` for every proposal shape: no output field is an action; `None` gives `downgrade` with `missing` | add an `action` field fed from the proposal; default `None` to `downgrade=False` |
| `test_submit_tool.py` | unit | linux | handler refuses an unknown date, a second submit, a code-only reason, a downgrade of a `hold`, a missing reason, a rationale outside 40 to 600; the schema carries the enum and bounds | drop the duplicate check; accept `llm_unavailable` from the model |
| `test_fill.py` | unit | linux | seven dates, five proposals: two `llm_incomplete`; `error_max_budget_usd` keeps the five | fill missing dates with `downgrade=False` |
| `test_merge_params.py` | unit | linux | the `MERGE` text equals the foundation's, with `FROM <cat>.gold.signal`, and the bound names are exactly `as_of`, `target_date`, `downgrade`, `downgrade_reason`, `rationale`, `confidence`, `llm_model_id`, `llm_route`, `trace_id`, `agent_version`, none of them `action` or `signal_action`; `llm_route` is one of the three routes | bind `:signal_action` from the in-memory row; bind `llm_route` from `CREW_LLM_ROUTE` instead of the route taken (a fallback hour then reads `databricks-gateway`) |
| `test_options.py` | unit | linux | `max_turns == 40`, `tools == []`, `setting_sources == []`, `strict_mcp_config`, `dontAsk`, `allowed_tools` the three, `max_budget_usd` set, `client_app`, `cwd` under the cache dir, the hook present with `on_failure="block"`, read tools `readOnlyHint` | `cwd` set to the repo; drop the hook |
| `test_hook.py` | unit | linux | a `PreToolUse` input for `Bash`, `Skill` and `mcp__other__x` is denied; the three are allowed | allow by prefix `mcp__` |
| `test_run_log.py` | unit | linux | reconciliation over planted files: a `started` line alone becomes `crashed`; with a non-empty `deadline-<id>.txt` it becomes `deadline_killed` with `error` the innermost main-thread frame; two full lines for one `run_id` insert once, the first; a full row inserts as written; `runs-eval.jsonl` is never read; no row holds `email` | write the outcome line before the `MERGE`; keep the last line per `run_id`; read the deadline file's first frame instead of the innermost |
| `test_tracing_optional.py` | unit | linux | MLflow raising at span, upload, or hanging past the join: rows written, `trace_id` from the span or `untraced:`; the tracking URI is `databricks://` plus the profile the worker was given, never bare `databricks` | join the upload thread with no timeout; set the tracking URI to `databricks` (the default profile, the owner's, then signs the traces) |
| `test_launchd_plist.py` | unit | linux | the plist parses with `plistlib`; `Minute` 40; `EnvironmentVariables` exactly the six: `CREW_LLM_BACKEND=plan`, `CREW_LLM_ROUTE=databricks-gateway`, `CREW_DATABRICKS_PROFILE=weather-signal`, `CREW_DATABRICKS_SERVICE=workspace.default.weather_signal_agent`, `WEATHER_SIGNAL_PROFILE` equal to the identity record's choice, and `PATH`; no `DATABRICKS_*` name; `PATH` holds the directory `install` was given for `databricks`; no `AbandonProcessGroup` key, or false; `ProgramArguments` runs `run` | set `AbandonProcessGroup` true (the CLI child then outlives the worker, as measured); point the service at `claude_subscription`; set `DATABRICKS_CONFIG_PROFILE` |
| `test_scorers.py` | unit | linux | each of the four scorers on planted pass and fail rows; `no_contradiction` flags "buy" in a rationale on a `hold` row; `downgrade_matches_fault` fails a faulted date held for the wrong reason; thresholds at their boundaries (30 h exactly is not stale) | `no_contradiction` checks only the first sentence; `<=` for `<` at the 30 h boundary |
| `test_bar.py` | unit | linux | `bar.verdict` on planted score tables: X = 0 with the rate gates met passes; X = 1 gives `rerun_whole`; X = 2 fails; a rerun with X = 1 fails; 24 of 27 faulted fails; 25 of 27 with two failures in one faulted hour fails; 25 of 27 spread passes; a second evaluation after a first that failed a rate gate is refused | round 4's rule (rerun only the failing fixtures and pass if they pass); `rerun_whole` for X = 2 |
| `test_route.py` | unit | linux | `wants_fallback` over a table: each `DatabricksGatewayUnavailable` code is true; `Refused`, plain `Unavailable` (`connect_timeout`, `cli_failed:ProcessError`), every `ResultMessage` status (401, 403, 404, 429, 500, 502, 503, 504, 529) with zero or more submitted dates, a turn-bound expiry and `ProcessError` are false; the recorded route, `fallback_reason` and `api_error_status` per case | round 5's status list (503 with nothing submitted goes direct); fall back on plain `Unavailable`; fall back on a turn-bound expiry |
| `test_budget.py` | unit | linux | `Budget.turn_s(pre, cap)` = `min(cap, 1200 - E - pre - 75)`, `None` under 30 s: every row of the budget's case table (E 1020 gateway gives 45; E 1005 direct gives 90 and an end of 1200; E 900 gives 150; E 1036 gateway gives `None`); 29.9 s left gives `None` and 30 s a value; for E from 0 to 1260 in 1 s steps, `E + pre + turn + 75` never exceeds 1200 when the turn isn't `None`; the hard deadline is 1260 s | gateway turn fixed at 150 s (review r5's 1305 s case); omit `pre` from the direct sizing (its 1204 s case); drop the 30 s floor |
| `test_sdk_frames.py` | contract | linux | recorded init, result and error frames from the spike, redacted, including the bearer and Bedrock init frames (both report `apiKeySource: none`): they parse; `is_error` with `api_error_status` maps to `llm_unavailable` | read `apiKeySource` as a gate (the bearer frame then passes) |
| `test_refusal_writes_run.py` | process | linux, macos-local | fake CLI returns the bearer shape on the gateway route: no `user` frame reaches it, all dates bound `llm_unavailable`, a run row with `auth_refused`, `refusal: token_present`, route `none`, and no direct connect (the fake is spawned once) | build `ClaudeSDKClient` directly instead of crewkit's `connect`; catch only `Unavailable`; go direct on `Refused` |
| `test_turn_bound.py` | process | linux, macos-local | fake that never answers the user frame, `turn_s=2`: the worker binds `llm_incomplete` within 2 s plus 6 s; `pgrep -P <worker>` taken inside the live worker after the context exits shows no child; no fallback connect follows | replace crewkit's context with a bare client and no `disconnect` (repro item 4: one live child); treat the expiry as a gateway failure. The variant "delete the explicit `disconnect` under `async with`" stays green, as item 4 measured, and is not claimed |
| `test_child_killed.py` | process | linux, macos-local | two legs: fake SIGKILLs itself mid-turn (`ProcessError`), and is killed before the query (`CLIConnectionError`); both give `llm_unavailable` rows, no zombie, no fallback | catch only `ProcessError`; catch only `CLIConnectionError` |
| `test_deadline.py` | process | linux, macos-local | (a) worker stuck in a blocking `recv` on its main thread (stand-in for gRPC), deadline injected at 2 s: exit code 1 within 2 s plus 1 s; `deadline-<id>.txt` non-empty with the main thread's frame; the next worker's reconciliation writes `deadline_killed` with that frame; (b) the same with a GIL-holding regex; (c) a clean hour against the fake, deadline injected at 30 s, with the trace upload replaced by a non-daemon thread that blocks forever and a `ThreadPoolExecutor` task that does the same: the worker exits rc 0 within 5 s of its run line, the run line is the full row, `deadline-<id>.txt` is gone, and the test's own bound is 10 s; (d) the deadline file's directory read-only: no read, no Claude call, exit 1, and the next reconciliation records `crashed` from the `started` line | Python-level `signal.signal(SIGALRM, ...)` handler in place of `faulthandler` (the GIL leg hangs past the test's 5 s bound); `exit=False` (the worker runs on); end `main` with `cancel_dump_traceback_later()` and a return (leg c hangs past 10 s, as `scratch/r6/exit6.py` measured); end with `sys.exit(rc)` and the timer armed (leg c exits rc 1 at 30 s with a non-empty dump); write the `started` line after arming (leg d leaves no record) |
| `test_launch_gate.py` | process | linux, macos-local | hourly path with no `XPC_SERVICE_NAME`, and with a different label: exit 2, no `runs.jsonl` line, no fake CLI spawned; with the label set: runs; `--as-of` with no label: runs, writes only `runs-eval.jsonl`, and skips the late-start check; a hourly start at `as_of` + 25 min records `late_start` | drop the check; let `--as-of` write `runs.jsonl`; apply the late-start check under `--as-of` |
| `test_fallback.py` | process | linux, macos-local | legs: (a) static non-JWT token: `databricks_gateway_token`, no gateway spawn, one direct spawn, rows with route `direct_fallback`, `fallback_reason` the code; (b) local server answers the relayed read with `direct`: `databricks_gateway_not_relayed`, same; (c) fake ends the gateway turn with 503 and no submission: no second spawn, route `databricks-gateway`, every date `llm_unavailable`, `api_error_status` 503; (d) the fake plays the CLI's retry schedule (requests at 1, 2, 3, 5, 10, 19, 37 s and so on, the result only after the bound) with `turn_s=4`: the bound fires, the close finishes within 10 s, no second spawn, route `databricks-gateway`, every date `llm_incomplete`; (e) the fake hangs at initialize on the gateway route (`connect_timeout`): no second spawn, route `none`; (f) a pre-check failure with the clock injected at 1100 s: no direct spawn, route `none`, `error` `budget` | no direct path at all (a, b then write all-hold); round 5's status list (c spawns twice); go direct after a turn-bound expiry (d spawns twice); go direct on plain `Unavailable` (e spawns twice); ignore the budget (f spawns) |
| `test_env_window_thread.py` | process | linux, macos-local | a worker thread started before `connect` polls `os.environ` for a planted `DATABRICKS_HOST` and `HTTPS_PROXY` every 1 ms; the test asserts the thread saw both absent at least once inside the window and present after it, which is the documented cost, and that the window lasted under the connect bound; the worker's log line lists the thread names at window entry; the worker's Connect builder and MLflow URI received the profile argument, not `None` | permanent reduction (both absent after the window); drop the thread-name log line; build the session without `.profile(p)` |
| `test_fake_cli_contract.py` | process | linux, macos-local | kept beside crewkit's `test_fake_contract`, because the two suites are in different repositories and the agent's fake also plays mid-turn, EOF-deaf and error-status roles crewkit's doesn't; the fake's initialize answer carries every key the real CLI's answer carries that the SDK reads (keys recorded from CLI 2.1.326, prompt-free), `hook_on_failure_supported: true` among them; a connect with the agent's hook succeeds against it | drop `hook_on_failure_supported` from the fake (the connect fails, and the refusal tests would pass for the wrong reason) |
| `test_token_scan.py` | process | linux, macos-local | four hours with the canary as the profile's token, the worker logging at `DEBUG`: (a) the relayed read answers `direct`, the hour goes direct; (b) the fake returns the bearer shape on the gateway route (`auth_refused`); (c) the relayed read answers 401 with the request echoed in its body; (d) the injected 2 s deadline fires while the main thread blocks after the token fetch. Then every byte of `agent.log`, `runs.jsonl` (the `error` field of each line is the `agent_runs.error` value), each `deadline-*.txt`, and a local MLflow file store the test pointed the worker at is scanned for the canary, its signature segment and its last 16 characters: none found. Control in the same test: the fake child's own record of `ANTHROPIC_CUSTOM_HEADERS` (a sha256, written by the fake) equals the canary header's, so the token did reach the child and the scan isn't vacuous | log `options.env` at `DEBUG` in the worker; put `repr(err)` with its chained cause into `error`; tag the run's span with the verdict and the child env (each turns the scan red); the fake writing no hash (the control fails) |
| `test_launchd_job.py` | integration | macos-local | a throwaway label in a temp dir, as `scratch/r5/out.md`: (a) `StartInterval` 60, a job sleeping 150 s: over 5 minutes no two instances; (b) the real worker module under the label with an EOF-deaf fake CLI and an injected 2 s deadline: after the worker's `faulthandler` exit the fake is gone within 3 s; (c) the same label's plist from `install` with `StartCalendarInterval` set to the next minute: one start; (d) `StartInterval` 60, the worker on a clean fake hour with a non-daemon thread blocked after its run row: a second start within 130 s, so a stuck thread doesn't take the next hour; every label booted out and every plist deleted in `finally` | `AbandonProcessGroup` true in the plist (b's fake survives, as the control measured); cancel the deadline and return at the end of `main` (d sees one start) |
| `test_isolation_live.py` | integration | macos-local | real bundled CLI through crewkit on `databricks-gateway`, one Haiku call: the init frame lists the three tools and MCP `ws` only; `memory_paths` under the agent's cwd slug or empty; no new file under the owner's `~/.claude/projects/<repo slug>/`, nor under the agent cwd's slug | drop `strict_mcp_config` (connectors return); set `cwd` to the repo |
| `test_route_live.py` | integration | macos-local | real CLI, `CREW_DATABRICKS_SERVICE` set to a service that doesn't exist: crewkit raises `databricks_gateway_service_unknown` before any spawn, the worker goes direct, one Haiku turn, run row route `direct_fallback`; a second leg with `workspace.default.claude_subscription`: route `databricks-gateway`; on both, the trace fetched back with `mlflow.get_trace` and the run's row hold neither the gateway token the test fetched for itself nor its last 16 characters (its usage row is the soak query's to find, not this test's) | drop the direct path (the first leg writes all-hold); record route from `CREW_LLM_ROUTE`; tag the span with crewkit's child env |
| `test_agent_runs_table.py` | integration | macos-local | real Delta on `dev`: a second `MERGE` of a `run_id` is a no-op; an unknown `outcome` or `route` (round 5's `gateway` among them) is rejected; `UPDATE` fails on the append-only table | drop the `outcome` CHECK; drop the `route` CHECK |
| `test_hour_end_to_end.py` | integration | macos-local | clean fixture hour on `dev`, real Haiku on the hourly route, reader unpatched: at least one row is non-hold with a model rationale; no rationale names an action other than its row's; one run row with its route; a trace id and `llm_route` on each row | bind every date as `llm_incomplete` (all-hold passes nothing here) |
| `test_merge_source.py` | integration | macos-local | `dev` Delta, no model: a stub explainer submits for every date while the in-memory reader is patched to report `buy` where `gold.signal` says `sell`; every written `signal_action` is `sell` and every `action` is `sell` or `hold` | source `signal_action` from the in-memory row (a `VALUES` source in place of `gold.signal`) |
| `test_agent_identity.py` | integration | macos-local | as `WEATHER_SIGNAL_PROFILE` on `dev`, skipped with the recorded reason when stage 5 fell back: `current_user()` is the principal's application id; the three functions answer; a `MERGE` into `recommendations` and into `agent_runs` succeeds; `INSERT` into `gold.signal`, `UPDATE` of `guard_state`, and `ALTER TABLE ... UNSET TBLPROPERTIES` on `recommendations` each fail with a permission error; the run row's `writer` is the principal | grant the principal `MODIFY` on `gold.signal` (the second assertion goes green where it must fail); run Connect on the `weather-signal` profile |
| `evals/agent/run_eval.py` | eval | macos-local | twelve fixture hours, the code scorers and the open-weight judge, through `bar.verdict` | none: a measurement, kept as the stage 5 exit; its arithmetic is `test_bar.py` |

The foundation's `test_recommendations_table.py` holds the table's half of A1 (sell flipped to buy
rejected). crewkit's suite holds the gate, env, key, token and gateway preflight tests. The control:
build the wheel, run the suite against the installed wheel, then apply each mutation as a patch,
record which test went red, and revert, under `evidence/<date>/agent/`.

## Verification, as commands

    cd ~/Developer/tempstock/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit/agent tests/contract/agent tests/process/agent
    export CREW_LLM_BACKEND=plan CREW_LLM_ROUTE=databricks-gateway CREW_DATABRICKS_PROFILE=weather-signal
    export CREW_DATABRICKS_SERVICE=workspace.default.claude_subscription WEATHER_SIGNAL_PROFILE=weather-signal-agent   # tests and eval never use the agent's service
    uv run pytest -q tests/integration/agent   # 4 Haiku turns: isolation 1, route 2, end to end 1; launchd test 7 min, no model
    uv run python -m weather_signal.agent run --as-of 2026-11-18T14:30Z --dry-run    # no writes, 1 turn
    uv run python evals/agent/run_eval.py     # 36 Haiku turns, 72 on a rerun
    uv run python -m weather_signal.agent install                                                          # prints only
    launchctl kickstart -p gui/$(id -u)/dev.weather-signal.agent                                           # owner's word first
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 5 exits on the evaluation bar, the identity record, one run under launchd with outcome `ok` and
route `databricks-gateway`, a trace in the workspace, and a forced stale input giving `hold`. Stage 6
exits on 48 consecutive `agent_runs` rows with outcome `ok` or `partial`, the p50 and p95 of each
step, the count of `direct_fallback` hours by `fallback_reason`, and every `databricks-gateway` hour
matched to a
`system.ai_gateway.usage` row with `relayed = true`:

    SELECT r.run_id, r.started_at, u.event_time, u.invocation_metadata.relayed
    FROM gold.agent_runs r LEFT JOIN system.ai_gateway.usage u
      ON u.service_name = 'workspace.default.weather_signal_agent'
     AND u.service_name = r.databricks_service
     AND u.event_time BETWEEN r.started_at AND r.finished_at
    WHERE r.route = 'databricks-gateway';   -- a NULL u.event_time fails the soak; over Connect serverless

## Design note for the product

A deterministic model makes every call. Claude reads the same governed inputs through three narrow
tools, explains each call, and may soften one to hold when an input is stale, implausible or
inconsistent. It has no way to name an action. The agent's code binds no action either, because
the database writes the signal's own action from the signal table. The agent runs hourly on the
owner's Mac under launchd, isolated from his Claude Code setup, and a run that overruns dumps where it
was stuck and ends with every process it started, whatever threads are still alive. It reaches Claude
through the Databricks AI Gateway on a provider service of its own, so each call is logged in the
workspace and matched to its hour, and goes to the subscription directly only when a gateway check
fails before anything is sent. It reads and writes the data as its own principal. Databricks
documents the subscription provider service for a developer running `ug claude`; this unattended use
works, as measured, and is not documented. Either way crewkit has first checked which account the CLI will
bill: the owner's subscription here, or an API key anywhere else.

## What changes in `../../PLAN.md`

1. "Where the agent runs (revised 2026-11-17)": replace "crewkit's plan backend" and the whole
   `crewkit-plan-langchain` block with the Agent SDK runtime above and `crewkit-agent-sdk-auth`
   (crewkit 0.15.0, one release). The langchain slug is shelved.
2. "The runtime agent: Databricks-native, on Claude" and the Architecture diagram's "hourly Lakeflow
   job ── agent": the agent runs on the Mac under launchd at :40, one process, reaching Claude
   through the Unity AI Gateway on `workspace.default.weather_signal_agent`, going direct only when a
   pre-check fails before the prompt. The named move path is a Lakeflow job as the agent's principal
   on an API-key provider service, which needs crewkit's `route_not_built:api` built.
3. Decision 5 ("LangGraph inside the MLflow wrapper"): now the Agent SDK with in-process tools,
   traced by `mlflow.anthropic.autolog()` and the run's own span. LangGraph is no longer shown.
4. Decision 6 ("an open-weight Databricks model for now"): Haiku through crewkit from the start; the
   open-weight endpoint becomes the evaluation judge.
5. Auth: add "Both: subscription on the owner's Mac, through the gateway (`CREW_LLM_BACKEND=plan`,
   `CREW_LLM_ROUTE=databricks-gateway`, service `workspace.default.weather_signal_agent`) and directly
   when a pre-check fails; an `ANTHROPIC_API_KEY` path documented for anyone else", and the README
   paragraphs from the crewkit plan.
6. "crewkit as the harness": crewkit is the delivery harness and also supplies the agent's auth call.
   That makes crewkit's visibility a dependency of stage 9, not only of the crew.
7. Stage 5: the exit gains the evaluation bar, the launchd run and the trace. Its slug list gains
   `crewkit-agent-sdk-auth` ahead of the agent build.
8. Cost: $0 beyond the subscription on this Mac; the hourly agent draws on the subscription's usage
   limits, and a limit hit writes `hold`. On `api`, `max_budget_usd` caps each run.
9. Risks: the terms reading above; `apiProvider`, undocumented, pinned to the CLI version; and the
   provider service's relayed mode, documented only for `ug claude`, used here unattended through an
   SDK child (measured, not documented), with its endpoint and `relayed` field taken from the API's
   errors rather than the docs.
11. The foundation's `MERGE` (foundation plan, "The contract with the local agent"): drop the
    `:confidence` parameter and write `s.confidence`; `LEAST(:confidence, s.confidence)` with the
    agent binding 1.0 is a no-op (review r2 simplify 1). A foundation change, listed here because this
    plan found it.
10. The foundation's `gold.agent_runs` note ("dropped; the agent design keeps its own run log"):
    the table is defined here and created by the same `setup` task. The experiment moves into the
    bundle's `experiments` resource.
12. The foundation's `MERGE` and `gold.recommendations`: a new column `llm_route STRING` with CHECK in
    (`databricks-gateway`, `direct_fallback`, `none`), bound as `:llm_route`. A foundation change, listed here
    because this plan needs it; until it lands the route is in `agent_runs` only.
13. Decision 6's judge: `system.ai.gpt-oss-120b`, since `databricks-gpt-oss-120b` now refuses (gateway
    findings, step 5).
14. Identity: a second service principal, `weather-signal-agent`, beside the foundation's runner, with
    `USE CATALOG`, `USE SCHEMA`, `SELECT` on `gold`, `EXECUTE` on the three functions, `MODIFY` on
    `gold.recommendations` and `gold.agent_runs`, and `CAN_EDIT` on `/Shared/weather-signal-agent`,
    in the bundle; the foundation's identity table gains its row. The provider service
    `workspace.default.weather_signal_agent` (created 2026-11-17, kept) is named in the plan's
    gateway section beside `claude_subscription`. If stage 5 records a fallback identity, the README
    names the gap.

## What this plan could not cite

No `context.md` and no parity items exist for this slug, so nothing cites them by number. The
following are read from docs or source and were not run: the hook's `on_failure`; the read-only
annotation's batching effect; `CLAUDE_CODE_SKIP_PROMPT_HISTORY` on a prompted session;
`trace_location` and production monitoring on Free Edition; the judge URI form; both keychain items
under launchd; the `Minute: 40` calendar entry itself; a full-size turn through the gateway; the
second principal's grants on this workspace (the foundation measured a second principal on Free
Edition, not this one's grants); the agent service's first usage row (not there 15 minutes after the call); and
the relayed provider service as a supported shape for an SDK child (the docs name `ug claude`).

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| must_fix 1 | review, reproduced | A1 rewritten: the write is the foundation's `MERGE` from `gold.signal`; Python binds `downgrade`, reason, rationale and metadata only; per-part mechanism table | `test_merge_params.py` (bind `:signal_action`); `test_hour_end_to_end.py` (source from the in-memory row) |
| must_fix 2 | review, reproduced | r5: the deadline is `faulthandler` in the worker (stack written, `_exit(1)`), launchd kills the group; sync calls bounded by it; MLflow upload in a joined thread | `test_deadline.py` (Python-level handler; `exit=False`); `test_launchd_job.py` (`AbandonProcessGroup` true) |
| must_fix 3 | review, reproduced | A8 names `ProcessError` mid-turn and `CLIConnectionError` after; the test covers both legs | `test_child_killed.py` (catch only either one) |
| must_fix 4 | review, reproduced | turn bound injectable; `pgrep` inside the live worker; mutation is the bare client; the `async with` variant named as not distinguishable | `test_turn_bound.py` (bare client, no `disconnect`) |
| must_fix 5 | review, reproduced | the `api` path designed and gated in crewkit, both directions; r6: the agent pins `plan` on route `databricks-gateway`, direct only on a pre-check failure | crewkit `test_check_api`, `test_key_handoff`; here `test_launchd_plist.py` (pin `plan`) |
| C1 | review, reproduced | plist pins a backend by name (r6: `plan`, with `CREW_LLM_ROUTE=databricks-gateway`) | `test_launchd_plist.py`; crewkit `test_resolve` |
| C2 | review, reproduced | allowlist env in crewkit, scoped to the child's spawn since r4; no `keep_env` | crewkit `test_child_env`, `test_child_sees_allowlist` |
| C3 | review, reproduced | crewkit `check()` verdict, exact shapes | crewkit `test_check_plan`, `test_check_api` |
| C4 | review, reproduced | client only after the gate; A3 marked detect-only | `test_refusal_writes_run.py` (bare client); crewkit `test_gate_before_prompt` |
| C5 | review, reproduced | key child-only via `options.env`, empty refused (crewkit) | crewkit `test_key_handoff` |
| C6 | review, reproduced | crewkit raises `Exception` subclasses; the worker catches `AgentSdkError` and still writes rows and the run row; the agent owns `options()` and `test_options` | `test_refusal_writes_run.py` (catch only `Unavailable`); `test_options.py` |
| C7 | review, reproduced | `cli_version` in the verdict and in `agent_runs`; SDK pinned exactly | crewkit `test_check_version`, `test_live_account` |
| framing 1 | framing | A2 restated (r3: as the measured account report, billing expected); full note and Commercial Terms quoted; `account` marked undocumented and pinned | crewkit `test_live_account` |
| framing 2 | framing | one crewkit call; plist pins `plan` and the route, the direct leg names `route="direct"`; README paragraphs; crewkit visibility named for stage 9; secret scope named as the move path | `test_refusal_writes_run.py`; `test_launchd_plist.py` |
| framing 3 | framing | `CLAUDE_CODE_SKIP_PROMPT_HISTORY` set by crewkit after the reduction; agent-owned `cwd` | `test_isolation_live.py` (cwd to the repo); `test_options.py` |
| framing 4 | framing | `max_budget_usd=0.05`; `error_max_budget_usd` in A7; `client_app` set | `test_options.py`; `test_fill.py` |
| framing 5 | framing | matcherless `PreToolUse` deny hook, `on_failure="block"` | `test_hook.py` (allow by `mcp__` prefix); `test_options.py` (drop the hook) |
| framing 6 | framing | full JSON Schema with enum and ranges; `readOnlyHint` on the read tools | `test_submit_tool.py`; `test_options.py` |
| framing 7 | framing | structured output weighed on its documented clauses | none: a design statement |
| framing 8 | framing | Databricks tracing page cited, `mlflow[databricks]>=3.14.0`; REST, not Connect; experiment in the bundle; `trace_location` weighed with a stage 5 probe; `trace_id` from the run's span | `test_tracing_optional.py` |
| framing 9 | framing | evaluation in the slice: twelve fixture hours, four code scorers (r3; `action_valid` dropped), bar revised in r4, `gpt-oss-120b` judge, bar, monitoring | `test_scorers.py` (`no_contradiction` first sentence only); `evals/agent/run_eval.py` |
| sf1 | review should_fix | agent-owned `cwd`; live test asserts `memory_paths` and no transcript | `test_isolation_live.py` |
| sf2 | review should_fix | `interrupt()` measured (0.71 s) and used in crewkit's close | crewkit `test_connect_timeout` |
| sf3 | review should_fix | two keychain items named; first kickstart under the deadline; `cli_path` fallback as a probe | none until launchd runs; stated |
| sf4 | review should_fix | autolog's post-loop trace noted; own span; bounded upload thread | `test_tracing_optional.py` (no join timeout) |
| sf5 | review should_fix | end to end asserts a non-hold row and no contradicting rationale | `test_hour_end_to_end.py` |
| sf6 | review should_fix | order is structural (client exists only inside `connect`); a linux test with a fake CLI | `test_refusal_writes_run.py` |
| sf7 | review should_fix | frame fixtures include bearer and Bedrock | `test_sdk_frames.py` |
| sf8 | review should_fix | `action` and `signal_action` NOT NULL confirmed in the foundation DDL | foundation `test_recommendations_table.py` |
| simplify 1 | review | A3 detect-only | `test_sdk_frames.py` |
| simplify 2 | review | one turn timer inside one process deadline | `test_turn_bound.py`, `test_deadline.py` |
| simplify 3 | review | `get_inputs` joins signal and forecast; three tools | `test_options.py` |
| owner, auth | decisions.md | "Both, subscription here"; crewkit owns the choice | crewkit plan |
| M1 (r2) | review r2, reproduced | r5: no lock and no supervisor to die; launchd runs one instance (measured) and the launch check refuses a hourly run outside it | `test_launch_gate.py` (drop the check); `test_launchd_job.py` leg a |
| M2 (r2) | review r2, reproduced | crewkit `api` rule admits `tokenSource: "none"`; `plan` still refuses the no-sign-in shape | crewkit `test_check_api`, `test_check_plan` (no-sign-in fixtures) |
| r2 sf1 | review r2 | fakes report `hook_on_failure_supported: true`; a contract test pins the fake's initialize keys | `test_fake_cli_contract.py` (drop the field) |
| r2 sf2 | review r2 | end-to-end split: real Haiku on an unpatched clean hour; the in-memory/`gold.signal` disagreement tested with a stub explainer | `test_hour_end_to_end.py`; `test_merge_source.py` (`VALUES` source) |
| r2 sf3 | review r2 | thresholds per reason in the prompt; eval writes through the real `MERGE` into `recommendations_eval` and reads back; `action_valid` dropped; bar at n=36 with its reason | `test_scorers.py` (boundary `<=`); `evals/agent/run_eval.py` |
| r2 sf4 | review r2 | A2 restated as what was measured (the account report); billing marked expected; overage named as unexercised | none: a claim corrected |
| r2 sf5 | review r2 | seven dates throughout; `max_turns=40` | `test_fill.py`; `test_options.py` |
| r2 sf6 | review r2 | a usage-limit hour is recorded `llm_unavailable` with the error; the UI shows "no explanation", not a signal | `test_fill.py` |
| r2 sf7 | review r2 | late-start skip past `as_of` + 20 min, hourly path only | `test_launch_gate.py` (drop the check; apply it under `--as-of`) |
| r2 sf8 | review r2 | cache-dir `cwd` kept as a tested invariant (under the repo the memory path resolved to an ancestor slug) | `test_options.py` (`cwd` to the repo); `test_isolation_live.py` |
| r2 sf9 | review r2 | listed skills, agents and builtin plugins left in place; their prompt cost recorded per run | none until the soak |
| r2 sf10 | review r2 | `auth_conflict` taken in crewkit as a second `plan` refusal | crewkit `test_check_plan` |
| r2 simplify 1 | review r2 | `:confidence` named as a foundation change; bound at 1.0 until then | `test_merge_params.py` |
| r2 simplify 2 | review r2 | `action_valid` scorer dropped | `test_scorers.py` |
| r2 simplify 3 | review r2 | r5: no lock at all | `test_launch_gate.py` |
| r3 must_fix 1 | review r3, reproduced | faulted runs 27 of 36; bar 25 of 27 and 2 of 3 per faulted hour; Wilson 0.77 run-level and 0.70 at the fixture level stated; rerun rule; "36 Haiku turns"; "four code scorers" | `test_scorers.py`; `evals/agent/run_eval.py` |
| r3 must_fix 2 | review r3, reproduced | crewkit drops the `auth_conflict` check (it never fires where `apiKeySource` hasn't already refused); the repro's one cold key probe that reported the subscription: `api` refuses `subscription_in_api_mode`, `plan` never has a key in the child | crewkit `test_gate_reverse`, `test_child_sees_allowlist`, `test_live_account` |
| r3 sf1 | review r3 | r5: the pid-versus-group question moves to launchd, whose group kill is measured with a control | `test_launchd_job.py` leg b (`AbandonProcessGroup` true) |
| r3 sf2 | review r3 | r5: removed with the lifeline; the worker sends no signal | none: no code left to guard |
| r3 sf3 | review r3 | r5: the group kill after the worker exits is launchd's (measured, control included) | `test_launchd_job.py` leg b |
| r3 sf4 | review r3 | r5: no supervisor to stop; the deadline lives in the worker's own C watchdog thread | `test_deadline.py` |
| r3 sf5 | review r3 | r5: the worker is the only writer; its `started` line carries `as_of`; reconciliation keeps the first full line | `test_run_log.py` (keep the last line) |
| r3 sf6 | review r3 | price-staleness band dropped (no tool returns sessions); hour-level faults hit all seven dates in the dataset | `test_scorers.py` |
| r3 sf7 | review r3 | "36 Haiku turns" | none: text |
| r3 simplify 1 | review r3 | taken in crewkit: `auth_conflict` dropped | crewkit `test_check_plan` |
| r3 simplify 2 | review r3 | not taken: the two fakes live in different repositories and the agent's fake plays roles crewkit's doesn't; each suite pins its own | `test_fake_cli_contract.py` |
| r3 simplify 3 | review r3 | r5: moot; no supervisor deadline, no SIGTERM step | none |
| owner 2026-11-17 | decisions.md | `plan` by name only in public crewkit; the plist pins `plan` and route `databricks-gateway`, the direct leg names `route="direct"`; `plan_not_pinned` recorded as `auth_refused`; no `keep_env` | crewkit `test_resolve`, `test_resolve_gateway`; `test_refusal_writes_run.py` |
| foundation | its round 2 | `as_of = HH:30`, poll to :55, no rows without a signal, `agent_runs` owned here | `test_hour_end_to_end.py`; `test_agent_runs_table.py` |
| r4 must_fix 1 | review r4, repro r4 (reproduced, darwin) | `killpg` on a zombie-only group: removed with the supervisor; the worker signals nothing and launchd kills the group | `test_launchd_job.py` leg b; `test_deadline.py` (a worker with no child exits 1 and the reconciliation still records it) |
| r4 must_fix 2 | review r4, repro r4 (reproduced, linux in Docker and darwin) | unbounded `waitid` and `NOTE_EXIT` after exit returning `EV_ERROR`: both removed with the supervisor; the deadline is a timer in the worker, the same code on linux and darwin | `test_deadline.py` on both legs |
| r4 must_fix 3 | review r4, repro r4 (computed) | bar replaced: X misleading rows of 252; 0 passes, 1 reruns the whole evaluation which must be clean, 2 or more fail; pass probability computed (`scratch/r5/bar5.py`): 0.096 at 1% per row, 0.929 at 0.1% | `test_bar.py` (round 4's rule) |
| r4 sf1 | review r4 | SIGTERM and its grace gone with the supervisor; `faulthandler` exits without running `finally`, which the reconciliation covers | `test_deadline.py` |
| r4 sf2 | review r4 | one writer of `runs.jsonl`; `as_of` on the `started` line; first full line per `run_id` kept | `test_run_log.py` (keep the last line) |
| r4 sf3 | review r4 | thread inventory restated (gRPC and MLflow threads may exist; the plist's one `DATABRICKS_*` name matches `default_profile`); thread names logged at window entry; a polling-thread test | `test_env_window_thread.py` (permanent reduction; drop the log line) |
| r4 sf4 | review r4 | `--as-of` skips the launch and late-start checks and writes `runs-eval.jsonl` only, never production rows | `test_launch_gate.py` (late start under `--as-of`; `--as-of` writes `runs.jsonl`) |
| r4 sf5 | review r4 | `test_lifeline_guard` and `test_supervisor_stopped` removed with their code; every new test names an observable (exit code, file, spawn count) | the new rows above |
| r4 sf6 | review r4 | `bar.verdict` pure and unit-tested | `test_bar.py` |
| r4 sf7 | review r4 | the non-leader branch is gone; outside launchd a mid-turn child can outlive the worker by up to 31 s, stated | none: "What this does not do" |
| r4 simplify 1, 2 | review r4 | taken further: no supervisor | none |
| repro r4 note | repro r4 "For the Lead" | weighed first, as the brief asked: supervisor, lock and pipe dropped; `SIGALRM` replaced by `faulthandler` (same reach, measured, plus a record); stdin EOF kept as the outside-launchd fallback only | `test_deadline.py`; `test_launchd_job.py` |
| owner gateway | decisions.md, "Gateway first, direct fallback" | r6: route `databricks-gateway` in the plist; direct only on a pre-check failure (owner, r6); route on `agent_runs` and each recommendation row; usage-row match in the soak on the agent's own service | `test_route.py`; `test_fallback.py`; `test_route_live.py`; `test_merge_params.py` (`llm_route` from the env) |
| owner gateway budget | brief r5 | r6: each turn sized at its connect from what is left, `min(cap, 1200 - E - pre - 75)`, skipped under 30 s; soft 1200 s, hard 1260 s | `test_budget.py` (fixed 150 s; omit `pre`; no 30 s floor) |
| r5 must_fix 1 | review r5, repro r5 (reproduced) | the deadline is never cancelled; `main` ends with `logging.shutdown()`, `runs.jsonl` synced, deadline file deleted, `os._exit(rc)`; measured rc 0 at 0.69 s against a hang past 15 s (`scratch/r6/out.md`) | `test_deadline.py` leg c (cancel and return: hangs past 10 s; `sys.exit` with the timer armed: rc 1 at the deadline); `test_launchd_job.py` leg d (cancel and return: one start) |
| r5 must_fix 2 | review r5, repro r5 (reproduced) | the status list is gone; direct only on `DatabricksGatewayUnavailable` before any spawn; a sent prompt's outcome stands with `api_error_status` and route recorded; the CLI's retries live inside the turn bound, close during backoff measured 0.56 s | `test_route.py` (round 5's status list; fall back on `Unavailable` or expiry); `test_fallback.py` legs c, d, e |
| r5 sf1 | review r5 | the token is readable in the CLI child's environment by the owner's user (`ps -E`, review r5's measurement), stated in "does not do" and crewkit's plan | none: a claim corrected |
| r5 sf2 | review r5 | a canary token through four failure hours; `agent.log`, `runs.jsonl`, the `error` field, deadline files and a local MLflow store scanned; a positive control in the fake; `error` never takes a `repr` or chained cause | `test_token_scan.py` (log `options.env`; `repr(err)` in `error`; env on the span); `test_route_live.py` (trace leg) |
| r5 sf3 | review r5 | budget overruns 1305 s and 1204 s fixed by sizing each turn at its connect; worked cases in "Budget" | `test_budget.py` |
| r5 sf4 | review r5 | 401 to 404 no longer go direct after the prompt; the whole status list is dropped | `test_route.py` |
| r5 nit | review r5 | `started` line before the deadline is armed | `test_deadline.py` leg d (arm first) |
| owner fallback | decisions.md, 2026-11-17 r6 | "Fall back only before the prompt": `wants_fallback` true only for crewkit's pre-check exception | `test_route.py`; `test_fallback.py` |
| owner route | decisions.md, 2026-11-17 r6 | `CREW_LLM_BACKEND=plan` with `CREW_LLM_ROUTE=databricks-gateway`; no `gateway` backend | `test_launchd_plist.py`; crewkit `test_resolve_route` |
| owner principal | decisions.md, 2026-11-17 r6 | data and MLflow as `weather-signal-agent`, gateway token the owner's; stage 5 records the attempt; fallback to one principal with the README naming the gap; change 14 | `test_agent_identity.py` (grant `MODIFY` on `gold.signal`; Connect on the owner's profile); `test_tracing_optional.py` (bare `databricks` URI) |
| framing r2 G1 | framing r2, change 1 | "Identity, per surface": Connect and MLflow as the principal's profile, the gateway token the owner's; `MODIFY` on `gold.agent_runs` in change 14; keyring sentence corrected for M2M; the pair pinned in the plist | `test_launchd_plist.py` (set `DATABRICKS_CONFIG_PROFILE`); `test_agent_identity.py` |
| framing r2 G2 | framing r2, change 2 | agent-only provider service `workspace.default.weather_signal_agent`, created 2026-11-17 and kept; tests and the eval set `claude_subscription`, so their calls can't land in the soak's join whenever they run; soak joins on the agent's service | `test_launchd_plist.py` (service `claude_subscription`) |
| framing r2 G3 | framing r2, change 3 | relayed mode stated as documented for `ug claude` and measured, not documented, here, endpoint and `relayed` field from API errors, under "does not do", Risks (change 9) and the design note; move path restated as a principal-run job on an API-key provider service, needing crewkit's `route_not_built:api` built | crewkit `test_resolve_route` (`route_not_built:api`) |
| framing r2 G4 | framing r2 | `set_active_model` not taken: each `gold.agent_runs` row carries `agent_version`, `prompt_sha` and `trace_id`, so any trace gets its version by a Delta join (the span itself is tagged only `as_of`, `run_id`, `backend`, `cli_version`); `set_active_model` would add an external LoggedModel to the experiment for one local process, not a registry step (MLflow 3.18.0, per framing r3) | none |
| framing r2 change 4 | framing r2 | the `account` line corrected: documented in the TypeScript reference (`AccountInfo`), `apiProvider` undocumented | none: text |
| crewkit framing r2 names | crewkit framing r2 | Databricks-only names: `CREW_DATABRICKS_*`, `DatabricksGatewayUnavailable`, `databricks_gateway_*` codes, `databricks_service`, route `databricks-gateway` | crewkit `test_resolve_route`, `test_databricks_preflight` |
| gateway judge | gateway findings step 5 | judge on `system.ai.gpt-oss-120b`; the old endpoint name refuses | `evals/agent/run_eval.py` |

## Build (2026-11-17, branch `agent` off `foundation` 6ff283f)

Built in `~/Developer/tempstock/databricks/weather-signal-agent`; evidence in
`evidence/2026-11-17/agent-build/`. What the build did that this plan doesn't say:

- **Trace id, not span id (UI review M4).** `Tracer.start` returns `span.trace_id` (`tr-` and 32
  hex), which `mlflow.get_trace` resolves; the run row and every `recommendations` row carry it.
  `test_tracing_optional` (a fake span with both ids) and `test_trace_id` (real MLflow file store,
  `get_trace` on the row's id) go red when the span id is stored. Measured live: four run rows, each
  `tr-` and 32 hex. Until foundation change 10 gives `agent_runs` a `trace_id` column it sits in
  `detail` as JSON, so the UI reads `detail:trace_id` until then.
- **crewkit** from `git+https://github.com/deliciousmonster/crewkit.git@v0.16.0`, extras
  `agent-sdk,databricks`, in an `agent` extra so the jobs' wheel never carries the SDK.
- **Deadline backstop.** `faulthandler`'s dump was measured hanging once mid-dump while MLflow's
  telemetry thread ran; a watchdog process SIGKILLs the worker 15 s past the deadline.
- **launchd's group kill is SIGTERM only (measured).** A job child that ignores SIGTERM lived on
  after the job exited, with or without `ExitTimeOut`; `scratch/r5` measured only a child that
  dies on SIGTERM. So the watchdog ignores SIGTERM itself and, when the worker leads its process
  group (as under launchd), SIGKILLs the group once the worker is gone. `test_launchd_job` leg b
  failed before this and passes after; `test_deadline`'s group-leader leg holds it off launchd.
- **MLflow** telemetry off in the worker (it posted to MLflow's host on the first run), and the
  worker `chdir`s to its cache, since `mlflow.anthropic.autolog` writes `.claude/mlflow/` under the cwd.
- **Budget floor** applies to the hour's remainder, not to the cap, so an injected short cap works.
- **`guard_hold`** is an outcome: the foundation's contract requires the guard read.
- **Foundation changes needed, not made:** 10 (the full `agent_runs` columns and its `outcome` and
  `route` CHECKs; `test_agent_runs_table`'s two CHECK legs fail until then, as expected), 11 (drop
  `:confidence`), 12 (`llm_route` on `recommendations`; bound only when the column exists),
  `dev_gold.recommendations_eval` (`run_eval.py` refuses without it), and a README pointer to
  `docs/agent.md`.
- **Identity** fell back to the `weather-signal` profile: the agent principal has no OAuth secret,
  and creating one is the owner's act (`docs/agent.md` has the steps).
- **Tests.** `test_launchd_job` leg b takes a 12 s deadline, not 2 s, because the worker's start
  runs past 2 s. `test_token_scan` gained a fifth hour, a clean gateway hour, without which logging
  the child's env stayed green. `test_route_live` scans the local MLflow store's files rather than
  calling `get_trace`; `test_trace_id` does that offline.
