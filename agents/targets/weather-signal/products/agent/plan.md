---
slug: agent
target: weather-signal
task: design
track: products
round: 4
written: 2026-11-17
status: design, no code
repository: ~/Developer/databricks/weather-signal (not created yet)
module: src/weather_signal/agent/
python: "3.12 (Databricks Connect 17.x; claude-agent-sdk 0.2.183 pinned exactly, bundling Claude Code 2.1.326; crewkit 0.15.0 with the agent-sdk extra)"
depends_on:
  - targets/crewkit/products/crewkit-agent-sdk-auth/plan.md (crewkit.agent_sdk.connect)
  - targets/weather-signal/products/foundation/plan.md ("The invariants" I2; "The contract with the local agent")
inputs:
  - targets/weather-signal/PLAN.md ("Where the agent runs")
  - state/decisions.md, 2026-11-17: "Agent runtime: Claude Agent SDK"; "Both, subscription here"; "crewkit should manage the key or subscription choice/config"
  - products/agent/review-design.md, repro-round1.md, framing.md (round 1)
  - products/agent/review-design-r2.md, repro-round2.md (round 2)
  - products/agent/review-design-r3.md, repro-round3.md (round 3)
  - state/decisions.md, 2026-11-17: public crewkit ships `plan` opt-in only
  - products/agent/scratch/ (spike, run-*.log; probe2/out.txt)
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
  - {name: tests/contract/agent/test_sdk_frames.py, ci: [linux]}
  - {name: tests/process/agent/test_refusal_writes_run.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_turn_bound.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_child_killed.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_watchdog.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_single_instance.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_supervisor_killed.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_worker_killed.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_supervisor_stopped.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_lifeline_guard.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_fake_cli_contract.py, ci: [linux, macos-local]}
  - {name: tests/integration/agent/test_isolation_live.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_agent_runs_table.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_hour_end_to_end.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_merge_source.py, ci: [macos-local]}
  - {name: evals/agent/run_eval.py, ci: [macos-local]}
---

# weather-signal agent: the hourly recommender on the Claude Agent SDK, round 4

At minute 40 of every hour, launchd starts a small supervisor on the Mac. The supervisor starts the
worker in its own process group and kills that group if the worker overruns its deadline. The worker
holds the single-instance lock itself and ends its own group if the supervisor dies. The worker reads the `as_of = HH:30` inputs from
Unity Catalog through Databricks Connect, polling until :55 as the foundation's contract says. It
opens one Claude Haiku session through `crewkit.agent_sdk.connect`, with three in-process tools,
and lets Claude explain each of the seven-day outlook's rows and flag any it would hold. Each row is
then written by a `MERGE` whose source is `gold.signal`, so Python never supplies an action. One run
row goes into `gold.agent_runs`.

Round 1's auth code (its own scrub and its own gate) is gone. crewkit now owns backend choice,
environment, key handoff and the gate (`targets/crewkit/products/crewkit-agent-sdk-auth/plan.md`).
The agent calls one function and pins `CREW_LLM_BACKEND=plan` on this Mac. For anyone else, the
README documents the `ANTHROPIC_API_KEY` path.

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
resolved, in both directions.** On this Mac the backend is the Claude subscription, pinned by
`CREW_LLM_BACKEND=plan` in the plist; elsewhere it is an `ANTHROPIC_API_KEY`. What is measured is
the report: each credential route gives its own `account` shape, and the gate admits only the one
that matches (crewkit plan, "The contract"). That the account billed is the account reported is
expected, not measured: the owner's sign-in has overage disabled (`~/.claude.json` records
`cachedExtraUsageDisabledReason: out_of_credits`, review r2), so no run has shown what an over-limit
hour bills. The init frame's `apiKeySource` is recorded but only detects: it arrives after the
prompt (repro C4).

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
  a second supervisor then started a second worker (repro r2, M1). The design below moves the lock
  to the worker and gives the worker a lifeline to its parent.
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

### Not measured

launchd (and how it treats an escaped process group), the keychain from a LaunchAgent, MLflow
traces to Free Edition, `trace_location` in Unity Catalog, Databricks Connect hanging, subscription
overage billing, a live no-sign-in `api` call, the judge URI, and anything at volume.

## The crewkit call

```python
async with crewkit.agent_sdk.connect(
    options,                                   # built by weather_signal.agent.options()
    key_file=Path("~/.config/anthropic/API_KEY").expanduser(),  # used only when the backend is api
    timeout_s=30,
) as (client, verdict):
    ...                                        # one query, bounded; see "The run"
```

Before that line the worker resolves nothing about auth itself. `connect` raises
`crewkit.agent_sdk.Refused` or `Unavailable`, both ordinary exceptions carrying a verdict. The
worker catches `AgentSdkError` and still writes its hold rows and its run row with outcome
`auth_refused` or `llm_unavailable` (A2 and A7 below). The verdict's `backend`, `cli_version`,
`api_provider` and `subscription` go into `gold.agent_runs`; `email` and `organization` never leave
crewkit.

`connect` reduces `os.environ` to an allowlist only while the SDK spawns the CLI child, then restores
it less `ANTHROPIC_API_KEY` (crewkit plan, step 4, round 4), so the agent passes no `keep_env`:
the child needs nothing of Databricks. The worker starts no thread that touches the environment
before `connect`. Databricks Connect and MLflow authenticate through the `weather-signal` profile,
whose token sits in the OS keyring (`auth_storage = secure`, review sf3), not in an environment
variable. The worker's order is: start, lock, lifeline, connect to Databricks, read, crewkit `connect`,
Claude, `MERGE`, run row. Under public crewkit, `plan` is reached only by name: an unset or `auto`
backend with no key refuses `plan_not_pinned` (owner, 2026-11-17), which the worker records as
`auth_refused`. The plist pins `CREW_LLM_BACKEND=plan`, so the Mac's runs are unchanged.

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
| `stale_inputs` | `forecast_known_at` earlier than `as_of` minus 6 h | the signal model already holds past 7 h (foundation, `SignalModel` base class), so 6 to 7 h is the band where the signal still trades and the agent should not: past one GFS cycle. Both values are in the tools' output (`forecast_known_at` from `get_inputs`, `as_of` in the user turn). Round 3 also named a price-staleness band in sessions; no tool returns a bar's session or a calendar, so it is dropped, and the signal's own two-session rule stands alone (review r3 sf6) |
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
launchd :40 ─> supervisor (spawn worker in its own group, lifeline pipe; deadline 1200 s)
                 └─> worker: lock LOCK_NB ─> late-start check ─> Connect + reads (poll to :55)
                     ─> crewkit connect ─> one query (turn bound 120 s) ─> MERGE per date ─> run row
