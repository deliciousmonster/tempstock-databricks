---
slug: crewkit-usage-hook
task: parity_review
release: 0.14.2
branch: usage-report at 67046e1 (`~/Developer/crews/crewkit-usage-report`)
base: 50bc13b (tag v0.14.1, main)
parityPatchId: b6fabca10f4da4a49205fbe991b975f6b705d26e
reviewed: 2026-11-17
reviewer: maintainer proxy, Claude (Opus family). The branch's author is presumably the same family. No second opinion ran; the brief allowed nothing outbound.
---

# Parity review, 0.14.2: crewkit-usage-hook

Read on a detached clone of the branch at 67046e1 (`<scratchpad>/parity-0142/c142`, made with
`git clone --no-hardlinks`; the worktree was not touched and `git status` there is clean): the diff
against 50bc13b whole, crewkit's history back to 0.11.1, `scripts/push.sh`, `plan.md` round 8
(Release, Tests, Verification), `framing-r5.md`, the product's `AGENTS.md` and
`evidence/2026-11-17/` (`r142-red.log`, `control-0.14.2.log`, `mut142/`). `parityPatchId` is the first
field of `git diff 50bc13b...HEAD | git patch-id --stable`. The folder holds no `check.json`, so the id
is recorded here only.

## What ran here (measured on darwin, 2026-11-17, load average about 40 from a peer's Rust build)

