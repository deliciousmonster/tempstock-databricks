# agent-hardening r4: the three should-fix items from break r3

Branch agent-hardening-r4 from main 19c6391. Changed: refused.py, hour.py (one call), test_replay_refused.py.

- S1 (row lost during a replay). The hour's move aside (`refused.append`) and the replay's read and
  rewrite take one flock on `runs-refused.lock`. The inserts run outside the lock, so an hour never
  waits on Spark, only on two short file operations. At the rewrite the replay reads the file again
  and carries over every line appended after its first read. If the file is not an extension of the
  first read (a second replay rewrote it), the replay raises and changes nothing; the rows it
  inserted are found present by the next replay.
- S2 (duplicate run_id). Rows are keyed by run_id, first occurrence wins, and each run_id is tried and
  counted once.
- S3 (bad or torn line). A line that is not JSON, not an object, or has no string run_id goes verbatim
  to `runs-refused.bad`, and the replay goes on. `refused.append` writes a newline first when the
  file ends in a torn line, so the hour's row never fuses with the fragment.

Not fixed: two replays at once still fail the second one (it raises rather than loses). The lock is
advisory, so a person editing the file by hand during a replay is not covered.

| file | what |
|---|---|
| fails-on-base.txt | the 5 new tests on main: 5 failed |
| controls.txt | each part reverted alone: exactly its test fails |
| suite.txt | full suite, run once |
| gates.txt | gates --base main |
