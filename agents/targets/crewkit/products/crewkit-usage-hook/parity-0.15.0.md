---
slug: crewkit-usage-hook
task: parity_review
release: 0.15.0
branch: usage-hook at 423704f (`~/Developer/crews/crewkit-usage-hook`); round 1 read 9196bcd
base: v0.14.2 (annotated tag 0976d32 on 8b6837f, main)
parityPatchId: 678641fb92d7373bbf0cf4a9ad5f928eda17f9b0
reviewed: 2026-11-17, round 2
reviewer: maintainer proxy, Claude (Opus family). The branch's author is presumably the same family. No second opinion ran; the brief allowed nothing outbound.
---

# Parity review, 0.15.0: crewkit-usage-hook

## Round 2: 423704f

Round 2 reads 423704f, amended from 9196bcd, against v0.14.2 on a fresh detached clone
(`<scratchpad>/parity-0150/c150b`); the worktree is clean. `parityPatchId` above is
`git diff v0.14.2...HEAD | git patch-id --stable` at 423704f; round 1's
`f00134d160f62c67ba9fa4123611dd37a72d2875` (9196bcd) is stale. Between the two tips only `README.md`
and `tests/test_spec.py` change; `src/`, `pyproject.toml` and `uv.lock` are byte-identical, so the
wheel control (`control.log`) and L1 at 9196bcd still cover the code.

| Run, measured on darwin | Result |
|---|---|
| `unittest discover -s tests` | 239 OK, 22 skipped |
| `PYTHONPATH=tests python tests/test_spec.py` | 13 tests ran (10 in round 1) |
| `uv lock --check` | agrees |
| `gates all`, `fails-on-base` (4 files), `test-layers` (3 layers), all `--base v0.14.2` | pass |

The record's `v150-tag/*-amend.log` agree: suite OK (22 skipped), the three gates pass at 423704f.

| Change | State on 423704f |
|---|---|
| 1 Commit body | done: what the hook prints and when it is silent, a bullet per file, the pin rule, `others` only between crews on 0.15.0 or later, the per-session cost (30 to 40 ms), the state folder `uninstall` leaves with nothing to prune it, and the four test files that fail on v0.14.2 (fails-on-base confirms) |
| 2 README | done: (a) `uninstall` leaves the folder, only the hook prunes it, remove it by hand, `$XDG_CACHE_HOME` named; (b) the doctor row in a double-backtick span; (c) the launcher's sync named, `[warn]` mainly from `crewkit doctor --root <clone>` |
| 3 `test_spec.py` | done: `StoplineRow` above the `__main__` block. It leaves three blank lines before the class, where the file uses two; the gates pass and nothing asks for it |

Author and committer `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
`2026-11-17T21:13:25Z`; no trailer. Parity items 7 and 8 move to met. The crews' commit B relock
waits on the real v0.15.0 tag by design and is not counted against this release.

## Round 1: 9196bcd

Round 1 reads 9196bcd against v0.14.2 on a fresh detached clone
(`<scratchpad>/parity-0150/c150`, `git clone --no-hardlinks`, tags fetched from the worktree). The
worktree was not touched: `git status` there is clean and HEAD is still 9196bcd. `parityPatchId` is
the first field of `git diff v0.14.2...HEAD | git patch-id --stable` at 9196bcd. The folder holds no
`check.json`, so the id is recorded here only. `usage-hook` sits directly on 8b6837f, the commit
v0.14.2 tags, so the diff is 0.15.0's alone.

## What ran here (measured on darwin, 2026-11-17, load average 12 to 17)

| Run | Result |
|---|---|
| `uv run python -m unittest discover -s tests`, uv's default interpreter | 239 tests OK, 22 skipped |
| Same, `--python 3.11` (crewkit's floor, 3.11.17) | 239 tests OK, 22 skipped |
| `uv lock --check` | lock agrees with `pyproject.toml` |
| `developer gates all --profile python --dir . --base v0.14.2` | pass |
| `gates fails-on-base --base v0.14.2 --head HEAD --test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"` | pass, 4 files |
| `gates test-layers --base v0.14.2 --plan plan.md` | pass, 3 layers |
| 15 mutations of my own on `stopline.py` (below) | 12 red, 3 equivalent |
| Stop hook install, run and uninstall on a scratch `HOME` (below) | as designed, one README claim wrong |
| `PYTHONPATH=tests python tests/test_spec.py` | 10 tests ran; `-m unittest test_spec` runs 13 |

The record's logs agree and were read, not rerun: `v150-tag/control.log` (wheel 60 OK as built; with
`stopline.py` deleted and the doctor row removed, 2 import errors and the three D tests fail), `l1.log` and
`l1-transcript-summary.txt` (three lines, 18.3k, 39.6k, 61.3k), `mut150/mutations.log` (16 of 16 red).

### Mutations sampled here

Each a hand edit of `src/crewkit/stopline.py` in the scratch clone, run against the named test files
with `uv run --no-sync` on 3.11.17, then reverted. None of these is among `mut150/`'s sixteen.