| Run | Result |
|---|---|
| `uv run python -m unittest discover -s tests`, Python 3.14.6 | 196 tests OK, 21 skipped |
| Same, `--python 3.11` (crewkit's floor, 3.11.17) | 196 tests OK, 21 skipped |
| `uv lock --check` | lock agrees with `pyproject.toml` |
| `developer gates all --profile python --dir . --base 50bc13b` | pass |
| `gates fails-on-base ... --test-cmd "uv run python -m unittest {file}"`, the plan's command | **fail**: `tests/test_usage.py` fails on head too, `ModuleNotFoundError: usagecase` |
| Same with `--test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"` | pass |
| `gates test-layers ... --plan plan.md` | **fail**: process and live layers have no test; they are 0.15.0's files |
| Mutation: `meta()` raises on a bad `.meta.json`, and an absent agent `.jsonl` is read anyway (`mut-meta-raises.patch` in the scratch folder) | `test_usage` stays 18 of 18 OK |

The fails-on-base failure is the command, not the branch. `tests/usagecase.py` is imported the way
`tests/installcase.py` already is at 50bc13b, which file mode cannot import either
(`uv run python -m unittest tests/test_install_settings.py` errors the same way). The test-layers
failure is the one `framing-r5.md` predicted: the plan's `layers` list covers both releases. Neither
log for 0.14.2's gates is in `evidence/2026-11-17/`, and the product's `AGENTS.md` says all three
passed; what ran here does not support that for test-layers or for the plan's fails-on-base command.

## Parity items

| # | Item | State | Source |
|---|---|---|---|
| 1 | `context.md` names the notes of touched and sibling directories | not met: no `context.md`, no `targets/crewkit/UPSTREAM-PRACTICE.md`, no waiver in the folder | plan front matter `context_brief: none`; `framing-r5.md`, Carried forward |
| 2 | Invariant stated, a named test enforces it | met for 0.14.2's half: R1 (depth 2), R2 (fork replay once), R4 (U+2028), R5 (one `seen` per report), R6 (`by_key` cents), U1c (hand-worked `nanos` and line) | `tests/test_usage.py`, `tests/usagecase.py` at 67046e1 |
| 3 | Unknown authorizes no destructive act | met: `report` is read-only. One behaviour moves from a traceback to silence: an empty or corrupt `.meta.json` now drops its agent (`meta()`), and a selected agent with no `.jsonl` counts as empty (`f.is_file()`). Both were exceptions at 50bc13b. No test holds either, and the mutation above leaves the suite green | `usage.py` `meta`, `report` at 67046e1; change 3 |
| 4 | Upstream's primitive reused | met: the change is crewkit's own `usage.py`; `walk`'s positional signature is kept and the new arguments are keyword-only, so `developercrew` `tools/usage.py` `tickets` (the only external caller of `by_key`) runs unchanged | diff; `developercrew` `src/developercrew/tools/usage.py` at cb036c5 |
| 5 | Test layers fit, a test exercises the mechanism | met: every 0.14.2 row is a unit test of `report` over files on disk, which is the mechanism. 9 of 18 `test_usage` tests fail on base (`r142-red.log`); 8 of 8 named mutations turn a test red (`mut142/mutations.log`). R2b passes on base, since `id(r)` stays unique while one `walk` holds its rows; it guards the call key against the `key-by-id-r` mutation instead, and the plan's "every test fails on 50bc13b" overstates it for R2b | evidence; plan, Tests |
| 6 | Every CI leg collects the tests, each leg ran or is named | met: crewkit has no CI; the one leg is local darwin, and `discover -s tests` collects `test_usage.py`. Run here on 3.14.6 and on the 3.11 floor. No Linux leg: placed for it, not run there | `targets/crewkit/AGENTS.md`; runs above |
| 7 | Design note where the target keeps notes | met: README, "Token use and API price", gains the paragraph the plan's Release item 1 lists (nested agents, one `seen`, `nanos`, `session_path`, figures that rise and fall); `usage.py`'s docstring gains two lines | diff of `README.md`, `usage.py` |
| 8 | Alternatives and accepted limits written for the maintainer | met in the plan (Alternatives, What this does not do); the commit message carries neither direction of the figures nor what fails on v0.14.1 (change 2) | plan; `git log -1 67046e1` |
| 9 | Target's published review checks applied | not applicable: crewkit publishes none and no `UPSTREAM-PRACTICE.md` records any | target folder |
| 10 | Built-artifact control, every leg run | met: wheel installed in a scratch venv, `usage.py` reverted to 50bc13b in site-packages, 9 tests fail (R1, R2, R3, R4, R5 twice, R6, U1c, the existing `by_key` test); the plan said R1 to R6, and R2b is not among them for the reason in item 5 | `control-0.14.2.log` |

## Release shape against crewkit's history

- **Scope.** Six files: `usage.py`, `test_usage.py`, a new `tests/usagecase.py`, `README.md`,
  `pyproject.toml`, `uv.lock`. Nothing outside the plan's Release item 1. `stopline`, `spec`,
  `install` and doctor are untouched. `dist/` in the worktree is ignored by uv's own `.gitignore`.
- **Version and lock.** `pyproject.toml` and the lock's `crewkit` entry both move 0.14.1 to 0.14.2 and
  nothing else in `uv.lock` changes, the same two-line shape as `50bc13b` and `ada919d`. The newest
  tag is still `v0.14.1`, so 0.14.2 is the next free patch.
- **Title.** `crewkit 0.14.2: usage counts nested agents and each call once`, crewkit's form
  (`ada919d`, `edb5356`, `1d92181`). 0.14.1 (`50bc13b`) is the one release without it.
- **Body.** `ada919d` opens on what was wrong and that "Each has a test that fails on v0.11.1", then a
  bullet per file. 67046e1 has one prose paragraph of what the code does: no statement of what fails on
  v0.14.1, and not the direction of the figures, which the plan's report contract says the release
  note carries. crewkit keeps no changelog and its tags are lightweight, so the commit message is the
  release note. Change 2.
- **Trailer.** Each of the last 30 commits on main carries a `Claude-Session:` trailer; 67046e1 carries
  none. The crew's rule (`acting-account.md`, commits carry no session trailer) governs, and nothing in
  crewkit requires one. Not a change.
- **Date.** Author and committer at `2026-11-17T20:00:06Z`, +0000.

## The author address

67046e1 is authored and committed as `deliciousmonster <jaxon@deliciousmonster.com>`, the workspace
record's `git_author` (`state/workspace.yaml`). crewkit's practice, read from its history, is a GitHub
noreply address: all 45 commits on every ref before this branch use one, 34 as
`2762604+deliciousmonster@users.noreply.github.com` (through 0.13.0, including `ada919d`) and 11 as
`328022287+helpfulsoftwarecrew@users.noreply.github.com` (0.14.0 and 0.14.1, and the clone's own
`user.email`). This branch and `usage-hook` hold the only 3 commits with a personal address. Nothing in
the repository enforces an address: `scripts/push.sh` checks the pushing account (`deliciousmonster`),
the origin URL and that the repository is private, never the author. Of the two noreply addresses,
deliciousmonster's is the one that matches the account `push.sh` pushes as and the release author of
`ada919d`, the release the plan models this one on.

Whether GitHub would refuse the push (the account's "block command line pushes that expose my email"
setting, if `jaxon@deliciousmonster.com` is a private address there) was not checked; it needs a read
of the account's email settings. Expected risk, not measured.

The crew's rule is the recorded author, or the one the target's folder names (`target-harness.md`,
Author per target), and `targets/crewkit/AGENTS.md` names none. So the fix runs through the record:
the owner names crewkit's author there, and the commit is re-authored to it. Change 1.

## Changes

1. **Author.** The owner records crewkit's commit author in `targets/crewkit/AGENTS.md`
   (crewkit's practice: `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`), and
   67046e1 is re-authored to it with `-c user.name=... -c user.email=...` on the one command
   (`git commit --amend --reset-author --no-edit` under `TZ=UTC`), on the worktree only by the
   Engineer. The patch id is unchanged by a re-author. If the owner keeps `jaxon@deliciousmonster.com`,
   that is his decision recorded in the folder, and the push risk above is read first.
2. **Commit message.** Add to the body, in `ada919d`'s order: the defects at v0.14.1 (depth-2 agents
   not selected; a fork's replayed calls counted per file; an id-less row keyed by `id(r)`; a row split
   at U+2028; `by_key` summing rounded floats), the sentence "Each has a test that fails on v0.14.1,
   except the id-less key, which v0.14.1 gets right within one walk and the test guards once `seen` is
   shared", and the direction: totals rise on sessions with depth-2 agents, and a per-agent or
   per-ticket figure can fall where a fork's replayed calls now count where first visited.
3. **A test for the new silence.** In `tests/test_usage.py`: U1's fixture with one selected agent's
   `.meta.json` empty and another selected agent's `.jsonl` deleted; `report(..., "cycle")` returns,
   and its total equals the fixture's constant less those two agents. It raises on 50bc13b
   (`JSONDecodeError`, `FileNotFoundError`) and turns red under `mut-meta-raises.patch`. Its patch id
   then changes, and this review's `parityPatchId` is rewritten from the new diff.
4. **Item 1.** A short `context.md` for crewkit (the touched `src/crewkit/usage.py` and its README
   section; the siblings guarding the same figures, `developercrew` `tools/usage.py` and
   `employmentcrew`'s usage tool), or the Lead's waiver of item 1 for crewkit written in the folder.
5. **Record, not branch.** Save 0.14.2's gate logs in `evidence/2026-11-17/`; change the plan's
   Verification `--test-cmd` to `env PYTHONPATH=tests uv run python -m unittest {file}` for both
   releases; give 0.14.2 a layer list of its own (unit: `tests/test_usage.py`) or record test-layers
   as not applicable to it; and correct the product `AGENTS.md` line that says test-layers passed for
   0.14.2.

Verdict: changes
