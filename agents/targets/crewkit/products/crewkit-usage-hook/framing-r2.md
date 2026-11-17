---
slug: crewkit-usage-hook
task: framing_review
round: 2
reviewed: plan.md round 5, as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1, main); developercrew cb036c5; employmentcrew dbddcd4
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing outbound.
---

# Framing review, round 2: crewkit-usage-hook

Read at `50bc13b`: `src/crewkit/spec.py` (`home`, `config_dir`, `doctor`), `src/crewkit/install.py`
(`_read_others`, `install`, `uninstall`, `main`), `src/crewkit/usage.py` whole, `README.md` whole,
`scripts/push.sh`, and the release commits `edb5356` (0.14.0) and `50bc13b` (0.14.1) by `git show
--stat`. In the crews: both `pyproject.toml` hook tables and both `tools/usage.py` for what they read
out of `report`. Nothing was run but the reads and one count noted under change R5.

## Round 1's changes

All eleven are closed. Line numbers are `plan.md` round 5.

| # | Change | State | Plan lines |
|---|---|---|---|
| 1 | Weigh skill-frontmatter hooks, with probes | closed: measured, FM1 passed and FM2 failed on `--resume`; settings route kept with the clause table | 14, 157-159, 371-385 |
| 2 | Cost in unrelated sessions; bound state growth | closed: cost stated per reply and on first Stop; 30-day prune, temp orphans after a day | 186-192, 298-303, 436 |
| 3 | One stdlib manifest reader in `spec.py` | closed: `spec.installed_skills()`, every scope, used by `_read_others`; P8 | 273-284, 511 |
| 4 | Round per agent as `report` does | closed by a different rule: integer nano-dollars in both, so the hook and `report` agree by construction; U1b, U1c | 208-212, 474-475 |
| 5 | Retry an absent `.meta.json` | closed; U4 | 268-270, 480 |
| 6 | Final call in two text blocks | closed: joined text of every row with the last call's key; U9 | 287-291, 489 |
| 7 | P4 on an unclosed stdin; `O_NONBLOCK` and `fstat` | closed; P4, P10 | 235-240, 507, 513 |
| 8 | L1 through `crewkit install --scope project`, a second prompt | closed, and call 2 adds a `--resume`d reply | 517 |
| 9 | Keep both commands; `--session`; selection in crewkit | closed: `usage.session_path`; C3, C4. `${CLAUDE_SESSION_ID}` reaching SKILL.md text stays expected, not measured, and the plan says so | 217-219, 329-332, 520-521 |
| 10 | Stage the Lead-text removal; employ timing | closed: two commits per crew, V-int between, `decisions.md` entry | 333-345, 522 |
| 11 | Its own minor | closed | 12 |

Parity item 1 is still unmet: no `context.md` and no `targets/crewkit/UPSTREAM-PRACTICE.md` (line 23).
Round 1 did not make it a change and this round does not either; it is the parity review's to hold or
the Lead's to waive in the folder.

## What the later rounds added, read as crewkit's maintainers would

### The settings-file Stop hook through `[[tool.crewkit.hooks]]`

It fits. `load_spec` takes `event` and `command` with no matcher, `_hook_groups` writes a
matcher-less group with `{crew_path}` shell-quoted, and install records and removes the group like the
crews' PreToolUse and SubagentStop entries. The command differs from those entries in `-I`, `-m` and
`|| true`, each with a test that fails without it (P2, P9, C1, C2). One consequence the plan should
carry in its release note: each crew runs the `crewkit.stopline` of the crewkit tag it pins, so a crew
not yet bumped has no hook entry at all and the `others` rule only works between crews both on the new
minor. That is ordinary for crewkit (the crews already move their pins one at a time) and needs a
sentence, not a change.

### The `crewkit doctor` row