| Mutation | Red |
|---|---|
| never set `checked_at` | U9 |
| no deadline check inside an agent file | U7b |
| parse every window before a cycle | U17 |
| backward search stops at the first hit window | U18 (false hit in the last window) |
| skill argument unvalidated in `state_path` | U14 |
| feed agents before a cycle starts | P11, U1 |
| cache a meta that did not parse | U11 |
| on an agent's identity mismatch, keep the state | U5b |
| keep the own skill in `others` | P8, U8c |
| skip the Lead's identity check | U5, U5b |
| `mkdir` and `chmod` without 0700 | P5 |
| no sleep between the three re-reads | U9 |
| `Path.home()` in place of `spec.home()` | none: equivalent, `spec.home()` reads `HOME` and falls back to `Path.home()` |
| drop only the `os.chmod` after `mkdir(mode=0o700)` | none: equivalent on a new folder |
| `--check` prints without touching `usage` | none: equivalent, the module imports `crewkit.usage` at its top, so P12's bare-interpreter case still fails the import |

### Install and uninstall on a scratch HOME

A fixture crew `stopcrew` with skill `stopdemo`, one `[[tool.crewkit.hooks]]` Stop entry in
`COMMAND`'s form and a wrapper `.venv/bin/python`; `settings.json` held a foreign Stop group
(`their-stop`) first. With `HOME` pinned and `XDG_CACHE_HOME` unset:

- `crewkit install --root <crew>` printed `[ok  ] stopline hook` and appended a matcher-less Stop
  group after `their-stop`; `install.json` recorded only its own group.
- The installed command, run through `sh -c` with a Stop event on `usagecase.build`'s fixture under
  `<HOME>/.claude/projects/`, printed `{"systemMessage": "Tokens this cycle: 10.1k · API price: $0.05"}`
  and exited 0; a second Stop with no new bytes printed the same. State landed at
  `<HOME>/.cache/crewkit/stopline/sess-1-stopdemo.json`, file 0600, folder 0700.
- `crewkit uninstall` removed the link, its Stop group and `install.json`, kept `their-stop`, and left
  the state file and `.pruned` without naming them.

## Parity items

| # | Item | State | Source |
|---|---|---|---|
| 1 | `context.md` names the notes of touched and sibling directories | met: README "Token use and API price" and "Installing a crew's skills from a clone" for `stopline.py`, `spec.py`, `install.py`; the crews' `usage.py` and `test_install.py` as siblings; the Stop hook reference and the transcript layout as the upstream APIs | `context.md` |
| 2 | Invariant stated, a named test enforces it | met: U1 over every split of the fixture, U1c against `report`, U1d for the pre-cycle replay, U2 and U2b for no typed cycle, U7 for the budget | `tests/test_stopline.py` |
| 3 | Unknown authorizes no destructive act | met: the hook deletes only files matching `STATE` or `TEMP` past their age (U13, foreign file kept); any identity doubt discards state and recounts (U5, U5b, U6); every error is silent with exit 0 (P1, P7, P9) | runs above; `mut150/` |
| 4 | Upstream's primitive reused | met: `usage.tally`, `call_key`, `selected`, `cycle_usd` and `line` from 0.14.2, so the hook and `report` share the counting rule (U1c); `[[tool.crewkit.hooks]]` with no spec or installer change; `install._read_others` now reads through `spec.manifests()` | diff |
| 5 | Test layers fit, a test exercises the mechanism | met: unit for counting and state, process for the interpreter boundary (`-I`, `\|\| true`, FIFO, alarm, `HOME`), live for Claude Code's delivery and `--resume` (L1). 28 of 31 mutations across `mut150/` and this round red; the three green are equivalent | logs; table above |
| 6 | Every CI leg collects the tests, each leg ran or is named | met for the documented leg: no CI, local darwin on uv's default and 3.11.17, `discover -s tests` collects every new file. L1 ran once, live, with the owner's allowance. No Linux leg: placed for it, not run there. A direct script run of `tests/test_spec.py` collects 10 of 13 (change 3) | runs above |
| 7 | Design note where the target keeps notes | added, with corrections: README gains the stopline paragraph, the doctor row and the hooks example; the uninstall sentence contradicts the plan (change 2) | diff |
| 8 | Alternatives and limits written for the maintainer | not met in the release note: the plan's Release item 2 requires the note to say each crew runs the `crewkit.stopline` of the tag it pins and that `others` silences only between crews both on 0.15.0 or later; the commit body says neither (change 1) | `git log -1 9196bcd`; plan Release |
| 9 | Target's published review checks applied | not applicable: crewkit publishes none, and no `targets/crewkit/UPSTREAM-PRACTICE.md` exists | target folder |
| 10 | Built-artifact control, every leg run | met: wheel control at 9196bcd red with the module and the row removed (`control.log`); L1 at the same build | `v150-tag/` |

## Release shape against crewkit's history

