# crewkit-usage-hook

Plan round 8 (`plan.md`), framing round 5 sound (`framing-r5.md`). Built 2026-11-17 by the Python
Engineer; local commits only, nothing tagged or pushed. Evidence is in `evidence/2026-11-17/`.

| Part | Where | State |
|---|---|---|
| 0.14.2 | `usage-report` in `~/Developer/crews/crewkit-usage-report`, 67046e1 on 50bc13b | Gates all, fails-on-base and test-layers pass against 50bc13b; 9 of 18 red on base; 8 of 8 mutations red; wheel control red with usage.py reverted; suite 196 OK |
| 0.15.0 | `usage-hook` in `~/Developer/crews/crewkit-usage-hook`, 8cefa21 on 67046e1 | Gates against 67046e1 pass (all, fails-on-base on 4 files, test-layers on 3 layers); 16 of 16 mutations red (`mut150/`); wheel control red with stopline.py and the doctor row removed; suite 238 OK (22 skipped); L1 passed live |
| developercrew | `usage-hook` worktree `~/Developer/crews/developercrew-usage-hook` on cb036c5, uncommitted (`crew-developercrew.diff`) | Stop entry, `usage --line --session`, totals in nanos; C1 and C3; 161 OK with crewkit editable from the usage-hook worktree; C1, C3 and the nanos row red on base source |
| employmentcrew | `usage-hook` worktree `~/Developer/crews/employmentcrew-usage-hook` on dbddcd4, uncommitted (`crew-employmentcrew.diff`) | Stop entry, `--session` through `session_path`; C2 and C4; 343 OK (6 skipped); C2 and C4 red on base source |

L1 (`l1.log`, `l1-transcript-summary.txt`): two `claude -p` runs, three haiku replies, lines 18.3k,
37.2k and 56.1k, the second equal to `line(report(...))`; the throwaway crew's `~/.config` folder and
state file were removed. The session's transcript stays under `~/.claude/projects/`, as Claude Code wrote it.

Gates for 0.15.0 ran against the local `usage-report` head, since v0.14.2 is not tagged; they rerun
from v0.14.2 once the owner tags it and main is merged into `usage-hook`.

Commits carry `deliciousmonster <jaxon@deliciousmonster.com>`, the workspace record's author; crewkit's
history uses `2762604+deliciousmonster@users.noreply.github.com`. The owner picks one before pushing.

Owner's next: land 0.14.2 on main and tag it (scripts/push.sh), merge main into `usage-hook` and rerun
its gates from v0.14.2, the parity reviews (`parity-0.14.2.md`, `parity-0.15.0.md`), tag 0.15.0, then
crew commits A and B after each tag, V-int, then commit C.
