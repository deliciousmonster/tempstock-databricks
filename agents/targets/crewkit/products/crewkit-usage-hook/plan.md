---
slug: crewkit-usage-hook
target: crewkit
task: design
track: products
written: 2026-11-17
round: 8 (rounds 1 to 7 at scratch/plan-r1.md to plan-r7.md); round 8 answers framing-r4.md D1 and its clause on the installed clone
answers: framing.md (changes 1 to 11), framing-r2.md (R1 to R5), framing-r3.md (C1 to C4), framing-r4.md (D1), review-design.md (M1, M2, should_fix 1 to 11), review-design-r2.md (R2-M1, R2-S1 to R2-S5), review-design-r3.md (R3-M1, R3-M2, S1 to S7), review-design-r4.md (S-A to S-G), repro-round1.md to repro-round3.md
status: design, no code
repository: ~/Developer/crews/crewkit
base: 50bc13b (tag v0.14.1, main), read 2026-11-17
release: 'two crewkit commits, each a release in crewkit''s form. First `crewkit 0.14.2: usage counts nested agents and each call once` (the `report` fix and `session_path`), landed and tagged on main, which is merged into usage-hook before the second; the next free patch above main''s newest tag if main has moved past 0.14.1. Then `crewkit 0.15.0: the cycle''s usage line printed by a Stop hook`, tagged when this slug clears parity; 0.15.0 if it tags first, else the next free minor. Not bundled with crewkit-agent-sdk-auth or crewkit-plan-langchain. Tags and pushes go through scripts/push.sh, an outbound act the owner names; the build makes local commits only (see Release).'
python: ">=3.11 (crewkit's floor); standard library only, like spec.py and guard.py"
route: settings (`[[tool.crewkit.hooks]]`, event Stop); the skill-frontmatter route failed FM2 (repro-round2.md)
also_changes:
  - '~/Developer/crews/developercrew at cb036c5 (commit A: pin v0.14.2, `usage --session`, `nanos` sums; commit B: pin v0.15.0, Stop hook; commit C: Lead text. Each made only once its tag exists; no path pin committed)'
  - '~/Developer/crews/employmentcrew at dbddcd4 (commit A: pin v0.14.2, `--session` through `session_path`; commit B: pin v0.15.0, Stop hook; commit C: Lead text and decisions.md)'
inputs:
  - owner's ask, 2026-11-17: the end-of-reply usage line computed fresh by the harness after every Lead reply
  - Claude Code hooks reference, code.claude.com/docs/en/hooks, read 2026-11-17
  - framing.md, review-design.md to review-design-r3.md, repro-round1.md to repro-round3.md in this folder
  - agents/evidence/2026-11-17/crewkit-usage-hook/ (probe hook, probe runs, prototype, prefilter and backward-search benches)
context_brief: none written for this slug; no targets/crewkit/UPSTREAM-PRACTICE.md exists (framing parity item 1, unmet)
layers:
  - name: unit
    path: ["tests/test_stopline.py", "tests/test_usage.py"]
  - name: process
    path: ["tests/test_stopline_process.py", "tests/test_spec.py"]
  - name: live
    path: "tests/test_stopline_live.py"
tests:
  - {name: tests/test_stopline.py, ci: [macos-local]}
  - {name: tests/test_usage.py, ci: [macos-local]}
  - {name: tests/test_stopline_process.py, ci: [macos-local]}
  - {name: tests/test_spec.py, ci: [macos-local]}
  - {name: tests/test_stopline_live.py, ci: [macos-local]}
  - {name: "developercrew: tests/test_install.py, tests/test_usage.py (added cases)", ci: [macos-local]}
  - {name: "employmentcrew: tests/test_install.py, tests/test_usage.py (added cases)", ci: [macos-local]}
---

# crewkit: the cycle's usage line printed by a Stop hook

