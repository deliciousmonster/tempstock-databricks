---
slug: crewkit-usage-hook
task: framing_review
round: 4
reviewed: plan.md round 7, as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1, main); developercrew cb036c5; employmentcrew dbddcd4
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing outbound.
---

# Framing review, round 4: crewkit-usage-hook

Read: `plan.md` round 7 against `framing-r3.md`: front matter, Item map, the crews' bullets, Release,
Verification. Nothing was run.

## Round 3's changes

All four are closed. Line numbers are `plan.md` round 7.

| # | Change | State | Plan lines |
|---|---|---|---|
| C1 | 0.14.2 on `main` first; next-free rule | closed: built on `usage-report` off `main`, landed and tagged on `main` by the owner, `main` merged into `usage-hook` before 0.15.0 is cut, re-versioned to the next free patch if `main` has moved; the 0.11.2 precedent and the `newer_tag` reason are cited | 12, 405-424 |
| C2 | `nanos` on `by_key` rows | closed: the row's keys listed; R6 asserts `nanos` is an `int` equal to the cycle total and fails with a `KeyError` without it | 243, 252-255, 606 |
| C3 | The crews take 0.14.2 | closed: commit A pins `v0.14.2` with `--session` and the `nanos` sums; commit B pins `v0.15.0` with the Stop entry; commit C the Lead text after V-int | 16-17, 376-380, 386-388 |
| C4 | No path pin committed | closed: crews tested uncommitted by `uv pip install -e <crewkit worktree>` into the crew worktree's own `.venv` and `uv run --no-sync`, `pyproject.toml` and `uv.lock` left at the base pin; commits only from the tag | 381-385, 431-434, 656-658 |

`uv run --no-sync` is required there, not a detail: a plain `uv run` resyncs `.venv` to the lock and
removes the editable install, and the suite would then pass against v0.14.1. The plan has it.

## What round 7 introduced, and one thing round 6 did that round 3 missed

### Two releases, one verification

The plan now ships two crewkit releases from two branches, but its Verification still runs every
gate against `--base 50bc13b` from one worktree (lines 640-647). Two consequences:

- `fails-on-base`, `test-layers` and the control against the built artifact for 0.15.0 would count
  0.14.2's R1 to R6 and the `usage.py` changes as this branch's, and `parityPatchId`
  (`git diff <base>...HEAD | git patch-id --stable`, `maintainer-parity.md`) would key 0.15.0's parity
  to a diff that holds both releases.
- Line 414-415 says 0.14.2 "does not wait on V-int or parity". Not waiting on V-int is right. But
  0.14.2 is itself a release that changes figures the crews print, and under the product track a
  release is prepared only after its own parity review. That sentence arrived in round 6, and round 3
  should have caught it.

Name the verification per release: 0.14.2 on `usage-report` with base `50bc13b`, its own gates,
control and `parity.md`; 0.15.0 on `usage-hook` with base the tagged 0.14.2 commit on `main` once
merged, its own gates and `parity.md`. Change "does not wait on V-int or parity" to "does not wait on
V-int or this slug's hook". See D1.

### Which crew checkout gets the editable install

Not required, and worth a clause. The installed hooks run `{crew_path}/.venv/bin/python`, where
`crew_path` is the clone `~/.config/<crew>/crew-path` names, `~/Developer/crews/developercrew` and
`~/Developer/crews/employmentcrew` on this box. An editable install of an in-progress crewkit into
that `.venv` would put it under every live session's guard hooks. The plan says "the crew's
worktree", which `procedure-worktrees.md` makes a separate checkout; one clause saying it is never the
installed clone removes the ambiguity.

### Nothing else

Commits A, B and C pin only tags that exist, which is crewkit's "depend by tag" rule. The owner
landing 0.14.2 on `main` and tagging it through `scripts/push.sh` is the outbound act the plan already
names. The `nanos` row change stays additive.

## Required change

- D1. Give each release its own verification and parity: 0.14.2 against `50bc13b` on `usage-report`,
  0.15.0 against the tagged 0.14.2 on `usage-hook`, each with its gates, control and `parity.md`; and
  reword line 414-415 so 0.14.2 waits on its own parity review.

designVerdict was not written: the folder holds no `check.json`. D1 does not change the design; it
changes which base each release's gates read.

Verdict: revise
