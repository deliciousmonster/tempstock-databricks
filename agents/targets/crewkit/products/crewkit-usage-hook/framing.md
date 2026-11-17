---
slug: crewkit-usage-hook
task: framing_review
reviewed: plan.md as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1); developercrew cb036c5; employmentcrew dbddcd4
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing that calls Claude and nothing outbound.
---

# Framing review: crewkit-usage-hook

Read without a `context.md` (the plan says none was written) and without a
`targets/crewkit/UPSTREAM-PRACTICE.md`, which does not exist, so parity item 1 is unmet. In their
place this review read, at `50bc13b`: `README.md`, `pyproject.toml`, `src/crewkit/spec.py`
(`load_spec`), `src/crewkit/install.py` (`_hook_groups`, `_settings_edit`, `_read_others`,
`install`), `src/crewkit/usage.py` whole, `tests/test_usage.py` and `tests/test_install_settings.py`
by name; developercrew's and employmentcrew's `pyproject.toml`, `tools/usage.py` whole, and the
Lead passages the plan rewrites (`skills/developer/SKILL.md` Reporting, `config/agents.yaml` `lead`,
`skills/employ/SKILL.md` steps 2 and "Every cycle ends with its tokens and API price"). The evidence
folder `agents/evidence/2026-11-17/crewkit-usage-hook/` holds the six files the plan lists; they were
listed, not re-run.

## Premise

The premise holds. The line the Lead types is produced by a command the model has to remember to
run, and both crews pick the session by newest mtime (`developercrew/tools/usage.py` `cli`,
`found[-1]`; `employmentcrew/tools/usage.py` `main`, `sessions[-1]`), so a stale or crossed figure is
a defect in the mechanism, not only in the Lead's discipline. A synchronous Stop hook that reads its
own `transcript_path` and returns `systemMessage` is what the docs offer for this: the PreModelSwitch
section says "a cost-report hook can return `{"systemMessage": "..."}` and exit 0", and "How async
hooks execute" says an async hook's `systemMessage` goes to Claude on the next turn and "neither field
is shown to you", which confirms the plan's rejection of `async`.

## Fit with crewkit's hook declaration and install model

The declaration fits as written. `load_spec` accepts a hook with `event`, `command` and an optional
`matcher` and nothing else; `_hook_groups` writes a group with no `matcher` key when none is given,
which is right for Stop ("no matcher support | always fires on every occurrence", hooks reference);
`{crew_path}` goes in shell-quoted, and `'<root>'/.venv/bin/python` is valid shell. The venv
interpreter called directly matches both crews' guard hooks. `-I` is needed where the guards do not
need it, since `-m` puts the cwd on `sys.path` and a script path does not; P2 tests that. No spec key
and no installer change are needed, and the plan is right not to add `timeout`: the default is 600 s
for a command hook and nothing on Stop lowers it.

Three things in the install model the plan does not account for:

- **Scope.** A `[[tool.crewkit.hooks]]` entry is written to `~/.claude/settings.json` at the default
  user scope, so both crews' hooks run, in parallel, after every reply of every Claude Code session
  on the box. The plan sees this (its third defect bullet) and answers it with silence, but silence is
  not free: each hook still starts an interpreter, reads every unrelated session's transcript from
  byte 0 on its first Stop (up to the 1.5 s budget per reply until it catches up), and leaves a state
  file per session per crew that nothing prunes. On a box with two crews that is two state files for
  every session ever opened.
