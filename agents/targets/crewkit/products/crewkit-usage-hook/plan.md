---
slug: crewkit-usage-hook
target: crewkit
task: design
track: products
written: 2026-11-17
round: 2 (round 1 kept at scratch/plan-r1.md)
answers: framing.md (changes 1 to 11), review-design.md (M1, M2, should_fix 1 to 11, S1 to S3), repro-round1.md
status: design, no code
repository: ~/Developer/crews/crewkit
base: 50bc13b (tag v0.14.1, main), read 2026-11-17
release: its own crewkit minor, tagged when this slug clears parity; not bundled with crewkit-agent-sdk-auth or crewkit-plan-langchain. 0.15.0 if it tags first, else the next free minor.
python: ">=3.11 (crewkit's floor); standard library only, like spec.py and guard.py"
also_changes:
  - ~/Developer/crews/developercrew at cb036c5 (SKILL.md frontmatter hook, tag bump, `usage --session`, Lead text in a second commit)
  - ~/Developer/crews/employmentcrew at dbddcd4 (SKILL.md frontmatter hook, tag bump, Lead text and decisions.md in a second commit)
inputs:
  - owner's ask, 2026-11-17: the end-of-reply usage line computed fresh by the harness after every Lead reply
  - Claude Code hooks reference, code.claude.com/docs/en/hooks, read 2026-11-17 (Stop; JSON output; Hooks in skills and agents; Limits on skill hooks; async hooks)
  - framing.md, review-design.md, repro-round1.md in this folder
  - agents/evidence/2026-11-17/crewkit-usage-hook/ (probe hook, two probe runs, prototype)
context_brief: none written for this slug; no targets/crewkit/UPSTREAM-PRACTICE.md exists (framing parity item 1, unmet)
layers:
  - name: unit
    path: ["tests/test_stopline.py", "tests/test_usage.py"]
  - name: process
    path: "tests/test_stopline_process.py"
  - name: live
    path: "tests/test_stopline_live.py"
tests:
  - {name: tests/test_stopline.py, ci: [macos-local]}
  - {name: tests/test_usage.py, ci: [macos-local]}
  - {name: tests/test_stopline_process.py, ci: [macos-local]}
  - {name: tests/test_stopline_live.py, ci: [macos-local]}
  - {name: "developercrew: tests/test_install.py, tests/test_usage.py (added cases)", ci: [macos-local]}
  - {name: "employmentcrew: tests/test_install.py, tests/test_usage.py (added cases)", ci: [macos-local]}
---

# crewkit: the cycle's usage line printed by a Stop hook

crewkit gains `crewkit.stopline`, run by Claude Code as a synchronous `Stop` hook after every reply of
the main session. It reads the transcript Claude Code names on its stdin, totals the cycle that began
at the last prompt the owner typed to run the crew's skill (`/developer`, `/employ`), the Lead's
calls and every agent spawned in that cycle at any depth, each API call once across all files, and
prints `{"systemMessage": "Tokens this cycle: … · API price: $…"}`. On every error, in a session with
no typed cycle, and when it could not finish counting inside its budget, it prints nothing and exits 0.

Each crew declares the hook in its skill's frontmatter, so Claude Code registers it only in a session
where the skill ran, provided the two probe rows below pass on the live layer; otherwise each crew
declares the same command under `[[tool.crewkit.hooks]]` (the settings route).

`usage.report` is fixed in the same change, since `developer usage --line` and `employmentcrew usage`
share its two counting gaps (M1), and gains selection by session id so both commands stop guessing the
session by mtime. The Lead keeps typing the line until one interactive render of the hook's line has
been seen; a second commit in each crew then drops it.

## Item map