crewkit gains `crewkit.stopline`, run by Claude Code as a synchronous `Stop` hook after every reply of
the main session. Each crew declares it under `[[tool.crewkit.hooks]]` with `event = "Stop"`, and
`crewkit install` writes it to the user's `settings.json` as it does the crews' other hooks. The hook
reads the transcript Claude Code names on its stdin, totals the cycle that began at the last prompt the
owner typed to run the crew's skill (`/developer`, `/employ`), the Lead's calls and every agent spawned
in that cycle at any depth, and prints `{"systemMessage": "Tokens this cycle: … · API price: $…"}`.
On every error, in a session with no typed cycle, and when it could not finish counting inside its
budget, it prints nothing and exits 0. Its first Stop in a session searches the transcript backward
for the skill's marker bytes and parses only from the last cycle start; a session that never ran the
skill is ruled out before any row is parsed (0.54 s on the box's largest transcript, 308 MB), and
every later Stop reads only new bytes. `crewkit doctor` gains a soft row that runs the interpreter the
hook command names; it reads `[warn]` only where doctor runs outside the crew's own launcher, since the
launcher's `uv run` syncs `.venv` first and so repairs the common breakage before the row runs.

`usage.report` is fixed in the same change, since `developer usage --line` and `employmentcrew usage`
share its counting gaps, and gains selection by session id so both commands stop guessing the session
by mtime. The Lead keeps typing the line until one interactive render of the hook's line has been
seen; a third commit in each crew (C, after the hook commit B) then drops it.

## Item map

| Item | Where answered | Tests |
|---|---|---|
| M1 leg 2: depth-2 agents never selected | Invariant; Counting rule; `report` fix | U1, R1 |
| M1 leg 1: fork replay counted per file | Counting rule (one `seen` across all selected files); `report` fix | U1, R2 |
| M1 oracle: not `report` alone | U1's fixture has hand-computed totals; U1c checks agreement with the fixed `report` | U1, U1c |
| M2: P4 cannot go red | P4 blocks on an unclosed stdin pipe; the transcript is opened `O_NONBLOCK` and `fstat`ed | P4, P10 |
| Coordinator r2: fix `report` itself | `usage.py` changes | R1, R2, R2b, C3 |
| R2-M1: frontmatter hook does not survive `--resume` | Route is settings; frontmatter moved to Alternatives with the measurement; C1, C2, L1, Cost, design note rewritten | C1, C2, L1 |
| R2-M1.1 / SF4 / F2: first Stop on a long non-crew session | Step 4 byte prefilter and backward first run; Cost, measured on the 308 MB transcript | U17, U18, P11 |
| R2-S1: forks replaying pre-cycle rows | Invariant softened; What this does not do (1 call, 91,875 tokens measured) | U1d |
| R2-S2: id-less rows under a shared `seen` | Call key: message id, `requestId`, `uuid`, else file name and byte offset; never `id(r)` | R2b, U1 |
| R2-S3: agent-file identity | Step 3 guards every file; any mismatch discards the whole state | U5b |
| R2-S4: mkstemp orphans, prune pattern | Step 10: temp named `<id>-<skill>.json.<rand>.tmp`; pruning matches both forms; skill `[A-Za-z0-9]+` | U13, U14 |
| R2-S5: one rounding rule | `usage.cycle_usd` over integer nano-dollars (round 4, R3-S1) | U1b, U1c |
| R3-M1: symlinked fixture interpreter cannot import crewkit under `-I` | Fixture `.venv/bin/python` is a `#!/bin/sh` wrapper that execs the test's interpreter; P2 and L1 assert a positive line, so a silent hook fails | P2, L1 |
| R3-M2: no state for another crew's later prompt | Step 3 stores `start_at` and `other_at` (byte offsets of the rows); step 6 rule; step 8's `checked_at` | U8 (three runs), U9 |
| R3-S1 / R2-S5: rounding order | Integer nano-dollars per call, summed, divided once (`cycle_usd`) | U1b |
| R3-S2: `usage.rows` splits at U+2028 and kin | `rows` splits on `\n` only; U1 holds a usage row with U+2028 | U1, R4 |
| R3-S3: U12's patched `open` misses reads | U12 becomes P11: an audit hook records every `open` and `os.scandir` in a subprocess | P11 |
| R3-S4: L1's install writes `~/.config/<crew>` | L1 names a throwaway crew, keeps the real `HOME` for the login, uninstalls and removes its config folder in `finally` | L1 |
| R3-S5: first Stop in a long crew session over budget | Step 4 first run searches backward for the last start (measured 0.05 s on the 110 MB session); What this does not do names a whole-session cycle | U18 |
| R3-S6: Skill-tool-only invocation; leading space | What this does not do | U2b |
| R3-S7: no signal when the hook cannot run | `stopline --check`; a `crewkit doctor` row | P12, D1 |
| F1: weigh skill-frontmatter hooks | Alternatives, a row per clause, with FM1 pass and FM2 fail | none (measured, repro-round2.md) |
| F3: one stdlib manifest reader | `spec.installed_skills()`, used by `install._read_others` and step 6 | P8 |
| F5: retry an absent `.meta.json` | Step 5 | U4 |
| F6: final call in two text blocks | Step 8 | U9 |
| F7: unclosed stdin; `O_NONBLOCK` and `fstat` | Steps 1, 2 | P4, P10 |
| F8: L1 through `crewkit install --scope project`, second prompt in one process | L1 | L1 |
| F9: keep both commands; `--session`; selection by id in crewkit | `usage.session_path`; crew changes | R3, C3, C4 |
| F10 / SF9: stage the Lead-text removal; employ timing | The Lead's instructions; V-int | V-int |
| F11: its own minor | front matter `release` | none |
| SF1: transcript rewritten in place | Step 3 hash of the 64 bytes before each offset | U5 |
| SF2: `\|\| true` | Declaration | P9, C1, C2 |
| SF3: growth; state only after the cycle; name without `/` | Step 3; step 10 | P11, U13, U14 |
| SF5: a row longer than the window | Step 4 grows the window | U10 |
| SF6: corrupt `.meta.json` | Step 5 | U11 |
| SF7: unique temporary name | Step 10 `mkstemp` | U15 |
| SF8: disarm the alarm before printing | Step 10 | U16 |
| SF10, SF11 | P8; U9 | as listed |
| S1 to S3 | Alarm kept and reached by P4; `others` kept with P8 | P4, P8 |
| R4 S-A: U1b has no fixture | U1b's ten calls written into the plan; asserted over groupings across files; mutation run with `+=` and `sum()` | U1b |
| R4 S-B: discarded state vs "no state" | Step 3: a discarded state takes the no-state path, the backward search; failure table rows say so | U5, U5b, U6 |
| R4 S-C: a row starting two crews; own skill in `others` | Step 6: `others` drops the argument skill; a tie (`other_at == start_at`) is silent for both crews | U8c, P8 |
| R4 S-D: `others` on the backward first run | U8b | U8b |
| R4 S-E: P11 misses `os.listdir`; agent files unwindowed | P11 records `os.listdir`; step 5 reads agent files in the same 8 MB windows with the deadline checked between them | P11, U7b |
| R4 S-F: process tests read the box's `~/.config` | Every process test but L1 pins `HOME` to a temporary folder and unsets `XDG_CACHE_HOME` (round 6, after F2-R2) | P1 to P12, D1, D2 |
| R4 S-G: "never incomplete"; "two replies"; parity gaps | Invariant reworded; catch-up figure restated as about five replies; What this does not do names the decoding and compaction gaps; 105 MiB cycle is 390 rows | none (text) |
| F2-R1: doctor row's reach | Step 9 and the summary restate it: `[warn]` only outside the crew's launcher; `install` runs the check too; silence is no longer its justification | D1, D2 |
| F2-R2: state path via `spec.home()`; uninstall residue | Step 3 path; What this does not do; design note | P5, U14 |
| F2-R3: `report`'s contract | "`report`'s contract after the change": dict keys, `nanos`, `seen` per turn mode, `by_key` in integers, figures that fall; developercrew `data` sums `nanos` | R5, R6 |
| F2-R4: release commit | Release section; front matter `release`; the `report` fix as 0.14.2 first | none (commit shape) |
| F2-R5: state size and rewrite time | Speed table row, measured on the 323 MB session; `seen` left unbounded | none (measured, `statesize.py`) |
| F2 settings note: crews pinned below the new minor | Release note sentence | none |
| F3-C1: where 0.14.2 lands | Release: tagged on `main`, `main` merged into `usage-hook` before 0.15.0, as 0.11.2 before 0.12.0; next-free-patch rule; front matter `release` | none (history) |
| F3-C2: `nanos` on `by_key` rows | Keys and `by_key` bullets | R6 |
| F3-C3: the crews take 0.14.2 | Crew commit A pins `v0.14.2` with `--session` and `nanos` sums, ahead of commit B's hook | C3, C4 |
| F4-D1: each release its own gates, control and parity | Release item 1 waits on `parity-0.14.2.md`; Verification split per release, 0.14.2 on base 50bc13b, 0.15.0 on base v0.14.2 | as listed per release |
| F4 clause: which clone gets the editable install | Crew bullets and Verification: the crew's usage-hook worktree, never the clone `crew-path` names | none |
| F3-C4: no path pin committed in a crew | Crews tested by an uncommitted editable install; commits only with the tag pin, after the owner tags | none (commit shape) |

## The invariant

**The usage line shown after a Lead reply is computed by the harness at that reply's Stop, from that
session's transcript and the agent files beside it, and counts each API call of the cycle once: the
Lead's calls from the cycle's start and every agent the cycle spawned, at any depth. The one exception
is a call that a fork agent replays from before the cycle's start, which counts once in the cycle. The
line is complete for the agents whose `.meta.json` is readable at that Stop, and is never shown when the
hook could not finish counting or when the session has no typed cycle.** The model never types it.

Where code at 50bc13b breaks it:

- `usage.report` selects an agent only when its `toolUseId` is an `Agent` call in the Lead's window or
  its id is in a `toolUseResult` there. A depth-2 agent's `toolUseId` sits in its parent agent's file;
  reproduced at +1.36% (13 depth-2 files, 55.1M tokens) and +0.17% on two sessions (`repro-round1.md`).
- `walk` keeps `seen` per file and a fork (`isFork: true`) replays its parent's rows. Once nesting is
  selected, per-file `seen` overcounts: nested alone +1.36%, nested with one `seen` +1.09%.
- `walk` keys a row without a message id, `requestId` or `uuid` by `id(r)`, an address CPython reuses
  once a row is freed; under a shared `seen` that drops calls (`review-design-r2.md`, R2-S2: 15,001
  tokens expected, 1,001 counted on a fixture). Real rows always carry a `uuid` (0 of 32,205 usage rows
  lack all three), so it bites fixtures and the hook's serialised keys.
- `usage.rows` splits a transcript with `str.splitlines()`, which also breaks a row at U+2028, U+2029,
  U+0085 and other separators JSON leaves unescaped inside strings. Measured (`review-design-r3.md`, S2):
  14 rows on the box hold one, 4 of them assistant usage rows of 87k to 197k tokens, and `report` drops
  all four, since neither half parses.
- The Lead types the line from a command it must remember to run, and both commands pick the session
  by newest mtime (`developercrew` `tools/usage.py` `cli`, `found[-1]`; `employmentcrew`
  `tools/usage.py` `main`, `sessions[-1]`).
- `report(turn="cycle")` falls back to the last prompt when the command never ran; the hook must be
  silent there.

## What Claude Code gives a Stop hook

Read from the hooks reference on 2026-11-17: Stop runs when the main agent finishes responding, not on
a user interrupt; API errors fire StopFailure, which discards `systemMessage`. Input adds
`stop_hook_active`, `last_assistant_message`, `background_tasks` and `session_crons` to the common
fields. `transcript_path` "may lag the in-memory conversation". An async hook's `systemMessage` is not
shown to the user. Exit 2 on Stop sends the model back to work.

Measured on darwin, Claude Code 2.1.326, haiku, scratch projects with throwaway project settings and
`--setting-sources project`:

- Round 1, settings-file Stop hook, two runs (evidence folder): the final assistant row with `usage` was
  in the transcript at Stop and the file ended in a newline; stream-json delivered the line as an
  informational message, `Stop says: …`; `-p` text mode showed nothing; the transcript recorded it as an
  `attachment` row, which `usage.prompt` ignores.
- Round 2, skill-frontmatter Stop hook (`review-design-r2.md`, reproduced in `repro-round2.md`, 3 calls
  each): it fired on the reply that invoked the skill and on a second reply in the same process, and on
  neither of two `--resume`d replies of the same session id.
- Not measured: the interactive terminal, the remote session view, and a settings-file hook on a
  `--resume`d reply (L1 call 2 measures it).

## Speed and cost (measured)

Darwin, warm cache.

| Run | Figure |
|---|---|
| `report(cycle)`, this session (5.6 MB + 25 MB agents) | 128 to 145 ms |
| `report(cycle)`, largest session (308 MB + 2.9 GB, 529 agents) | 9 to 14 s, 3.1 GB RSS |
| Prototype, next run with no new bytes, same three sessions | 0.5 to 10.8 ms |
| Byte prefilter alone, 308 MB, skill `employ` (never typed there) | 0.43 to 0.70 s, 61 MB RSS; 1 window held the marker bytes and was parsed (2,550 rows) |
| Byte prefilter alone, 308 MB, skill `developer` | 0.28 to 0.30 s; 3 windows parsed |
| Byte prefilter alone, 110 MB Resume session, skill `developer` | 0.13 s; 0 windows parsed |
| Backward search, no state, 308 MB, skill `employ` (never typed) | 0.54 s, 39 windows, nothing parsed |
| Backward search, no state, 110 MB Resume session, skill `employ` | 0.04 to 0.05 s, 1 window; the cycle's rows parsed in 5 ms (390 rows on r4's rerun, which matched a forward scan's start; round 4's 223 was stale) |
| Backward search, no state, 308 MB, skill `developer` (cycle is the whole session) | 0.62 s to find the start, then 1.98 s to parse 114,453 rows |
| Interpreter start plus `import crewkit.usage` | 30 to 40 ms |
| State for the 323 MB session's whole-session cycle (535 files, 59,156 distinct message ids read from the transcript and its agent files) | 1.98 MB of JSON; load plus `set(seen)` 8.3 ms median, 14.3 ms max; serialise, `mkstemp`, write and `os.replace` 50.3 ms median, 91 ms max (20 runs, Python 3.14.5, load 13 to 19) |