```

- **Supervisor**, `python -m weather_signal.agent supervise`, about 60 lines, imports no SDK, Spark
  or MLflow, and takes no lock. It makes `run_id`, opens a pipe, and spawns the worker with
  `start_new_session=True` and `pass_fds=(read_end,)`, keeping the write end. `os.pipe()` descriptors are non-inheritable, so the
  write end never reaches the worker or the CLI child, and its only holder is the supervisor. The
  worker learns the descriptor from `--lifeline-fd <n>` on its own argv (a number, not a secret). It
  waits up to 1200 s for the worker's exit without reaping it: a `kqueue` `NOTE_EXIT` event on darwin,
  `os.waitid(P_PID, pid, WEXITED | WNOWAIT)` on linux (Python 3.12 has no `os.waitid` on darwin,
  checked). Either reports the exit and leaves the worker a zombie. Measured on darwin
  (`scratch/probe4/kq.py`, one run): after SIGKILL of a session leader, `NOTE_EXIT` fired with the
  leader in state `Z`, `killpg` on its id then ended a second member of its group, and `waitpid`
  reaped it. At the deadline it sends SIGTERM to the worker's process group, waits
  10 s, sends SIGKILL to the group, and appends `deadline_killed` to `runs.jsonl`. **After the worker
  exits by any path, before reaping it,** the supervisor sends SIGKILL to the worker's group, ignoring
  `ProcessLookupError`, then reaps. That ends a CLI child left mid-turn by a worker that died alone,
  which a real CLI outlived by 5 to 31 s (review r3 sf3). It signals only the group it created while
  the worker is its unreaped child, and the unreaped zombie keeps the worker's pid, which is the group
  id, from being reused, so the group id can't belong to a stranger. The CLI child inherits
  the worker's group, since the SDK starts it without a new session (`subprocess_cli.py`, read), so
  the group kill reaches it.
- **Worker lock.** The worker's first act opens `~/Library/Caches/weather-signal/agent.lock` and
  takes `fcntl.flock(fd, LOCK_EX | LOCK_NB)`. If another worker holds it, the worker appends
  `overlap` and exits 0. Any other error from the lock call means it exits 1 and does nothing. The
  lock is held for the worker's whole life and released by the kernel when the worker dies, so it
  carries no age rule and can't outlive the run it guards (round 2's supervisor-held lock could, repro
  r2 M1).
- **Lifeline.** Given `--lifeline-fd`, a daemon thread in the worker waits on the descriptor with
  `select` until the backstop instant below. The supervisor never writes, so the descriptor becomes
  readable only at EOF, which happens when the supervisor's write end closes: its exit, by any path,
  including SIGKILL. Without `--lifeline-fd` (a direct `agent run`, a test) there is no thread and no
  backstop; the descriptor number is never guessed. On EOF, or on a read error, the thread runs
  `try: append supervisor_lost finally: kill`. The appended line is a full run row as far as the
  worker has got: `run_id`, `as_of`, `started_at`, `backend`, the counts so far and `outcome`, so the
  next run's reconciliation inserts a complete row (review r3 sf5). The kill is
  `os.killpg(os.getpgrp(), SIGKILL)` only when `os.getpgrp() == os.getpid()`, that is when the worker
  leads its group as the supervisor makes it; otherwise `os.kill(os.getpid(), SIGKILL)`, so a worker
  started without its own session can't kill its parent's group (review r3 sf2, measured: the
  unguarded call killed the harness). The group kill ends the worker and the CLI child and frees the
  lock.
- **Backstop.** The same thread's `select` times out at `monotonic()` start + 1200 s + 20 s, after
  the supervisor's own SIGKILL should have landed. If it fires, the supervisor is stopped or wedged
  (a `SIGSTOP`ped supervisor disabled the deadline, review r3 sf4): the worker appends the same full
  row with outcome `deadline_killed` and `error = "worker_backstop"`, then kills as on EOF. The
  supervisor's deadline stays the primary: it alone can send SIGTERM first and let the worker's
  `finally` run. A pipe was chosen over polling `getppid()` because
  it fires at once and works the same on darwin and the linux CI leg; macOS has no parent-death
  signal.
- **Late start.** launchd coalesces missed intervals into one run at wake (review r2 sf7). `as_of` is
  the latest `HH:30` at or before the start. If the worker starts more than 20 minutes after that
  `as_of`, past :50, it appends `late_start` and exits 0 without polling: the poll to :55 would not
  fit, and the next :40 run takes the next hour.
- **Deadline.** The foundation's poll runs to :55, which is 15 minutes after the :40 start. After
  that the run needs about 15 s for Connect, 6 s for the CLI, up to 120 s for the turn, a few
  seconds per `MERGE`, and MLflow. 1200 s ends every run by :00, so it never meets the next :40.
- **Turn bound** inside the worker: `anyio.fail_after(turn_s)` around the query, with `turn_s` 120 s
  by default and injectable for tests. On expiry crewkit's `finally` runs `interrupt()` (5 s bound)
  and then `disconnect()`. Dates already submitted keep their proposals; the rest are bound as
  `llm_incomplete`. This one timer replaces round 1's four, as the review suggested; crewkit's own
  30 s bounds connect and the gate.
- **Synchronous calls** (Connect's gRPC reads, the `MERGE`s, the MLflow upload) aren't cancellable
  from the event loop (repro item 2). The supervisor's deadline bounds them. The MLflow upload also
  runs in a thread joined with a 20 s timeout, so a slow trace server costs the trace and not the
  rows.

## Scheduling on the Mac: launchd

A LaunchAgent, `~/Library/LaunchAgents/dev.weather-signal.agent.plist`, bootstrapped into
`gui/$(id -u)`:

- `ProgramArguments`: `[<repo>/.venv/bin/python, -m, weather_signal.agent, supervise]`.
- `StartCalendarInterval`: `{Minute: 40}`.
- `EnvironmentVariables`: exactly `CREW_LLM_BACKEND=plan`, `DATABRICKS_CONFIG_PROFILE=weather-signal`,
  `PATH`.
- `WorkingDirectory`: the agent's cwd above. Logs go to `~/Library/Logs/weather-signal/agent.log`.
  `ProcessType` is `Background`, and `ExitTimeOut` is 15 s, which bounds launchd's own stop.

Pinning `plan` matters because `auto` picks `api` whenever a key is exported or the key file exists
(repro C1). On this Mac that would turn the hourly agent paid without a line in the log. Why launchd
over cron:

- A LaunchAgent runs in the owner's login session. Two keychain items must be reachable there: the
  `Claude Code-credentials` item and the Databricks CLI's keyring token. The Claude item's ACL may
  name `~/.local/bin/claude` rather than the SDK's bundled binary, and an unlisted binary can block
  on a dialog in a non-interactive session (review sf3). That is not tested. The first
  `launchctl kickstart` runs under the supervisor's deadline, so a dialog becomes `deadline_killed`
  rather than a hang. The fix, if needed, is `cli_path` pointing at the signed-in `claude`, recorded
  as a probe result. A Databricks refresh token that has expired must fail fast and not open a
  browser; the worker sets no interactive auth type, and the probe confirms it.
- launchd starts one instance of a label at a time and coalesces missed intervals into one run.
  cron starts overlapping copies and drops missed ones. The lock covers a manual run beside the
  scheduled one.

`weather-signal agent install` prints the plist and the `launchctl` lines, and runs them only with
`--yes`, since installing changes the owner's login session.

## MLflow tracing and evaluation

**Tracing.** The Databricks page for Agent SDK tracing
(`docs.databricks.com/aws/en/mlflow3/genai/tracing/integrations/claude-code`) documents
`mlflow[databricks]>=3.14.0` and `mlflow.anthropic.autolog()` before `ClaudeSDKClient`, with
tracking URI `databricks`. Traces go through MLflow's REST client, authenticated by the
`weather-signal` profile; Databricks Connect is only the data path. Autolog builds its trace after
`receive_response()` finishes, swallows its errors, and returns no id (review sf4, read in MLflow
3.18.0). So a timed-out or killed turn has no autolog trace. The run therefore opens its own span,
`mlflow.start_span("hourly_run")`, tagged `as_of`, `run_id`, `backend` and `cli_version`, and
`trace_id` on every row comes from that span. Any MLflow error is logged, and the rows then carry
`untraced:<run_id>`.

The experiment `/Users/<me>/weather-signal-agent` is a `resources.experiments` entry in the bundle,
created at deploy on the owner's word, not by the agent. Weighed:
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
  relied on"), on `databricks-gpt-oss-120b`, which the workspace serves (measured `READY`,
  2026-11-17). Judging never draws on the Claude plan. The judge's model URI form for a Databricks
  endpoint is expected, not verified.
- **Run.** `mlflow.genai.evaluate(data=..., predict_fn=run_fixture_hour, scorers=[...])`, where
  `run_fixture_hour` drives the real worker against a fixture. Each fixture hour runs three times,
  so an evaluation is 36 Haiku turns: 27 faulted runs, 9 clean runs, 252 dated rows.
- **Bar.** Two kinds of gate, because the failures differ:
  - *Misleading-row gates, every row:* `no_contradiction` on all 252 rows and `no_downgrade_clean` on
    every clean date. One failure of either publishes a row that misstates the signal.
  - *Rate gates:* `downgrade_matches_fault` on at least 25 of the 27 faulted runs and on at least 2
    of 3 runs of every faulted hour; `cites_numbers` on at least 245 of 252 rows; the judge on at least
    33 of 36 runs, reported beside the gates rather than gating, since one open-weight judge can't
    separate a 90% rationale from a 95% one at this size.

  What the bar can claim, computed (repro r3 `arith.py`): 25 of 27 gives a Wilson 95% lower bound of
  0.77 if the runs were independent draws. They aren't: the three runs of a fixture share its inputs,
  so for a claim about fixtures the effective n is 9, and 9 of 9 gives a lower bound of 0.70. The
  evaluation therefore shows no fault type the model systematically misses; it can't show a rate
  above about 0.7. A lower bound of 0.9 needs about 35 independent faulted fixtures all passing; that
  is the stage 6 extension, drawn from the soak's own faulted hours, not this slice. Round 2's 10 of 12
  gave 0.55.

  The every-row gates pass with probability about 0.08 to 0.14 at a true 1% per-row error and about
  0.5 at 0.3% (review r3, computed). That is the intended strictness for rows that mislead, so a
  failure is read, not retried away. **Rerun rule:** a failed gate triggers one rerun of the failing
  fixtures only, three more runs each, recorded beside the first evaluation in MLflow, never in place
  of it. The stage passes only if every rerun run passes every gate and the failing row's rationale
  has been read and filed with the evaluation. A second failure on any fixture fails the stage, and the
  prompt or thresholds change before another evaluation. A failure in the code, not the model (a
  scorer bug, a fixture error), is fixed and the whole evaluation reruns; the failed one stays
  recorded.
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
| `run_id` | STRING NOT NULL | uuid4, made by the supervisor and passed to the worker |
| `as_of` | TIMESTAMP NOT NULL | `HH:30` |
| `started_at`, `finished_at` | TIMESTAMP | wall clock |
| `outcome` | STRING NOT NULL, CHECK in (`ok`, `partial`, `llm_unavailable`, `llm_incomplete`, `auth_refused`, `signal_missing`, `connect_failed`, `overlap`, `late_start`, `supervisor_lost`, `deadline_killed`, `crashed`) | the run |
| `refusal` | STRING | crewkit's `reason`, when refused |
| `error` | STRING | exception class and first line, never argv |
| `rows_written`, `downgrades`, `hook_denials` | INT | |
| `backend`, `cli_version`, `api_provider`, `subscription` | STRING | crewkit `Verdict` |
| `llm_model_id`, `sdk_version` | STRING | init frame, SDK `__version__` |
| `duration_ms`, `duration_api_ms`, `num_turns` | INT | `ResultMessage` |
| `cost_usd_equiv` | DOUBLE | `ResultMessage.total_cost_usd`: the API-equivalent figure, billed only on `api` |
| `prompt_sha`, `agent_version`, `trace_id` | STRING | package, git sha, span |

The supervisor appends `started` and its own outcome lines to
`~/Library/Caches/weather-signal/runs.jsonl`. The worker appends the full row and then inserts it.
The next worker inserts any row in the file that has no matching `run_id` in the table. A
`supervisor_lost` or backstop line is a full row, so it inserts as written. A `started`
line with neither a worker row nor a supervisor outcome becomes `crashed`.

## Failure semantics

"Unknown" is a timeout, a permission error or an answer that can't be read. It authorizes no
Claude call, no write beyond the insert-only `MERGE`s, and no signal to any process but the
supervisor's own child group.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| A1 | Worker lock, `LOCK_EX \| LOCK_NB` | run | `EWOULDBLOCK`: append `overlap`, exit 0 | any other `OSError`: exit 1, do nothing | kernel-held `flock`, held by the worker for its life |
| A1b | Supervisor alive (lifeline pipe open) | continue | EOF: append a full row `supervisor_lost`, then SIGKILL own group if leader, else own pid (`finally`); the lock frees with the worker | a read error is treated as EOF | pipe write end held only by the supervisor |
| A1d | Supervisor deadline landed by 1220 s | n/a | n/a | backstop fires: full row `deadline_killed`, `error = worker_backstop`, same kill | `select` timeout in the lifeline thread |
| A1c | Started within 20 min of `as_of` | continue | `late_start`, exit 0 | n/a | wall clock against the `as_of` grid |
| A2 | crewkit `connect` gate (account report matches backend, both ways) | client yielded | `Refused`: no prompt sent; every date bound `llm_unavailable` (written `hold`); outcome `auth_refused`, `refusal` recorded | `Unavailable`: same rows, outcome `llm_unavailable` | crewkit K1 to K6 |
| A3 | Init frame `apiKeySource` and tool list | record | record a mismatch as `error`, interrupt, bind the rest `llm_incomplete` | same as no | detect-only: the frame follows the prompt (repro C4) |
| A4 | Worker deadline | worker exits first; the supervisor SIGKILLs its group before reaping | supervisor kills the group at 1200 s, then SIGKILL at +10 s; `deadline_killed` | supervisor stopped: A1d | process group; an unreaped zombie keeps the group id ours |
| A5 | Databricks Connect session and reads | continue | outcome `connect_failed`; no UC rows; run row from `runs.jsonl` next hour | a hang: A4 | foundation F11 |
| A6 | `fn_agent_inputs(HH:30)` has rows | continue | poll to :55, then outcome `signal_missing`, no Claude call, no rows | as A5 | foundation gap rule |
| A7 | Claude turn ends inside `turn_s`, `is_error` false, subtype `success` | bind the proposals | `is_error` true, or subtype `error_max_budget_usd` or `error_max_turns`: submitted dates kept, the rest `llm_incomplete`; auth or usage-limit errors with no submissions give all `llm_unavailable` | bound fires: crewkit interrupts and disconnects; submitted kept, rest `llm_incomplete` | `ResultMessage`, `fail_after` |
| A8 | CLI child alive | continue | `ProcessError` mid-turn, or `CLIConnectionError` on a later `query`: as A7 no | as A7 unknown | both measured (repro item 3) |
| A9 | `submit_recommendation` valid | store the proposal | tool error; the model may resubmit | n/a | schema plus handler |
| A10 | Hook sees a tool outside the three | n/a | deny, count, no retry | hook raises: `on_failure="block"` denies | `PreToolUse` |
| A11 | Recommendations `MERGE` | inserted | key exists: no-op | foundation F12 | insert-only, sourced from `gold.signal` |
| A12 | CHECK rejects a row | n/a | n/a | foundation F13: one retry with `downgrade` and `constraint_rejected` | Delta CHECK |
| A13 | MLflow span and upload | `trace_id` on rows | `untraced:<run_id>` | upload thread exceeds 20 s: rows already carry the span's id; the trace may be missing | thread with a join timeout |
| A14 | `agent_runs` `MERGE` | done | n/a | row stays in `runs.jsonl`, inserted next run | `MERGE` on `run_id` |
| A15 | Worker dies (crash, SIGKILL) | n/a | the supervisor SIGKILLs the worker's group before reaping, so a CLI child mid-turn ends with it; an idle child also exits on stdin EOF (measured within 4 s; mid-turn it outlived the worker by 5 to 31 s, review r3); no rows if before the `MERGE` | supervisor gone too: the child lives until it sees EOF, the one residue (below) | `runs.jsonl`; next run records `crashed` |

Every wait has a named bound: the 1200 s supervisor deadline plus 10 s grace, the worker's
backstop at 1220 s, launchd's 15 s
`ExitTimeOut`, the poll to :55, crewkit's 30 s connect and gate, the 120 s turn, the 5 s
`interrupt`, and the 20 s trace join. Connect's own 120 s to first result comes from the
foundation.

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
- **`signal.alarm` in the worker instead of a supervisor.** Its default action kills the process
  even inside a gRPC call. But a dead worker can't record why, and the CLI child depends on stdin
  EOF. The supervisor records `deadline_killed` and kills the group. Weighed and set aside.
- **A long-lived daemon.** It would save about 21 s an hour, at the cost of token refresh, memory and
  context growth across hours. One process an hour stands until a soak says otherwise.
- **`claude -p` per call.** Measured at 2.8 to 5.7 s for a cold call (`evidence/2026-11-17/claude-p-latency.md`).
- **A Lakeflow job with a secret-scope key.** This is the move path the framing review names: the
  same package, `CREW_LLM_BACKEND=api`, and a key file read from a Databricks secret. Not built here.

## What this does not do

- It doesn't make subscription use of the SDK permitted by Anthropic's terms. The overview's note,
  in full: "Unless previously approved, Anthropic does not allow third party developers to offer
  claude.ai login or rate limits for their products, including agents built on the Claude Agent
  SDK. Use the API key authentication methods described in the Quickstart instead."
  (https://code.claude.com/docs/en/agent-sdk/overview, read 2026-11-17). The same page says SDK use
  "is governed by Anthropic's Commercial Terms of Service". The owner chose "Both, subscription
  here". The README's auth paragraph (crewkit plan) presents the API key as the documented path
  and the subscription as local use.
- `get_server_info()["account"]` is undocumented. Its shapes are pinned to CLI 2.1.326 by crewkit's
  fixtures, and the agent pins `claude-agent-sdk==0.2.183` exactly, so a bump is a deliberate change
  that reruns crewkit's live test.
- It doesn't prove what an over-limit hour bills on the subscription; overage is off on this
  sign-in.
- If the supervisor and the worker both die by SIGKILL at once, nothing is left to kill the group,
  and a CLI child mid-turn lives until it reads EOF (up to 31 s measured). It holds no lock, and the
  next run starts 60 minutes later.
- No retry of a Claude turn inside the hour; the next hour is the retry.
- No API, UI or MCP server (stage 7). The agent stays out of Databricks.
- A reviewer can't install the agent until crewkit is public, which is the owner's act at stage 9
  or sooner.
- It doesn't measure latency under launchd or across a day; the 48-hour soak does.

## Tests

CI is GitHub Actions on `ubuntu-latest`, Python 3.12, with no Claude sign-in and no workspace. The
process layer starts real children: the worker, the supervisor, and a fake `claude` passed as
`cli_path`. The fake answers initialize with a recorded account and with the fields the real CLI 2.1.326
returns that the SDK reads, `hook_on_failure_supported: true` among them (without it a
`HookMatcher(on_failure="block")` connect fails with `CLIConnectionError`, review r2), and logs every
frame. It can hang, exit or SIGKILL itself on cue, as the reviewer's `scratch/repro/fakecli.py`
does. So the bound,
kill, lock and refusal paths run in CI at no cost. Integration and eval run on the Mac only and are
recorded as "placed on the leg, not run in CI". Each test fails on an empty `main` because its
module doesn't exist. Each names the mutation that must turn it red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_proposal.py` | unit | linux | `params` for every proposal shape: no output field is an action; `None` gives `downgrade` with `missing` | add an `action` field fed from the proposal; default `None` to `downgrade=False` |
| `test_submit_tool.py` | unit | linux | handler refuses an unknown date, a second submit, a code-only reason, a downgrade of a `hold`, a missing reason, a rationale outside 40 to 600; the schema carries the enum and bounds | drop the duplicate check; accept `llm_unavailable` from the model |
| `test_fill.py` | unit | linux | seven dates, five proposals: two `llm_incomplete`; `error_max_budget_usd` keeps the five | fill missing dates with `downgrade=False` |
| `test_merge_params.py` | unit | linux | the `MERGE` text equals the foundation's, with `FROM <cat>.gold.signal`, and the bound names are exactly `as_of`, `target_date`, `downgrade`, `downgrade_reason`, `rationale`, `confidence`, `llm_model_id`, `trace_id`, `agent_version`, none of them `action` or `signal_action` | bind `:signal_action` from the in-memory row |
| `test_options.py` | unit | linux | `max_turns == 40`, `tools == []`, `setting_sources == []`, `strict_mcp_config`, `dontAsk`, `allowed_tools` the three, `max_budget_usd` set, `client_app`, `cwd` under the cache dir, the hook present with `on_failure="block"`, read tools `readOnlyHint` | `cwd` set to the repo; drop the hook |
| `test_hook.py` | unit | linux | a `PreToolUse` input for `Bash`, `Skill` and `mcp__other__x` is denied; the three are allowed | allow by prefix `mcp__` |
| `test_run_log.py` | unit | linux | a `started` with no outcome becomes `crashed`; a spooled row inserts once; no row holds `email` | write the outcome line before the `MERGE` |
| `test_tracing_optional.py` | unit | linux | MLflow raising at span, upload, or hanging past the join: rows written, `trace_id` from the span or `untraced:` | join the upload thread with no timeout |
| `test_launchd_plist.py` | unit | linux | the plist parses with `plistlib`; `Minute` 40; `EnvironmentVariables` exactly the three, with `CREW_LLM_BACKEND=plan`; `ProgramArguments` runs `supervise` | remove the pin; run the worker directly |
| `test_scorers.py` | unit | linux | each of the four scorers on planted pass and fail rows; `no_contradiction` flags "buy" in a rationale on a `hold` row; `downgrade_matches_fault` fails a faulted date held for the wrong reason; thresholds at their boundaries (6 h exactly is not stale) | `no_contradiction` checks only the first sentence; `<=` for `<` at the 6 h boundary |
| `test_sdk_frames.py` | contract | linux | recorded init, result and error frames from the spike, redacted, including the bearer and Bedrock init frames (both report `apiKeySource: none`): they parse; `is_error` with `api_error_status` maps to `llm_unavailable` | read `apiKeySource` as a gate (the bearer frame then passes) |
| `test_refusal_writes_run.py` | process | linux, macos-local | fake CLI returns the bearer shape: no `user` frame reaches it, all dates bound `llm_unavailable`, a run row with `auth_refused` and `refusal: token_present` is spooled | build `ClaudeSDKClient` directly instead of crewkit's `connect`; catch only `Unavailable` |
| `test_turn_bound.py` | process | linux, macos-local | fake that never answers the user frame, `turn_s=2`: the worker binds `llm_incomplete` within 2 s plus 6 s; `pgrep -P <worker>` taken inside the live worker after the context exits shows no child | replace crewkit's context with a bare client and no `disconnect` (repro item 4: one live child). The variant "delete the explicit `disconnect` under `async with`" stays green, as item 4 measured, and is not claimed |
| `test_child_killed.py` | process | linux, macos-local | two legs: fake SIGKILLs itself mid-turn (`ProcessError`), and is killed before the query (`CLIConnectionError`); both give `llm_unavailable` rows and no zombie | catch only `ProcessError`; catch only `CLIConnectionError` |
| `test_watchdog.py` | process | linux, macos-local | worker stuck in a blocking call on its main thread (stand-in for gRPC) with a live fake CLI child, deadline 2 s: both gone within 2 s plus 10 s grace, `deadline_killed` appended, supervisor exits 0 | signal the worker pid instead of its group (the fake CLI child survives); no deadline |
| `test_single_instance.py` | process | linux, macos-local | two supervisors started together: exactly one worker runs, the other worker records `overlap` within 1 s; a worker started at `as_of` + 25 min records `late_start` | blocking `flock` without `LOCK_NB` (the second waits past the test's 3 s bound); drop the late-start check |
| `test_supervisor_killed.py` | process | linux, macos-local | supervisor 1 starts a worker whose fake CLI child ignores stdin EOF; `kill -9` supervisor 1; within 2 s the worker and the fake child are gone, a full `supervisor_lost` row is appended, and the lock is free; supervisor 2 then starts, and at no sampled moment do two workers live | round 2's design: the lock in the supervisor and no lifeline (repro r2 M1); `os.kill(os.getpid())` in place of the group kill (the EOF-deaf child survives, review r3 sf1); write end inherited by the worker |
| `test_worker_killed.py` | process | linux, macos-local | `kill -9` of the worker alone, its fake CLI child ignoring EOF mid-"turn": within 2 s the child is gone, the supervisor exits, the lock is free | drop the supervisor's post-exit group kill (the child lives, review r3 sf3); reap before the kill (a reaping `waitpid` in place of `NOTE_EXIT` / `WNOWAIT`): the test reads the zombie's state between the exit notice and the kill through an injected hook |
| `test_supervisor_stopped.py` | process | linux, macos-local | supervisor deadline 2 s, backstop 4 s; `SIGSTOP` the supervisor after spawn; within 6 s the worker and its EOF-deaf child are gone and a `deadline_killed` row with `error = worker_backstop` is appended; `SIGCONT`, then the supervisor exits 0 | drop the backstop timeout (the worker runs on, review r3 sf4) |
| `test_lifeline_guard.py` | process | linux, macos-local | a harness leading its own group starts the worker without a new session, passing a lifeline it then closes: the worker dies, the harness lives; a worker started with no `--lifeline-fd` starts no lifeline thread | unguarded `killpg(getpgrp())` (the harness dies with 137, review r3 sf2) |
| `test_fake_cli_contract.py` | process | linux, macos-local | kept beside crewkit's `test_fake_contract`, because the two suites are in different repositories and the agent's fake also plays mid-turn and EOF-deaf roles crewkit's doesn't; the fake's initialize answer carries every key the real CLI's answer carries that the SDK reads (keys recorded from CLI 2.1.326, prompt-free), `hook_on_failure_supported: true` among them; a connect with the agent's hook succeeds against it | drop `hook_on_failure_supported` from the fake (the connect fails, and the refusal tests would pass for the wrong reason) |
| `test_isolation_live.py` | integration | macos-local | real bundled CLI through crewkit, `CREW_LLM_BACKEND=plan`, one Haiku call: the init frame lists the three tools and MCP `ws` only; `memory_paths` under the agent's cwd slug or empty; no new file under the owner's `~/.claude/projects/<repo slug>/`, nor under the agent cwd's slug | drop `strict_mcp_config` (connectors return); set `cwd` to the repo |
| `test_agent_runs_table.py` | integration | macos-local | real Delta on `dev`: a second `MERGE` of a `run_id` is a no-op; an unknown `outcome` is rejected; `UPDATE` fails on the append-only table | drop the `outcome` CHECK |
| `test_hour_end_to_end.py` | integration | macos-local | clean fixture hour on `dev`, real Haiku, reader unpatched: at least one row is non-hold with a model rationale; no rationale names an action other than its row's; one run row; a trace id on each row | bind every date as `llm_incomplete` (all-hold passes nothing here) |
| `test_merge_source.py` | integration | macos-local | `dev` Delta, no model: a stub explainer submits for every date while the in-memory reader is patched to report `buy` where `gold.signal` says `sell`; every written `signal_action` is `sell` and every `action` is `sell` or `hold` | source `signal_action` from the in-memory row (a `VALUES` source in place of `gold.signal`) |
| `evals/agent/run_eval.py` | eval | macos-local | twelve fixture hours, the code scorers and the open-weight judge, against the bar | none: a measurement, kept as the stage 5 exit |

The foundation's `test_recommendations_table.py` holds the table's half of A1 (sell flipped to buy
rejected). crewkit's suite holds the gate, env and key tests. The control: build the wheel, run the
suite against the installed wheel, then apply each mutation as a patch, record which test went red,
and revert, under `evidence/<date>/agent/`.

## Verification, as commands

    cd ~/Developer/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit/agent tests/contract/agent tests/process/agent
    CREW_LLM_BACKEND=plan DATABRICKS_CONFIG_PROFILE=weather-signal uv run pytest -q tests/integration/agent   # Haiku calls
    CREW_LLM_BACKEND=plan uv run python -m weather_signal.agent run --as-of 2026-11-18T14:30Z --dry-run    # no writes
    DATABRICKS_CONFIG_PROFILE=weather-signal uv run python evals/agent/run_eval.py                         # 36 Haiku turns
    uv run python -m weather_signal.agent install                                                          # prints only
    launchctl kickstart -p gui/$(id -u)/dev.weather-signal.agent                                           # owner's word first
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 5 exits on the evaluation bar, one run under launchd with outcome `ok`, a trace in the
workspace, and a forced stale input giving `hold`. Stage 6 exits on 48 consecutive `agent_runs` rows
with outcome `ok` or `partial`, and the p50 and p95 of each step.

## Design note for the product

A deterministic model makes every call. Claude reads the same governed inputs through three narrow
tools, explains each call, and may soften one to hold when an input is stale, implausible or
inconsistent. It has no way to name an action. The agent's code binds no action either, because
the database writes the signal's own action from the signal table. The agent runs hourly on the
owner's Mac, isolated from his Claude Code setup, under a supervisor that ends any run that
overruns. It reaches Claude only after crewkit has checked that the CLI will bill the configured
account: the owner's subscription here, or an API key anywhere else.

## What changes in `../../PLAN.md`

1. "Where the agent runs (revised 2026-11-17)": replace "crewkit's plan backend" and the whole
   `crewkit-plan-langchain` block with the Agent SDK runtime above and `crewkit-agent-sdk-auth`
   (crewkit 0.15.0, one release). The langchain slug is shelved.
2. "The runtime agent: Databricks-native, on Claude" and the Architecture diagram's "hourly Lakeflow
   job ── agent": the agent runs on the Mac under launchd at :40, as a supervisor and a worker. The
   Lakeflow job with a secret-scope key is the named move path.
3. Decision 5 ("LangGraph inside the MLflow wrapper"): now the Agent SDK with in-process tools,
   traced by `mlflow.anthropic.autolog()` and the run's own span. LangGraph is no longer shown.
4. Decision 6 ("an open-weight Databricks model for now"): Haiku through crewkit from the start; the
   open-weight endpoint becomes the evaluation judge.
5. Auth: add "Both: subscription on the owner's Mac, `CREW_LLM_BACKEND=plan`; an `ANTHROPIC_API_KEY`
   path documented for anyone else", and the README paragraph from the crewkit plan.
6. "crewkit as the harness": crewkit is the delivery harness and also supplies the agent's auth call.
   That makes crewkit's visibility a dependency of stage 9, not only of the crew.
7. Stage 5: the exit gains the evaluation bar, the launchd run and the trace. Its slug list gains
   `crewkit-agent-sdk-auth` ahead of the agent build.
8. Cost: $0 beyond the subscription on this Mac; the hourly agent draws on the subscription's usage
   limits, and a limit hit writes `hold`. On `api`, `max_budget_usd` caps each run.
9. Risks: the terms reading above, and the undocumented `account` field pinned to the CLI version.
11. The foundation's `MERGE` (foundation plan, "The contract with the local agent"): drop the
    `:confidence` parameter and write `s.confidence`; `LEAST(:confidence, s.confidence)` with the
    agent binding 1.0 is a no-op (review r2 simplify 1). A foundation change, listed here because this
    plan found it.
10. The foundation's `gold.agent_runs` note ("dropped; the agent design keeps its own run log"):
    the table is defined here and created by the same `setup` task. The experiment moves into the
    bundle's `experiments` resource.

## What this plan could not cite

No `context.md` and no parity items exist for this slug, so nothing cites them by number. The
following are read from docs or source and were not run: the hook's `on_failure`; the read-only
annotation's batching effect; `CLAUDE_CODE_SKIP_PROMPT_HISTORY` on a prompted session;
`trace_location` and production monitoring on Free Edition; the judge URI form; launchd and both
keychain items.

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| must_fix 1 | review, reproduced | A1 rewritten: the write is the foundation's `MERGE` from `gold.signal`; Python binds `downgrade`, reason, rationale and metadata only; per-part mechanism table | `test_merge_params.py` (bind `:signal_action`); `test_hour_end_to_end.py` (source from the in-memory row) |
| must_fix 2 | review, reproduced | supervisor with `LOCK_NB`, own process group, 1200 s deadline, group SIGTERM then SIGKILL; sync calls bounded by it; MLflow upload in a joined thread | `test_watchdog.py` (signal the pid, not the group; no deadline); `test_single_instance.py` (blocking `flock`) |
| must_fix 3 | review, reproduced | A8 names `ProcessError` mid-turn and `CLIConnectionError` after; the test covers both legs | `test_child_killed.py` (catch only either one) |
| must_fix 4 | review, reproduced | turn bound injectable; `pgrep` inside the live worker; mutation is the bare client; the `async with` variant named as not distinguishable | `test_turn_bound.py` (bare client, no `disconnect`) |
| must_fix 5 | review, reproduced | the `api` path designed and gated in crewkit, both directions; the agent pins `plan` | crewkit `test_check_api`, `test_key_handoff`; here `test_launchd_plist.py` (remove the pin) |
| C1 | review, reproduced | plist pins `CREW_LLM_BACKEND=plan` | `test_launchd_plist.py`; crewkit `test_resolve` |
| C2 | review, reproduced | allowlist env in crewkit, scoped to the child's spawn since r4; no `keep_env` | crewkit `test_child_env`, `test_child_sees_allowlist` |
| C3 | review, reproduced | crewkit `check()` verdict, exact shapes | crewkit `test_check_plan`, `test_check_api` |
| C4 | review, reproduced | client only after the gate; A3 marked detect-only | `test_refusal_writes_run.py` (bare client); crewkit `test_gate_before_prompt` |
| C5 | review, reproduced | key child-only via `options.env`, empty refused (crewkit) | crewkit `test_key_handoff` |
| C6 | review, reproduced | crewkit raises `Exception` subclasses; the worker catches `AgentSdkError` and still writes rows and the run row; the agent owns `options()` and `test_options` | `test_refusal_writes_run.py` (catch only `Unavailable`); `test_options.py` |
| C7 | review, reproduced | `cli_version` in the verdict and in `agent_runs`; SDK pinned exactly | crewkit `test_check_version`, `test_live_account` |
| framing 1 | framing | A2 restated (r3: as the measured account report, billing expected); full note and Commercial Terms quoted; `account` marked undocumented and pinned | crewkit `test_live_account` |
| framing 2 | framing | one crewkit call; plist pin; README paragraph; crewkit visibility named for stage 9; secret scope named as the move path | `test_refusal_writes_run.py`; `test_launchd_plist.py` |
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
| simplify 2 | review | one turn timer inside one process deadline | `test_turn_bound.py`, `test_watchdog.py` |
| simplify 3 | review | `get_inputs` joins signal and forecast; three tools | `test_options.py` |
| owner, auth | decisions.md | "Both, subscription here"; crewkit owns the choice | crewkit plan |
| M1 (r2) | review r2, reproduced | lock moved into the worker; lifeline pipe ends the worker's group when the supervisor dies; supervisor takes no lock | `test_supervisor_killed.py` (round 2's design); `test_single_instance.py` (blocking `flock`) |
| M2 (r2) | review r2, reproduced | crewkit `api` rule admits `tokenSource: "none"`; `plan` still refuses the no-sign-in shape | crewkit `test_check_api`, `test_check_plan` (no-sign-in fixtures) |
| r2 sf1 | review r2 | fakes report `hook_on_failure_supported: true`; a contract test pins the fake's initialize keys | `test_fake_cli_contract.py` (drop the field) |
| r2 sf2 | review r2 | end-to-end split: real Haiku on an unpatched clean hour; the in-memory/`gold.signal` disagreement tested with a stub explainer | `test_hour_end_to_end.py`; `test_merge_source.py` (`VALUES` source) |
| r2 sf3 | review r2 | thresholds per reason in the prompt; eval writes through the real `MERGE` into `recommendations_eval` and reads back; `action_valid` dropped; bar at n=36 with its reason | `test_scorers.py` (boundary `<=`); `evals/agent/run_eval.py` |
| r2 sf4 | review r2 | A2 restated as what was measured (the account report); billing marked expected; overage named as unexercised | none: a claim corrected |
| r2 sf5 | review r2 | seven dates throughout; `max_turns=40` | `test_fill.py`; `test_options.py` |
| r2 sf6 | review r2 | a usage-limit hour is recorded `llm_unavailable` with the error; the UI shows "no explanation", not a signal | `test_fill.py` |
| r2 sf7 | review r2 | late-start skip past `as_of` + 20 min | `test_single_instance.py` (drop the check) |
| r2 sf8 | review r2 | cache-dir `cwd` kept as a tested invariant (under the repo the memory path resolved to an ancestor slug) | `test_options.py` (`cwd` to the repo); `test_isolation_live.py` |
| r2 sf9 | review r2 | listed skills, agents and builtin plugins left in place; their prompt cost recorded per run | none until the soak |
| r2 sf10 | review r2 | `auth_conflict` taken in crewkit as a second `plan` refusal | crewkit `test_check_plan` |
| r2 simplify 1 | review r2 | `:confidence` named as a foundation change; bound at 1.0 until then | `test_merge_params.py` |
| r2 simplify 2 | review r2 | `action_valid` scorer dropped | `test_scorers.py` |
| r2 simplify 3 | review r2 | one lock, owned by the worker | `test_supervisor_killed.py` |
| r3 must_fix 1 | review r3, reproduced | faulted runs 27 of 36; bar 25 of 27 and 2 of 3 per faulted hour; Wilson 0.77 run-level and 0.70 at the fixture level stated; rerun rule; "36 Haiku turns"; "four code scorers" | `test_scorers.py`; `evals/agent/run_eval.py` |
| r3 must_fix 2 | review r3, reproduced | crewkit drops the `auth_conflict` check (it never fires where `apiKeySource` hasn't already refused); the repro's one cold key probe that reported the subscription: `api` refuses `subscription_in_api_mode`, `plan` never has a key in the child | crewkit `test_gate_reverse`, `test_child_sees_allowlist`, `test_live_account` |
| r3 sf1 | review r3 | `test_supervisor_killed` uses an EOF-deaf fake and gains the pid-only kill mutation | `test_supervisor_killed.py` (pid-only kill) |
| r3 sf2 | review r3 | group kill only when the worker leads its group; `--lifeline-fd` names the descriptor; no thread without it | `test_lifeline_guard.py` (unguarded `killpg`) |
| r3 sf3 | review r3 | supervisor SIGKILLs the worker's group after it exits, before reaping, via `NOTE_EXIT` (darwin, measured) or `waitid(WNOWAIT)` (linux); A15 restated with the mid-turn measurement | `test_worker_killed.py` (drop the post-exit kill) |
| r3 sf4 | review r3 | worker backstop at 1220 s in the lifeline thread | `test_supervisor_stopped.py` (drop the backstop) |
| r3 sf5 | review r3 | `supervisor_lost` and backstop lines are full rows; append in `try`, kill in `finally` | `test_supervisor_killed.py` (row fields) |
| r3 sf6 | review r3 | price-staleness band dropped (no tool returns sessions); hour-level faults hit all seven dates in the dataset | `test_scorers.py` |
| r3 sf7 | review r3 | "36 Haiku turns" | none: text |
| r3 simplify 1 | review r3 | taken in crewkit: `auth_conflict` dropped | crewkit `test_check_plan` |
| r3 simplify 2 | review r3 | not taken: the two fakes live in different repositories and the agent's fake plays roles crewkit's doesn't; each suite pins its own | `test_fake_cli_contract.py` |
| r3 simplify 3 | review r3 | not taken: the supervisor's deadline stays primary because only it sends SIGTERM first and lets the worker's `finally` write rows; the backstop covers a stopped supervisor | `test_watchdog.py`; `test_supervisor_stopped.py` |
| owner 2026-11-17 | decisions.md | `plan` by name only in public crewkit; the plist already pins it; `plan_not_pinned` recorded as `auth_refused`; no `keep_env` under crewkit's scoped reduction | crewkit `test_resolve`; `test_refusal_writes_run.py` |
| foundation | its round 2 | `as_of = HH:30`, poll to :55, no rows without a signal, `agent_runs` owned here | `test_hour_end_to_end.py`; `test_agent_runs_table.py` |
