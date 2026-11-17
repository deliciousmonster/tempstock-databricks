# crewkit

The shared runtime under the account's crews (developercrew, employmentcrew): model tiers, a choice
between an Anthropic API key and the Claude plan Claude Code is signed in to, knowledge inlined into
each role, a config-driven CrewAI crew builder, and the installer that links a crew's skills into
Claude Code. A private repository of the account, `deliciousmonster/crewkit`, pushed only through its
own `scripts/push.sh`. Product track, local.

- Clone: `~/Developer/crews/crewkit`, read only to the crew unless a brief names a worktree.
- Base: tag `v0.14.1` at `50bc13b` (`main`), read 2026-11-17.
- Tests: `uv run python -m unittest discover -s tests` runs the core and skips CrewAI's;
  `uv run --extra run --python 3.13 python -m unittest discover -s tests` runs all. No CI workflow
  exists in the repository; every leg is local darwin.
- Products: `products/<slug>/`.
- Author: `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`, crewkit's practice
  (its history through 0.13.0), set per command, for every crewkit commit from 2026-11-17
  (coordinator, after `products/crewkit-usage-hook/parity-0.14.2.md` change 1).

## State

`crewkit-plan-langchain`: design round 2 written 2026-11-17 to
`products/crewkit-plan-langchain/plan.md` (round 0 kept at `scratch/plan-r0.md`), answering
`review-design.md` and `framing.md` round 1. One release, 0.15.0, with full tool calling, by the
owner's decisions of 2026-11-17. It also fixes a v0.14.1 defect: a Session pooled after the
`_unread` retry (`plan_llm.py:212`). No code.