Benches: `evidence/2026-11-17/crewkit-usage-hook/prefilter_bench.py` (forward, reads and searches 8 MB
windows, does not parse the windows it flags) and `backward_bench.py` (backward search for the last
start, then `json.loads` of every row after it). The backward figures were taken at a load average of
40 on a shared box, so they are upper bounds. The prototype figures predate the M1 fix; the global `seen` adds
set lookups, not reads, so they are expected to hold. Expected, not measured.

What the settings route costs: after every reply in every Claude Code session on the box, both crews'
hooks start an interpreter in parallel (30 to 40 ms each, measured). In a session that never typed the
skill, the first Stop searches the whole transcript once without parsing (0.54 s backward on the
largest transcript here, measured as a bench, not as the hook) and every later Stop searches only new
bytes;
the state holds an offset and a hash, and pruning removes it 30 days after the session's last reply.
Agent files are not read until a cycle starts.

## Design

### The counting rule, shared by `report` and the hook

- **Selection.** An agent file is selected when its `toolUseId` is an `Agent` call in the Lead's
  window, its id is in a `toolUseResult` in the window, or its `parentAgentId` is a selected agent.
  Agents are visited in `(spawnDepth, name)` order, so a parent is decided before its children; a meta
  without `spawnDepth` counts as depth 1. `parentAgentId` appears only on depth-2 metas (26 of 1,720 on
  the box), each naming an existing meta (`review-design-r2.md`).
- **The call key.** `message.id`, else `requestId`, else `uuid`, else the file's name and the row's byte
  offset. All four are stable across runs and across files; `id(r)` is gone from `walk`.
- **De-duplication.** One `seen` spans the Lead's window and every selected file. A fork that replays a
  call from before the cycle's start counts it once in the cycle, since the hook keeps no pre-cycle ids
  (measured: 1 call, 91,875 tokens, on one session of the box).
- **Price.** Each counted call's price becomes integer nano-dollars, `round(usage.price(...) * 1e9)`,
  and sums are kept as integers; `usage.cycle_usd(nanos)` divides once and rounds to four places, and
  `usd_text` then rounds to cents. Integer addition does not depend on order or grouping, so the hook's
  per-file partials and `report`'s per-call sum print the same figure. Per-agent rows in `report`'s text
  use the same integers.

`usage.py` changes: `rows` splits on `"\n"` only; the per-call block of `walk` moves into
`_tally(row, key, seen, acc)`; `walk` takes
an optional `seen` that `report` passes across the Lead's chunk and the agents; `report` selects by
the closure above and totals through `cycle_usd`. New: `session_path(session_id) -> Path | None`,
validating the id against `[A-Za-z0-9-]{1,64}` and returning the single
`~/.claude/projects/*/<id>.jsonl` that exists.

The tests that pin today's numbers in crewkit, developercrew and employmentcrew `test_usage.py` hold no
nested or forked agent and passed against a hand-applied copy of the round-2 rule
(`review-design-r2.md`); a nano-dollar copy of the base passed crewkit's 187 tests and the crews' 6 and
3 (`review-design-r4.md`, measured).

#### `report`'s contract after the change

- **Keys.** Every key `walk` and `report` return today stays, with its type: `usd` is a float rounded to
  four places at every level (`lead`, each agent, `total`, `lead_usd`, `agents_usd`), `models` holds
  floats. One key is added: `nanos`, an `int` of nano-dollars, in each `walk` result (so in `lead` and in
  each agent), in `total`, and in each row `by_key` returns; each level's `usd` equals `cycle_usd(nanos)` of that level. Nothing is
  renamed or removed. employmentcrew's `--save` writes each turn dict, so its journal lines gain
  `nanos` in `lead` and in each agent; readers that ignore unknown keys are unaffected.
- **What one `seen` spans.** One `seen` per `report` call, shared by every window it picks, visited in
  order: each turn's Lead window, then that turn's selected agents in `(spawnDepth, name)` order.
  `"cycle"`, `"last"` and a turn number pick one window, so `seen` spans it and its agents, and a call a
  fork replays from before that window counts once there. `"all"` picks every turn, so `seen` spans
  the session: a fork in turn 2 replaying a turn-1 call counts in turn 1 only. So `report(s, "all")`'s
  total can be below the sum of `report(s, n)` over each `n`, and the gap is replayed calls.
- **`by_key`.** Each row is `{"tokens", "usd", "nanos", "agents", "unpriced"}`: it sums each agent's
  `nanos` into the row's `nanos` and sets `usd = cycle_usd(nanos)`, so a ticket's figure and a cycle line
  over the same calls print the same cents. developercrew's `data` sums `r["total"]["nanos"]` and the
  keyed rows' `nanos` the same way, in the crew's commit A.
- **Direction.** Totals rise on sessions with nested agents (depth 2 now selected) and fall where a
  per-file `seen` used to count a fork's replayed calls twice. A per-agent or per-ticket figure can
  fall, since a call a fork replays from its parent is counted where it is first visited, the Lead's
  window or the parent, and leaves the fork's row. The release note says both directions.

### `crewkit/stopline.py` (new, about 280 lines)

```
COMMAND = "{crew_path}/.venv/bin/python -I -m crewkit.stopline {skill} || true"
def check() -> int                      # `-m crewkit.stopline --check`: prints "stopline ok", exits 0
def total(transcript: Path, skill: str, state: dict, others: set[str], deadline: float) -> dict | None
def main(argv: list[str] | None = None) -> int
```

1. **Arm and read the event.** `main` points `sys.stderr` at `os.devnull`, arms
   `signal.setitimer(ITIMER_REAL, 3.0)` whose handler calls `os._exit(0)`, and reads stdin as JSON.
   Stdin is the one read with no bound of its own. It acts only when `hook_event_name == "Stop"`,
   `session_id` matches `[A-Za-z0-9-]{1,64}` and the skill argument matches `[A-Za-z0-9]+`.
2. **Open the transcript.** `os.open(transcript_path, O_RDONLY | O_NONBLOCK)`, then `os.fstat` on the
   descriptor; anything but a regular file whose name ends `.jsonl` is silent.