The row checks less than the plan says it does (lines 53, 293-297, 433). `<crew> doctor` reaches
`install.main` through the crew's launcher, `uv run --quiet --project <clone> ...`, or, with no `bin`,
`uv run --directory <clone> crewkit` (`spec.Spec.command`). Both sync `.venv` to the lock before
crewkit starts, and both run the crewkit the crew pins. So in the failure the row is meant to catch, a
pulled clone whose `.venv` was never synced, running doctor repairs the venv first and the row then
reads `[ok  ]`; and on a crew still pinned below the new minor, the doctor that runs has no row at all.
The row reports a broken hook only when doctor runs from another environment against the clone
(`crewkit doctor --root <clone>` from crewkit's own checkout) or when `.venv` is not the environment
uv uses. D1 exercises the row with a constructed wrapper and can go red, but it does not show that the
row is reachable in the case named. `install` also calls `doctor(spec, which)` (`install.py:413`), so
every install now starts the 5 s check subprocess; the plan does not say so, and crewkit's README
lists doctor's checks by name ("hard: uv, git, Python 3.11 or newer; soft: what the crew declares").

The row is cheap and harmless; the claim around it is the problem. See R1.

### State under `${XDG_CACHE_HOME:-~/.cache}/crewkit/stopline/`

The brief says the state is under `~/.config`; the plan puts it under `~/.cache` (line 241), and only
L1's throwaway install writes to `~/.config`. `~/.cache` is the right place for per-session data, and a
maintainer would not ask for it under `config_dir(crew)`, which holds the crew's install record. Two
things crewkit's practice asks that the plan does not give:

- Every path crewkit computes goes through `spec.home()`, which reads `HOME` (`spec.py:51`), so a test
  that pins `HOME` moves everything. The plan honours `XDG_CACHE_HOME`, which nothing else in crewkit
  reads, and the process tests pin both. Say the fallback is `spec.home() / ".cache"`, so pinning `HOME`
  alone is enough, as it is for every other crewkit path.
- crewkit's README states what `uninstall` leaves behind, path by path ("It names what it leaves").
  The stopline folder is written by the hook, not by install, so `install.json` does not record it and
  `uninstall` will not remove it; and once the hook is gone nothing prunes it, so its files stay
  indefinitely. That belongs in What this does not do and in the README note, or `uninstall` removes
  `*-<skill>.json` for the crew's own skills. The first matches crewkit's rule that uninstall removes
  only what install recorded. See R2.

### Nano-dollar sums and the global `seen` changing `report`

The hook's half is sound. The `report` half changes a public function's figures and leaves its
contract unstated, and the crews read that contract:

- developercrew's per-ticket table and `--ticket` call `usage.report(s, "all", top=0)` and then
  `usage.by_key` (`developercrew/tools/usage.py` `data`). The plan specifies one `seen` across "the
  Lead's chunk and the agents" for the cycle (lines 205, 215-216) and says nothing of `turn="all"` or a
  turn number: one `seen` per turn, or one across all turns. A fork in turn 2 replaying turn 1's rows
  counts differently under the two.
- `by_key` still sums per-agent floats with `round(k["usd"] + a["usd"], 4)`, the order-dependent rule
  the plan rejected (line 400). A ticket's line and the cycle line can still disagree by a cent.
- With one `seen`, a call a fork replays from inside the cycle is counted where it is first visited,
  the Lead's window, and leaves the fork's row. Per-agent and per-ticket figures can fall, not only rise;
  the plan's release text says "figures rise on sessions with nested agents" (lines 221, 448).
- employmentcrew's `--save` writes each turn's dict as JSON to the journal. If `report` gains a nano
  field or changes a key, the journal's line shape changes with it. The plan says "per-agent rows in
  `report`'s text use the same integers" (line 212) but not what the returned dict holds.

See R3.

### The release shape

crewkit ships one commit per release, titled `crewkit X.Y.Z: <what changed>`, carrying the
`pyproject.toml` version, `uv.lock`, README, code and tests together (`edb5356`, 0.14.0); a usage
defect shipped alone as the patch 0.14.1 (`50bc13b`). The tag and the push go through
`scripts/push.sh`, an outbound act the owner names. The plan details both crews' commits (lines
333-345) and names no crewkit commit: not the version bump, `uv.lock`, or the README edits beyond the
design note, which are three today: the `crewkit.usage` section, the `install` paragraph's list of
doctor's checks, and the hooks example in the `[tool.crewkit]` block, if a Stop entry is to be shown.
See R4.

