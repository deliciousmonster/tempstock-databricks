# deadline-flake

`test_group_leader_takes_a_sigterm_deaf_child_with_it` failed under load for two reasons, both in the
test. deadline.py is unchanged.

- The 6 s deadline raced the fake CLI's spawn. Under load the spawn landed 4.2 to 6.3 s after start
  (probe-deadline6.jsonl, probe-deadline20.jsonl), so the dump sometimes killed the worker before any
  child existed: `StopIteration` at the `next(...)` for the spawn line.
- When the dump hangs (deadline.py's own comment says this was measured), the backstop SIGKILLs the
  worker at deadline + `BACKSTOP_S`: rc -9 at 21.6 s. The test asserted rc == 1. This is the r3 and
  agent-timing failure (`assert -9 == 1`, elapsed 21.57 s).

The group kill itself held: once the worker was gone, the child died in 0.06 to 0.36 s in all 18 probe
runs (load average 41 to 86). The fixed 3 s window was never the cause.

Fix (test only): deadline 20 s, rc 1 or rc -9 at or past deadline + `BACKSTOP_S`, and a poll on the
child's exit with a 30 s ceiling.

| file | what |
|---|---|
| before-main.txt | main's test, 10 runs beside `load.sh 10`: 8/10, one StopIteration, one -9 |
| after-fix.txt | fixed test, same load: 10/10 |
| control.txt | watchdog `os.killpg` removed: fixed test fails (child still alive at 30 s) |
| probe-*.jsonl | spawn time, rc, child-exit latency per run |
| suite.txt, gates.txt | full suite and gates --base main |

Load averages reached 50 to 100, not 10 to 25: ten busy processes on 10 cores on top of peer lanes. The
-9 path did not occur in the 10 runs after the fix, so its acceptance is shown by the base failure, not
exercised on the branch. Cost: this test now takes about 21 s instead of 7 s.
