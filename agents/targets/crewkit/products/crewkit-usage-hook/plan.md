---
slug: crewkit-usage-hook
target: crewkit
task: design
track: products
written: 2026-11-17
status: design, no code
repository: ~/Developer/crews/crewkit
base: 50bc13b (tag v0.14.1, main), read 2026-11-17
release: crewkit 0.15.0 (or the next minor after crewkit-agent-sdk-auth, whichever tags first)
python: ">=3.11 (crewkit's floor); standard library only, like spec.py and guard.py"
also_changes:
  - ~/Developer/crews/developercrew at cb036c5 (pyproject hook, tag bump, Lead text)
  - ~/Developer/crews/employmentcrew at dbddcd4 (pyproject hook, tag bump, Lead text)
inputs:
  - owner's ask, 2026-11-17: the end-of-reply usage line computed fresh by the harness after every Lead reply
  - Claude Code hooks reference, code.claude.com/docs/en/hooks (Stop, JSON output), read 2026-11-17
  - scratch probes and measurements under the session scratchpad, usagehook/ (listed in Evidence)
context_brief: none written for this slug; the upstream surface is Claude Code's Stop hook, cited from its docs below
layers:
  - name: unit
    path: "tests/test_stopline.py"
  - name: process
    path: "tests/test_stopline_process.py"
  - name: live
    path: "tests/test_stopline_live.py"
tests:
  - {name: tests/test_stopline.py, ci: [macos-local]}
  - {name: tests/test_stopline_process.py, ci: [macos-local]}
  - {name: tests/test_stopline_live.py, ci: [macos-local]}
  - {name: "developercrew: tests/test_install.py (one added test)", ci: [macos-local]}
  - {name: "employmentcrew: tests/test_install.py (one added test)", ci: [macos-local]}
---

# crewkit 0.15: the cycle's usage line printed by a Stop hook

crewkit gains `crewkit.stopline`, a module run as `python -I -m crewkit.stopline <command>` from a
crew's `[[tool.crewkit.hooks]]` entry on the `Stop` event. Claude Code runs it after every reply of
the main session and hands it the session's own transcript path on stdin. It totals the cycle that
began at the last prompt that ran `<command>` (`/developer`, `/employ`), the Lead's calls and every
subagent spawned since, and prints one JSON object, `{"systemMessage": "Tokens this cycle: … · API
price: $…"}`, which Claude Code shows to the user. It prints nothing and exits 0 on every error, on a
session with no cycle, and on a cycle it could not finish counting inside its budget. The Lead stops
typing the line.

No crewkit file besides the new module changes, apart from one extraction in `usage.py` so both
counters share the per-call arithmetic. No spec key is added: `spec.py` already accepts
`event`/`command`/`matcher` (`load_spec`, at 50bc13b), and `install._hook_groups` already writes a
matcher-less group, which is what a `Stop` entry needs.

## The invariant

**The usage line the owner sees after a Lead reply is computed by the harness from that session's
transcript at that reply's Stop, counts each API call of the cycle once, and is never shown when it
is incomplete or when the session has no cycle.** The model never types it, so it cannot be stale.

Where today's code breaks it:

- The Lead types `developer usage --line` output into its reply (`skills/developer/SKILL.md`,
  Reporting; `config/agents.yaml`, the `lead` backstory) and `employmentcrew usage --turn cycle
  --line` (`skills/employ/SKILL.md`, "Every cycle ends with its tokens and API price"). Nothing makes
  the run fresh; the Lead pasted a stale figure for five replies.
- Both commands pick the session by newest mtime in the folder (`developercrew/tools/usage.py`
  `cli`, `found[-1]`; `employmentcrew/tools/usage.py` `main`, `sessions[-1]`). Two sessions in one
  folder can report each other's figure. The hook reads `transcript_path` from its own stdin instead.
- `usage.report(turn="cycle")` falls back to the last prompt when the command never ran
  (`pick = [(runs[-1] if runs else starts[-1], …)]`). A hook installed at user scope fires in every
  Claude Code session on the box, so the hook must stay silent there rather than label a stray turn
  "this cycle".

