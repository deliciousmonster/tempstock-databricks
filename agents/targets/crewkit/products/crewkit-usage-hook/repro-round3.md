# Round 3 reproduction, crewkit-usage-hook

Round number for `reviewRounds`: 3. Scripts: `scratch/repro3/m1.sh`, `scratch/repro3/m2.py`. Plan read: `plan.md` (steps 3, 4, 6; U8, P2, L1). No Claude calls, nothing outbound.

## R3-M1: reproduced (measured on darwin, crewkit 0.14.0 venv, CPython 3.13)

Command: `sh scratch/repro3/m1.sh`. Cwd holds a planted `crewkit/__init__.py` that writes `PLANTED_MARKER`.

| interpreter | `-I -c 'import crewkit'` | `-I -m crewkit.usage` | P2 shape `sh -c '<py> -I -m crewkit.usage \|\| true'` |
|---|---|---|---|
| real `crewkit/.venv/bin/python` | imports `~/Developer/crews/crewkit/src/crewkit` | rc 0 | marker no |
| fixture `.venv/bin/python` symlink to it | `ModuleNotFoundError: No module named 'crewkit'` | rc 1 | rc 0, marker no, silent |
| fixture `.venv/bin/python` as `#!/bin/sh` wrapper `exec <real> "$@"` | imports the real `src/crewkit` | rc 0 | marker no |
| symlink to the resolved base interpreter | `ModuleNotFoundError` | | |

Without `-I`, all three run from the planted cwd import the planted package and write the marker. So the symlink fixture makes P2's green leg pass because crewkit is unimportable, not because `-I` blocked the plant; L1's installed hook would exit 0 through `|| true` and print nothing. The wrapper fixture imports the real package and keeps both legs meaningful. Not run: the L1 flow itself (it needs `claude`).

## R3-M2: reproduced against the plan as specified (a model of the spec, not stopline; `stopline` does not exist)

Command: `~/Developer/crews/crewkit/.venv/bin/python scratch/repro3/m2.py`. Model: plan step 4's cycle rule and step 6's `others` rule, over only the state the plan lists; step 6 is evaluated on the rows fed in that run, since no state field holds the other crew's prompt. Transcript: rows 1-2 `/developer` + reply, rows 3-4 `/employ` + reply, rows 5-6 a plain typed follow-up (starts no skill) + reply. Runs split at the Stop boundaries.

| | run 1 | run 2 | run 3 | one call, whole file (U8 as written) |
|---|---|---|---|---|
| developer hook as specified | prints | silent | prints | silent |
| employ hook | silent | prints | prints | |
| developer hook with `start` and `last_other` ordinals in state | prints | silent | silent | silent |

Both hooks print after reply 3 in the `/employ` cycle. U8 as written (the final column) stays green against the defect because the whole file in one call shows `/employ` after `/developer`; only the three-run split shows run 3. Mutation "drop the field" is the as-specified row. Assumption stated: the plan does not say how step 6 behaves when the run holds no other-crew prompt; the reading used is "none seen this run, so print", the only one state permits. The step 8 flag ("a run at this offset that passed the check") also has no state field; read, not run.
