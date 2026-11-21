# TASK-044 delivery harness, merged 5e32124

- Rendered: six agents in .claude/agents/, skills /check, /deploy, /demo in .claude/skills/, from crew/ via crew/render.py (crewkit v0.16.2 library).
- Check: tests/unit/test_claude_harness.py, 9 tests; fails on stale or edited render, and when .claude/worktrees/ is not ignored.
- Lead rerun on rebase: 1548 passed, gates pass.
- Open: /deploy and /demo not run against dev; fresh-clone exit test not run; staleness test skipped in CI (no agent extra).
