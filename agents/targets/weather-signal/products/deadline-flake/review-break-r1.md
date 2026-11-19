# deadline-flake break review r1 (46d8cbe vs main)

Must-fix: 0.

Ran in scratch copy review-df (detached 46d8cbe), 3 test runs total, no load generator (load1 15.9 at start).

1. Defect still caught (measured). Replaced `os.killpg(parent, signal.SIGKILL)` in deadline.py's _WATCHDOG with `pass`:
   test_group_leader_takes_a_sigterm_deaf_child_with_it fails at test_deadline.py:103 `assert False`
   (child alive after the 30 s poll), 1 failed in 50.33 s. Restored with git checkout; unmutated file: all 5 tests in
   test_deadline.py pass, 47.44 s.
2. Accepting -9 does not hide a child leak (read from source, plus the mutation run above). The child-gone assertion
   runs after the rc check on every path, so a -9 worker with a surviving child still fails. harness.run uses
   subprocess.run(timeout=...), which raises TimeoutExpired rather than returning -9, so a harness timeout cannot
   satisfy the -9 branch. The -9 branch is gated on elapsed >= DEADLINE_S + BACKSTOP_S (35 s); elapsed counts from
   process start and the watchdog's limit counts from arm, so a real backstop kill always clears it.
3. Diagnosis consistent with deadline.py (read, not re-measured). The watchdog limit is seconds + BACKSTOP_S from arm;
   at deadline 6 that gives about 21 s, matching the recorded -9 at 21.6 s. On -9 the watchdog breaks out of its loop
   and, as group leader (test uses new_session=True), runs killpg, so the child dying 0.06 to 0.36 s later fits.
   The README's claim that deadline.py is unchanged holds (diff touches only the test and evidence).

Should-fix, minor, not binding:
- An external SIGKILL at 35 s or later (for example an OOM kill) would also pass the rc check. Unlikely and the child
  assertion still holds.
- The 20 s deadline still races a spawn slower than 20 s; spawn was measured at up to 6.3 s, so the margin is about 3x.
- The -9 branch was never exercised on the branch (README says so); it is covered only by the base failure.
- Cost: the test takes about 21 s, and about 50 s on the mutation (30 s poll).
