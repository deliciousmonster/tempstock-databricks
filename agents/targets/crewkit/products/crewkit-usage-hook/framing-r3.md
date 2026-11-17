---
slug: crewkit-usage-hook
task: framing_review
round: 3
reviewed: plan.md round 6, as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1, main); developercrew cb036c5; employmentcrew dbddcd4
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing outbound.
---

# Framing review, round 3: crewkit-usage-hook

Read: `plan.md` round 6 against `framing-r2.md`; `evidence/2026-11-17/crewkit-usage-hook/statesize.py`
(read, not rerun); crewkit's history by `git log --graph --all` for how a patch and a minor have
shipped together before. Nothing was run.

## Round 2's changes

All five are closed. Line numbers are `plan.md` round 6.

| # | Change | State | Plan lines |
|---|---|---|---|
| R1 | Doctor row's reach | closed: step 9 says `[warn]` comes only outside the crew's launcher or with `UV_PROJECT_ENVIRONMENT` set, that a crew pinned below 0.15.0 has no row, and that `install` runs the check; D2 drives `install.main(["doctor", "--root", …])` from crewkit's own environment and `install(...)`, and can go red on the current interpreter | 53-55, 325-336, 499-501, 598 |
| R2 | State path through `spec.home()`; uninstall residue | closed: `XDG_CACHE_HOME` when set, else `spec.home() / ".cache"`; P5 pins `HOME` alone and fails on `Path.home()` read early; limits and the README uninstall passage name the folder as left behind | 272, 404, 502-504, 589 |
| R3 | `report`'s contract | closed: keys and types kept, `nanos` added at `walk` and `total`, one `seen` per `report` call with `"all"` spanning the session, `by_key` in integers, figures that fall; R5 and R6 can each go red on the named mutation | 234-255, 583-584 |
| R4 | Release commit | closed: two commits in crewkit's `crewkit X.Y.Z:` form, each with version, `uv.lock`, README; tags and push through `scripts/push.sh` as an owner-named act | 12, 386-411 |
| R5 | State size and rewrite time | closed: measured as a bench, 59,156 keys, 1.98 MB, load 8.3 ms and rewrite 50.3 ms medians, 91 ms max; `seen` left unbounded and named; state written only when the run read new bytes | 186, 327-328, 505-506 |

The bench writes the `msg_` ids and a stand-in per-file record, not every field step 3 stores
(selected tool and agent ids are absent). The plan labels it a bench, not the hook, and the margin
against 1.5 s is wide, so this does not need a change.

## What round 6 introduced

### The `nanos` field

It fits crewkit's practice. Nothing is renamed or removed, every `usd` stays a float, and the added
key is an `int` beside it, so a reader of the 0.14.1 shape (developercrew's table, employmentcrew's
budgets) keeps working, and R5 asserts the key set. employmentcrew's `--save` lines gain `nanos`; the
journal is append-only JSON lines, and older lines without it stay readable. One gap in the
statement: line 250 has developercrew's `data` summing "the keyed rows' `nanos`", which needs `by_key`'s
rows to carry `nanos`, but the Keys bullet lists only `walk` results and `total`. Add `by_key` rows to
the Keys bullet and have R6 assert it (the C2 below).

### The two-commit release, 0.14.2 then 0.15.0

The form is right; the order on crewkit's history is not stated, and the crews' side does not use the
split it argues for.

- **Where 0.14.2 lands.** crewkit's precedent for a patch that a minor builds on is 0.11.2: tagged on
  `main` (`ada919d`), merged into the feature branch (`70be1f0`, "Merge v0.11.2 into agents-root, so
  v0.12.0 carries the newest install and update"), then 0.12.0. The plan puts both commits on one branch
  and says 0.14.2 "can tag alone" without saying it reaches `main` first. Two other slugs plan 0.15.0
  off `main` (`targets/crewkit/AGENTS.md`). If one of them tags 0.15.0 first while 0.14.2 exists only on
  this branch, crewkit's `update` ranks tags by version alone (`update.py` `_version`, `newer_tag`), so a
  crew on `v0.14.2` reads `v0.15.0` as newer and moving to it drops the usage fix. The second commit has
  a rule for this ("the next free minor"); the first has none. State it: the 0.14.2 commit goes to
  `main` and is tagged there, and `main` is merged into this branch before 0.15.0 is cut. If `main` has
  moved past 0.14.x by then, the first commit takes the next free patch above `main`'s newest tag.
- **The crews do not take 0.14.2.** Line 397 says the patch goes first because "the crews' `--session`
  needs only it", but each crew's first commit is "the hook, the tag bump, `--session`" (line 372),
  which needs 0.15.0. So the corrected figure and `--session` reach the crews only when the hook
  clears parity, which is the wait the split was meant to avoid. Either give each crew a commit that
  pins `v0.14.2` with `--session` and the `nanos` sums, before the hook commit, or drop the claim
  from line 397.
- **A path pin committed in a crew.** Lines 409-411: "the crews' first commits pin the crewkit worktree
  by path for testing only and are re-pinned to the tag when the owner tags." crewkit's README has a
  crew depend "by tag", and `crewkit update` reads a pin that is not an x.y.z tag as `not checked`. A
  committed `[tool.uv.sources]` path to a local worktree, and the `uv.lock` resolved from it, break
  `uv run` in any other clone of the crew and, through the launcher, every installed skill on the box
  that syncs from that clone. Test against the worktree with an uncommitted override (or `uv run
  --with`/`uv pip install -e` in the lane's own venv) and commit the crew changes only with the tag
  pin, after the owner tags.

## Parity items a plan can meet

Unchanged from round 2, with items 7 and 8 now met: the README edits and the uninstall residue are
named. Item 1 (no `context.md`) is still unmet and still the parity review's to hold or the Lead's to
waive.

## Required changes

- C1. Say the 0.14.2 commit is tagged on `main`, with `main` merged into this branch before 0.15.0, as
  0.11.2 went before 0.12.0; and give the first commit the same next-free rule the second has.
- C2. Add `nanos` on `by_key` rows to the Keys bullet, and to R6's assertions.
- C3. Make the crews' commits match the split: a commit pinning `v0.14.2` with `--session` and the
  `nanos` sums ahead of the hook commit, or drop "the crews' `--session` needs only it".
- C4. Commit no path pin in a crew: test the crews against the worktree with an uncommitted override,
  and make the crews' commits with the tag pin only.

designVerdict was not written: the folder holds no `check.json`. None of the four changes the design;
all four concern how it ships.

Verdict: revise