3. **Load state and check identity.** `<cache>/crewkit/stopline/<session_id>-<skill>.json`, where
   `<cache>` is `XDG_CACHE_HOME` when set and otherwise `spec.home() / ".cache"`, so pinning `HOME`
   alone moves it as it moves every other crewkit path; file 0600 in a 0700 folder. For the Lead's file and, once a cycle has started, for every agent file
   it has read, state holds `st_dev`, `st_ino`, the offset and the SHA-256 of the 64 bytes before it.
   On load each recorded file is checked: same device and inode, size at least the offset, same hash.
   Any disagreement in any file, or a state that does not parse, discards the whole state, `seen`
   included, and the run then takes the no-state path of step 4, the backward search, not a forward
   parse from byte 0 (114,453 rows on the 308 MiB session); discarding one agent's offset alone would
   leave its calls in `seen` and drop them. State also holds, only once a cycle has started, `seen`, the per-file sums,
   in tokens and integer nano-dollars, the selected tool and agent ids, per agent its `toolUseId`,
   `parentAgentId` and `spawnDepth`, and three byte offsets in the Lead's file: `start_at`, the row of
   this skill's last cycle start; `other_at`, the row of the last typed prompt that started a skill in
   `others` (absent until one is seen); `checked_at`, the offset at which the final-call check last
   passed. No prompt, tool input, result, reply text or hint is stored.
4. **Feed the Lead, prefiltered.** With no state, the first run reads 8 MB windows backward from the
   end, each starting at a row boundary, and searches them as bytes for `<command-name>/<skill>` and
   `"/<skill>`; the last window holding one is parsed, and its last row that passes the cycle rule
   becomes the offset the count starts from. A window whose hit is not a typed start sends the search
   further back. No hit anywhere sets the offset to the end, with no cycle. Every later run goes
   forward from the offset: read 8 MB windows cut at the last newline; a window
   with no newline grows until one is found or the file ends, and a half-written last line waits for
   the next run. Until a cycle has started, a window is searched as bytes for
   `<command-name>/<skill>` and `"/<skill>`; a window holding neither advances the offset and hash with
   no `json.loads`. A window holding either, and every window after a cycle starts, is parsed row by
   row through `usage.prompt` and the cycle rule copied from `report` (a typed prompt holding
   `<command-name>/<skill>` or starting `/<skill>`). A start resets the sums, `seen` and selection and
   sets `start_at`; a typed prompt that starts a skill in `others` sets `other_at`. Offsets and sums are
   committed after each window.
5. **Feed agents.** Only after a cycle starts. One `stat` per `agent-*.jsonl`. A `.meta.json` that is
   absent, empty or does not parse is skipped this run and read again on the next; nothing about it is
   cached. Selected files that grew are fed from their offsets through `_tally` and the shared `seen`,
   in the same newline-cut 8 MB windows as the Lead's file, with offsets committed and the deadline
   checked after each window (the largest agent file on the box is 58 MiB).
