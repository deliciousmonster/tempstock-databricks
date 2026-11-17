# Design review, round 3: crewkit-usage-hook

Read against `plan.md` (round 3) and crewkit 50bc13b (read-only). Scratch: `<scratchpad>/r3` (`recall.py`, `fp.py`,
`skilltool.py`, `rnd.py`, `u2028.py`, `sv/`, `proj/`). Nothing under `~/.claude`, the crew clones or crewkit was
edited by hand; the two Haiku calls wrote their own transcript under `~/.claude/projects` as Claude Code does.
Measured on darwin, Claude Code 2.1.326, load average 22 to 44 (shared box, so timings are upper bounds), unless
marked "read from the source".

## Verdict

Two must-fix items, both in the tests and state the plan names rather than in the counting rule. The byte
prefilter did not miss a real invocation and did not flag non-crew sessions beyond 1.5% of windows. R2-M1 is
closed; of the R2 should-fix items, R2-S5 is not.

## Job 1: round 2 items

| Item | Status | Basis |
|---|---|---|
| R2-M1 route moved to settings | closed | Front matter, Declaration, Cost, C1, C2, L1, design note all say settings; the frontmatter text left is in Alternatives and the item map. Measured: scratch project with a settings-file Stop hook, `claude -p "/probe say ok"` then `claude -p --resume <same id> "say ok again"`: `fired.log` has 2 lines, same session id, `transcript_path` on both. The settings route survives `--resume` where the frontmatter route did not |
| R2-S1 forks and pre-cycle rows | closed | Invariant softened; What this does not do; U1d |
| R2-S2 id-less rows | closed | key chain; R2b (measured in round 2: 10 of 150 calls under `id(r)`) |
| R2-S3 agent identity | closed in design | step 3, U5b |
| R2-S4 orphans, prune pattern | closed in design | step 10, U13, U14 |
| R2-S5 rounding | **open** | S1 below |

## must_fix

### R3-M1. L1 cannot go green and P2's green leg is vacuous: a symlinked interpreter cannot import crewkit under `-I`

Plan, L1 and P2: "`.venv/bin/python` linked to the test interpreter". Under `uv run`, `sys.executable` is
`.venv/bin/python`, itself a symlink to the base interpreter. A symlink placed in another folder finds no
`pyvenv.cfg` beside it, so the venv's site-packages (where crewkit lives) is not on the path, and `-I` removes
the only other route.

```sh
mkdir -p /tmp/x/crew/.venv/bin /tmp/x/cwd && ln -s ~/Developer/crews/crewkit/.venv/bin/python /tmp/x/crew/.venv/bin/python
cd /tmp/x/cwd && ../crew/.venv/bin/python -I -c 'import crewkit'      # ModuleNotFoundError (measured)
~/Developer/crews/crewkit/.venv/bin/python -I -c 'import crewkit'     # works (measured)
```

Consequences: L1's installed hook (`{crew_path}/.venv/bin/python -I -m crewkit.stopline probecycle || true`)
imports nothing, exits 0 through `|| true`, prints nothing, and L1's "two informational messages" never appear.
P2 passes without the planted `crewkit/` ever being tested against `-I`, because the real package is also
unimportable; its red leg (drop `-I`, the planted package imports) still works, so P2 proves less than it states.
Fix: make the fixture's `.venv/bin/python` a two-line `#!/bin/sh` wrapper `exec <sys.executable> "$@"` (measured:
`wrap -I -c 'import crewkit'` imports from `src/crewkit`), and give P2 a control leg that runs `-m crewkit.stopline`
from the planted cwd and shows the real module ran.

### R3-M2. The `others` rule is evaluated per run, but state does not carry its answer

Step 6 prints "only when its cycle started after the last typed prompt that started any skill in `others`".
Steps 3 and 4 feed only new bytes after the first run, and the state list (selected ids, `seen`, sums, per-agent
fields) has no field for the other crew's prompt. Sequence: reply 1 types `/developer`; reply 2 types `/employ`
(developer hook sees both in its new bytes, silent); reply 3 adds no typed prompt, so the developer hook's new
bytes hold no `/employ` and nothing in state records it. Read from the source of the plan, not run: the developer
hook prints a figure for the rest of the `/employ` cycle after every reply, beside the employ hook's line. The same
gap covers step 8's "a run at this offset that passed the check" flag. U8 feeds the whole transcript in one call,
so it stays green against that defect; U1's per-offset split checks the figure, not the print decision.
Fix: state holds the ordinal of the cycle start and of the last other-crew prompt (reset with a new start), and U8
becomes three runs: `/developer`+reply, `/employ`+reply, a reply with no typed prompt; the developer hook is silent
in runs 2 and 3. Mutation: drop the field.

## Job 2: breaking the prefilter and the rest

**Prefilter recall (measured).** `recall.py` parsed every typed-prompt candidate in all 1,000-odd main transcripts
on the box (user rows without a `tool_result` block) and applied the cycle rule: 9 real `developer` and 89 real
`employ` prompts, every one of them a string holding `<command-name>/<skill>`, every one carrying a marker in its
raw line. 0 misses. The window cut is at a newline, so a row (and so a marker) never straddles windows; read from
the plan and the bench, not run on a constructed fixture. U17 has no boundary case: add a marker row crossing the
8 MB cut.

