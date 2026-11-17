---
slug: crewkit-usage-hook
task: framing_review
round: 5
reviewed: plan.md round 8, as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1, main); developercrew cb036c5; employmentcrew dbddcd4
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing outbound.
---

# Framing review, round 5: crewkit-usage-hook

Read: `plan.md` round 8 against `framing-r4.md`: Item map rows F4-D1 and F4 clause, the crews'
bullets, Release item 1, Verification. Nothing was run.

## Round 4's change and clause

| Item | State | Plan lines |
|---|---|---|
| D1: each release its own verification and parity | closed: 0.14.2 on `usage-report` in `~/Developer/crews/crewkit-usage-report`, base `50bc13b`, its own suite, `gates all`, `fails-on-base`, wheel control (R1 to R6 fail with `usage.py` reverted) and `parity-0.14.2.md`; 0.15.0 on `usage-hook`, base `v0.14.2` once `main` is merged in, its own gates, control and `parity-0.15.0.md`. Release item 1 now says 0.14.2 waits on its own gates, control and parity review | 121, 418-419, 645-668 |
| Clause: which checkout gets the editable install | closed: the crew's usage-hook worktree, never the clone `~/.config/<crew>/crew-path` names, with the reason given | 122, 384-389, 675-676 |

The sibling worktree paths follow the box's existing practice: `~/Developer/crews/crewkit-agents-root`
and `developercrew-agents-root` sit the same way beside their clones.

## Anything crewkit's practice would reject

Nothing. Since round 1 the plan has met crewkit's practice on each point raised: the hook goes
through `[[tool.crewkit.hooks]]` with no spec or installer change; state lives outside the
install record and the plan names what `uninstall` leaves; `report` gets an additive `nanos` key with
every existing key and type kept; each release is its own `crewkit X.Y.Z:` commit, with the patch on
`main` before the minor as 0.11.2 went before 0.12.0; the crews pin tags only; and tags and pushes go
through `scripts/push.sh` as acts the owner names.

Two notes for the build, neither required by crewkit:

- 0.14.2's block runs `gates all` and `fails-on-base` but not `test-layers`. The plan's front-matter
  `tests` and `layers` list both releases' files, so `test-layers` against `plan.md` would look for
  `stopline` tests that 0.14.2 does not have. The parity review of 0.14.2 has to read layers by hand
  from the R rows, or the Engineer gives 0.14.2 a layer list of its own. That is the crew's release
  gate, not crewkit's practice.
- 0.15.0's gates cannot resolve `--base v0.14.2` until the owner tags it; the plan says they run
  against `usage-report`'s head until then and are rerun against the tag. `parity-0.15.0.md`'s
  `parityPatchId` should come from the rerun.

## Carried forward, not blocking framing

Parity item 1 is still unmet: no `context.md` and no `targets/crewkit/UPSTREAM-PRACTICE.md`. The
parity reviews will hold it, unless the Lead waives it in the folder. `${CLAUDE_SESSION_ID}` reaching
the SKILL.md passages, and the hook line rendering interactively (V-int), are still expected, not
measured. The plan says so, and commit C waits on V-int.

designVerdict was not written: the folder holds no `check.json`.

Verdict: sound