6. **Who prints.** `others` is the set of skills of every installed crew, from
   `spec.installed_skills()`: each `~/.config/*/install.json` that parses as an object, each
   `links[].path` whose parent folder is named `skills`, at user or project scope; the hook then drops
   its own argument skill, since it knows its skill and not its crew's name, and a set holding its own
   skill would set `other_at` on every own start. The hook prints only
   when `start_at` is set and `other_at` is absent or less than `start_at`. One row that starts two
   crews (a command row whose arguments quote the other's `<command-name>/<skill>`) sets
   `other_at == start_at` in both hooks, so both are silent until one skill is typed alone; neither wins.
   On the backward first run `other_at` is rebuilt from the rows after the start the search found. Both live in state, so the
   rule holds on a reply whose new bytes carry no typed prompt at all. Another crew's start before this
   crew's cycle never matters, which is why the prefilter need not find it. Unreadable manifests are
   skipped. `install._read_others` reads the manifests through the same helper.
7. **Deadline.** A cooperative 1.5 s deadline is checked between windows and files. Past it, the hook
   commits state, prints nothing and exits 0; the next reply resumes.
8. **The final call.** The final call's text blocks, from every row sharing the last call's key, joined
   with whitespace runs collapsed, are compared in memory with `last_assistant_message` treated the same
   way. On a mismatch the hook re-reads new bytes three times 100 ms apart, then is silent for this
   reply. When this run reads no new bytes and `checked_at` equals the offset, the check is skipped;
   a pass sets `checked_at` to the offset.
9. **Silence.** The body runs under one `except BaseException`; every path the module controls exits
   0. The declared command ends `|| true`, so a missing interpreter or a crewkit without the module
   exits 0 too. `check()` lets doctor test the interpreter the command names: `crewkit doctor` runs
   `<crew root>/.venv/bin/python -I -m crewkit.stopline --check` with a 5 s timeout for each crew whose
   hooks name `crewkit.stopline`, and prints a `[warn]` row with the fix (`uv sync` in the crew clone)
   when it does not print `stopline ok`. A soft row: the line is a convenience. Its reach is narrow.
   `<crew> doctor` enters through the crew's launcher (`uv run --project <clone>`, or
   `uv run --directory <clone> crewkit` with no `bin`), which syncs `.venv` to the lock before crewkit
   starts, so a pulled clone never synced is repaired and the row reads `[ok  ]`; a crew pinned below
   0.15.0 runs a doctor with no row at all. The row reads `[warn]` when doctor runs outside the launcher
   (`crewkit doctor --root <clone>` from crewkit's own checkout, D2) or when uv's environment for the
   clone is not `.venv` (`UV_PROJECT_ENVIRONMENT` set), which is where the hook's `.venv` path and the
   synced environment part. `install` calls `doctor` (`install.py` `install`, at 50bc13b), so each
   install now runs this check once per crew declaring the hook: about 40 ms, 5 s at most (expected).
10. **Commit, prune, print.** State is written, only when the run read new bytes, through
    `tempfile.mkstemp(dir=<state folder>, prefix="<id>-<skill>.json.", suffix=".tmp")` and
    `os.replace`d into place. Once a day (the mtime of a `.pruned` marker) the hook removes files in the
    state folder matching `^[A-Za-z0-9-]{1,64}-[A-Za-z0-9]+\.json$` older than 30 days and
    `^[A-Za-z0-9-]{1,64}-[A-Za-z0-9]+\.json\.\w+\.tmp$` older than one day, which covers a temp left by
    the alarm's `os._exit` between `mkstemp` and `os.replace`. Nothing else in the folder is touched.
    The timer is cancelled, then the JSON object is written and flushed.

### Declaration

developercrew `pyproject.toml`, beside its PreToolUse and SubagentStop entries, with the crewkit tag
bumped to the new minor in the same commit:

```toml
# The cycle's usage line after every reply, computed by crewkit from the session's transcript.
[[tool.crewkit.hooks]]
event = "Stop"
command = "{crew_path}/.venv/bin/python -I -m crewkit.stopline developer || true"
```

employmentcrew the same with `employ`. `install._hook_groups` writes it as a matcher-less Stop group
with `{crew_path}` shell-quoted, and `spec.load_spec` accepts it (read from the source,
`install.py` `_hook_groups`, `spec.py` `load_spec`, at 50bc13b); no spec or installer change. Neither
SKILL.md declares a hook: a skill's copy and a settings copy of one handler stay separate and both
would print.

`-I` keeps the session's working directory off `sys.path`; without it a planted `crewkit/` there
imports (checked by the Reviewer, review-design S3).

### `usage` commands and the Lead's instructions

- developercrew `tools/usage.py` `cli` gains `--session <id>` through `usage.session_path`;
  employmentcrew's `main` keeps its `--session` and resolves it through the same helper. Both SKILL.md
  passages that run them pass `--session ${CLAUDE_SESSION_ID}`; that the substitution reaches these
  passages is expected from the skills reference, not measured.
- Commit A in each crew, made once `v0.14.2` is tagged: the pin moves to `v0.14.2` with `uv.lock`,
  `--session` through `usage.session_path`, and in developercrew `data`'s `nanos` sums; C3, C4. The
  corrected figure and `--session` reach the crews here, without waiting on the hook.
- Commit B in each crew, made once `v0.15.0` is tagged: the pin moves to `v0.15.0` with `uv.lock`, and
  the Stop entry; C1, C2. The Lead's typed line stays.
- No crew commit carries a path pin or a `uv.lock` resolved from one. Before the tags exist, each
  crew's worktree is tested uncommitted: the crewkit worktree installed editable into that crew
  worktree's own `.venv`, never into the clone `~/.config/<crew>/crew-path` names, whose `.venv` runs
  every live session's installed hooks (`uv pip install -e <crewkit worktree>`), suites run with `uv run --no-sync`,
  `pyproject.toml` and `uv.lock` left at the base pin. A committed path to a local worktree would break
  `uv run` in every other clone and, through the launcher, every installed skill that syncs from it.
- V-int, after commit B and before commit C: one interactive `/developer` reply in the terminal, and in the remote
  session view if the owner reads replies there, shows the hook's line; recorded with the Claude Code
  version and a screenshot path in the evidence folder.
- Commit C, developercrew: SKILL.md Reporting says the harness prints the cycle's line after each
  reply and the Lead does not type it; `developer usage --line --session ${CLAUDE_SESSION_ID}` prints it
  on demand. The `lead` backstory in `config/agents.yaml` drops "and each cycle ends with the cycle's
  usage line"; `lead.md` is re-rendered.
- Commit C, employmentcrew: "Every cycle ends with its tokens and API price" is rewritten the same
  way and step 2 drops "end with the token line below". The line now prints after every reply, survey
  questions included, superseding the 2026-11-04 rule that it comes once the cycle is complete; that
  goes into the workspace's `decisions.md` under the owner's 2026-11-17 ask. The journal line
  (`usage --save`) stays.

### Release

crewkit ships one commit per release, titled `crewkit X.Y.Z: <what changed>`, carrying the
`pyproject.toml` version, `uv.lock`, README, code and tests together (`edb5356` for 0.14.0; `50bc13b`
for 0.14.1, a usage defect shipped alone). This change is two such commits, ordered on crewkit's
history as 0.11.2 went before 0.12.0: 0.11.2 tagged on `main` (`ada919d`), `main` merged into the
feature branch (`70be1f0`), then 0.12.0. A patch that exists only on a feature branch would lose to any
0.15.0 another slug tags off `main`, since `crewkit update` ranks tags by version alone (`update.py`
`_version`, `newer_tag`, at 50bc13b, read by framing-r3).

1. `crewkit 0.14.2: usage counts nested agents and each call once`. `usage.py` (closure, call key,
   newline split, `_tally`, the shared `seen`, `nanos` and `cycle_usd`, `by_key` in integers,
   `session_path`), R1 to R6, version 0.14.2, `uv.lock` relocked with `uv lock` at the pinned uv, and
   the README's `crewkit.usage` section: nested agents, one `seen` per report, `nanos`, `session_path`,
   figures that rise and fall. It goes first because it corrects the figure the Lead types today and
   does not wait on V-int or this slug's hook, and the crews' commit A takes it. It does wait on its
   own gates, control and parity review (`parity-0.14.2.md`), as any release does. Built on a branch `usage-report`
   off `main` in its own worktree; the owner lands it on `main` and tags it there through
   `scripts/push.sh`. If `main`'s newest tag is past 0.14.1 by then, the commit is re-versioned to the
   next free patch above it before landing.
2. `crewkit 0.15.0: the cycle's usage line printed by a Stop hook`, on `usage-hook`, cut after `main`
   (holding the tagged patch) is merged into `usage-hook`; until then `usage-hook` builds on
   `usage-report`'s commit. `stopline.py`,
   `spec.installed_skills()` and `_read_others` through it, the doctor row, the U, P, D and L tests,
   version 0.15.0 and `uv.lock`, and three README edits: the design note under "Token use and API
   price"; the `install` paragraph's list of doctor's checks gains the soft stopline row and says
   `install` runs it; the `[tool.crewkit]` hooks example gains the Stop entry in `COMMAND`'s form. The
   README's uninstall passage names `~/.cache/crewkit/stopline/` as left behind. The release note says
   each crew runs the `crewkit.stopline` of the tag it pins, so a crew not yet bumped has no hook entry,
   and `others` silences a crew only for crews both on 0.15.0 or later.

Tags `v0.14.2` and `v0.15.0` and the push go through `scripts/push.sh`, an outbound act the owner
names. The build makes both crewkit commits locally under the recorded author and stops there. The
crews' commits A and B wait for their tags (see the crews' bullets above); until then their changes
stay uncommitted in the crews' worktrees, tested against the crewkit worktree by an editable install.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| stdin parses as a Stop event with valid session id and skill | continue | silent, exit 0 | stdin never closes: the 3 s alarm, `os._exit(0)`, no write |
| transcript opens and `fstat` says regular `.jsonl` | continue | missing, EACCES, a FIFO or a folder: silent, state untouched | EIO mid-read: silent; state keeps its last committed window |
| Lead-file identity (`st_dev`, `st_ino`, size, hash) and state parse | resume | absent: backward search | any disagreement or parse failure: discard the whole state, backward search |
| agent-file identity, for each file state has read | resume that file | file gone: discard the whole state, backward search | shrank, other inode, or hash differs (a revived agent rewritten): discard the whole state, backward search |
| `.meta.json` readable | select by the rule | absent: skip, retry next run | empty or corrupt: skip, retry next run, nothing cached |
| window holds the skill's marker bytes (before a cycle) | parse it | advance with no parse | not possible: a byte search answers yes or no |
| typed cycle in the session | count it | silent | not possible: absence is read from the whole transcript |
| another crew's skill typed after `start_at` (`other_at` in state) | silent, on this and every later reply until this skill is typed again | print | manifests unreadable: print for the own cycle; one row starting both: silent for both |
| no state: backward search finds a typed start | count from that row | offset to the end, no cycle | a hit that is not a typed start: search further back |
| `--check` from `crewkit doctor` | `[ok  ]` row | `[warn]` row naming `uv sync` (reached outside the crew's launcher only) | timeout after 5 s: `[warn]` row |
| final call present at Stop | print | three re-reads, then silent for this reply | no new bytes since a run that passed: print |
| deadline | under 1.5 s: print | over: commit, silent, resume next reply | 3 s alarm: `os._exit(0)`, no write; a temp left behind is pruned after a day |
| state write | replaced into place | ENOSPC, EACCES: the line still prints | same as no |
| pruning | old matching files removed | nothing old | unreadable entry: skipped |

The hook takes no lock and spawns nothing; it deletes only its own state and temp files, by name and
age. Two crews' hooks on one Stop write different files.

## Alternatives

- **Skill-frontmatter Stop hook.** Registered only where the skill ran, with no settings entry and no
  work in unrelated sessions. Measured (`review-design-r2.md`, `repro-round2.md`, Claude Code 2.1.326,
  haiku): it fired on the invoking reply (FM1, command substitution of `~/.config/<crew>/crew-path`
  resolved) and on a later reply in the same process, and on neither of two `--resume`d replies of the
  same session id (FM2 failed). The registration lives with the process that invoked the skill, so a
  resumed or `--continue`d `/developer` session would lose the line until the owner retyped the skill.
  Rejected on that measurement. Its clauses, for the record:

| Clause | Bearing |
|---|---|
| Registered when "you or Claude invoke the skill", for the rest of the session | Measured: the rest of the process, not of the session id |
| A skill's copy of a handler stays separate from a settings copy | Only one route is declared; C1, C2 assert no SKILL.md hook |
| `strictPluginOnlyCustomization` drops personal skills' frontmatter hooks | Drops settings hooks too; no difference |
| 1,024 hooks per source | Does not bind |
| `${CLAUDE_SKILL_DIR}` in a hook command not documented | Not needed; the crew-path file worked (FM1) |

- **Call `report` on every Stop, no state.** 9 to 14 s and 3 GB on the long session, every reply.
- **No prefilter.** The first Stop on a long unrelated session parses every row; with the 1.5 s budget
  that is several silent replies per crew. The byte search does it in one, under 0.7 s.
- **Forward-only first run (round 3).** Parses from the first marker window: 2.97 s on the 110 MB
  session's 40,522 rows (`review-design-r3.md`, S5), where the backward search took 0.05 s. Replaced.
- **Count `Skill` tool calls as a cycle start.** One of 30 `employ` sessions on the box started the
  skill only that way. Not taken: `report` and the Lead's own rules count typed cycles, and a model's
  call to the skill mid-reply is not the owner starting a cycle. Named below.
- **An `async: true` hook.** Its `systemMessage` is not shown to the user.
- **The status line.** One per user, not per crew, and not after each reply.
- **A `usage_line` key in `[tool.crewkit]`.** The hooks table already carries the entry; C1 and C2
  catch a drift from `COMMAND`.
- **A `timeout` key on hooks.** The in-process alarm bounds the run at 3 s with no spec change.
- **Round each file's price before summing (round 2).** Order-dependent once files share calls; replaced
  by `cycle_usd`.

Copied rules: the cycle rule is copied from `report` so the hook and the command agree; its premise (a
typed skill invocation records `<command-name>/developer`) holds in this session's transcript. The
fail-open rule is copied from developercrew's `guard.py`; nothing depends on the line.

## What this does not do

- No line after an interrupted reply or one ending in an API error.
- The line is a notice after the reply, not text inside it; `-p` text mode shows nothing (measured).
- Where another Stop hook blocks and the turn continues, the line can show more than once; each is fresh.
- A call a fork replays from before the cycle's start counts once in the cycle (1 call, 91,875 tokens,
  on one session of the box).
