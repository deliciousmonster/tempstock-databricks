# Repro round 4 (reproduce_must_fix, plan.md vs review-design-r4.md)

Skeptic: fresh developer-reviewer, did not write the findings. Round number for `reviewRounds`: 4. Scratch: `scratch/repro4/`. Darwin 27.2 arm64, Python 3.14.5 for k1/k2/bar4, Python 3.12 venv for the SDK run. Prototypes written from the plan text only; the review's scripts were not run. 0 Haiku calls, nothing outbound, no commits. Only PIDs I started were signalled (one leftover fake CLI, pid 20842, killed by pid).

## must_fix 1: REPRODUCED (darwin, measured)
`python3 scratch/repro4/k1.py` (plan's supervisor shape: `start_new_session` worker, kqueue `NOTE_EXIT`, `killpg` before reap).
- worker with no child: `ps` shows the group leader in state `Z`; `os.killpg(pid, SIGKILL)` raises `PermissionError [Errno 1]`, which the plan's `ProcessLookupError`-only handler does not catch; after `p.wait()` the same call raises `ProcessLookupError`.
- worker with a live second member (`sleep 20`): `killpg ok`.
Linux: not run; expected to succeed on a zombie-only group (read, not measured).

## must_fix 2: REPRODUCED (linux, measured in Docker)
Docker answered (`docker info` server 29.9.3). Image: `python:3.12-slim` (pulled; the pull took longer than the 20 s first try), one run, under 2 minutes.
`docker run --rm -v scratch/repro4:/w python:3.12-slim python /w/w1.py`:
- `os.waitid(P_PID, pid, WEXITED|WNOWAIT)` on a sleeping child, in a thread: still blocked at 5.0 s ("waitid returned? False"); the call has no timeout parameter.
- `WEXITED|WNOWAIT|WNOHANG` polled every 0.1 s: returned None 30 times and the loop was bounded at 3.1 s.
- `w2.py`: `os.pidfd_open` plus `select` with a 2 s timeout timed out at 2.0 s. Both fixes work.
(The ChildProcessError traceback in the first output is my own `p.wait()` reaping the child under the blocked thread; it is not part of the claim.)
Second half, darwin, measured: `python3 scratch/repro4/k2.py`: `NOTE_EXIT` registered on a worker that had already exited returned an entry with flags `0x4011` (`EV_ERROR` set), `data=3` (ESRCH), and no exit notice. The plan names no handling.

## must_fix 3: REPRODUCED (computed)
`python3 scratch/repro4/bar4.py`; 12 fixtures of 21 rows (252), per-fixture pass q=(1-p)^21, rerun once, stage passes if every rerun passes: P=(q+(1-q)q)^12.

| per-row error | bar as stated | with the rerun rule |
|---|---|---|
| 0.3% | 0.469 | 0.956 |
| 1% | 0.079 | 0.642 |
| 2% | 0.006 | 0.217 |

At 1% the stage passes with probability 0.64, against 0.08 for the all-rows gate. The plan's text says "about 0.08 to 0.14" for the gate and "a failure is read, not retried away"; the rerun rule retries it away. Cross-check: q^12 equals (1-p)^252 in every row.

## For the Lead (not a finding)
`scratch/repro4/parent.py` with the real `claude-agent-sdk` 0.2.183 (uv venv in scratch), `cli_path` set to `fakecli.py`, `ClaudeSDKClient.connect()` succeeded, then `signal.alarm(3)` and a blocking `socket.recv` on a socketpair with no timeout.
- The default SIGALRM action ended the Python process: shell rc 142 (signal 14), in a C call, with the event loop frozen. Measured on darwin.
- EOF-exiting fake CLI: saw stdin EOF 3.03 s after its init reply (the alarm was set right after connect, so that is the parent's death) and exited 7 ms later.
- EOF-deaf fake CLI: saw EOF the same way and then kept running; still alive when I looked 2.5 s later, until I killed pid 20842. The SDK gives the child its own stdin pipe and the parent's group, so the plan's group kill is what reaches a deaf child.
- Not measured: the real CLI (only a fake; its EOF behaviour is the plan's own measured 4 s idle / up to 31 s mid-turn), and launchd.
