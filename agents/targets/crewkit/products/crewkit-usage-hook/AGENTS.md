# crewkit-usage-hook

Plan round 8 (`plan.md`), framing round 5 sound (`framing-r5.md`). Built 2026-11-17 by the Python
Engineer; local commits only, nothing tagged or pushed. Evidence is in `evidence/2026-11-17/`.

| Part | Where | State |
|---|---|---|
| 0.14.2 | `usage-report` in `~/Developer/crews/crewkit-usage-report`, 8b6837f on 50bc13b (was 67046e1) | Against 50bc13b: gates all pass (`gates-142-all.log`); fails-on-base passes with `--test-cmd "env PYTHONPATH=tests uv run python -m unittest {file}"` (`gates-142-fob.log`; the plan's earlier command without `PYTHONPATH` cannot import `usagecase` on either side); test-layers passes on `layers-0.14.2.md`'s one unit layer (`gates-142-layers.log`; on `plan.md`'s list it fails, since process and live are 0.15.0's). 10 of 19 red on base (`r142-red.log`); 8 of 8 mutations red (`mut142/`), and the two new ones for the empty-meta and missing-file silence (`mut142b/`); wheel control red with usage.py reverted (`control-0.14.2.log`, run at 67046e1); suite 197 OK, 21 skipped (`suite-142.log`) |
| 0.15.0 | `usage-hook` in `~/Developer/crews/crewkit-usage-hook`, 9196bcd on 8b6837f (was 8cefa21 on 67046e1) | Against 8b6837f: gates all, fails-on-base on 4 files and test-layers on 3 layers pass (`gates-150-*.log`); 16 of 16 mutations red (`mut150/`, run at 8cefa21); wheel control red with stopline.py and the doctor row removed (`control-0.15.0.log`, at 8cefa21); suite 239 OK, 22 skipped (`suite-150.log`); L1 passed live at 8cefa21 |
| developercrew | `usage-hook` worktree `~/Developer/crews/developercrew-usage-hook` on cb036c5, uncommitted (`crew-developercrew.diff`) | Stop entry, `usage --line --session`, totals in nanos; C1 and C3; 161 OK with crewkit editable from the usage-hook worktree; C1, C3 and the nanos row red on base source |
| employmentcrew | `usage-hook` worktree `~/Developer/crews/employmentcrew-usage-hook` on dbddcd4, uncommitted (`crew-employmentcrew.diff`) | Stop entry, `--session` through `session_path`; C2 and C4; 343 OK (6 skipped); C2 and C4 red on base source |

L1 (`l1.log`, `l1-transcript-summary.txt`): two `claude -p` runs, three haiku replies, lines 18.3k,
37.2k and 56.1k, the second equal to `line(report(...))`; the throwaway crew's `~/.config` folder and
state file were removed. The session's transcript stays under `~/.claude/projects/`, as Claude Code wrote it.

Gates for 0.15.0 ran against the local `usage-report` head, since v0.14.2 is not tagged; they rerun
from v0.14.2 once the owner tags it and main is merged into `usage-hook`.

Both commits are authored and committed as `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
crewkit's author (`targets/crewkit/AGENTS.md`), after `parity-0.14.2.md` change 1. The 0.14.2 body
now names what fails on v0.14.1 and which way the figures move (change 2). `context.md` answers item 1.
The `agent-sdk` branch is still on 67046e1 and rebases onto 8b6837f later. `parity-0.14.2.md`'s
`parityPatchId` predates the new test and is the reviewer's to rewrite.

Owner's next: land 0.14.2 on main and tag it (scripts/push.sh), merge main into `usage-hook` and rerun
its gates from v0.14.2, the parity reviews (`parity-0.14.2.md`, `parity-0.15.0.md`), tag 0.15.0, then
crew commits A and B after each tag, V-int, then commit C.