- The cycle rule's prefix match is unchanged: `/developer` also matches a typed `/developerx`, and the
  byte search flags the same.
- A skill the model invoked through the `Skill` tool, with no typed prompt, starts no cycle, so that
  session shows no line (1 of 30 `employ` sessions on the box, 0 of 9 `developer`; measured in
  `review-design-r3.md`).
- A typed prompt with leading whitespace before `/<skill>` passes the cycle rule (`.strip()`) but not
  the `"/<skill>` byte marker; 0 real rows of that shape on the box. If one appears, the hook misses that
  cycle until the skill is typed again.
- The first Stop after install in a session whose cycle is long still parses the whole cycle: 1.73 to
  1.98 s for the Lead's 114,453 rows on the 308 MiB session, and its 534 agent files hold 1,270 MiB,
  about 5.4 s at the 236 MiB/s sampled in r4. At 1.5 s a reply that is about five replies with no line,
  each adding up to 1.5 s of synchronous latency. Expected, not measured on the hook.
- A `.meta.json` that never appears leaves its agent uncounted (3 of 1,734 agent files on the box);
  the line is complete only for agents whose metas are readable.
- `usage.rows` decodes with `errors="replace"` while the hook parses bytes; a row with invalid UTF-8
  could count in one and not the other (0 such files on the box, measured in r4).
- A `/compact` writes no assistant usage row on 2.1.326, so neither the hook nor `report` counts the
  compaction's own call (measured in r4).
- A typed row that starts two crews at once silences both crews' lines until one skill is typed alone.
- The hook never says it cannot run. `crewkit doctor`'s row says so only when doctor runs outside the
  crew's launcher, since the launcher syncs `.venv` first; through `<crew> doctor` a broken hook
  interpreter is usually repaired rather than reported.
- `uninstall` leaves `~/.cache/crewkit/stopline/` (or `$XDG_CACHE_HOME/crewkit/stopline/`): the hook
  writes it, `install.json` does not record it, and crewkit's uninstall removes only what install
  recorded. Once the hook is removed nothing prunes it; its files stay until deleted by hand.
- `seen` is not bounded: a whole-session cycle on the box's largest session holds 59,156 keys, 1.98 MB,
  rewritten in 50 to 91 ms (measured, as a bench, not as the hook).
- Per-agent and per-ticket figures in `report` and `by_key` can fall after the change, where a fork's
  replayed calls move to the window that first visits them.
- A session forked or resumed into a new transcript that copies earlier rows counts them again; `seen`
  spans one session's files, not sessions.
- Every Claude Code session on the box runs both crews' hooks after each reply.
- The price is the API list rate, not what the plan bills.

## Design note (for the crewkit README, "Token use and API price")

`crewkit.stopline` prints the current crew cycle's tokens and API list price after every reply of the
main session, as a Claude Code Stop hook a crew declares under `[[tool.crewkit.hooks]]` with
`event = "Stop"` and the command in `crewkit.stopline.COMMAND`. It reads only the transcript Claude Code
names and the agent files beside it, finds the last typed cycle with a backward byte search before
parsing anything, counts each API call once at any agent depth, keeps numbers, call ids and byte
offsets under `~/.cache/crewkit/stopline/` for 30 days, and stays silent with exit 0 where the skill was
never typed, past its 1.5 s budget, and on any error. `crewkit doctor --root <clone>` warns when the
interpreter the command names cannot import it; through a crew's own launcher, the launcher's sync
repairs that first. `crewkit uninstall` leaves the state folder, and nothing prunes it once the hook is
gone. `usage.report` counts the same way, with one `seen` per report; totals rise on sessions with
nested agents, and per-agent or per-ticket figures can fall where a fork replayed its parent's calls.

## Tests

Every test fails on 50bc13b: `stopline` does not exist, `report` lacks the closure, the global `seen`,
`cycle_usd`, the stable call key and the newline split, `session_path` does not exist, and `doctor` has
no stopline row, and `by_key` sums rounded floats. Each mutation is a hand edit
saved as a patch, run, and reverted (`procedure-test-coverage.md`).

U1's fixture is built by hand and its expected totals are constants in the test, worked from the
fixture's `usage` blocks, not computed by `report`: a Lead with two cycles, a call written as three
rows, a fork whose file replays two Lead rows from inside the cycle and one from before it, an agent at
depth 1, a depth-2 agent whose `toolUseId` is in its parent's file and whose `parentAgentId` names the
parent, two agent files whose rows carry no message id, `requestId` or `uuid`, and a Lead usage row whose
text holds U+2028.

Every process and live test that runs the hook through a crew path builds that crew's
`.venv/bin/python` as a two-line `#!/bin/sh` wrapper, `exec <sys.executable> "$@"`, made executable. A
symlink there finds no `pyvenv.cfg` and cannot import crewkit under `-I` (`repro-round3.md`, R3-M1),
which would leave the hook silent and the test green for the wrong reason. Every process test but L1
runs its subprocess with `HOME` set to a temporary folder and `XDG_CACHE_HOME` removed from the
environment, so `others` and the state folder never depend on what the box running the suite has
installed; P5 also runs once with `XDG_CACHE_HOME` set.