| Item | Where answered | Tests |
|---|---|---|
| M1 leg 2: depth-2 agents never selected | Invariant; Counting rule; `report` fix | U1, R1 |
| M1 leg 1: fork replay counted per file | Counting rule (one `seen` across all selected files); `report` fix | U1, R2 |
| M1 oracle: not `report` alone | U1's fixture has hand-computed totals; U1c checks agreement with the fixed `report` separately | U1, U1c |
| M2: P4 cannot go red | P4 now blocks on an unclosed stdin pipe; the transcript is opened `O_NONBLOCK` and `fstat`ed (step 2) | P4, P10 |
| Coordinator: fix `report` itself | `usage.py` changes | R1, R2, C3 |
| F1: weigh skill-frontmatter Stop hooks | Declaration; Alternatives, a row per clause; probes FM1, FM2 | L1, C1, C2 |
| F2: cost in sessions that never ran a crew; state growth | Cost; state kept only after a cycle starts; pruning | U12, U13 |
| F3: one stdlib manifest reader | `spec.installed_skills()`, used by `install._read_others` and step 6 | P8, existing install tests |
| F4: round each file's price to four places | Counting rule | U1b |
| F5: retry an absent `.meta.json` | Step 5 | U4 |
| F6: final call in two text blocks; the comparison stated | Step 8 | U9 |
| F7: P4 on an unclosed stdin; `O_NONBLOCK` and `fstat` | Steps 1, 2, 9 | P4, P10 |
| F8: L1 through the declaration route, with a second prompt | L1 | L1 |
| F9: keep both commands; `--session`; selection by id in crewkit | `usage.session_path`; crew changes | R3, C3, C4 |
| F10: stage the Lead-text removal after an interactive render; employ timing | The Lead's instructions | V-int |
| F11: its own minor | front matter `release`; Release | none |
| SF1: transcript rewritten in place | Step 3 identity adds a hash of the 64 bytes before the offset | U5 |
| SF2: `\|\| true` | Declaration | P9, C1, C2 |
| SF3: state growth; state only after the cycle; name without `/` | Step 3; pruning | U12, U13, U14 |
| SF4: first Stop on a long non-crew session | Cost (frontmatter route removes it; settings route bounded by the budget) | U7 |
| SF5: a row longer than the window | Step 4 grows the window to the next newline | U10 |
| SF6: corrupt `.meta.json` | Step 5 skips it and retries next run | U11 |
| SF7: unique temporary state name | Step 10 `tempfile.mkstemp` | U15 |
| SF8: disarm the alarm before printing | Step 10 | U16 |
| SF9: sequence the release | The Lead's instructions; V-int | V-int |
| SF10: manifest reader untested; nested, forks, rewrite, double Stop | P8; U1; U5; U9 | as listed |
| SF11: keep the final-call check | Step 8 | U9 |
| S1: alarm half-done | Kept, and P4 now reaches it (stdin is the one unbounded read) | P4 |
| S2, S3 | `others` kept with P8; nothing else stripped | P8 |

## The invariant

**The usage line shown after a Lead reply is computed by the harness at that reply's Stop, from that
session's transcript and the agent files beside it, and counts each API call of the cycle exactly
once: the Lead's calls from the cycle's start and every agent the cycle spawned, at any depth. It is
never shown when it is incomplete or when the session has no typed cycle.** The model never types it.

Where code at 50bc13b breaks it:

- `usage.report` selects an agent only when its `toolUseId` is an `Agent` call in the Lead's window or
  its id is in a `toolUseResult` there. A depth-2 agent's `toolUseId` sits in its parent agent's
  file, so it is never selected; reproduced at +1.36% (13 depth-2 files, 55.1M tokens) and +0.17% on
  two sessions (`repro-round1.md`).
- `walk` keeps `seen` per file. A fork agent (`isFork: true`) replays its parent's rows, so a call id
  can sit in several files; 94 such ids on one session, 0.42% across all files. Today's selection
  never picks the files that hold them, so the printed figure does not move, but once nesting is
  selected, per-file `seen` overcounts: nested alone +1.36%, nested with one `seen` +1.09%. Both legs
  are fixed together.
- The Lead types the line from a command it must remember to run (`skills/developer/SKILL.md`,
  Reporting; `skills/employ/SKILL.md`, "Every cycle ends with its tokens and API price"), and both
  commands pick the session by newest mtime (`developercrew` `tools/usage.py` `cli`, `found[-1]`;
  `employmentcrew` `tools/usage.py` `main`, `sessions[-1]`).
- `report(turn="cycle")` falls back to the last prompt when the command never ran; the hook must be
  silent there.

## What Claude Code gives a Stop hook

