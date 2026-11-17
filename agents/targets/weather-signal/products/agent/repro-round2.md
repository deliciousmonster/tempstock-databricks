# Round 2 reproduction: weather-signal agent

Round number for `reviewRounds`: 2. Skeptic: fresh Reviewer; own prototypes in `scratch/repro2/` (`r2sup.py`, `r2worker.py`, `r2probe.py`, own venv, claude-agent-sdk 0.2.183). Caveat: I read the claim text of M1 and M2 before running (the command was embedded in it); the prototypes were written from the plan text.

## M1: reproduced (measured, darwin)
`r2sup.py`: flock `LOCK_EX|LOCK_NB` on a lock file, `Popen(worker, start_new_session=True)`, wait (plan section Supervisor). Sequence: start supervisor 1 (pid 75487, worker 75619); `kill -9 75487`; start supervisor 2.
- After the kill: worker 75619 alive, PPID 1, own pgid.
- Supervisor 2 took the lock and started worker 75751 (PPID 75630). `ps` showed two live workers, 75619 and 75751.
Cleaned up: both workers and supervisors killed, zero matching processes left.

## M2: reproduced (measured, darwin, prompt-free `get_server_info`, no prompt sent)
`r2probe.py` under `env -i HOME=<fresh mktemp dir> USER LOGNAME PATH TMPDIR`, `setting_sources=[]`, `permission_mode=dontAsk`, fake key `sk-ant-fake-not-a-key` in `options.env`:
```
apikey {"apiKeySource": "ANTHROPIC_API_KEY", "apiProvider": "firstParty", "tokenSource": "none"}   (3 of 3)
plan   {"apiProvider": "firstParty", "tokenSource": "none"}
```
`tokenSource` is `"none"`, not absent. The plan's api rule (`tokenSource`, if present, `== "claude.ai"`) refuses this shape with `token_present`. Read from the plan, not run against crewkit `check()` (not built).
Not run: the real-HOME signed-in shape (the plan records it).