## What Claude Code gives a Stop hook (read and measured)

Read from the hooks reference on 2026-11-17:

- `Stop` "runs when the main Claude Code agent has finished responding. Does not run if the stoppage
  occurred due to a user interrupt. API errors fire StopFailure instead." Subagents fire
  `SubagentStop`, a separate event.
- Input: the common fields (`session_id`, `transcript_path`, `cwd`, `hook_event_name`, …) and
  `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`.
- `transcript_path` "is written asynchronously and may lag the in-memory conversation"; for Stop,
  "the transcript file isn't guaranteed to include the final message at Stop time on all versions."
- `systemMessage`: "Warning message shown to the user"; in stream-json it arrives as an informational
  message. An async hook's `systemMessage` is not shown to the user, so the hook must be synchronous.
- Default timeout for a command hook on Stop is 600 s; exit 2 on Stop blocks the stop and sends the
  model back to work, so the hook must never exit 2.

Measured on darwin, Claude Code 2.1.326, two `claude -p` runs on haiku in a scratch project whose
`.claude/settings.json` held only a probe Stop hook, run with `--setting-sources project` (the owner's
`~/.claude/settings.json` was not loaded and not touched):

| Probe | Run 1 (stream-json, no tool) | Run 2 (text, one Bash call) |
|---|---|---|
| stdin keys | the eleven above, `prompt_id` and `effort` included | same |
| `stop_hook_active` | false | false |
| final assistant row in the transcript at Stop, with `usage` | yes, text equals `last_assistant_message` | yes, 3 assistant rows, last matches |
| transcript ends with a newline at Stop | yes | yes |
| rows grew in the 1.5 s after Stop | no (31 → 31) | no (40 → 40) |
| what the user is shown | `{"type":"system","subtype":"informational","content":"Stop says: PROBE-LINE …"}` | nothing: `-p` text mode printed only `done` |
| what the transcript records | an `attachment` row of type `hook_system_message` with the line, and a `hook_success` row with stdout | not read |

Not measured: how the interactive terminal renders the message, where the Lead runs. The docs say it
is shown to the user; the stream-json label `Stop says:` suggests it appears as a notice after the
reply rather than inside the reply text. That is expected, not measured, and the Lead's first
`/developer` cycle after release is the check.

The hook's own line lands in the transcript as an `attachment` row; `usage.prompt` ignores it (it
reads only `type == "user"`), so the line never starts or splits a cycle.

## Speed (measured)

On darwin, warm page cache, crewkit 0.14.1 in developercrew's venv:

| Transcript | Size | `usage.report(…, "cycle")` | Prototype, first run | Prototype, next run, no new bytes |
|---|---|---|---|---|
| this session (`/developer`), 21 subagents | 5.6 MB + 25 MB | 128 to 145 ms | 157 ms | 0.5 ms |
| a Resume session (`/employ`), 0 agents in cycle | 110 MB | 677 to 870 ms, 1.1 GB RSS | 521 ms | 0.6 ms |
| the largest on the box (`/developer`), 529 subagents | 308 MB + 2.9 GB | 9.3 to 13.6 s, 3.1 GB RSS | 7.7 s | 10.8 ms |

Interpreter start plus `import crewkit.usage`: 30 to 40 ms; `uv run --no-sync` adds about 15 ms and
the whole `developer usage --line` is 220 ms on this session. The prototype
(`usagehook/proto_stopline.py` in the scratchpad) matched `report`'s token total exactly and its
price to $0.0001 on all three (report rounds each agent to four places before summing).

Calling `report` on every reply is fine for the typical session and not for the long ones: a 13 s,
3 GB pause after every reply of a long `/developer` session is a regression the owner would feel. The
design keeps a small per-session state so each reply reads only the bytes written since the last one.

## Design

### `crewkit/stopline.py` (new, about 170 lines)

```
COMMAND = "{crew_path}/.venv/bin/python -I -m crewkit.stopline {command}"

def total(transcript: Path, command: str, state: dict, others: set[str], deadline: float) -> dict | None
def main(argv: list[str] | None = None, stdin=None, env: dict | None = None) -> int
```