Read from the hooks reference on 2026-11-17: Stop runs when the main agent finishes responding, not on
a user interrupt; API errors fire StopFailure, which discards `systemMessage`. Input adds
`stop_hook_active`, `last_assistant_message`, `background_tasks` and `session_crons` to the common
fields. `transcript_path` "may lag the in-memory conversation". An async hook's `systemMessage` is not
shown to the user. Exit 2 on Stop sends the model back to work. Skill frontmatter hooks are registered
"when you or Claude invoke the skill" and run "for the rest of the session".

Measured on darwin, Claude Code 2.1.326, two `claude -p` runs on haiku in a scratch project with a
throwaway project settings file and `--setting-sources project` (evidence folder, `stop.jsonl`,
`run1.jsonl`, `run2.txt`): the final assistant row with `usage` was in the transcript at Stop on both
runs and the file ended in a newline; stream-json delivered the line as
`{"type":"system","subtype":"informational","content":"Stop says: …"}`; `-p` text mode showed
nothing; the transcript recorded the line as an `attachment` row of type `hook_system_message`, which
`usage.prompt` ignores. Not measured: the interactive terminal, the remote session view, a frontmatter
hook, and a resumed session.

## Speed (measured, round 1)

Darwin, warm cache. `report(cycle)` on this session: 128 to 145 ms; on the largest session on the box
(308 MB plus 2.9 GB of agent files, 529 agents): 9 to 14 s and 3.1 GB RSS. The incremental prototype
(`evidence/…/proto_stopline.py`) matched `report` there and took 0.5 to 10.8 ms on a run with no new
bytes. Interpreter start plus `import crewkit.usage`: 30 to 40 ms. These figures predate the M1 fix;
the global `seen` adds set lookups, not reads, so the next-run figure is expected to hold. Expected,
not measured.

## Design

### The counting rule, shared by `report` and the hook

- **Selection.** An agent file is selected when its `toolUseId` is an `Agent` call in the Lead's
  window, or its id is in a `toolUseResult` in the window, or its `parentAgentId` is a selected agent.
  Agents are visited in `(spawnDepth, name)` order, so a parent is decided before its children; a meta
  without `spawnDepth` counts as depth 1 (one of 645 metas on the reproduced session lacks
  `toolUseId`, none lacks `spawnDepth`).
- **De-duplication.** One `seen` set spans the Lead's window and every selected file, in that order.
  The Lead owns a call it shares with a fork; between agents the shallower, then the
  lexically first, owns it. Totals do not depend on the order; per-agent rows in `report`'s text do.
  That a replayed row carries the same `usage` as its original is expected from the shared message
  id, not measured.
- **Price.** Each file's price is rounded to four places before summing, as `report` does today, so
  the hook and `developer usage --line` print the same cents.

`usage.py` at 50bc13b changes as follows: the per-call block of `walk` moves into
`_tally(row, seen, acc)`; `walk` takes an optional `seen` that `report` passes across the Lead's chunk
and the agents; `report` selects by the closure above. New: `session_path(session_id) -> Path | None`,
which validates the id against `[A-Za-z0-9-]{1,64}` and returns the single
`~/.claude/projects/*/<id>.jsonl` that exists.

### `crewkit/stopline.py` (new, about 220 lines)

```
def skill_command(crew: str, skill: str) -> str   # the declared command, one source for both crews
def total(transcript: Path, command: str, state: dict, others: set[str], deadline: float) -> dict | None
def main(argv: list[str] | None = None) -> int
```

`skill_command("developercrew", "developer")` returns
`"$(cat ~/.config/developercrew/crew-path)"/.venv/bin/python -I -m crewkit.stopline developer || true`.

1. **Arm and read the event.** `main` points `sys.stderr` at `os.devnull`, arms
   `signal.setitimer(ITIMER_REAL, 3.0)` whose handler calls `os._exit(0)`, and reads stdin as JSON.
   Stdin is the one read with no bound of its own. It acts only when `hook_event_name == "Stop"` and
   `session_id` matches `[A-Za-z0-9-]{1,64}`.
