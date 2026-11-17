---
slug: agent
target: weather-signal
task: design
track: products
written: 2026-11-17
status: design, no code
repository: ~/Developer/databricks/weather-signal (not created yet)
module: src/weather_signal/agent/
python: "3.12 (Databricks Connect 17.x; claude-agent-sdk 0.2.183 bundles Claude Code 2.1.326)"
inputs:
  - targets/weather-signal/PLAN.md ("Where the agent runs")
  - targets/weather-signal/products/foundation/plan.md ("The contract with the local agent", F9 to F11)
  - state/decisions.md, 2026-11-17, "Agent runtime: Claude Agent SDK"
  - evidence/2026-11-17/claude-p-latency.md
  - products/agent/scratch/ (this design's spike, run-*.log)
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
tests:
  - {name: tests/unit/agent/test_settle.py, ci: [linux]}
  - {name: tests/unit/agent/test_submit_tool.py, ci: [linux]}
  - {name: tests/unit/agent/test_fill.py, ci: [linux]}
  - {name: tests/unit/agent/test_env_scrub.py, ci: [linux]}
  - {name: tests/unit/agent/test_auth_gate.py, ci: [linux]}
  - {name: tests/unit/agent/test_options.py, ci: [linux]}
  - {name: tests/unit/agent/test_run_log.py, ci: [linux]}
  - {name: tests/unit/agent/test_tracing_optional.py, ci: [linux]}
  - {name: tests/unit/agent/test_launchd_plist.py, ci: [linux]}
  - {name: tests/contract/agent/test_sdk_frames.py, ci: [linux]}
  - {name: tests/process/agent/test_run_bound.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_child_killed.py, ci: [linux, macos-local]}
  - {name: tests/process/agent/test_single_instance.py, ci: [linux, macos-local]}
  - {name: tests/integration/agent/test_isolation_live.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_agent_runs_table.py, ci: [macos-local]}
  - {name: tests/integration/agent/test_hour_end_to_end.py, ci: [macos-local]}
---

# weather-signal agent: the hourly recommender on the Claude Agent SDK

Every hour at minute 40, a launchd job on the Mac starts one Python process. It reads the hour's
signal rows from Unity Catalog through Databricks Connect, asks Claude Haiku through
`claude-agent-sdk` to explain each of the seven-day outlook's rows and to say whether any input
warrants holding, settles each row in code, and inserts the rows into `gold.recommendations` and
one row into `gold.agent_runs`. Claude reaches the model through the Claude subscription Claude Code
is signed in to, with no API key. Nothing here changes the foundation's three functions; it adds
columns to `gold.agent_runs` (below).

## The invariant

**A row's `action` is the signal model's action, or `hold`; the language model can never produce
any other value.** Three mechanisms hold it, each sufficient alone:

1. The model has no way to say an action. Its one write tool, `submit_recommendation`, takes
   `downgrade: bool`, a reason from a closed list and a rationale; there is no `action` field.
2. `weather_signal.agent.rules.settle(signal_row, proposal)` is the only function that computes
   `action`, and it returns `signal_action` or `"hold"`. It takes its input as arguments and calls
   nothing.
3. The table's `never_flip` and `downgrade_named` CHECKs reject anything else on every write
   (foundation plan, "The contract with the local agent").

A second invariant: **no Claude call leaves this process billed to anything but the subscription.**
The process scrubs its environment before the SDK starts, then asks the CLI who it is and refuses to
send a prompt unless the answer is the first-party subscription (measured below).

## What the spike measured (2026-11-17, this Mac)

All in `products/agent/scratch/`, its own uv project on Python 3.12, `claude-agent-sdk` 0.2.183,
model `haiku` (the init frame names `claude-haiku-5-5`). Runs used `./clean.sh`, which execs with
`env -i` and only `HOME`, `USER`, `LOGNAME`, `PATH`, `TMPDIR`, the way launchd starts a job. Logs are
`scratch/run-*.log`. About eight prompts reached the model in all; four more failed auth before any
API call (`duration_api_ms` 0).

### Latency (`run-timing.log`, one run, n=1 per row)

| Step | Wall | Notes |
|---|---|---|
| `ClaudeSDKClient` connect (CLI start, MCP handshake) | 5.88 s | one `claude` child, the SDK's bundled binary |
| First turn, "reply ok" | 1.76 s | `duration_ms` 1641 |
| Later turn on the same client | 0.89 s | `duration_ms` 879 |
| Turn with three tool calls (`get_signal`, `get_forecast`, `get_signal`) | 3.65 s | 4 model turns; the in-process tools ran in the Python process |
| Turn asking for Bash | 0.95 s | the model answered it had no shell; no tool call, no denial needed |

Set beside `claude -p` (2.8 to 5.7 s a call, `evidence/2026-11-17/claude-p-latency.md`), one client
pays process start once and each later turn costs about the model's own time. One run per row is a
spike, not a benchmark; the build's soak measures the distribution.

### Billing (`run-billing.log`, `run-info.log`)

| Environment added to the clean one | Init `apiKeySource` | `get_server_info()["account"]` | Result |
|---|---|---|---|
| nothing | `none` | `apiProvider: firstParty`, `subscriptionType` set, no `apiKeySource` key | answered |
| `ANTHROPIC_API_KEY=` (empty) | `none` | (not probed) | answered; empty counts as unset |
| `ANTHROPIC_API_KEY=<dummy>` | `ANTHROPIC_API_KEY` | `subscriptionType: None`, keys `apiKeySource`, `tokenSource` | "Invalid API key", no API time |
| `ANTHROPIC_AUTH_TOKEN=<dummy>` | **`none`** | `subscriptionType: None`, key `tokenSource` | 401 "Invalid bearer token" |
| `CLAUDE_CODE_USE_BEDROCK=1` | **`none`** | `apiProvider: bedrock` | "AWS authentication failed" |
| `CLAUDE_CODE_USE_VERTEX=1` | **`none`** | (not probed) | "Could not load Google Cloud credentials" |

The init frame's `apiKeySource` reads `none` for a bearer token, Bedrock and Vertex, so it can't be
the guard. `ClaudeSDKClient.get_server_info()` returns the CLI's initialize response before any
prompt is sent, and its `account` block tells the cases apart: the subscription alone carries
`subscriptionType` with `apiProvider: firstParty` and neither `apiKeySource` nor `tokenSource`. That
is the gate (A2 below). Every auth failure came back as a `ResultMessage` with `is_error: true`, not
an exception, so the run checks `is_error` on every result.

`ClaudeAgentOptions.env` is merged over the parent's environment and can't delete a variable
(read from `subprocess_cli.py`, `connect`), so the scrub happens on `os.environ` before the client is
built. Variables removed, from the quickstart's list and today's probes: `ANTHROPIC_API_KEY`,
`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `CLAUDE_CODE_USE_BEDROCK`,
`CLAUDE_CODE_USE_ANTHROPIC_AWS`, `ANTHROPIC_AWS_WORKSPACE_ID`, `CLAUDE_CODE_USE_VERTEX`,
`CLAUDE_CODE_USE_FOUNDRY`, and every inherited `CLAUDE_CODE_*` and `CLAUDECODE` from a parent
session. `apiKeyHelper` lives in settings files, which `setting_sources=[]` keeps from loading.

### Isolation (`run-timing.log` against `run-defaults.log`)

| Option | Isolated run | SDK defaults |
|---|---|---|
| `tools=[]` | tools: the two `mcp__ws__*` only | 532 tools, Bash, Write, WebFetch, Task among them |
| `strict_mcp_config=True`, `mcp_servers={"ws": ...}` | MCP: `ws` only | 13 servers: the owner's user MCP servers, cockroachdb plugin servers, and claude.ai connectors including Gmail and Google Drive |
| `setting_sources=[]` | plugins: four `@builtin` only; no user skills | nine plugins including the owner's five user plugins; 73 skills |
| `permission_mode="dontAsk"`, `allowed_tools=<the agent's four>` | `dontAsk` | `auto` |

With `tools=[]` the `Skill` and `Agent` tools are absent, so the skill and agent names the init frame
still lists cannot be invoked. The four built-in plugins (`cc-plugin-telemetry` among them) load
whatever the options say; none adds a tool here. `disallowed_tools` adds nothing once `tools=[]`
removes the built-ins, so it is not set.

### Failure (`run-failure.log`, `run-exit.log`)

| Event | What `ps` showed | SDK behaviour |
|---|---|---|
| `asyncio.timeout(0.5)` around a turn | the child kept running after the timeout | `disconnect()` took 5.53 s: 5 s grace for EOF, then SIGTERM; no child after |
| SIGKILL the CLI child | no child, no zombie, 0.5 s later | reader logs exit -9; next `query` raises `CLIConnectionError` |
| `sys.exit` without `disconnect` | child gone within 1 s | the SDK's `atexit` reaper sends SIGTERM |
| `os._exit(0)` (skips `atexit`) | child gone within 1 s | the CLI exits on stdin EOF |
| SIGKILL of Python, idle and mid-turn | child gone before the poller's first check | same, stdin EOF |

The SDK does not start the child in its own process group (`anyio.open_process` without
`start_new_session`), so a launchd stop that signals the job's group reaches the child as well.
Measured here with one child, idle and mid-turn; not measured under launchd.

### Terms

The Agent SDK overview and quickstart (https://code.claude.com/docs/en/agent-sdk/overview, read
2026-11-17) carry one note on subscription sign-in: "Unless previously approved, Anthropic does not
allow third party developers to offer claude.ai login or rate limits for their products, including
agents built on the Claude Agent SDK." Read plainly, it bars a developer from letting the product's
users sign in with their claude.ai accounts or ride a subscription's rate limits. This agent offers
no login to anyone: it runs on the owner's Mac under his own sign-in, for his own demo, and viewers
see only rows in a table. The docs neither permit nor forbid that case in words, and the same page
says SDK use is governed by the Commercial Terms, while a Claude subscription sits under the consumer
terms. So the docs support "not what the note prohibits", not "permitted". The owner decided the
runtime knowing this; the fallback is one environment change to an API key, which the gate in A2
would then have to admit by name.

## Tools, prompt and output

Tools are in-process (`@tool`, `create_sdk_mcp_server("ws", ...)`), registered as
`mcp__ws__<name>`. The run reads the three UC functions once at its start, for this `as_of`, and the
read tools serve slices of those frames from memory: the model can't cause a Spark query, a second
read can't see different data, and `input_versions` is recorded once.

| Tool | Arguments | Returns | Notes |
|---|---|---|---|
| `get_signal` | `target_date` (one of this run's dates) | the `fn_agent_inputs` row: `signal_action`, `score`, `confidence`, `signal_reasons`, `horizon_days`, `inputs_max_known_at`, `forecast_known_at`, `last_close`, `ret_5d` | unknown date: tool error text |
| `get_forecast` | `target_date` | `fn_forecast_index` row: `index_c`, `normal_c`, `anomaly_c`, `known_at` | |
| `get_prices` | `days` (1 to 30) | last `days` CDW daily bars from `fn_prices` | clamped, never a new query |
| `submit_recommendation` | `target_date`, `downgrade: bool`, `reason` (enum below, required iff `downgrade`), `rationale` (40 to 600 chars) | `"accepted"` or the validation error | one per date; a second for the same date is refused |

The model may downgrade for `stale_inputs`, `out_of_range` or `inconsistent_inputs`. Code alone sets
`signal_missing`, `llm_unavailable`, `llm_incomplete` and `constraint_rejected`. A downgrade of a row
whose signal is already `hold` is refused by the tool, since `downgrade_named` would reject it.

The system prompt is a file in the package, `agent/prompt.md`, and its sha256 goes into
`agent_runs.prompt_sha`. In substance: you explain a deterministic signal you cannot change; read
each date's signal and forecast, and prices once; submit one recommendation per date; downgrade only
for the three reasons, and say which input; cite the numbers you read; this is not investment advice.
The user turn lists the run's `as_of` and target dates and nothing else.

One client, one turn per run, covering all dates. `max_turns=40` bounds the loop (eight dates, four
calls each, fewer when the model batches calls), and the whole turn sits in `anyio.fail_after(120)`.
On the bound, the run calls `client.interrupt()` with its own 5 s bound, then `disconnect()`; the
measured `disconnect()` alone took 5.5 s because the child kept its request open through the grace
period. That `interrupt()` shortens it is expected, not measured.

The output schema is the foundation's `gold.recommendations` row, unchanged. `rationale` is the
model's text; `llm_model_id` is the init frame's `model`; `trace_id` is the MLflow trace id or
`untraced:<run_id>`.

`settle` in full, since the invariant rides on it:

```python
def settle(row: SignalRow, proposal: Proposal | None, *, missing: str) -> Recommendation:
    if proposal is None:
        return _hold(row, reason=missing, rationale=_template(row))
    if proposal.downgrade and row.signal_action != "hold":
        return _hold(row, reason=proposal.reason, rationale=proposal.rationale)
    return Recommendation.of(row, action=row.signal_action, reason=None, rationale=proposal.rationale)
```

A row with no usable explanation is written as `hold` with `llm_unavailable` or `llm_incomplete`, not
as the signal's action with a stock sentence. A call nobody explained isn't published as a trade.
That choice holds an hour the signal might have traded; the framing review can reverse it in one
line.

## Scheduling on the Mac: launchd

A LaunchAgent, `~/Library/LaunchAgents/dev.weather-signal.agent.plist`, loaded with
`launchctl bootstrap gui/$(id -u)`, `StartCalendarInterval` `{Minute: 40}`, `ProgramArguments`
`[<repo>/.venv/bin/python, -m, weather_signal.agent, run]`, `WorkingDirectory` the repo,
`EnvironmentVariables` only `DATABRICKS_CONFIG_PROFILE=weather-signal` and `PATH`, stdout and stderr
to `~/Library/Logs/weather-signal/agent.log`, `ProcessType` `Background`.

Why launchd over cron:

- A LaunchAgent runs in the owner's login session, where Claude Code's OAuth credential and the
  Databricks CLI's OAuth token cache are reachable; a cron job runs outside the GUI session, where
  keychain access is not assured. Expected from how macOS scopes keychains, not measured; the
  first `launchctl kickstart` is the probe.
- launchd starts one instance of a label at a time and coalesces missed intervals into one run on
  wake; cron starts overlapping copies and drops missed ones. The run also takes an `fcntl.flock` on
  `~/Library/Caches/weather-signal/agent.lock`, which the kernel releases when the holder dies, so
  overlap is refused without any age rule.
- launchd's environment is already near the clean one the spike measured; the scrub still runs.

Installing the plist and bootstrapping it changes the owner's login session, so `weather-signal
agent install` prints the plist and the `launchctl` line and runs them only with `--yes`.

## MLflow tracing to the workspace

`mlflow.anthropic.autolog()` instruments `ClaudeSDKClient` (read from the docstring of
`mlflow.claude_code` in MLflow 3.18.0, not run). The run sets `mlflow.set_tracking_uri("databricks")`
with the `weather-signal` profile and an experiment `/Users/<me>/weather-signal-agent`, wraps the
run in `mlflow.start_span("hourly_run")` tagged with `as_of` and `run_id`, and records the trace id
on every row. Tracing never blocks a run: any MLflow error is logged, the span is dropped and rows
carry `untraced:<run_id>`. The experiment is created by the `setup` job, not by the agent, since
creating anything in the workspace waits on the owner's word. Whether Free Edition accepts traces
from a Connect client is stage 5's first probe.

## Run logging: `gold.agent_runs`

One row per run, inserted by `MERGE ... WHEN NOT MATCHED` on `run_id`, so a replay from the local
spool can't double it. The foundation listed six columns; this design needs these:

| Column | Type | Source |
|---|---|---|
| `run_id` | STRING NOT NULL | uuid4 at start |
| `as_of` | TIMESTAMP NOT NULL | top of the hour |
| `started_at`, `finished_at` | TIMESTAMP | wall clock |
| `outcome` | STRING NOT NULL, CHECK in (`ok`, `partial`, `llm_unavailable`, `auth_refused`, `signal_missing`, `connect_failed`, `overlap`, `crashed`) | the run |
| `error` | STRING | first line of the exception or `ResultMessage.errors`, never argv |
| `rows_written` | INT | MERGE result |
| `downgrades` | INT | |
| `llm_model_id`, `claude_code_version`, `sdk_version` | STRING | init frame, `_version` |
| `api_provider`, `subscription` | STRING | `get_server_info()["account"]`, the two fields only; never email or organization |
| `duration_ms`, `duration_api_ms`, `num_turns` | INT | `ResultMessage` |
| `cost_usd_equiv` | DOUBLE | `ResultMessage.total_cost_usd`: the API-equivalent figure, not a charge |
| `prompt_sha`, `agent_version`, `trace_id` | STRING | package, git sha, MLflow |

Every run first appends a `started` line to `~/Library/Caches/weather-signal/runs.jsonl`; a run that
finds an earlier `started` with no `finished` records it as `crashed`. When UC is unreachable the row
waits in that file and the next run inserts it.

## Failure semantics

"Unknown" is a timeout, a permission error or an answer that can't be read; it authorizes no Claude
call, no UC write beyond the insert-only MERGEs, and no kill of a process the run did not start.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| A1 | Scrub the environment | n/a | n/a | n/a | `scrub(os.environ)` before any SDK import; removes the named list and `CLAUDE_CODE_*` |
| A2 | Auth gate: `get_server_info()` account is first party with a subscription and no `apiKeySource`/`tokenSource` | send the prompt | no prompt; rows `hold`/`llm_unavailable`; outcome `auth_refused` | same as no | measured: the four account shapes above |
| A3 | Init frame `apiKeySource == "none"` and tools equal the four | continue | interrupt, disconnect, treat as A2 no | same as no | second check after the gate, recorded |
| A4 | Single-instance lock | run | outcome `overlap`, exit 0 | lock call errors: exit without running | `fcntl.flock`, released by the kernel |
| A5 | Connect session and the three reads | continue | outcome `connect_failed`; no UC rows; spool the run row | same as no | foundation F9 |
| A6 | `fn_agent_inputs` has rows for this hour | continue | foundation rule: latest within 2 h, else all rows `hold`/`signal_missing`, no Claude call | same as no | foundation contract |
| A7 | Claude turn ends in time with `is_error` false | settle | `is_error` true (auth, rate limit, usage limit): rows `hold`/`llm_unavailable` | `fail_after(120)` fires: `interrupt`, `disconnect`; submitted rows settle, the rest `llm_incomplete` | `ResultMessage.is_error`, measured as the auth failure shape |
| A8 | CLI child alive | continue | `CLIConnectionError`: as A7 no | as A7 unknown | measured: SIGKILL gives `CLIConnectionError` and no zombie |
| A9 | `submit_recommendation` arguments valid | store the proposal | tool returns the error; the model may resubmit | n/a | pure validator |
| A10 | Recommendations MERGE | inserted | key exists: no-op | foundation F10 | insert-only |
| A11 | CHECK rejects a row | n/a | n/a | foundation F11: one retry as `hold`/`constraint_rejected` | Delta CHECK |
| A12 | MLflow trace | trace id on rows | `untraced:<run_id>` | same as no | tracing outside the decision path |
| A13 | `agent_runs` MERGE | done | n/a | keep in `runs.jsonl`, insert next run | MERGE on `run_id` |
| A14 | Process dies mid-run | n/a | child exits on stdin EOF (measured); no rows if before the MERGE | next run records `crashed` | stdin EOF, `runs.jsonl` |

Every wait has a bound: Connect 120 s to first result (foundation), client connect 30 s, the Claude
turn 120 s, `interrupt` 5 s, `disconnect` its own 15 s worst case. The run's whole budget is under
six minutes, inside the hour.

## Alternatives considered

- **Do less: no LLM.** The signal and a template rationale. It drops the posting's Claude, agents and
  tool calling, which the demo exists to show.
- **`claude -p` per call, or crewkit's pooled stream-json `Session`.** Measured 2.8 to 5.7 s a cold
  call; the SDK is that same pooled process, maintained upstream, with in-process tools and
  `get_server_info`. The owner shelved `crewkit-plan-langchain` for this.
- **LangGraph over a chat-model adapter.** Shelved with it; it added a framework to translate tool
  calls that the SDK makes natively.
- **Structured output (`output_format`) instead of a submit tool.** One schema for the whole run, but
  a validation failure fails the run where a tool error lets the model correct one date. Not run.
- **A long-lived daemon holding one client.** Saves about 21 s an hour (5.9 s CLI start, 15.1 s
  Connect) and brings token refresh, memory and context growth across hours. One process an hour
  until a soak says otherwise.
- **An API key.** Costs money and contradicts the owner's decision; kept as the fallback A2 names.
- **The Databricks serving endpoint.** No Claude endpoint on Free Edition (measured 2026-11-17).

## What this does not do

- It does not make subscription use of the SDK permitted by Anthropic's terms; it records what the
  docs say and leaves the decision where the owner put it.
- No retry of a failed Claude turn within the hour; the next hour is the retry.
- No evaluation set or judges yet; stage 5's exit (`PLAN.md`) still needs them.
- No API, UI or MCP server (stage 7). It doesn't move the agent into Databricks.
- It doesn't measure latency under launchd or across a day; the 48-hour soak does.
- No guard against the subscription's usage limits beyond recording the error: an hour that hits
  them writes `hold`.

## Tests

CI is GitHub Actions on `ubuntu-latest`, Python 3.12, no Claude sign-in and no workspace. The
process layer starts a real child, a fake `claude` passed as `cli_path` (a short Python script that
answers the initialize request and then sleeps, or exits on cue), so it runs in CI at no cost. The
integration layer runs on the Mac only, against the real CLI and the `dev` target, and the folder
records it as "placed on the leg, not run in CI". Each test fails on an empty `main` because its
module doesn't exist, and each names the mutation that must turn it red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_settle.py` | unit | linux | every `(signal_action, proposal)` pair: a `sell` never becomes `buy`; downgrade gives `hold` with the reason; no proposal gives `hold` with `missing` | return `proposal.action` when present; default a missing proposal to `signal_action` |
| `test_submit_tool.py` | unit | linux | handler refuses an unknown date, a second submit for a date, a reason outside the enum, a code-only reason, a downgrade of a `hold`, a rationale outside 40 to 600 chars | drop the duplicate check; accept `llm_unavailable` from the model |
| `test_fill.py` | unit | linux | eight rows, five proposals: three `llm_incomplete`; `is_error` result: eight `llm_unavailable` | fill missing rows from `signal_action` |
| `test_env_scrub.py` | unit | linux | each named variable and any `CLAUDE_CODE_*` absent after `scrub`; `DATABRICKS_CONFIG_PROFILE`, `HOME`, `PATH` kept | remove `CLAUDE_CODE_USE_BEDROCK` from the list |
| `test_auth_gate.py` | unit | linux | today's four account shapes, recorded with email and organization removed: only the subscription passes; a missing `account` fails | test `apiProvider == "firstParty"` alone (passes the API key and bearer shapes) |
| `test_options.py` | unit | linux | built options have `tools == []`, `setting_sources == []`, `strict_mcp_config`, `permission_mode == "dontAsk"`, `allowed_tools` equal to the four names | `setting_sources=None`; `allowed_tools` with a wildcard |
| `test_run_log.py` | unit | linux | a `started` with no `finished` becomes `crashed`; the spooled row replays once; the row holds no email | write the `finished` line before the MERGE |
| `test_tracing_optional.py` | unit | linux | MLflow raising at start, span or flush: rows still written with `untraced:` | let the tracing exception propagate |
| `test_launchd_plist.py` | unit | linux | the generated plist parses with `plistlib`; `Minute` 40; `EnvironmentVariables` hold none of the scrubbed names; `ProgramArguments` hold no secret | add `ANTHROPIC_API_KEY` to the template |
| `test_sdk_frames.py` | contract | linux | recorded init, result and error frames from the spike (redacted) parse into the run's types; `is_error` with `api_error_status` maps to `llm_unavailable` | read `apiKeySource` as the gate |
| `test_run_bound.py` | process | linux, macos-local | fake CLI that never answers: the run ends inside 120 s plus its bounds, outcome `llm_incomplete`, and `pgrep -P` shows no child | remove `disconnect()` from the `finally` |
| `test_child_killed.py` | process | linux, macos-local | fake CLI killed with SIGKILL mid-turn: outcome `llm_unavailable`, rows `hold`, no zombie | catch only `ProcessError`, not `CLIConnectionError` |
| `test_single_instance.py` | process | linux, macos-local | two runs started together: one runs, one records `overlap`; a holder killed with SIGKILL frees the lock | remove the `flock` |
| `test_isolation_live.py` | integration | macos-local | real bundled CLI, scrubbed env: the gate passes, and the init frame lists exactly the four tools, MCP `ws` only, no user plugins; one Haiku call | drop `strict_mcp_config` (the claude.ai connectors return) |
| `test_agent_runs_table.py` | integration | macos-local | real Delta on `dev`: a second MERGE of one `run_id` is a no-op; `outcome` outside the list rejected | drop the `outcome` CHECK |
| `test_hour_end_to_end.py` | integration | macos-local | fixture hour on `dev`: eight rows written, every `action` equal to `signal_action` or `hold`, one `agent_runs` row, a trace id on each row | let `settle` pass a proposal's action through |

The foundation's `test_recommendations_table.py` already holds the table's half of the invariant
(sell flipped to buy rejected). The control: build the wheel, run the suite against the installed
wheel, then apply each mutation as a patch, record which test went red, and revert, under
`evidence/<date>/agent/`.

## Verification, as commands

    cd ~/Developer/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit/agent tests/contract/agent tests/process/agent
    DATABRICKS_CONFIG_PROFILE=weather-signal uv run pytest -q tests/integration/agent   # one Haiku call per run
    uv run python -m weather_signal.agent run --as-of 2026-11-18T14:00Z --dry-run         # gate, reads, Claude; no writes
    uv run python -m weather_signal.agent install                                         # prints plist and launchctl line
    launchctl kickstart -p gui/$(id -u)/dev.weather-signal.agent                          # owner's word first
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 5 exits on the foundation's evaluation bar plus: one run under launchd with outcome `ok`, a
trace in the workspace, and a forced stale input giving `hold`. Stage 6 exits on 48 consecutive
`agent_runs` rows with outcome `ok` or `partial` and the p50/p95 of each step.

## Design note for the product

A deterministic model makes every call. Claude reads the same governed inputs through four
narrow tools, writes the explanation, and may soften a call to hold when an input is stale,
implausible or inconsistent; it has no way to name any other action, the code that settles a row
can't produce one, and the table refuses one. The agent runs on the owner's Mac on the Claude
Agent SDK, isolated from his own Claude Code setup, and refuses to start a model call unless the
CLI reports the subscription sign-in.

## What changes in `../../PLAN.md`

1. "Where the agent runs (revised 2026-11-17)": replace "crewkit's plan backend" and the whole
   `crewkit-plan-langchain` block with the Claude Agent SDK runtime above; the slug is shelved.
2. "The runtime agent: Databricks-native, on Claude" and the Architecture diagram's "hourly Lakeflow
   job ── agent": the agent runs on the Mac under launchd at minute 40, not in a Lakeflow job.
3. Decision 5, "Agent: written on LangGraph inside the MLflow wrapper": now the Claude Agent SDK with
   in-process tools, traced by `mlflow.anthropic.autolog()`. LangGraph is no longer shown; the
   posting's keyword goes unanswered unless the owner wants it elsewhere.
4. Decision 6, "an open-weight Databricks model for now": Haiku through the subscription from the
   start; the `llm_model_id` example in the foundation's DDL changes with it.
5. "crewkit as the harness": the headless runtime sentence ("can't be the runtime for the hourly
   agent") stands; crewkit stays the delivery harness only.
6. Stage 5's text, "UC functions, the MLflow agent on Claude": the SDK agent, the auth gate and the
   isolation test join its exit.
7. Cost: still $0 beyond the subscription; add a line that the hourly agent draws on the
   subscription's usage limits (about 720 short runs a month, each eight tool rounds), and a limit
   hit writes `hold`.
8. Risks: add the terms reading above.
9. The foundation plan's `gold.agent_runs` grows from six columns to the list above, and its `setup`
   job creates the MLflow experiment.

## What this plan could not cite

No `context.md` and no parity items exist for this slug, so nothing cites them by number. Read from
source, not run: `mlflow.anthropic.autolog()` on the SDK, the effect of `interrupt()` on the 5 s
close, launchd's keychain access and group signalling, and traces from a Connect client to Free
Edition. Measured once each: every latency in the table above.