`total` takes everything as arguments so the unit layer drives it without a process or a home folder.

1. **Read the event.** `main` reads stdin as JSON. It acts only when `hook_event_name == "Stop"`, the
   `transcript_path` is a regular file ending in `.jsonl`, and `session_id` matches
   `[A-Za-z0-9-]{1,64}` (it names the state file, so it must not carry a path).
2. **Load state.** `${XDG_CACHE_HOME:-~/.cache}/crewkit/stopline/<session_id>-<command>.json`, created
   0600 in a 0700 folder. It records the transcript's path, `st_dev` and `st_ino`, the Lead's byte
   offset, the call ids seen since the cycle began, the Lead's tokens, price and unpriced count, the
   tool-use ids of `Agent` calls and the agent ids of `toolUseResult`s since the cycle began, and per
   subagent its `toolUseId` (from `.meta.json`, read once), offset, seen ids and sums. It holds no
   prompt, no tool input, no result text and no hint string; `walk`'s `top` list is not computed.
3. **Feed new bytes.** From the Lead's offset, read in 8 MB windows, each cut at its last newline; a
   half-written last line waits for the next run. Each complete row goes through the same tests
   `report` uses: a row for which `usage.prompt` is not None and that starts `command` resets the Lead's
   sums, its seen ids and both agent-id sets; each assistant row with `usage` is counted once by
   `message.id`, else `requestId`, else `uuid`, else its byte position (report's `id(r)` fallback,
   made stable across runs). The offset and sums are committed after each window, never mid-window.
4. **Subagents.** One `stat` per `agent-*.jsonl` (534 stats took 2.3 ms). An agent counts when its
   `toolUseId` is among the cycle's `Agent` tool ids or its id among the `toolUseResult` agent ids,
   as in `report`; a file that grew is fed from its offset the same way, so a background agent still
   running at Stop is counted up to its last complete line.
5. **Who prints.** `others` is the set of commands of every other crewkit crew installed for this
   user, read from `~/.config/*/install.json` `links[].path` entries under `~/.claude/skills/`
   (`/developer`, `/employ` on this box). The hook prints only when the cycle's start is later than
   the last prompt that started any command in `others`. Unreadable manifests leave `others` empty and
   the hook prints for its own cycle.
6. **Print.** When the cycle exists, every window and file was read to its last complete line before
   the deadline, the hook prints `json.dumps({"systemMessage": usage.line({"total": t})})`, the same
   text `developer usage --line` prints. State is written to a temporary file in the same folder and
   renamed into place.
7. **Budget and silence.** A cooperative deadline of 1.5 s is checked between windows and files: past
   it, the hook commits state, prints nothing and exits 0, and the next reply resumes where it
   stopped. `signal.setitimer` arms a hard 3 s alarm whose handler calls `os._exit(0)`, which also
   ends a read blocked on a FIFO or a stalled mount. `sys.stderr` is pointed at `os.devnull` before
   any work and the body runs under one `except BaseException`, so no traceback, and no row text
   inside one, reaches the user, the transcript's `hook_success` row or the debug log.
8. **The final call.** At Stop the hook checks that the last assistant row it read has text equal to
   `last_assistant_message` (compared in memory, never stored). If not, it re-reads new bytes up to
   three times 100 ms apart. Still missing, it prints nothing for this reply; the call is counted at
   the next one.

`usage.py` changes in one place: the per-call block of `walk` (dedupe by id, `_context`, output,
`price`, unpriced) moves into `_tally(row, seen, acc)`, which `walk` and `stopline` both call. The
existing `test_usage.py` cases cover `walk` through the move.

### How the crews declare it

developercrew `pyproject.toml`, beside its PreToolUse and SubagentStop entries, and the crewkit
source bumped to `tag = "v0.15.0"` in the same commit, so `developer install` never writes a hook
whose module the venv lacks:

```toml
# The cycle's usage line after every reply, computed by crewkit from the session's transcript.
[[tool.crewkit.hooks]]
event = "Stop"
command = "{crew_path}/.venv/bin/python -I -m crewkit.stopline /developer"
```

employmentcrew the same with `/employ`. `-I` is the line that matters: the hook runs with the
session's working directory, any repository the owner opens, and `python -m` without `-I` puts that
directory first on `sys.path`, so a `crewkit/` or `json.py` there would run. Each crew's install test
asserts its declared Stop command equals `crewkit.stopline.COMMAND` with its own skill filled in.

The venv's interpreter is called directly, as the guard hooks are, not `uv run`: no resolver, and 15
ms less per reply.

### The Lead's instructions

Drop the typed line. A typed figure beside the harness's figure is the failure the owner reported,
now with two numbers to disagree.

- developercrew `skills/developer/SKILL.md`, Reporting: replace "Each `/developer` cycle ends with
  `developer usage --line`, … as the last line of the reply." with "After each reply the harness
  prints the cycle's `Tokens this cycle: … · API price: $…` (crewkit's Stop hook); the Lead does not
  type it. `developer usage --line` prints the same figure on demand." Drop "and each cycle ends with
  the cycle's usage line" from the `lead` backstory in `config/agents.yaml` and re-render `lead.md`.
- employmentcrew `skills/employ/SKILL.md`: rewrite "Every cycle ends with its tokens and API price"
  to say the harness prints it after each reply, and drop "end with the token line below" from the
  quiet-check step. The journal line (`employmentcrew usage --save`, rules.md) and `--line` stay: a
  journal is a file the Lead writes, not the reply.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| stdin parses as a Stop event with a usable path and id | continue | silent, exit 0 | (empty or closed stdin, wrong event name) silent, exit 0 |
| transcript readable | continue | (missing, EACCES) silent, state untouched | (EIO mid-read, a FIFO, a hang) silent; the alarm ends a hang; state keeps its last committed window |
| state file identity: same path, `st_dev`, `st_ino`, size ≥ offset, parses | resume from the offset | (absent) count from byte 0 | (corrupt JSON, other inode, file shorter than offset) discard and count from byte 0; never trusted |
| state write | renamed into place | (ENOSPC, EACCES) the line still prints, since it was computed whole; next reply recounts | same as no |
| the command started a cycle in this session | count it | silent: no line in a session the crew was never run in | not possible: absence is read from the whole transcript, never a guess |
| another crew's command started later | silent; that crew's hook prints | print | (manifests unreadable) print for the own cycle |
| final call present in the transcript at Stop | print | re-read 3 × 100 ms, then silent for this reply | same as no |
| deadline | under 1.5 s: print | over: commit, silent, resume next reply | hard 3 s: `os._exit(0)`, no write |

The hook takes no lock, deletes nothing and spawns nothing. Two crews' hooks on one Stop write
different state files (`<session>-<command>`). Exit codes are 0 on every path the code controls.

## Alternatives

- **Call `report` on every Stop, no state (doing less).** Correct by construction and 150 ms on this
  session, but 9 to 14 s and 3 GB RSS on the long session above, every reply. Rejected on that
  measurement; it remains the oracle the unit tests compare against.
- **An `async: true` hook.** No pause at all, but the docs say an async hook's `systemMessage` "is not
  shown to you" and goes to the model on the next turn: the opposite of the ask.
- **The status line (`statusLine` setting).** Claude Code recomputes it and passes the transcript
  path, but it is one per user, not per crew, it is not "after every reply", and the crews do not own
  it. Not taken.
- **A `usage_line = "/developer"` key in `[tool.crewkit]`** that the installer expands to the hook,
  so the `-I` command lives only in crewkit. One line less per crew and a spec change; the existing
  `hooks` table already carries it, and the `COMMAND` assertion in each crew's test catches a drift.
  Not taken; a third crew would tip it.
- **A `timeout` key on `[[tool.crewkit.hooks]]`.** Claude Code's 600 s default is only a backstop
  here; the in-process alarm bounds the hook at 3 s without a spec change.
- **Keep the Lead's typed line as well.** Rejected above.

