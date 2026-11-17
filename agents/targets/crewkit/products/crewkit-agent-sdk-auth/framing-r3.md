---
slug: crewkit-agent-sdk-auth
target: crewkit
task: framing_review
round: 3
reviewed: 2026-11-17
plan: products/crewkit-agent-sdk-auth/plan.md, round 6 (70,642 bytes)
previous: framing-r2.md (Verdict: revise, changes 1 to 4, K1 to K4)
base: crewkit 50bc13b (tag v0.14.1), read-only: src/crewkit/llm.py, tests/test_crewkit.py, README.md via git show and git grep
reviewer: maintainer proxy, Claude Opus 5.5; the plan's author is also Claude, same model family; no second opinion ran (nothing outbound)
scope: the owner's, decisions.md 2026-11-17 ("Round 6, then build"): confirm only that framing r2's changes close in round 6, and check CREW_LLM_ROUTE against llm.backend() at 50bc13b; no new scope
---

# Framing review, round 3: crewkit-agent-sdk-auth

All four r2 changes close in round 6, and the route split doesn't touch anything `llm.backend()`
reads at `50bc13b`. Nothing here was run; every line below is a reading of the plan or of crewkit at
that commit. No `check.json` exists in the folder, so `designVerdict` was not set.

## r2 changes in round 6

| # | r2 change | State | Plan line |
|---|---|---|---|
| 1 | Weigh `gateway` as a route beside an unchanged `CREW_LLM_BACKEND` against a fourth value, with the two-domain clause and the API-key-mode service; `Verdict.route` beside `Verdict.backend` (K1) | closed, split chosen by the owner ("Separate route setting") | 58 to 61; `Route` and `Verdict.route` 217, 222; step 1 route rules 273 to 285; Alternatives entry with the two-domain clause and the fifth-value clause 449 to 456; `test_resolve_route` 589 pins `llm.BACKENDS` at three values and `llm.backend()` unchanged with the route set |
| 2 | Databricks names; preflight in its own module (K2) | closed | 70 to 73: `crewkit[databricks]`, `CREW_DATABRICKS_PROFILE`, `CREW_DATABRICKS_SERVICE`, `DatabricksGatewayUnavailable`, `databricks_gateway_*`, `crewkit.databricks_gateway`; 250 (module header), 298 to 300 |
| 3 | `api_client` weighed on the redaction clause; endpoint and `relayed` undocumented with dated fixtures; pin or justify the SDK floor (K3) | closed | Alternatives 471 to 480 (headers reach log text and an error only under `DATABRICKS_DEBUG_HEADERS`, 300 s GET retries; rejected); 188 to 193 and fixtures under `tests/fixtures/databricks/2026-11-17/`; `databricks-sdk==0.167.0` pinned in front matter 13, with the two dependents' ranges read from PyPI (706) |
| 4 | README gateway paragraph: `plan` scope, the note, `ug claude` as the documented client; fix "one of two credentials" (K4) | closed | 644 to 655 ("your own use on your own machine, under the note above"; "Databricks documents this mode for `ug claude` run by a developer"); 634 is true again with two backends; "does not do" 524 to 530 |

The K3 reading of databricks-sdk 0.167.0 is the plan's (round 6 probe table, 210), not repeated here.

## `CREW_LLM_ROUTE` against `llm.backend()` at `50bc13b`

`llm.backend()` reads `CREW_LLM_BACKEND` (`llm.py` line 13 at `50bc13b`) and `ANTHROPIC_API_KEY`
(line 18), exits on anything outside `BACKENDS = ("auto", "api", "plan")` (lines 9, 14 to 15), and
nothing else. `git grep CREW_LLM_ROUTE 50bc13b` finds no hit in source, tests or README, so the new
name collides with nothing. Round 6 leaves `BACKENDS` and `backend()` as they are (282 to 283), so a
crew that sets `CREW_LLM_ROUTE` and builds a CrewAI agent through `llm()` gets the same answer as
before, and `test_resolve_route` asserts that. The `CREW_LLM_` prefix could suggest the route applies
to `llm()` as well; the README's last sentence (655) and "does not do" (531 to 534) say it doesn't.
The existing test at `tests/test_crewkit.py:49` (`CREW_LLM_BACKEND=cloud` exits) keeps passing
unchanged, and round 5's `gateway` value now refuses on both paths, which `test_resolve_route` pins.

Round 6 refuses `api` on `databricks-gateway` as `route_not_built:api` (276 to 280). That matches the
owner's "valid only with plan or api" in its domain and builds only `plan`, and it is the move path
the weather-signal plan names; nothing in it contradicts crewkit or Databricks practice.

Verdict: sound