Not required: the `report` fix (closure, call key, newline split, `session_path`) corrects the figure
the Lead types today and does not wait on V-int. On crewkit's 0.14.1 precedent it could tag first as
0.14.2, letting the crews take the correct figure and `--session` before the hook. Bundled, the crews
wait for the hook to clear parity to get it. Either is consistent with crewkit's practice; the plan
should say which and why.

### Size of the state the hook rewrites each reply

State carries `seen`, every call key of the cycle (line 248), and is loaded and rewritten through
`mkstemp` and `os.replace` on every Stop. On the box's largest session (`1df6781ddb1a`, 323 MB plus its
agents), a byte count of distinct `"id":"msg_…"` across the transcript and its agent files gives 59,156
(measured: `grep -o | sort -u | wc -l`, 4.9 s). At about 35 bytes a key that is roughly 2 MB of JSON
read and written after each reply of a whole-session cycle, inside the 1.5 s budget; expected, not
measured. The Speed table measures everything else the hook does and not this. See R5.

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1 context.md | not met | plan line 23 |
| 2 invariant and its test | met: U1, U1c, U8, U9, L1 | plan lines 112-119, Tests |
| 3 unknown authorizes nothing | met: deletions only of its own files by name and age | Failure semantics, lines 349-367 |
| 4 upstream primitive weighed | met: frontmatter hooks measured and rejected; `_read_others` shares the reader; `report`'s rule shared | Alternatives |
| 5 layers fit | met; D1 tests a row whose real case is not shown (R1) | Tests |
| 6 legs named | met: local darwin only, no CI, Linux placed for and not run | plan lines 528-531 |
| 7 design note | present; README edits around it unnamed (R4) | plan lines 439-448 |
| 8 alternatives and limits | met, less the uninstall residue (R2) and the falling per-ticket figures (R3) | What this does not do |

## Required changes

- R1. Restate the doctor row's reach: it catches a broken hook interpreter when doctor runs outside
  the crew's launcher, and the launcher's sync repairs the common case before the row runs. Say that
  `install` now runs the check too. Keep the row or drop it; either way remove "the hook itself is
  silent then" as its justification, or show a path where the row reads `[warn]` from the crew's own
  command.
- R2. Resolve the state folder's fallback through `spec.home()`, and name in What this does not do and
  the README note that `uninstall` leaves `~/.cache/crewkit/stopline/` and that nothing prunes it once
  the hook is removed.
- R3. State `report`'s contract after the change: the returned dict's keys and that `usd` stays a float
  at every level (any integer field named); what one `seen` spans under `turn="all"` and a turn
  number; `by_key` summing integers; and that per-agent and per-ticket figures can fall. Add an R-row
  for `report(…, "all")` with a fork replaying an earlier turn's call, and one for `by_key` agreeing
  with the cycle line on U1b's calls.
- R4. Name crewkit's release commit: `crewkit X.Y.Z: …`, version and `uv.lock`, README edits listed
  above, tag and push through `scripts/push.sh` as an owner-named act; and say whether the `report` fix
  rides it or tags first as a patch.
- R5. Measure the state file's size and its load and write time on the largest session's whole-session
  cycle, and add the row to the Speed table; bound `seen` if it does not fit the budget.

designVerdict was not written: the folder holds no `check.json`. In the task's vocabulary none of the
five changes points to a better alternative or a wider change; each is a correction inside the design.

Verdict: revise