Copied rules checked: the cycle rule (`<command-name>/x` in the prompt, or a prompt starting `/x`) is
copied from `report` so the hook and `developer usage --line` agree; its premise, that a skill
invocation records `<command-name>/developer`, holds in this session's transcript (two such rows).
The fail-open rule is copied from developercrew's `guard.py` (`return 0  # a backstop fails open`);
its premise holds more strongly here, since nothing depends on the line.

## What this does not do

- No line after a reply the owner interrupts (Stop does not fire) or one that ends in an API error
  (StopFailure discards `systemMessage`).
- The line is not inside the reply text; it is a notice after it. In `-p` text mode nobody sees it
  (measured).
- A reply where another Stop hook blocks and the turn continues shows the line more than once; each
  is fresh.
- The command match is report's prefix rule, so `/developer` would also match a prompt starting
  `/developerx`. Unchanged, so the two figures agree.
- A forked or resumed session that copies earlier rows into a new transcript counts them again, as
  `report` does.
- State files are never pruned; typical 10 to 30 KB, 2 MB for the largest session on the box. The
  folder is crewkit's alone, and `crewkit uninstall` leaves it.
- If a crew installs the hook while its venv still holds crewkit 0.14.1, Python fails at import with
  exit 1 and a "No module named" on stderr, before any of the hook's own code runs. The tag bump and
  the hook land in one commit to prevent it; this is the one path that can show a hook error.
- The price is the API list rate, not what the plan bills, as today.

## Design note (for the crewkit README)

`crewkit.stopline` prints the current crew cycle's tokens and API list price after every reply of
the main session, as a Claude Code Stop hook. Declare it with `[[tool.crewkit.hooks]]`, `event =
"Stop"`, `command = "{crew_path}/.venv/bin/python -I -m crewkit.stopline /<skill>"`. It reads only
the transcript Claude Code names on stdin, keeps a per-session offset under
`~/.cache/crewkit/stopline/` holding numbers and call ids only, and stays silent, with exit 0, in
sessions where the skill never ran, past its 1.5 s budget, and on any error.

## Tests

Each test names the mutation that turns it red. Mutations are hand edits saved as patches
(`procedure-test-coverage.md`, Red on base, then green, then mutations). On base every test fails:
the module does not exist.

