# Design review, round 2: crewkit-usage-hook

Read against `plan.md` (round 2) and crewkit 50bc13b. Scratch: `<scratchpad>/fm` (probe), `<scratchpad>/ck`
(a copy of `src/crewkit` with the plan's `report` change applied by hand), `fork.py`, `idr.py`. Nothing in
`~/.claude`, the crew clones or crewkit was edited. Measured on darwin, Claude Code 2.1.326, unless marked
"read from the source" or "expected".

## Verdict

One must-fix, and it is the plan's own fallback rule firing: FM2 failed, so the declaration route is the
settings route, and the plan's front matter, Declaration, Cost and L1 still describe the frontmatter route as
the one that ships. Round 1's M1 and M2 are closed in the design; two residues under M1 are should-fix.

## FM1 and FM2, measured (3 Haiku calls, `--setting-sources project`, `--strict-mcp-config`)

Scratch project with `.claude/skills/probe-cycle/SKILL.md`, frontmatter `hooks.Stop[0].hooks[0].command:
'"$(cat <scratch>/crewpath)"/hook.sh || true'`; `hook.sh` appends a line to `fired.log` and prints a
`systemMessage`.

- Call 1, `claude -p "/probe-cycle say ok"`: hook fired once, command substitution resolved, stdin carried
  `hook_event_name: Stop`, `session_id`, `transcript_path`, `last_assistant_message: "ok"`,
  `stop_hook_active: false`; stream-json carried `{"subtype":"informational","content":"Stop says: ..."}`.
  **FM1 passes.**
- Call 2, `claude -p --resume <same session id> "say ok again"`: exit 0, same session id, `fired.log` gained no
  line, no informational message. **FM2 fails: a frontmatter hook does not survive `--resume`.**
- Call 3 (extra, same budget): one process, two stream-json user messages, `/probe-cycle say ok` then
  `say ok again`: fired on both replies. The hook lasts for the process that invoked the skill, not for the
  session id.

Interactive terminal and remote view still unmeasured.

## must_fix

### R2-M1. The plan's own rule says settings route, and the plan has not moved

Plan, Alternatives: "If it does not survive `--resume`, the settings route is taken"; test paragraph: "If L1
call 2 shows no line, FM2 failed: the declaration moves to the settings route". Call 2 shows no line. Left as
written, a resumed or `--continue`d session loses the line until the owner retypes `/developer`, and the
front matter, Declaration, C1 and C2 assert a route that does not hold.

Consequences the plan must absorb before build, because the settings route is now the live route:

1. Cost. Every Stop in every session on the box runs two interpreters (one per crew). The plan's mitigation for
   the first replies on a long non-crew session (110 to 164 MB, round-1 should_fix 4, framing change 2) was
   "frontmatter route removes it; settings route bounded by the budget". It is now bounded only by 1.5 s per
   reply per crew until caught up, printing nothing. Adopt the round-1 prefilter: scan each window's bytes for
   `<command-name>/<skill>` or a leading `/<skill>` before `json.loads`; a window with neither advances the
   offset with no parsing. Expected, not measured on the hook.
2. C1 and C2 assert the pyproject `[[tool.crewkit.hooks]]` entry and no SKILL.md hook; L1 builds its project
   through `crewkit install --scope project --target <tmp>` and checks a second prompt in the same process (call
   3 above shows that passes), not `--resume`.
3. `install._hook_groups` already accepts `event = "Stop"` and `{crew_path}` (read from `install.py:176-184`,
   `spec.py:85-88`); no spec change.
4. Release text and the design note drop "declared in the crew skill's frontmatter".

Reproduce: `<scratchpad>/fm` holds the skill, `hook.sh`, `call1.jsonl`, `call2.jsonl`, `call3.jsonl`,
`fired.log`; rerun `cd fm/proj && claude -p --resume <id> "say ok again" --model haiku --setting-sources
project --strict-mcp-config` and count lines of `fired.log` before and after.

## Round 1 and framing, closed or not

| Item | Status | Basis |
|---|---|---|
| M1 leg 2, depth-2 never selected | closed in design | `parentAgentId` exists only on depth-2 metas (26 of 1,720 on the box), and each names an existing sibling meta; depth order is sufficient. Residue below |
| M1 leg 1, fork replay | closed in design, partial | Residue R2-S1 |
| M1 oracle | closed | U1 constants by hand, U1c separate |
| M2, P4 | closed | stdin is the unbounded read and is under the alarm; P10 reaches the `O_NONBLOCK` open. Read, not run (no module) |
| SF1 rewrite hash | closed for the Lead file | residue R2-S3 for agent files |
| SF2 `\|\| true` | closed | P9 |
| SF3 growth, name | closed, one gap | R2-S4 |
| SF4 first-Stop cost | open | R2-M1 point 1 |
| SF5 to SF8, SF10, SF11 | closed | U10, U11, U15, U16, P8, U9 |
| SF9 sequencing | open | V-int is manual and the interactive display is unmeasured; the plan keeps the typed line meanwhile, which is the right guard |
| Framing 1 | closed by measurement | FM1 pass, FM2 fail |
| Framing 2 | open | R2-M1 point 1 |
| Framing 3 to 7, 9, 11 | closed | item map rows match the Design |
| Framing 8 | closed, wrong target | L1's call 2 is `--resume`; see R2-M1 point 2 |
| Framing 10 | open | V-int pending, as designed |

## Does the closure and one `seen` change an existing crew's figure

Yes, for a session that holds a depth-2 agent: the printed figure rises (+1.36% and +0.17% on the two box
sessions of `repro-round1.md`), `n_agents` rises, the per-agent rows grow, and `by_key` ticket totals gain any
nested agent whose label names a key. A fork agent that replays calls the Lead window holds loses them, so its
`start` and `peak` can move against a budget. This folder's own session (27 agents, 0 forks, 0 depth-2)
does not move (round 1). The change is intended; the release note should say that figures rise on sessions
with nested agents.

Tests that pin today's numbers, run against `<scratchpad>/ck` (the plan's `report` change applied by hand):
crewkit `tests/test_usage.py` (`54_150`, `51_000`, `$0.02`, by_key `51_000`), developercrew
`tests/test_usage.py` (`36_500`, `16_500`, `20_000`, `$0.1275`), employmentcrew `tests/test_usage.py`
(`427.0k`, `6 calls unpriced`, one agent, `n_agents == 1`): all pass, measured (crewkit 9 tests, developercrew
6, employmentcrew 3). None has a nested or forked agent, so none pins the change; R1 and R2 are the only tests
that would. Only the `test_usage.py` files were run on all three; a full crewkit suite run on the copy had not finished when this was written (not measured).