- **Scope.** Eleven files, 1,157 insertions, 14 deletions: `stopline.py` (new), `spec.py`
  (`manifests`, `installed_skills`, the doctor row), `install.py` (`_read_others` through
  `manifests`, `_read_json` gone with no other caller), README, three new test files, `test_spec.py`,
  `usagecase.py`, `pyproject.toml`, `uv.lock`. Nothing outside the plan's Release item 2.
- **Version and lock.** 0.14.2 to 0.15.0 in both, two lines, as 8b6837f did. Newest tag `v0.14.2`.
- **Author.** Author and committer `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
  `2026-11-17T20:44:54Z`, the row `targets/crewkit/AGENTS.md` names. Tag `v0.14.2` carries the same
  tagger.
- **Trailer.** None, under the crew's rule.
- **Message.** Title in crewkit's `crewkit X.Y.Z:` form. The body is three lines. crewkit's minors
  vary (0.14.0 has none; 0.12.0 and 0.6.0 say what changed and its edges), but this release changes
  every Claude Code session on the box, and the plan names what its note must say. See change 1.
- **README.** The hooks example carries the Stop entry in `COMMAND`'s form, labelled 0.15.0 or later.
  The doctor sentence names the soft row and that `install` runs it. Two defects, change 2.

## Changes

1. **Commit body.** Rewrite 9196bcd's body to carry the plan's release note, in 8b6837f's manner:
   what the hook prints and when it is silent; that a crew runs the `crewkit.stopline` of the tag it
   pins, so a crew not yet bumped declares no hook; that another crew's later start silences this
   crew's line only where both crews are on 0.15.0 or later; that every Claude Code session on the
   box runs each installed crew's hook after every reply (30 to 40 ms measured for interpreter start
   and import); that `uninstall` leaves `~/.cache/crewkit/stopline/` and nothing prunes it once no
   hook runs; and that each new test fails on v0.14.2 (fails-on-base passes on all four files) with
   the files listed. The body is outside the patch id; this change alone leaves it valid.
2. **README.** (a) The uninstall sentence says the state "is left for its own 30-day prune". Pruning
   runs only inside the hook (`stopline.prune`, from `_run`), so once the last crew declaring it is
   uninstalled nothing prunes the folder; the plan's design note and What this does not do say so, and
   the scratch run above left the files with no hook installed. Say the folder is left and is removed
   by hand. (b) The doctor row is quoted as `` `[warn] stopline hook - run `uv sync` in <clone>` ``,
   a code span with backticks inside it, which renders broken; use a double-backtick span. (c) The
   stopline paragraph's last sentence says doctor warns when the `.venv` cannot import the module; add
   the plan's reach, that through the crew's own launcher `uv run` syncs `.venv` first, so the row
   reads `[warn]` mainly from `crewkit doctor --root <clone>`.
3. **`tests/test_spec.py`.** `class StoplineRow` sits after the `if __name__ == "__main__":
   unittest.main()` block, so `python tests/test_spec.py` runs 10 tests and never D1 or D2
   (measured above). Every other test file in crewkit ends on that block. Move the class above it.

Changes 2 and 3 alter the diff, so `parityPatchId` goes stale and is rewritten at the next round;
the gates and the wheel control rerun on the amended commit, though neither change touches code the
control strips.

## Crew commits B (read, not run)

`v150-tag/crew-B-developercrew.diff` and `crew-B-employmentcrew.diff` match the uncommitted state of
`developercrew-usage-hook` (on 3e9b024) and `employmentcrew-usage-hook` (on 4c10aa7) byte for byte.
Each adds the Stop entry, `{crew_path}/.venv/bin/python -I -m crewkit.stopline <skill> || true`,
which equals `stopline.COMMAND` with the skill filled, and C1 or C2 asserting exactly one Stop entry
in that form and no `hooks` in the SKILL.md front matter.

- Neither diff moves the crewkit pin from `v0.14.2` to `v0.15.0` or touches `uv.lock`. The plan's
  commit B carries both, and C1 and C2 import `crewkit.stopline`, which v0.14.2 lacks; committed
  without the pin they fail, and the installed hook runs a module that is not there and stays silent
  through `|| true`. Commit B is made only with the tag pin and its relocked `uv.lock`.
- Each adds three blank lines before `class StopHook`, where the files use two.
- The crews' suites with crewkit editable from the worktree were recorded before the tag
  (`crew-developercrew.log`, `crew-employmentcrew.log`); the plan reruns them from the tag pin at
  commit B.

## Outside this release

- `starts` matches another crew's skill by prefix, as the plan accepts for the own skill
  (`/developer` matches `/developerx`). An installed skill that is a prefix of this crew's, such as a
  `dev` beside `developer`, would set `other_at` on every own start and tie, silencing the line for
  good. The box's installed skills are `developer` and `employ`, with no prefix pair (measured with
  `spec.installed_skills()`). Worth a line in What this does not do; no change asked for 0.15.0.
- Tests that call `stopline.main` in process leave `sys.stderr` pointing at an unclosed
  `/dev/null`, which `suite.log` shows as a `ResourceWarning`. Harmless in the hook's own process.

Verdict: ready
