---
slug: agent
target: weather-signal
task: framing_review
round: 3
reviewed: 2026-11-17
plan: products/agent/plan.md, round 6 (116,664 bytes)
previous: framing-r2.md (Verdict: revise, changes 1 to 4; G4 recommended, not required)
reviewer: maintainer proxy, Claude Opus 5.5; the plan's author is also Claude, same model family; no second opinion ran (nothing outbound)
scope: the owner's, decisions.md 2026-11-17 ("Round 6, then build"): confirm only that framing r2's changes close in round 6, and judge the declined G4 on its stated reason; no new scope
---

# Framing review, round 3: weather-signal agent

All four r2 changes close in round 6. The decline of G4 stands, though not on the reason the plan
gives: both clauses of that reason are wrong as written. Nothing was run that calls Claude or
Databricks; MLflow 3.18.0's source was read from `scratch/review2/.venv`. No `check.json` exists in
the folder, so `designVerdict` was not set.

## r2 changes in round 6

| # | r2 change | State | Plan line |
|---|---|---|---|
| 1 | Per-surface identity table; `MODIFY` on `gold.agent_runs` in "What changes"; keyring sentence corrected for M2M; the pair pinned in `test_launchd_plist` (G1) | closed | "Identity, per surface" 303 to 334; change 14 1055 to 1061; M2M sentence 604 to 606; plist 581 to 585 and `test_launchd_plist` 942; `test_agent_identity` 963 |
| 2 | Agent-only provider service with the soak joined on it, or a `user_agent` join after a probe; tests and eval kept off the soak's match (G2) | closed | service created and kept 254 to 259; soak join 526 to 533 and 995; tests and eval on `claude_subscription` 977 to 978; `user_agent` measured as naming no caller 844 to 849 |
| 3 | Relayed mode documented for `ug claude`, this use measured not documented, under "does not do" and Risks; move path a principal-run job on an API-key service, naming the crewkit change (G3) | closed | "does not do" 885 to 893; Risks change 9 1039 to 1042; design note 1011 to 1012; move path 855 to 860, matching crewkit's `route_not_built:api` (crewkit plan 276 to 280) |
| 4 | `account` documented in the TypeScript reference, `apiProvider` undocumented (round 1 change 1) | closed | 873 to 877, now the same sentence as crewkit's |

The G1 identity follows the owner's later ruling ("Try a second principal, fall back to one"): a
second principal, `weather-signal-agent`, where r2 named the foundation's `${var.runner}`. It holds
less than the runner (no `MODIFY` on `gold.signal` or the guard tables, 318 to 321), so the departure
from r2's wording narrows the grant and is in line with Databricks practice.

On G2, the separation is by configuration: the agent's service and `claude_subscription` are both
called with the owner's token (315), so a Unity Catalog grant on the service can't keep the owner's
own sessions off it. The plan says only that nothing else is configured to use it (529 to 533). That
is enough for the soak's join; it is noted, not required.

## G4, declined

The plan's reason (item map, 1167): "the run's span carries `agent_version` and `prompt_sha`, which
the eval reads; a logged model adds a registry step for one local process."

- The span doesn't carry them. "Tracing" tags `hourly_run` with `as_of`, `run_id`, `backend` and
  `cli_version` (622); `agent_version` and `prompt_sha` are `agent_runs` columns (739), joinable to a
  trace through `trace_id`.
- `set_active_model` takes no registry step. At MLflow 3.18.0, `_set_active_model`
  (`mlflow/tracking/fluent.py`) searches the experiment's logged models by name and, finding none,
  calls `create_external_model`: an experiment entity, not the Model Registry or Unity Catalog. Its
  real cost is that search and create, a tracking-server round trip at each worker start, which can
  fail where the span itself would not.

The decline still holds on what the plan does carry: each `agent_runs` row holds `agent_version`,
`prompt_sha` and `trace_id`, so a version can be put on any trace by a Delta join, and G4 was never
required. Before build, the Lead should make 1167 true, either by adding `agent_version` and
`prompt_sha` to the span's tags at 622 or by restating the reason as the row join and the per-start
round trip. That is a text correction, not a re-review.

Verdict: sound