2. **Open the transcript.** `os.open(transcript_path, O_RDONLY | O_NONBLOCK)`, then `os.fstat` on the
   descriptor; anything but a regular file whose name ends `.jsonl` is silent. The type check and every
   read see the same file.
3. **Load state.** `${XDG_CACHE_HOME:-~/.cache}/crewkit/stopline/<session_id>-<skill>.json`, the skill
   without its slash, file 0600 in a 0700 folder. It holds `st_dev`, `st_ino`, the Lead's offset, the
   SHA-256 of the 64 bytes before that offset, and, only once a cycle has started, the cycle's `seen`
   ids, the Lead's sums, the selected tool and agent ids, and per agent its offset, sums and, once
   readable, its `toolUseId`, `parentAgentId` and `spawnDepth`. No prompt, tool input, result, reply
   text or hint is stored; `walk`'s `top` list is not computed. A state whose identity fields, size
   bound or hash disagree with the open file, or that does not parse, is discarded and the count starts
   at byte 0.
4. **Feed the Lead.** From the offset, read 8 MB windows cut at the last newline; a window with no
   newline grows until one is found or the file ends, and a half-written last line waits for the next
   run. Each complete row goes through `usage.prompt` and the cycle rule copied from `report` (a typed
   prompt holding `<command-name>/<skill>` or starting `/<skill>`); a start resets the Lead's sums,
   `seen` and selection. Before the first start only the offset and hash advance. Offsets and sums
   are committed after each window.
5. **Feed agents.** One `stat` per `agent-*.jsonl`. A `.meta.json` that is absent, empty or does not
   parse is skipped this run and read again on the next; nothing about it is cached. Selected files
   that grew are fed from their offsets through the same `_tally` and the same `seen`.
6. **Who prints.** `others` is the set of skills of every other installed crew, from
   `spec.installed_skills()`: each `~/.config/*/install.json` that parses as an object, each
   `links[].path` whose parent folder is named `skills`, at user or project scope. The hook prints only
   when its cycle started after the last typed prompt that started any skill in `others`. Unreadable
   manifests are skipped; with none readable, `others` is empty and the hook prints for its own cycle.
   `install._read_others` reads the manifests through the same helper.
7. **Deadline.** A cooperative 1.5 s deadline is checked between windows and files. Past it, the hook
   commits state, prints nothing and exits 0; the next reply resumes.
8. **The final call.** The text compared is the final call's text blocks, from every row sharing the
   last call's message id, joined and with runs of whitespace collapsed, against
   `last_assistant_message` treated the same way. On a mismatch the hook re-reads new bytes three times
   100 ms apart, then is silent for this reply. When a run reads no new bytes and the stored state
   says the previous run at this offset passed the check, the check is skipped, so a second Stop on the
   same transcript still prints. The texts are compared in memory and never stored.
9. **Silence.** The body runs under one `except BaseException`; every path the module controls exits
   0. The declared command ends `|| true`, so an interpreter that is missing or a crewkit without the
   module exits 0 too.
10. **Commit and print.** State is written through `tempfile.mkstemp` in the state folder and
    `os.replace`d into place. The timer is cancelled, then the JSON object is written and flushed.
    Once a day (the mtime of a `.pruned` marker), files in the state folder matching
    `<id>-<skill>.json` and older than 30 days are removed; nothing else in the folder is touched.

### Declaration (route chosen on the live probes)

Frontmatter route, taken when FM1 and FM2 pass on L1. developercrew `skills/developer/SKILL.md`
frontmatter gains:

```yaml
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"$(cat ~/.config/developercrew/crew-path)"/.venv/bin/python -I -m crewkit.stopline developer || true'
```

employmentcrew's `skills/employ/SKILL.md` the same with `employmentcrew` and `employ`. The crew-path
file is the one `crewkit install` already writes; no `${CLAUDE_SKILL_DIR}` expansion is relied on.
The crewkit tag bump to the new minor lands in the same commit.

Settings route, if either probe fails: each crew's `pyproject.toml` gains `[[tool.crewkit.hooks]]`,
`event = "Stop"`, `command = "{crew_path}/.venv/bin/python -I -m crewkit.stopline <skill> || true"`.
Never both: Claude Code keeps a skill's copy and a settings copy of one handler separate, and both
would print.