- **The upstream primitive not weighed.** Claude Code registers hooks declared in a skill's frontmatter
  "when you or Claude invoke the skill and keeps running them for the rest of the session, on turns
  after the skill's own turn as well" (hooks reference, "Hooks in skills and agents"; skills reference,
  `hooks` row). A Stop hook in `skills/developer/SKILL.md` frontmatter fires only in sessions where
  `/developer` ran, which is the plan's own invariant, with no settings entry, no install step and no
  state for unrelated sessions; uninstall is the skill link going away. Its clauses, each to weigh:
  - it fires on Claude's own Skill-tool invocation too, which the cycle rule ignores (`report` counts
    only typed prompts), so the hook must still return silent with no typed cycle;
  - "a plugin's or skill's copy of the same handler stays separate", so it is never de-duplicated
    against a settings copy; it must not be declared both ways;
  - an organisation's `strictPluginOnlyCustomization` drops personal skills' frontmatter hooks
    ("Limits on skill hooks"); the settings route is dropped by the same lock ("The hooks in your own
    settings files don't run either"), so this is no worse;
  - the per-source limit of 1,024 hooks does not bind here;
  - whether `${CLAUDE_SKILL_DIR}` is expanded inside a frontmatter hook command is not documented
    (the skills reference names only "the skill's markdown content, and Bash rules in the
    `allowed-tools` frontmatter"); `"$(cat ~/.config/<crew>/crew-path)"/.venv/bin/python` needs no
    expansion and reads the file `install` already writes;
  - whether registration survives `--resume` or `/clear` without a fresh invocation is not documented.
    Expected to need re-invocation; not measured.
  The last two are probe rows, one `claude -p` run each, the same harness as the plan's two Stop
  probes. The settings route stays if a probe fails; the plan has to show the comparison either way.
- **The `others` rule.** Step 5 re-derives the installed crews from `~/.config/*/install.json` with a
  narrower rule than crewkit's own reader: only `links[].path` under `~/.claude/skills/`, so a crew
  installed at project scope is not an "other" and both hooks print. `install._read_others` already
  globs the same manifests defensively; the stopline reader should be one stdlib helper both use (in
  `spec.py`, which is stdlib only), keyed on every recorded link whatever its scope. Under the
  skill-frontmatter route the rule is still needed for a session that ran both skills, but only there.

## Correctness against `report`

- `report` rounds each agent's `usd` to four places before summing; the plan's per-call `_tally`
  sums unrounded and the prototype matched to $0.0001. U1 asserts equality of `line()` text, which
  rounds to cents, so a fixture whose total lands on a half cent can disagree. Round per agent as
  `report` does, so the on-demand command and the hook agree by construction.
- Step 4 reads each `.meta.json` "once". A meta file written after its `agent-*.jsonl` appears must be
  retried while absent, not cached as absent; U4 should include that ordering.
- Step 8 compares the last assistant row's text with `last_assistant_message`. A final call written as
  two text blocks, or a final row the CLI trims, would make the hook silent on every such reply with
  no signal. Add a fixture with a final call of two text blocks and say whether the comparison is
  equality against the last row or against the call's joined text. The docs back the check itself
  ("the transcript file isn't guaranteed to include the final message at Stop time").

## Tests that cannot exercise their mechanism

- **P4.** Step 1 acts only when `transcript_path` "is a regular file", so a FIFO is refused before any
  read, and removing `setitimer` leaves P4 green. To reach the alarm, block where the code does read:
  stdin as a pipe the test never closes. Separately, open the transcript with `O_NONBLOCK` and
  `fstat` the descriptor, rather than `stat` then `open`, so the type check and the read see one file.
- **L1.** The plan says the hook "crosses ... a deployed configuration (settings.json written by
  `crewkit install`)", but L1 writes `.claude/settings.json` by hand. Build L1's project with
  `crewkit install --scope project --target <tmp>` from a fixture crew whose pyproject declares the
  Stop entry, so the shell quoting of `{crew_path}` and the matcher-less group are on the measured
  path. If the skill-frontmatter route is taken, L1 invokes the skill instead and adds a second prompt
  in the same session to show the hook fires on a later turn.
- **C1 and C2** compare a string with a string. They catch a dropped `-I`, which is their stated
  mutation, and nothing about whether the hook runs; that is acceptable once L1 goes through install.
- U1 through U9 and P1, P2, P3, P5, P6 can each go red on their named mutation as written.

## Should `developer usage` and `employmentcrew usage` collapse onto it

No. The hook replaces one output, the cycle line; the commands also carry the per-ticket table and
`--ticket` (developercrew) and per-agent budgets, the turn breakdown and `--save` to the journal
(employmentcrew), none of which belong in a Stop hook with a 1.5 s budget. What should move is the
defect the plan names and then leaves in place: `--line` still guesses the session by mtime, and the
plan keeps it as "the same figure on demand" and keeps employ's journal step on it. The skills
reference documents `${CLAUDE_SESSION_ID}` as a substitution in a skill's markdown, so both
SKILL.md passages can pass `--session ${CLAUDE_SESSION_ID}`; developercrew's `cli` needs the option
(employmentcrew's `main` already has it). Session selection by id belongs in `crewkit.usage` beside
`sessions()`, so both crews drop their own pick. Substitution in these two skills is expected from the
docs, not measured.

## The Lead-instruction change

Dropping the typed line is right in direction: two figures from two code paths is the failure the
owner reported. Two corrections:

- Interactive rendering is the one thing the plan did not measure, and the change removes the only
  line the owner sees today. Ship the hook first; drop the instruction in the crews only after one
  `/developer` cycle in the interactive terminal shows the notice, and on whatever other surface the
  owner reads the Lead's replies from (the remote session view included, if he uses one). Until then
  the Lead keeps typing the line, and the plan's "two numbers" risk is short-lived and visible.
- employmentcrew's rule says the line comes "when the whole `/employ` cycle is complete" (owner,
  2026-11-04). The hook prints after every reply, mid-cycle survey questions included, labelled "this
  cycle". The 2026-11-17 ask supports that, but the plan should say it supersedes the 2026-11-04
  timing, and record it in employmentcrew's `decisions.md` when the text changes.

## One release with crewkit-agent-sdk-auth

Not sound as a binding. `targets/crewkit/AGENTS.md` records a third slug, crewkit-plan-langchain, also
planned as 0.15.0; agent-sdk-auth's framing ended `Verdict: revise` with an owner decision outstanding
(publishing `plan` mode). The files are disjoint apart from `pyproject.toml`'s version and `README.md`,
so the merge is easy; the cost is downstream. The crews bump their tag to get a stdlib hook, and the
same bump brings `backend()`'s `_pick` refactor and the plan_llm rework into their CrewAI paths, which
then need their own checks before the owner's usage line can ship. The plan's front matter already
hedges ("or the next minor after crewkit-agent-sdk-auth, whichever tags first"), which contradicts the
brief. Tag whichever slug clears parity first as 0.15.0 on its own, and the next as 0.16.0. If the
owner wants one release anyway, the order is each slug's parity cleared, then one tag, and the crews'
bump commit runs both crews' full suites, not only C1 and C2.

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1 context.md | not met: none written, no UPSTREAM-PRACTICE.md | plan front matter |
| 2 invariant and its test | met: U1, U2, U8, U9, L1 | plan, Tests |
| 3 unknown authorizes nothing | met: every unknown row is silent with exit 0; nothing is destroyed | plan, Failure semantics |
| 4 upstream primitive weighed | not met: skill-frontmatter hooks and `${CLAUDE_SESSION_ID}` absent; `_read_others` not reused | hooks and skills references; `install.py` |
| 5 layers fit | partly: P4 cannot reach the alarm; L1 skips the install path | above |
| 6 legs named | met: local darwin only, no CI | `targets/crewkit/AGENTS.md` |
| 7 design note | present, for README "Token use and API price" | plan |
| 8 alternatives and limits | met, plus the frontmatter route and state growth | plan |

## Changes

1. Weigh skill-frontmatter Stop hooks against `[[tool.crewkit.hooks]]` in Alternatives, a row per
   clause listed above, with two probe rows (hook command path without `${CLAUDE_SKILL_DIR}`; survival
   across `--resume`). Take it if both probes pass, or record why not.
2. If the settings route stays: say what the hook costs in sessions that never ran a crew, and bound
   state growth (drop state whose transcript no longer exists, at most once a day), or record the
   growth under "What this does not do".
3. Put one stdlib reader of installed crews' manifests in `spec.py`, used by `install._read_others`
   and by step 5, counting links at every scope.
4. Round each agent's price to four places before summing, as `report` does, and name it in U1.
5. Retry an absent `.meta.json` on later runs; add that ordering to U4.
6. Add a final call written as two text blocks to U9's fixtures and state the step 8 comparison.
7. Rewrite P4 to block on an unclosed stdin pipe; open the transcript `O_NONBLOCK` and `fstat` the
   descriptor.
8. Build L1's project through `crewkit install --scope project` from a fixture crew (or through the
   skill, under change 1), with a second prompt in the same session.
9. Keep both usage commands; add `--session` to developercrew's `cli`, move selection by session id
   into `crewkit.usage`, and have both SKILL.md passages pass `${CLAUDE_SESSION_ID}`.
10. Stage the Lead-text removal after one measured interactive render, and record that the employ line
    now prints after every reply, superseding 2026-11-04's "once complete".
11. Release the hook on its own minor when it clears parity, not bound to crewkit-agent-sdk-auth or
    crewkit-plan-langchain; fix the front matter and the brief's 0.15.0 claim to agree.

Pages read 2026-11-17: code.claude.com/docs/en/hooks (Stop, Stop input, Stop decision control, JSON
output, `timeout` and `once` fields, How async hooks execute, Hooks in skills and agents, Limits on
skill hooks, PreModelSwitch's cost-report note, hook locations), code.claude.com/docs/en/skills
(frontmatter `hooks` row, variable substitutions).

designVerdict was not written: the folder holds no `check.json`, and the brief named only this file.
The brief's vocabulary is used for the verdict; in the task's, change 1 makes it better-alternative
until the comparison is written.

Verdict: revise