**Prefilter precision (measured).** Sessions with no real typed cycle: `developer` 2 windows hit of 131 (70
sessions), `employ` 2 of 114 (50 sessions); worst session 1 hit window. A false hit costs one parsed window and
no false print (the cycle rule decides). The bench reruns, three transcripts the plan did not use, bench's own
numbers, under load: 156 MB `developer` 0.28 s, 1 window, 920 rows; `employ` 1.18 s, 0 windows; 110 MB `developer`
0.25 s, 0 windows; 79 MB `employ` 0.35 s, 1 window; the plan's 308 MB `developer` 0.39 s, 3 windows, 8,996 rows,
and `employ` 0.30 s, 1 window, 2,550 rows (both match the plan's rows). Output held no content.

**Skill invoked by the model (measured).** 1 of the 30 `employ` sessions on the box (and 0 of 9 `developer`)
invoked the skill only through the `Skill` tool: no `<command-name>` row, so neither the hook nor `report` has a
cycle there (U2b pins that) and the owner sees no line. Not a defect against the plan's rule, but "What this does
not do" does not name it.

**Resumed session.** Same session id and transcript on `--resume` (measured, above); no state means a full
scan, state means incremental. A resume into a new transcript copying rows is already listed.

**Call-key chain.** Sound for real rows (every usage row carries an id, per round 2). The plan's "file name and
the row's byte offset" needs `usage.rows`, which returns dicts without offsets, to change or to use the row
index; either is unique per file, so the choice is free (S5).

## should_fix

- **S1. "Single rounding" is not order-independent (R2-S5 open).** `cycle_usd` sums floats; the hook sums
  per-file partials from state and `report` sums per call. `rnd.py`, 14,654 synthetic cycles of up to 12 calls
  through `usage.price`: the four-place figure differed with summation order or grouping in 86 (0.6%), the
  printed cents in 1. U1b and U1c use fixtures too small to see it. Sum integer nano-dollars (`round(p * 1e9)` per
  call) and divide once, and round once for the line (today four places, then `usd_text`'s two). Test: shuffle
  the call order in U1b.
- **S2. `report` and the hook split rows differently.** `usage.rows` uses `splitlines()`, which also splits at
  U+2028, U+2029, U+0085 and \x0b/\x0c/\x1c to \x1e; the hook splits at `b"\n"`. `u2028.py` over 1,804 files: 14
  rows hold such a character, 4 of them assistant usage rows (87k to 197k tokens each); `report` drops all four
  (neither half parses, measured by `u2.py`), the hook counts them, so U1c's agreement fails on real data though
  it holds on the fixture. Split `rows` on `"\n"` and add a U+2028 usage row to U1.
- **S3. U12 cannot see most reads.** "Patched `open` records paths" misses `Path.read_text`, `Path.open` and
  `os.open`: measured (3.14.5), 0 of 3 recorded. A hook that opens agent files before a cycle stays green. Record
  through a transcript dir with an agent file the test makes unreadable (`chmod 0`) and assert state and print are
  unchanged, or patch `os.scandir` and `os.stat` as well.
- **S4. L1 under `--scope project` still writes real `$HOME`.** `install` writes `~/.config/<crew>/crew-path` and
  `install.json` even for project scope (`install.py:446-451`, `spec.py:51-60`); a temporary `HOME` may lose the
  Claude login (not measured; no calls left). Name which, and run `crewkit uninstall` in a `finally`.
- **S5. First Stop after install, in a long crew session.** No state means parsing from the first marker window.
  Measured: Lead file of the 110 MB `employ` session, 40,522 rows, 2.97 s (load about 40), 134 agent files beside
  it, against a 1.5 s budget: several silent replies after an install-then-resume, none wrong. Searching backward
  for the last marker window, then the last start row in it, bounds the first run by the cycle. At least state
  the cost in "What this does not do".
- **S6. Name the model-invoked case and the leading-space case.** Skill-tool start: say it in "What this does not
  do", or extend both rules with a `Skill` tool_use for the skill. A prompt with leading whitespace passes the
  cycle rule (`.strip()`) but not the `"/<skill>` marker; 0 real rows of that shape, so a note will do.
- **S7. No operator signal when the hook cannot run.** A crew `.venv` whose crewkit lacks `stopline` exits 0
  through `|| true` and prints nothing. A `doctor` row that runs `-m crewkit.stopline --check` would show it.

## simplify

Nothing new. `others` stays (it is what R3-M2 depends on); the prefilter earns its place at 0.3 to 1.2 s against
9 to 14 s.

## What ran

Measured: 2 Haiku calls (`proj/`, `call1.json`, `call2.json`, `fired.log`); the recall, false-hit, skill-tool,
rounding and U+2028 scans over `~/.claude/projects` (read-only, counts only); the bench on four transcripts;
the symlink import. Read, not run: `stopline`, which does not exist; state fields, L1 flow, P2 red/green.
Not run: second-opinion provider (no key file checked), interactive terminal, remote view. A must-fix binds
only after a separate skeptic reproduces it.
