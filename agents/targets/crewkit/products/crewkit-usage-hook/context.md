# Context brief: crewkit-usage-hook

Written 2026-11-17 by the Python Engineer for `parity-0.14.2.md` item 1, after the build rather than
before it; no Cartographer brief existed (`plan.md` front matter `context_brief: none`). Read at
crewkit 50bc13b (v0.14.1), the crews at developercrew cb036c5 and employmentcrew dbddcd4. Each entry
is a path at those commits, or "none" with the search that found nothing.

## Notes of the touched directories

crewkit keeps its notes in two places: `README.md` at the root and each module's docstring. No
`docs/`, `AGENTS.md`, `CLAUDE.md` or `CONTRIBUTING.md` is tracked (`git ls-files | grep -iE '\.md$|docs/'`
at 50bc13b lists only `README.md`).

| Touched | Note that governs it | Release |
|---|---|---|
| `src/crewkit/usage.py` | Its module docstring (what a call is, the per-call figures, one call counted once by message id, 2026-11-05) and README "Token use and API price" | 0.14.2 |
| `tests/test_usage.py`, new `tests/usagecase.py` | none in tests/; `tests/installcase.py` is the existing shared-fixture module the new one follows | 0.14.2 |
| new `src/crewkit/stopline.py` | README "Token use and API price" (its last paragraph is new in 0.15.0) | 0.15.0 |
| `src/crewkit/spec.py` (`doctor`, `manifests`, `installed_skills`) | README "Installing a crew's skills from a clone" (the doctor checks `install` runs) | 0.15.0 |
| `src/crewkit/install.py` (`_read_others`) | Same README section (how another crew's `install.json` is read) | 0.15.0 |

## Siblings guarding the same figures

| Sibling | What it relies on |
|---|---|
| `developercrew` `src/developercrew/tools/usage.py` (`tickets`, `table`, `cli --line`) | The only external caller of `usage.by_key`; `walk`'s positional signature; `report(..., "all")` totals; picks the newest session by mtime for `--line` |
| `employmentcrew` `src/employmentcrew/tools/usage.py` (`report`, `line`, `main`) | `report(session, turn, top, command="/employ", budgets=)`; `line`; resolves `--session` as `<project dir>/<id>.jsonl` |
| `developercrew` `tests/test_usage.py`, `employmentcrew` `tests/test_usage.py` | The by-key row's exact key set (developercrew asserts it whole, so 0.14.2's `nanos` key changes its expectation) |
| `crewkit` `src/crewkit/guard.py` | none: reads no transcript (`grep -n usage src/crewkit/*.py` finds no caller of `crewkit.usage` inside crewkit) |

## Upstream APIs the change calls

| API | Source |
|---|---|
| Claude Code transcripts: `~/.claude/projects/<dashed folder>/<session>.jsonl`, `<session>/subagents/agent-<id>.jsonl` and `.meta.json` (`toolUseId`, `parentAgentId`, `spawnDepth`) | Read from real transcripts, `repro-round1.md` to `repro-round3.md`; Claude Code documents none of the layout |
| Claude Code `Stop` hook: stdin event (`session_id`, `transcript_path`, `last_assistant_message`), stdout `{"systemMessage": ...}` | code.claude.com/docs/en/hooks, read 2026-11-17; L1 measured it (`evidence/2026-11-17/l1-transcript-summary.txt`) |

No `targets/crewkit/UPSTREAM-PRACTICE.md` exists; crewkit's practice was read from its history for the
parity review (`parity-0.14.2.md`, Release shape).