| # | Layer, path | Mechanism | Mutation that turns it red |
|---|---|---|---|
| U1 | unit, `tests/test_stopline.py` | Fixture session (two cycles, calls written as several rows, one call split across a cut, two subagents). For every byte offset k, run `total` on the first k bytes then on the rest; the result equals `report(…, "cycle")`'s tokens and `line()` text | Advance the offset to the end of the read instead of the last newline; or drop `seen` from state (the split call counts twice) |
| U2 | unit | Session where `/developer` never ran: `total` returns None | Fall back to the last prompt, as `report` does |
| U3 | unit | A second `/developer` prompt resets Lead sums and agent sets; an agent spawned in the first cycle is not counted | Reset the Lead sums but not the agent-id sets |
| U4 | unit | A subagent file that grows between two runs is counted to its new last line | Skip a subagent whose state already exists |
| U5 | unit | State with a different `st_ino`, or an offset past the file's size, is discarded and the total equals a fresh count | Compare path only |
| U6 | unit | Corrupt state JSON: fresh count, same line | Treat a parse failure as empty state while keeping the offset field read so far |
| U7 | unit | Deadline already passed after the first window: returns None and commits state; a second call with time completes and equals `report` | Return the partial total |
| U8 | unit | `others={"/employ"}`, session runs `/developer` then `/employ`: the `/developer` hook is silent; reversed order, it prints | Ignore `others` |
| U9 | unit | Last assistant row text differs from `last_assistant_message` after the retries: silent | Print without the check |
| U10 | unit, `tests/test_usage.py` (existing) | `walk` after `_tally` is extracted | covered by existing cases; extraction that changes dedupe fails `test_a_call_written_as_several_rows_counts_once` |
| P1 | process, `tests/test_stopline_process.py` | `python -I -m crewkit.stopline /x` with garbage stdin, with `{}`, with a missing transcript: exit 0, stdout and stderr empty | Remove the outer `except BaseException` (a traceback reaches stderr) |
| P2 | process | Run from a cwd holding a planted `crewkit/__init__.py` that writes a marker, using the command from `COMMAND`: marker absent | Drop `-I` from `COMMAND` |
| P3 | process | Fixture rows carry a marker string in a prompt, a tool input, a tool result and `last_assistant_message`: marker absent from stdout, stderr and the state file's bytes | Store `usage.prompt(r)` in state, or let an exception message print |
| P4 | process | `transcript_path` is a FIFO with no writer: exit 0 within 3.5 s (subprocess timeout 10 s) | Remove the `setitimer` alarm |
| P5 | process | State file mode 0600 and folder 0700 under a temporary `XDG_CACHE_HOME` | Create with the default umask |
| P6 | process | Stdout is one JSON object whose `systemMessage` equals `developer usage --line`'s text format for the fixture | Print the bare line, not JSON |
| L1 | live, `tests/test_stopline_live.py`, skipped unless `CREWKIT_LIVE=1` | `claude -p "/probe-cycle say ok" --setting-sources project --output-format stream-json --verbose` in a temporary project with a project skill `probe-cycle` and a `.claude/settings.json` whose only hook is the Stop entry: a `system`/`informational` message carries `Tokens this cycle:` and equals `line(report(…))` read from the transcript afterwards. One haiku call per run | Point the hook at `SubagentStop` (no message), or make it async |
| C1 | process, developercrew `tests/test_install.py` | The pyproject's Stop hook equals `crewkit.stopline.COMMAND` with `/developer` | Drop `-I` or name another skill |
| C2 | process, employmentcrew `tests/test_install.py` | Same with `/employ` | Same |

Layers: the hook crosses a process boundary (Claude Code to the interpreter) and a deployed
configuration (settings.json written by `crewkit install`), so it gets the process layer and the
gated live layer beside the unit tests. Placement: crewkit has no CI workflow; every leg is local
darwin (`targets/crewkit/AGENTS.md`), so each test is collected by `unittest discover -s tests` in
the core leg, which needs no extra. No Linux leg is run; placed for it, not run there.

## Verification

```sh
cd <worktree>                                   # a worktree of ~/Developer/crews/crewkit off 50bc13b
uv run python -m unittest discover -s tests     # the core leg; U*, P*, the existing suite
CREWKIT_LIVE=1 uv run python -m unittest tests.test_stopline_live   # one haiku call
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base 50bc13b
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo . --base 50bc13b \
  --head <branch> --test-cmd "uv run python -m unittest {file}"
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base 50bc13b \
  --plan ~/Developer/databricks/agents/targets/crewkit/products/crewkit-usage-hook/plan.md
# Control against the built artifact: build the wheel, install it into a scratch venv, delete stopline.py
# from site-packages, rerun P1 to P6 against that interpreter; each must fail.
uv build && uv venv /tmp/<lane>/v && /tmp/<lane>/v/bin/pip install dist/crewkit-*.whl
# Speed, on the same three transcripts as above: first and next run under 1.5 s on this session,
# the next run under 50 ms on the 308 MB one.
python -I <lane scratch>/bench_stopline.py   # written with the build, from evidence/2026-11-17/crewkit-usage-hook/proto_stopline.py; read-only on ~/.claude/projects
```

The equivalence check on real transcripts (prototype total equals `report` on the three sessions) is
a control run read-only on `~/.claude/projects`, recorded in the evidence folder, never committed as a
fixture: those files are the owner's conversations.

## Evidence

`agents/evidence/2026-11-17/crewkit-usage-hook/`: `stop_probe.py` (the probe hook), `settings.json`
(the throwaway project settings), `stop.jsonl` (what the hook saw on both runs), `run1.jsonl` (the
stream-json run), `run2.txt` (the text run's stdout), `proto_stopline.py` (the prototype measured
above). The timing figures were printed to the terminal and are recorded only in this plan.
