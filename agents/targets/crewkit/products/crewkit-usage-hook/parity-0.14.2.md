---
slug: crewkit-usage-hook
task: parity_review
release: 0.14.2
branch: usage-report at 8b6837f (`~/Developer/crews/crewkit-usage-report`); round 1 read 67046e1
base: 50bc13b (tag v0.14.1, main)
parityPatchId: 281f5fd2daaa191f24662b775da34ba0aff014ce
reviewed: 2026-11-17, round 2
reviewer: maintainer proxy, Claude (Opus family). The branch's author is presumably the same family. No second opinion ran; the brief allowed nothing outbound.
---

# Parity review, 0.14.2: crewkit-usage-hook

Round 2 reads 8b6837f against 50bc13b on a fresh detached clone
(`<scratchpad>/parity-0142/c142b`, `git clone --no-hardlinks`); the worktree was not touched and
`git status` there is clean. `parityPatchId` is the first field of
`git diff 50bc13b...HEAD | git patch-id --stable` at 8b6837f; round 1's
`b6fabca10f4da4a49205fbe991b975f6b705d26e` (67046e1) is stale, since the diff gained a test. The folder
holds no `check.json`, so the id is recorded here only.

Between 67046e1 and 8b6837f the tree changes in one file: `tests/test_usage.py` gains class `Missing`
(16 lines). `usage.py`, the README, `pyproject.toml` and `uv.lock` are byte-identical to round 1, so
round 1's wheel control (`control-0.14.2.log`, at 67046e1) still covers the code.

## What ran here (measured on darwin, 2026-11-17)

| Run | Result |
|---|---|
| `uv run python -m unittest discover -s tests`, Python 3.14.6 | 197 tests OK, 21 skipped |
| Same, `--python 3.11` (crewkit's floor, 3.11.17) | 197 tests OK, 21 skipped |
| `uv lock --check` | lock agrees with `pyproject.toml` |
| `developer gates all --profile python --dir . --base 50bc13b` | pass |
| `gates fails-on-base --base 50bc13b --head HEAD --test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"` | pass |
| `test_usage.Missing` with `usage.py` at 50bc13b | error, `JSONDecodeError` |
| `test_usage.Missing` under round 1's `mut-meta-raises.patch` (bad meta raises, absent `.jsonl` read anyway) | error, `JSONDecodeError` |

The record's own logs agree: `gates-142-all.log` and `gates-142-fob.log` pass at 8b6837f, and
`gates-142-layers.log` passes on `layers-0.14.2.md`'s one unit layer. Those were read, not rerun.

## Parity items

| # | Item | State | Source |
|---|---|---|---|
| 1 | `context.md` names the notes of touched and sibling directories | met, written after the build rather than before it: README and the module docstrings as crewkit's notes, `tests/installcase.py` as the fixture precedent, the crews' `tools/usage.py` and `tests/test_usage.py` as siblings, and the transcript layout as the upstream API read from real files | `context.md` |
| 2 | Invariant stated, a named test enforces it | met: R1, R2, R4, R5, R6, U1c, and `Missing` for the dropped agent | `tests/test_usage.py` at 8b6837f |
| 3 | Unknown authorizes no destructive act | met: `report` is read-only. The move from a traceback to silence on an empty `.meta.json` or an absent agent `.jsonl` is now held by `Missing`, which fails on 50bc13b and under the mutation | runs above |
| 4 | Upstream's primitive reused | met: crewkit's own `usage.py`; `walk` keeps its positional signature with keyword-only additions, so developercrew's `tickets` runs unchanged | diff; `context.md` |
| 5 | Test layers fit, a test exercises the mechanism | met: unit tests of `report` over files on disk. The record counts 10 of 19 red on base (`r142-red.log`) and the named mutations red (`mut142/`, `mut142b/`). R2b passes on base and guards the call key against `key-by-id-r`; the commit body says so | evidence; commit body |
| 6 | Every CI leg collects the tests, each leg ran or is named | met: no CI; local darwin on 3.14.6 and 3.11.17, `discover -s tests` collects `test_usage.py`. No Linux leg: placed for it, not run there | runs above |
| 7 | Design note where the target keeps notes | met: README "Token use and API price" paragraph; two docstring lines in `usage.py` | diff |
| 8 | Alternatives and limits written for the maintainer | met: plan's Alternatives and What this does not do; the commit body now carries what failed at v0.14.1 and both directions of the figures | plan; `git log -1 8b6837f` |
| 9 | Target's published review checks applied | not applicable: crewkit publishes none | target folder |
| 10 | Built-artifact control, every leg run | met: wheel control red with `usage.py` reverted (`control-0.14.2.log`), at 67046e1, whose `usage.py` 8b6837f keeps byte for byte | `control-0.14.2.log`; `git diff 67046e1 8b6837f --stat` |

## Release shape against crewkit's history

- **Scope.** Six files, as round 1: `usage.py`, `test_usage.py`, `tests/usagecase.py`, `README.md`,
  `pyproject.toml`, `uv.lock`; 370 insertions, 48 deletions.
- **Version and lock.** 0.14.1 to 0.14.2 in both, two lines, as `ada919d` and `50bc13b`. Newest tag
  still `v0.14.1`.
- **Message.** Title in crewkit's `crewkit X.Y.Z:` form. The body follows `ada919d`'s order: what was
  wrong at v0.14.1 as bullets, "Each has a test that fails on v0.14.1" with the id-less key named as
  the exception, a bullet per file, then the direction of the figures. Each defect claim was checked:
  the empty-meta one by running `Missing` on 50bc13b's `usage.py`, the rest by round 1's `r142-red.log`
  and mutations.
- **Author.** Author and committer `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
  `2026-11-17T20:44:48Z`. On `main` all 45 commits use a GitHub noreply address (34 deliciousmonster's,
  11 helpfulsoftwarecrew's). Round 1 said every ref; that overstated it. Tag `v0.1.0` points at
  `b9eafa0`, off `main`, under the personal address. `targets/crewkit/AGENTS.md` now names the
  deliciousmonster noreply address as crewkit's author, set by the coordinator; it is not yet
  recorded as the owner's word. The re-check before `scripts/push.sh` compares the commit's author with
  that row, and the owner confirms it there.
- **Trailer.** None, under the crew's rule; crewkit's recent commits carry one, and nothing in crewkit
  requires it.

## Round 1's changes

| Change | State on 8b6837f |
|---|---|
| 1 Author | done: re-authored to crewkit's noreply address, named in `targets/crewkit/AGENTS.md`; the owner's confirmation of that row is still open (above) |
| 2 Commit message | done: defects at v0.14.1, the test sentence with the id-less exception, per-file bullets, both directions |
| 3 Test for the new silence | done: `Missing` asserts the empty-meta agent drops, the missing-file agent stays at zero, and tokens and `nanos` equal the fixture less those two; red on 50bc13b and under the mutation |
| 4 Item 1 | done: `context.md` |
| 5 Record | done: `gates-142-*.log` at 8b6837f; plan Verification uses `env PYTHONPATH=tests`; `layers-0.14.2.md`; the product `AGENTS.md` names which layer list passes and which fails |

Outside this release: commit `67046e1`, under the personal address, is still the base of the
`agent-sdk` branch, and `usage-hook` is now 9196bcd on 8b6837f. Neither is in 0.14.2's diff;
`parity-0.15.0.md` and the `agent-sdk` slug answer for them.

Verdict: ready