## should_fix

- **R2-S1. A fork replays rows from before the cycle, and `seen` starts at the window.** Measured on the box
  (read-only, `fork.py`): session `c155b6c5d834`, one fork, 1 replayed call whose id sits in the Lead file
  before the cycle's start (91,875 tokens) is counted in the cycle; the global `seen` does not hold it because
  it spans the window, not the session. The plan says "one `seen` spans the Lead's window and every selected
  file", and the invariant says each call "exactly once". Small, but the hook cannot close it without the
  Lead's pre-cycle ids, which state deliberately drops (U12). State the limit in "What this does not do", or
  drop the word "exactly".
- **R2-S2. A shared `seen` keyed by `id(r)` drops calls.** `walk` keys a row with no message id, requestId or
  uuid by `id(r)`. Across files in one `seen`, a freed agent's row addresses are reused by the next agent.
  Measured on the copy: 30 id-less agent files of 5 calls each, expected 15,001 tokens and 150 agent calls, got
  1,001 and 10 (`idr.py`; base prints 15,001). Real transcripts carry a uuid on every row (0 of 32,205 usage
  rows lack all three), so it bites only fixtures, but R1, R2, U1 and C-tests build fixtures and the hook state
  must serialise the keys. Key id-less rows by `(file, row index)` in `_tally`, and add an id-less
  multi-agent case to R2.
- **R2-S3. Agent files carry no identity.** Step 3's size and hash guard covers the Lead file; a selected
  agent keeps an offset only, and the failure table has no row for an agent file that shrank or was rewritten
  (the metas carry `revivedAt`, so agent files are reopened). Because `seen` is global, discarding one agent's
  state alone would drop its calls as already seen; any disagreement must discard the whole state and recount.
  Add the row and a test.
- **R2-S4. Orphans and the prune pattern.** An alarm `os._exit(0)` between `mkstemp` and `os.replace` leaves
  `tmp*` files the pruner ("`<id>-<skill>.json`, nothing else touched") never removes. Give the temp a
  `<id>-<skill>.json.tmp` name, and prune that suffix too. State what `<skill>` the matcher accepts: one
  `[A-Za-z0-9]+` after the last hyphen, so a skill named `x-employ` cannot make another crew's file match.
- **R2-S5. Price rounding under incremental ownership.** Each file's price is rounded to four places and calls go
  to whichever file reaches them first, so the hook and `report` can differ by a unit in the fourth place and,
  rarely, a cent at a boundary. U1c compares exactly; compare at `line()` text or state the tolerance.

## simplify

Nothing new. The `others` scan, `-I`, the alarm and the module stay as in round 1; the alarm is now tested.

## What ran and what did not

Measured: the three `claude -p` calls; `parentAgentId` shape across 1,720 metas; fork replay on two sessions;
the id-less collision; the plan's `report` change against the three crews' usage tests. Read, not run:
`stopline` (does not exist), P4 and P10 mechanisms, `install._hook_groups`. Not run: second-opinion provider,
interactive terminal, remote view. A must-fix binds only after a separate skeptic reproduces it.