| # | Layer, path | Mechanism | Mutation that turns it red |
|---|---|---|---|
| U1 | unit, `tests/test_stopline.py` | For every byte offset k of U1's fixture, `total` on the first k bytes then on the rest equals the hand-computed tokens and `line()` text | (a) per-file `seen`: in-cycle replays count twice; (b) drop the `parentAgentId` clause; (c) offset to the read's end, not the last newline; (d) drop `seen` from state; (e) key id-less rows by `id(r)` |
| U1b | unit | The ten calls of `review-design-r4.md` S-A, as `(model, input, output, cache_read, cache_creation)`: haiku-4-5 (50, 1921, 5000, 900); opus-5 (14, 1725, 26400, 4900); opus-4-8 (650, 1251, 6600, 2800); opus-4-8 (34, 7, 23800, 2900); haiku-4-5 (300, 1486, 25900, 200); opus-5 (36, 1857, 14700, 1600); opus-4-8 (1650, 639, 21900, 2100); haiku-4-5 (200, 1446, 3000, 900); opus-4-8 (55, 1183, 1800, 2700); opus-5 (170, 1095, 25600, 100). Spread over agent files in 50 seeded groupings and orders: the line is `$0.40` every time | Sum float per file then across files, with `+=` and again with `sum()` (Python 3.12's compensated `sum()` cannot flip on order alone, so the grouping does); or round per file |
| U1c | unit | `total` and the fixed `report(…, "cycle")` print the same `line()` text on U1's fixture | `report` totals without `cycle_usd` |
| U1d | unit | The fork's pre-cycle replayed call counts once in the cycle, as a constant in the test | Seed `seen` from pre-cycle rows in `total` only (hook and `report` diverge, U1c too) |
| U2 | unit | No typed `/developer` prompt: `None` | Fall back to the last prompt, as `report` does |
| U2b | unit | A `Skill` tool call for `developer` and no typed prompt: `None` | Treat a Skill tool invocation as a cycle start |
| U3 | unit | A second `/developer` resets sums, `seen` and selection; an agent of the first cycle is not counted | Reset the sums but not the selection |
| U4 | unit | An agent file that grows between runs counts to its new last line; a `.meta.json` written after its `.jsonl` is picked up on the next run | Skip an agent already in state; or cache an absent meta |
| U5 | unit | Lead file: another `st_ino`, a file shorter than the offset, a file rewritten in place longer with other bytes before the offset: recount equal to a fresh count | Drop the 64-byte hash (the third case prints the old figure) |
| U5b | unit | An agent file rewritten in place after a run (a revived agent): the next run discards the whole state and equals a fresh count | Discard only that agent's offset (its calls stay in `seen` and drop out); or skip agent identity |
| U6 | unit | Corrupt state JSON: fresh count, same line | Keep the offset from a partial parse |
| U7 | unit | Deadline passed after the first parsed window: `None`, state committed; a second call completes and equals U1's constants | Return the partial total |
| U7b | unit | One selected agent file of 20 MB, window size patched to 1 MB: a deadline passing inside it returns `None` with that file's offset short of its end; the next call completes to the right total | Read an agent file whole (offset jumps to the end, or the deadline never fires inside it) |
| U8 | unit | `others={"employ"}`, fed in three runs split at the Stop boundaries, state carried between them: run 1 `/developer` and a reply (prints); run 2 `/employ` and a reply (silent); run 3 a typed follow-up that starts no skill and a reply (silent). Then run 4 `/developer` again (prints) | Drop `other_at` from state (run 3 prints); or evaluate `others` only on the run's new bytes |
| U8b | unit | No state; a transcript holding `/developer`, a reply, `/employ`, a reply: the first run (backward path) is silent; then `/developer` and a reply appended: the next run prints | Leave `other_at` unset on the backward path (the first run prints) |
| U8c | unit | `others` passed holding `developer` too: `/developer` and a reply prints; a command row starting both crews: silent, and `employ`'s run on the same transcript is silent | Keep the own skill in `others` (never prints); or test `other_at <= start_at` as allowed (the tie prints) |
| U9 | unit | Final call in two text blocks across two rows: prints. Final call missing after three re-reads: silent. A second Stop with no new bytes after a passing run, state carried: prints | Compare against the last row only; drop `checked_at` from state |
| U10 | unit | A 9 MB row with no newline inside the first window: the offset passes it and its call counts | Cut at the last newline only |
| U11 | unit | An empty `.meta.json`: the run prints for the rest; fixed before the next run, its agent counts | Let the parse error reach the outer handler |
| U12 | unit | A transcript with no cycle leaves state with an offset and a hash only | Keep `seen` from byte 0 |
| U13 | unit | Pruning under a temporary cache folder: a state file 31 days old goes, 29 days stays; a `.json.<rand>.tmp` 2 days old goes, 1 hour stays; a foreign file stays; a second run the same day prunes nothing | Match `*` (the foreign file goes); match only `.json` (the orphan stays); drop the age test |
| U14 | unit | State path for skill `developer` is `<id>-developer.json`; a skill `x-employ` or `../x` is refused before any path is built | Use the argument unvalidated |
| U15 | unit | Two saves interleaved by a patched `os.replace`: both renames succeed and the file parses | A fixed temp name |
| U16 | unit | `sys.stdout` patched with a writer that records `signal.getitimer(ITIMER_REAL)`: `(0.0, 0.0)` at the write | Print before cancelling the timer |
| U17 | unit | State at offset 0, then 20 MB of new bytes with no marker: `json.loads` (patched to count) is called 0 times and the offset reaches the end; a marker row placed across the 8 MB cut: the window holding the whole row is parsed and the start found | Parse every window before the cycle; or cut windows at a fixed size, not a newline (the marker splits) |
| U18 | unit | No state; a 20 MB fixture whose only typed start sits in the last window, after a false hit (the marker inside a tool result) in an earlier window: `json.loads` runs only on the last window's rows; with the start in the first window and a false hit in the last, the search goes back past the false hit and the total equals U1's form | Search forward from byte 0 (parses every window); or stop at the first hit window |
| R1 | unit, `tests/test_usage.py` | `report` on U1's fixture counts the depth-2 agent | Drop the closure |
| R2 | unit | `report` counts the fork's in-cycle replayed calls once | Per-file `seen` |
| R2b | unit | Thirty agent files of five id-less calls each, all selected: 150 agent calls and the fixture's token constant | Key id-less rows by `id(r)` (measured: 10 calls) |
| R3 | unit | `session_path` finds `<id>.jsonl` under a temporary `HOME`; `../x` and an id with `/` return `None` | Skip the id pattern |
| R4 | unit | `usage.rows` on U1's fixture keeps the U+2028 usage row whole and `report` counts it | `splitlines()` (the row's halves fail to parse) |
| R5 | unit | A two-turn session whose turn-2 fork replays one turn-1 call: `report(s, "all")` counts it once, in turn 1, and the fork's row omits it (constants in the test); `report(s, 2)` counts it in turn 2; every level's `usd` is a float equal to `cycle_usd` of its `nanos`; the key set of each level equals 50bc13b's plus `nanos` | A fresh `seen` per turn under `"all"` (counted twice); or drop `usd` for `nanos` |
| R6 | unit | U1b's ten calls in agent files labelled `Build: ABC-1`, in a grouping fixed in the test and chosen at build time so that the base's `round(k["usd"] + a["usd"], 4)` prints other cents: the row's `nanos` is an `int` equal to the cycle's `total["nanos"]`, and `by_key`'s `usd_text` equals the cycle `line()`'s, `$0.40` | Sum rounded floats per agent, as at 50bc13b; or leave `nanos` off the row (`KeyError`) |
| P1 | process, `tests/test_stopline_process.py` | `python -I -m crewkit.stopline developer` with garbage stdin, `{}`, a missing transcript: exit 0, stdout and stderr empty | Remove the outer `except BaseException` |
| P2 | process | `COMMAND`, filled with a fixture crew whose `.venv/bin/python` is the wrapper, run through `sh -c` from a cwd holding a planted `crewkit/__init__.py` that writes a marker, with stdin a Stop event on U1's fixture: stdout is the expected line (the real module ran) and no marker | Drop `-I` (the marker appears); make the wrapper a symlink (no line, so the test fails rather than passing silently) |
| P3 | process | A marker string in a prompt, a tool input, a tool result and `last_assistant_message`: absent from stdout, stderr and the state file's bytes | Store `usage.prompt(r)` in state, or let an exception's text print |
| P4 | process | stdin is a pipe the test never closes: exit 0 within 3.5 s (subprocess timeout 10 s) | Remove the `setitimer` alarm |
| P5 | process | With only `HOME` pinned, the state file lands under `<HOME>/.cache/crewkit/stopline/`; with `XDG_CACHE_HOME` set, under it. File 0600, folder 0700 | Default umask; or fall back through `Path.home()` or `os.path.expanduser` read before `HOME` is pinned (the file lands outside the temporary `HOME`) |
| P6 | process | stdout is one JSON object whose `systemMessage` equals U1's line | Print the bare line |
| P7 | process | Exit code 0 on every case above, never 2 | Exit 1 on a bad event |
| P8 | process | Temporary `HOME` with four manifests (a user-scope link, a project-scope link, one for the running crew's own skill, one unreadable): `installed_skills()` holds all three skills, the hook's `others` the two foreign ones, and it prints for its own cycle; `install._read_others` reads the same manifests | Count only links under `~/.claude/skills`; raise on the unreadable one; or keep the own skill in `others` (no line) |
| P9 | process | `COMMAND` filled with a crew path that has no `.venv`: `sh -c` exits 0 with no output | Drop `\|\| true` (exit 127) |
| P10 | process | `transcript_path` is a FIFO with no writer: silent within 1 s | Open without `O_NONBLOCK` (blocks until the 3 s alarm) |
| P11 | process | The hook runs in a subprocess with `sys.addaudithook` installed by a `-c` launcher that then calls `stopline.main()`, recording every `open`, `os.scandir` and `os.listdir` event: on a session with no typed cycle and an agent folder beside it, no path under `<session>/subagents` appears; on U1's fixture it does | Feed or list agents before a cycle starts |
| P12 | process | `-m crewkit.stopline --check` through the wrapper prints `stopline ok` and exits 0; through a wrapper that execs an interpreter without crewkit, `sh -c '<cmd> \|\| true'` exits 0 silently | `--check` that does not import `crewkit.usage` |
| D1 | process, `tests/test_spec.py` | `doctor()` on a fixture crew declaring the Stop hook: a working wrapper gives an `[ok  ]` stopline row; a wrapper to an interpreter without crewkit gives a `[warn]` row naming `uv sync`; a crew without the hook gives no row; the exit code stays 0 | Skip the row; or run the check only when the venv folder exists (a broken wrapper passes) |
| D2 | process, `tests/test_spec.py` | The case doctor's row is for: `install.main(["doctor", "--root", <fixture crew>])` from crewkit's own environment, the path `crewkit doctor --root <clone>` takes (not the crew's launcher), with the fixture's `.venv/bin/python` a wrapper to an interpreter without crewkit: a `[warn]` stopline row naming `uv sync`; `install(...)` on the same fixture prints the same row | Run the check through the current interpreter instead of the crew's `.venv` (`[ok  ]`); or leave `install` without the row |
| L1 | live, `tests/test_stopline_live.py`, skipped unless `CREWKIT_LIVE=1` | A fixture crew named `crewkit-live-<pid>` (pyproject with skill `probecycle` and the Stop entry in `COMMAND`'s form, `.venv/bin/python` the wrapper) installed with `crewkit install --scope project --target <tmp>`. The real `HOME` stays, so `claude` keeps its login; install writes `~/.config/crewkit-live-<pid>/crew-path` and `install.json` there even at project scope (read from `install.py` `install` and `spec.config_dir`), and a `finally` runs `crewkit uninstall` and removes that folder. While it is installed, the real crews' hooks count `probecycle` among `others`, harmless outside the test project. Before any model call, the installed command is run through `sh -c` with a Stop event on U1's fixture and must print the expected line, so a hook that cannot import fails here for free. Call 1: one `claude -p --input-format stream-json --output-format stream-json --verbose --setting-sources project` process with two user messages, `/probecycle say ok` then `say ok again`: two informational messages carry `Tokens this cycle:`, the second larger, and the second equals `line(report(…))` read afterwards. Call 2: `claude -p --resume <id> "say ok once more" --setting-sources project --output-format stream-json --verbose`: a third line (the settings route survives `--resume`, where the frontmatter route did not). Two invocations, three haiku replies | Declare the hook under `SubagentStop`, or `async: true` (no message); write it to the skill's frontmatter (call 2 shows none) |
| C1 | process, developercrew `tests/test_install.py` | The pyproject declares exactly one Stop hook and its command equals `COMMAND` with `developer`; SKILL.md frontmatter has no `hooks` | Drop `-I` or `\|\| true`; declare it in SKILL.md too |
| C2 | process, employmentcrew `tests/test_install.py` | Same with `employ` | Same |
| C3 | process, developercrew `tests/test_usage.py` | `usage --line --session <older id>` prints the older session's figure while a newer session sits in the folder | Ignore `--session` (mtime pick) |
| C4 | process, employmentcrew `tests/test_usage.py` | `usage --session <older id> --turn cycle --line` resolves through `usage.session_path` and prints the older session's figure | Resolve through the folder glob |
| V-int | manual, after crew commit B, before commit C | An interactive `/developer` reply in the terminal (and the remote view if used) shows the line | Commit C waits |

The crews' C1 and C2 already read a real clone, whose `.venv/bin/python` is the venv's own; they
need no wrapper.

Layers: the hook crosses the Claude Code to interpreter boundary and a configuration `crewkit install`
deploys, so the process and live layers sit beside the units, and L1 goes through the installer.
Placement: crewkit has no CI; every leg is local darwin (`targets/crewkit/AGENTS.md`), and
`unittest discover -s tests` in the core leg collects every file above. No Linux leg runs; placed for
it, not run there. L1 needs the owner's allowance for two invocations per run.

## Verification

Each release is verified on its own, with its own gates, control and parity review, so each
`parity-<version>.md` and its `parityPatchId` cover only that release's diff.

```sh
# 0.14.2: branch usage-report, worktree ~/Developer/crews/crewkit-usage-report, base 50bc13b.
# Tests: R1 to R6, U1c's report half, and the existing suite.
cd ~/Developer/crews/crewkit-usage-report
uv run python -m unittest discover -s tests
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base 50bc13b
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo . --base 50bc13b \
  --head usage-report --test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"
# test-layers for 0.14.2 reads its own list (unit: tests/test_usage.py); the front matter's covers 0.15.0.
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base 50bc13b \
  --plan ~/Developer/databricks/agents/targets/crewkit/products/crewkit-usage-hook/layers-0.14.2.md
# Control: the wheel in a scratch venv; revert usage.py's closure, key, newline split, shared seen,
# nanos and by_key in site-packages; R1 to R6 each fail. Then parity review -> parity-0.14.2.md.
uv build && uv venv <lane scratch>/v142 && <lane scratch>/v142/bin/pip install dist/crewkit-0.14.2-*.whl

# 0.15.0: branch usage-hook, worktree ~/Developer/crews/crewkit-usage-hook, base the v0.14.2 commit on main
# once main is merged in (until then usage-report's head, rerun against the tag when it exists).
cd ~/Developer/crews/crewkit-usage-hook
uv run python -m unittest discover -s tests      # U*, P*, D*, and everything above
CREWKIT_LIVE=1 uv run python -m unittest tests.test_stopline_live    # L1, two invocations
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base v0.14.2
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo . --base v0.14.2 \
  --head usage-hook --test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base v0.14.2 \
  --plan ~/Developer/databricks/agents/targets/crewkit/products/crewkit-usage-hook/plan.md
# Control: the wheel in a scratch venv; delete stopline.py and the doctor row in site-packages;
# U*, P*, D1, D2 each fail. Then parity review -> parity-0.15.0.md.
uv build && uv venv <lane scratch>/v150 && <lane scratch>/v150/bin/pip install dist/crewkit-0.15.0-*.whl
# Real transcripts, read-only on ~/.claude/projects, never fixtures: the fixed report against
# scratch/repro/m1c.py's de-duplicated, nested totals on ffe2a3517ecc and 1df6781ddb1a (equal), and the
# hook's own first and next Stop times on the three sessions of the Speed table, skills developer and employ.
~/Developer/crews/developercrew/.venv/bin/python -I scratch/repro/m1c.py ffe2a3517ecc 1df6781ddb1a
# Crews, before any tag: in each crew's usage-hook worktree (never the clone ~/.config/<crew>/crew-path
# names), uncommitted, `uv pip install -e <crewkit worktree>` into that worktree's own .venv, then `uv run --no-sync python -m unittest discover -s tests` (or the crew's runner):
# the full suite, not only C1 to C4. Again from the tag pin when commits A and B are made.
```

## Evidence

`agents/evidence/2026-11-17/crewkit-usage-hook/`: `stop_probe.py`, `settings.json`, `stop.jsonl`,
`run1.jsonl`, `run2.txt` (round 1's settings-hook probe), `proto_stopline.py` (round 1's prototype, with
the per-file `seen` and depth-1 selection that M1 names), `prefilter_bench.py` (round 3's forward byte
search) and `backward_bench.py` (round 4's backward first run) and `statesize.py` (round 6's state size and rewrite time, read-only on the transcript); gates pass on the folder. This folder: `repro-round1.md` to `repro-round3.md`, `scratch/repro/`,
`scratch/repro3/`, `scratch/plan-r1.md` to `scratch/plan-r3.md`. The frontmatter probe files are in the session scratchpad
under `fm/` and `r2m1/`, as `review-design-r2.md` and `repro-round2.md` name them.
