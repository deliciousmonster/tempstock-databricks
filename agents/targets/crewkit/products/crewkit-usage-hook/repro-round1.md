# Reproduction, round 1 (reviewRounds: 1)

Reproduced by a Reviewer who did not write the findings, read-only on `~/.claude/projects/`, against
crewkit `50bc13b`. Scripts: `scratch/repro/m1.py`, `m1b.py`, `m1c.py`, `m2_stub.py`, `m2_p4.py`. Run with
`~/Developer/crews/developercrew/.venv/bin/python -I`. Measured on darwin; no transcript content printed.

## M1 leg 2, depth-2 agents never selected: reproduced, smaller than stated

`report(turn="all")` vs the same walk with selection closed under `parentAgentId`:

| session | agent files | selected | depth-2 unselected | printed tokens | with nested | change |
|---|---|---|---|---|---|---|
| ffe2a3517ecc | 645 | 631 | 13 | 4,065,427,066 | 4,120,532,962 | +1.36% |
| 1df6781ddb1a | 531 | 530 | 1 | 9,531,515,718 | 9,547,416,693 | +0.17% |

The 13 files hold 55.1M tokens, as the finding says. The finding's "about 106M (3%)" is not reproduced.

## M1 leg 1, fork replay: reproduced as duplication, not reproduced as a change to `report`

Across all files of ffe2a3517ecc, 94 call ids sit in more than one file; every one touches a fork file
(3 forks), none is in the Lead's file. Per-file total 4,171,321,746 vs globally de-duplicated
4,153,697,615: 17.6M, 0.42% (finding: 10.9M, 0.3%). 1df6781ddb1a: 0 duplicates.
But among the files `report` selects plus the Lead, a global `seen` removes nothing (+0.00%, printed
figure unchanged). The duplicates only matter once nested agents are selected: nested alone +1.36%,
nested with one global `seen` +1.09%. So the finding's fix (b) needs both; the invariant gap today is
leg 2 alone on these sessions.

## Effect on `developer usage --line` for `/Users/jrepp/Developer/databricks` today

One session (the live one), 27 agent files, 0 forks, 0 depth-2. Printed `105,796.7k tokens, $59.14`;
my recomputation equals it to the token; de-duplication, nested selection and both change it by 0.
Neither leg moves this folder's figure. (The session is live, so the figure grows.)

## M2, P4 cannot go red: reproduced

- `mkfifo f.jsonl; python3 -c "from pathlib import Path; print(Path('f.jsonl').is_file())"` prints `False`.
- `scratch/repro/m2_p4.py` models plan steps 1 and 7 and runs P4 as written (FIFO, no writer, exit 0
  under 3.5 s), once with `setitimer` and once with it removed:
  `alarm=1 exit=0 elapsed=0.038s P4_green=True`; `alarm=0 exit=0 elapsed=0.030s P4_green=True`.
  The stated mutation leaves P4 green. Model is a stub of the plan text, not crewkit code (none exists yet).