`-I` keeps the session's working directory off `sys.path`; without it a planted `crewkit/` there
imports (checked by the Reviewer, review-design S3).

### Cost

Frontmatter route: nothing runs in a session that never invoked the skill. A session where Claude, not
the owner, invoked the skill registers the hook; it reads the transcript and prints nothing, since the
cycle rule counts only typed prompts.

Settings route: in every other session on the box, each crew's hook starts an interpreter (30 to 40 ms,
measured) and walks the transcript once from byte 0, up to 1.5 s per reply until it catches up, then
only new bytes (expected, from the prototype's figures). Its state holds an offset and a hash and
nothing else until a cycle starts, and pruning removes it 30 days after the session's last reply.

### `usage` commands and the Lead's instructions

- developercrew `tools/usage.py` `cli` gains `--session <id>` through `usage.session_path`;
  employmentcrew's `main` keeps its `--session` and resolves it through the same helper. Both SKILL.md
  passages that run them pass `--session ${CLAUDE_SESSION_ID}`. That the substitution reaches these
  passages is expected from the skills reference, not measured.
- First commit in each crew: the hook, the tag bump, `--session`. The Lead's typed line stays.
- V-int, before the second commit: one interactive `/developer` reply in the terminal, and in the
  remote session view if the owner reads replies there, shows the hook's line. Recorded with the
  Claude Code version and a screenshot path in the evidence folder.
- Second commit, developercrew: SKILL.md Reporting says the harness prints the cycle's line after each
  reply and the Lead does not type it; `developer usage --line --session ${CLAUDE_SESSION_ID}` prints
  it on demand. The `lead` backstory in `config/agents.yaml` drops "and each cycle ends with the
  cycle's usage line"; `lead.md` is re-rendered.
- Second commit, employmentcrew: "Every cycle ends with its tokens and API price" is rewritten the
  same way and step 2 drops "end with the token line below". The line now prints after every reply,
  survey questions included, which supersedes the 2026-11-04 rule that it comes once the cycle is
  complete; that goes into the workspace's `decisions.md` under the owner's 2026-11-17 ask. The journal
  line (`usage --save`) stays.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| stdin parses as a Stop event with a valid session id | continue | silent, exit 0 | stdin never closes: the 3 s alarm, `os._exit(0)`, no write |
| transcript opens and `fstat` says regular `.jsonl` | continue | missing, EACCES, a FIFO or a folder: silent, state untouched | EIO mid-read: silent; state keeps its last committed window |
| state identity (`st_dev`, `st_ino`, size ≥ offset, hash of 64 bytes before it) and parse | resume | absent: count from byte 0 | any field disagrees or parse fails: discard, count from byte 0; never trusted |
| `.meta.json` readable | select by the rule | absent: skip, retry next run | empty or corrupt: skip, retry next run, nothing cached |
| typed cycle in the session | count it | silent | not possible: absence is read from the whole transcript |
| another crew's skill typed later | silent | print | manifests unreadable: print for the own cycle |
| final call present at Stop | print | three re-reads, then silent for this reply | no new bytes since a run that passed: print |
| deadline | under 1.5 s: print | over: commit, silent, resume next reply | 3 s alarm: `os._exit(0)`, no write; disarmed before printing |
| state write | replaced into place | ENOSPC, EACCES: the line still prints, since it was computed whole | same as no |
| pruning | old matching files removed | nothing old | unreadable entry: skipped |

The hook takes no lock and spawns nothing; it deletes only its own state files by name and age. Two
crews' hooks on one Stop write different files.

## Alternatives

- **Call `report` on every Stop, no state.** 150 ms here, 9 to 14 s and 3 GB on the long session,
  every reply. Rejected on that measurement.
- **Settings route as the only route.** Works today with no probe, but runs in every session on the
  box and leaves state for each (F2). Kept as the fallback.
- **Skill frontmatter, clause by clause (F1):**

| Clause (hooks and skills references) | Bearing |
|---|---|
| Registered when "you or Claude invoke the skill", kept for the rest of the session | The cycle rule still requires a typed prompt; U2b holds that |
| A skill's copy of a handler stays separate from a settings copy | Declare one route, never both; C1 and C2 check the frontmatter, and the crews' pyproject gains no Stop entry |
| `strictPluginOnlyCustomization` drops personal skills' frontmatter hooks | It drops settings hooks too; no worse |
| 1,024 hooks per source | One hook per crew skill; does not bind |
| `${CLAUDE_SKILL_DIR}` in a hook command not documented | Not used; the command reads `~/.config/<crew>/crew-path` (probe FM1) |
| Registration across `--resume` or `/clear` not documented | Probe FM2; expected to need the skill invoked again. If it does not survive `--resume`, the settings route is taken |

- **An `async: true` hook.** Its `systemMessage` is not shown to the user. Rejected.
- **The status line.** One per user, not per crew, and not after each reply. Not taken.
- **A `usage_line` key in `[tool.crewkit]`.** Moot under the frontmatter route; under the settings route
  the hooks table already carries it and C1, C2 catch drift.
- **A `timeout` key on hooks.** The in-process alarm bounds the run at 3 s with no spec change.

Copied rules: the cycle rule is copied from `report` so the hook and the command agree; its premise
(a typed skill invocation records `<command-name>/developer`) holds in this session's transcript. The
fail-open rule is copied from developercrew's `guard.py`; nothing depends on the line.

## What this does not do

- No line after an interrupted reply or one ending in an API error.
- The line is a notice after the reply, not text inside it; `-p` text mode shows nothing (measured).
- Where another Stop hook blocks and the turn continues, the line can show more than once; each is
  fresh.
- The cycle rule's prefix match is unchanged: `/developer` also matches a typed `/developerx`.
- A session forked or resumed into a new transcript that copies earlier rows counts them again; the
  global `seen` spans one session's files, not sessions.
- Under the settings route, the first replies after install on a long unrelated session do the
  catch-up work and print nothing.
- The price is the API list rate, not what the plan bills.

## Design note (for the crewkit README, "Token use and API price")

`crewkit.stopline` prints the current crew cycle's tokens and API list price after every reply of the
main session, as a Claude Code Stop hook declared in the crew skill's frontmatter with the command
`crewkit.stopline.skill_command()` returns. It reads only the transcript Claude Code names and the
agent files beside it, counts each API call once at any agent depth, keeps numbers and call ids under
`~/.cache/crewkit/stopline/` for 30 days, and stays silent with exit 0 where the skill was never typed,
past its 1.5 s budget, and on any error. `usage.report` counts the same way.

## Tests

Every test fails on 50bc13b: `stopline` does not exist, `report` lacks the closure and the global
`seen`, and `session_path` does not exist. Each mutation is a hand edit saved as a patch, run, and
reverted (`procedure-test-coverage.md`).

U1's fixture is built by hand and its expected totals are constants in the test, worked from the
fixture's `usage` blocks, not computed by `report`: a Lead with two cycles, a call written as three
rows, a fork whose file replays two Lead rows (same ids, same usage), an agent at depth 1 and a depth-2
agent whose `toolUseId` is in its parent's file and whose `parentAgentId` names the parent.

| # | Layer, path | Mechanism | Mutation that turns it red |
|---|---|---|---|
| U1 | unit, `tests/test_stopline.py` | For every byte offset k of U1's fixture, `total` on the first k bytes then on the rest equals the hand-computed tokens and `line()` text | (a) per-file `seen`: the fork's rows count twice; (b) drop the `parentAgentId` clause: the depth-2 agent is missing; (c) advance the offset to the read's end, not the last newline; (d) drop `seen` from state: a call split across k counts twice |
| U1b | unit | Two agents priced $0.00249996 each: printed `$0.01`, from four-place rounding per file | Sum unrounded (prints `$0.00`) |
| U1c | unit | `total` equals the fixed `report(…, "cycle")` on U1's fixture | Change `_tally` in one caller only |
| U2 | unit | No typed `/developer` prompt: `None` | Fall back to the last prompt, as `report` does |
| U2b | unit | A `Skill` tool call for `developer` and no typed prompt: `None` | Treat a Skill tool invocation as a cycle start |
| U3 | unit | A second `/developer` resets sums, `seen` and selection; an agent of the first cycle is not counted | Reset the Lead's sums but not the selection |
| U4 | unit | An agent file that grows between runs is counted to its new last line; a `.meta.json` written after its `.jsonl` is picked up on the next run | Skip an agent already in state; or cache an absent meta as absent |
| U5 | unit | State discarded and recount equal to a fresh count for: another `st_ino`; a file shorter than the offset; the file rewritten in place, longer, with different bytes before the offset | Drop the 64-byte hash (the third case prints the old figure) |
| U6 | unit | Corrupt state JSON: fresh count, same line | Keep the offset read from a partial parse |
| U7 | unit | Deadline passed after the first window: `None`, state committed; a second call completes and equals U1's constants | Return the partial total |
| U8 | unit | `others={"employ"}`: typed `/developer` then `/employ`, the developer hook is silent; reversed, it prints | Ignore `others` |
| U9 | unit | Final call in two text blocks across two rows: prints. Final call missing after three re-reads: silent. A second Stop with no new bytes after a passing run: prints | Compare against the last row only (first case); require new rows for the check (third case) |
| U10 | unit | A 9 MB row with no newline inside the first window: the offset passes it and its call counts | Cut at the last newline only (offset never moves) |
| U11 | unit | An empty `.meta.json`: the run still prints for the rest; fixed before the next run, its agent counts | Let the parse error reach the outer handler (silent every reply) |
| U12 | unit | A transcript with no cycle leaves state with an offset and a hash, no `seen` and no agent maps | Keep `seen` from byte 0 |
| U13 | unit | Pruning under a temporary cache folder: a matching file 31 days old goes, a 29-day file stays, a foreign file stays, a second run the same day prunes nothing | Glob `*` (the foreign file goes); or drop the age test |
| U14 | unit | State path for `/developer` is `<id>-developer.json` in the state folder | Use the command with its slash (lands in a subfolder) |
| U15 | unit | Two saves interleaved by a patched `os.replace`: both renames succeed and the file parses | A fixed `.tmp` name (the first rename fails) |
| U16 | unit | `sys.stdout` patched with a writer that records `signal.getitimer(ITIMER_REAL)`: `(0.0, 0.0)` at the write | Print before cancelling the timer |
| R1 | unit, `tests/test_usage.py` | `report` on U1's fixture counts the depth-2 agent | Drop the closure |
| R2 | unit | `report` counts the fork's replayed calls once | Per-file `seen` |
| R3 | unit | `session_path` finds `<id>.jsonl` under a temporary `HOME`; `../x` and an id with `/` return `None` | Skip the id pattern |
| P1 | process, `tests/test_stopline_process.py` | `python -I -m crewkit.stopline developer` with garbage stdin, `{}`, a missing transcript: exit 0, stdout and stderr empty | Remove the outer `except BaseException` |
| P2 | process | `skill_command` text run through `sh -c` from a cwd holding a planted `crewkit/__init__.py` that writes a marker, with the crew-path file under a temporary `HOME`: no marker | Drop `-I` |
| P3 | process | A marker string in a prompt, a tool input, a tool result and `last_assistant_message`: absent from stdout, stderr and the state file's bytes | Store `usage.prompt(r)` in state, or let an exception's text print |
| P4 | process | stdin is a pipe the test never closes: exit 0 within 3.5 s (subprocess timeout 10 s) | Remove the `setitimer` alarm (the subprocess times out) |
| P5 | process | State file 0600, folder 0700 under a temporary `XDG_CACHE_HOME` | Default umask |
| P6 | process | stdout is one JSON object whose `systemMessage` equals U1's line | Print the bare line |
| P7 | process | Exit code is 0 on every case above, never 2 | Exit 1 on a bad event |
| P8 | process | Temporary `HOME` with three manifests: one user-scope link, one project-scope link, one unreadable: `others` holds both skills; `install._read_others` reads the same two | Count only links under `~/.claude/skills`; or raise on the unreadable one |
| P9 | process | `skill_command` with no crew-path file: `sh -c` exits 0 with no output | Drop `\|\| true` (exit 127) |
| P10 | process | `transcript_path` is a FIFO with no writer: silent within 1 s | Open without `O_NONBLOCK` (the open blocks until the 3 s alarm, past 1 s) |
| L1 | live, `tests/test_stopline_live.py`, skipped unless `CREWKIT_LIVE=1` | Temporary project with a project skill `probe-cycle` whose frontmatter declares the Stop hook in `skill_command`'s form, the crew-path read from a file named by an env var. Call 1: `claude -p "/probe-cycle say ok" --setting-sources project --output-format stream-json --verbose`: an informational message carries `Tokens this cycle:` equal to `line(report(…))` read afterwards (FM1: a frontmatter hook runs, the command substitution works). Call 2: `claude -p --resume <id> "say ok again"` in stream-json: a second line, larger (FM2: the hook survives `--resume`). Two haiku calls a run | Declare the hook under `SubagentStop`, or `async: true` (no message) |
| C1 | process, developercrew `tests/test_install.py` | SKILL.md frontmatter `hooks.Stop[0].hooks[0].command == skill_command("developercrew", "developer")`, and the pyproject declares no Stop hook | Drop `-I` or `\|\| true`; or declare both routes |
| C2 | process, employmentcrew `tests/test_install.py` | Same with `employ` | Same |
| C3 | process, developercrew `tests/test_usage.py` | `usage --line --session <older id>` prints the older session's figure while a newer session sits in the folder | Ignore `--session` (mtime pick) |
| C4 | process, employmentcrew `tests/test_usage.py` | `usage --session <older id> --turn cycle --line` resolves through `usage.session_path` and prints the older session's figure | Resolve through the folder glob |
| V-int | manual, before the crews' second commit | Interactive `/developer` reply in the terminal (and the remote view if used) shows the line | The crews' second commit waits |

If L1 call 2 shows no line, FM2 failed: the declaration moves to the settings route, C1 and C2 assert the
pyproject entry instead, and L1 is rebuilt through `crewkit install --scope project --target <tmp>` from a
fixture crew (framing change 8, settings form).

Layers: the hook crosses the Claude Code to interpreter boundary and a deployed declaration, so the
process and live layers sit beside the units. Placement: crewkit has no CI; every leg is local darwin
(`targets/crewkit/AGENTS.md`), and `unittest discover -s tests` in the core leg collects every file
above. No Linux leg runs; placed for it, not run there. L1 needs the owner's allowance for two model
calls per run.

## Verification

```sh
cd <worktree>                                    # a worktree of ~/Developer/crews/crewkit off 50bc13b
uv run python -m unittest discover -s tests      # core leg: U*, R*, P*, the existing suite
CREWKIT_LIVE=1 uv run python -m unittest tests.test_stopline_live    # L1, two haiku calls
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base 50bc13b
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo . --base 50bc13b \
  --head <branch> --test-cmd "uv run python -m unittest {file}"
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base 50bc13b \
  --plan ~/Developer/databricks/agents/targets/crewkit/products/crewkit-usage-hook/plan.md
# Control against the built artifact: install the wheel into a scratch venv, delete stopline.py and revert
# usage.py's closure in site-packages, rerun P* and R*; each must fail.
uv build && uv venv <lane scratch>/v && <lane scratch>/v/bin/pip install dist/crewkit-*.whl
# Real transcripts, read-only on ~/.claude/projects, never fixtures: the fixed report against
# scratch/repro/m1c.py's globally de-duplicated, nested totals on ffe2a3517ecc and 1df6781ddb1a (equal),
# and the hook's first and next run times on the three sessions of the Speed table.
~/Developer/crews/developercrew/.venv/bin/python -I scratch/repro/m1c.py ffe2a3517ecc 1df6781ddb1a
# Crews, after the tag bump: each crew's full suite, not only C1 to C4.
```

## Evidence

`agents/evidence/2026-11-17/crewkit-usage-hook/`: `stop_probe.py`, `settings.json`, `stop.jsonl`,
`run1.jsonl`, `run2.txt`, `proto_stopline.py` (round 1's prototype, gates passing; it has the per-file
`seen` and depth-1 selection that M1 names). This folder: `repro-round1.md` and `scratch/repro/`
(the Reviewer's reproduction), `scratch/plan-r1.md`.
