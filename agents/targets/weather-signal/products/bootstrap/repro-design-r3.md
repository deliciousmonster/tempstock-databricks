---
slug: bootstrap
target: weather-signal
task: reproduce_must_fix
round: 3
reproduced_against: review-design-r3.md candidates N1, N2, N3, plan.md (round 3, 824 lines); source `.worktrees/agent` a30b69f, read only
skeptic: fresh Reviewer; commands run before reading the review's reasoning
---

# bootstrap design review, round 3: reproduction

Measured on darwin on 2026-11-18, profile `weather-signal`. Databricks: two `SHOW GRANTS` statements only. Source and plan: read, not run. Nothing written, committed or sent.

| Item | Verdict |
|---|---|
| N1 | reproduced (measured, plus plan read); the plan's wording does not handle it |
| N2 | reproduced (read from source, not run); the plan's wording does not handle it |
| N3 | reproduced as a literal reading of the plan (read; dev has no champion to measure); the plan half-handles it |

## N1: reproduced

`databricks api post /api/2.0/sql/statements --profile weather-signal` with `SHOW GRANTS ON VIEW workspace.dev_gold.v_ui_calls` and `...v_ui_backtest` (SUCCEEDED). Columns `Principal, ActionType, ObjectType, ObjectKey`. Each view returns three rows:

- `3d1e2e09-...` `SELECT` `TABLE` `workspace.dev_gold.v_ui_calls` (the App, direct; the same on `v_ui_backtest` with its own key);
- `1d4f74a4-...` `SELECT` `SCHEMA` `workspace.dev_gold` (inherited);
- `1b895fd1-...` `SELECT` `SCHEMA` `workspace.dev_gold` (inherited).

The review's command returned the same; the review named one inherited row, the output has two (the second principal is the other one). Plan, "Setup without writes" (`plan.md:347`): "the grants on each object equal the expected set: `setup.grants(n)` plus the App principal's `SELECT` on each `v_ui_*` view". `grep -n -i "inherit\|ObjectKey\|direct" plan.md` finds no instruction to filter by object; its only "direct" hits are the bundle engine. `setup.grants` returns `list[str]` of statements (`setup.py:115`), so the expected set is built from what setup grants, and a view's expected set has no schema row. Equality as written fails on every view. Line 2 and the baseline ("`SHOW GRANTS` on each ... view, per role", `plan.md:572`) have the same gap, but there both sides are read the same way, so they hold; only `done` compares to a constructed set.

Plan handles it: no.

## N2: reproduced

`hour.py` at a30b69f: `_write` returns 0 before `store.merge` when `h.args.dry_run` (line 162); `_end` returns 0 before `store.insert_run` when `h.args.dry_run` (line 226); `names_for` refuses a non-dry `--as-of` run unless the prefix is `dev_` (line 74). A grep for `recommendations` in `agent/src` and `ui/src` shows the writers are `agent/merge.py` and `agent/store.py`, reached only through `_write`; no setup or phase path inserts rows. Plan phase 13 (`plan.md:319-322`): on `accept` and `scratch`, "runs one `agent run --dry-run`" and nothing else; line 6 (`plan.md:598`): "`gold.signal`, `recommendations` and `agent_runs` have at least one row each", with no target split. Only line 8 and the mutation table mention targets, and not for line 6. So line 6 fails on `scratch` and `accept` for two of its three tables; `gold.signal` is filled by phase 12.

Plan handles it: no.

## N3: reproduced, partly handled by the plan

- Line 4 (`plan.md:592`): "The champion's tags equal the baseline's." The baseline's Champion entry (`plan.md:577`): "the tags, `TRAIN_AS_OF`, ...". Neither names tags.
- Train step 5 (`plan.md:432-434`) tags `params`, `train_as_of`, `fit` and "the git commit".
- The baseline is committed by the Lead after dev is trained (`plan.md:583-584`), and a copy clones that HEAD (`plan.md:633-634`) and trains at its own commit. Dev's training commit therefore cannot equal a copy's. A literal line 4 fails on every copy. Read, not run: dev has no champion version yet (review r3 measured `dev_gold.cdw_signal` empty), so no tag set exists to print.
- Handled in part: phase 11's done (`plan.md:309-311`) names three tags, `params`, `train_as_of`, `fit`, and the failure table (`plan.md:475`) says "champion tags equal the fit". Those two are train's own checks, not verify's line 4. Step 3 (`plan.md:427`) "compare with the current `@champion`'s tags" is unqualified; read literally it includes the commit and every new commit registers a new version, which also contradicts "Equal: exit 0, nothing written".

Plan handles it: only for phase 11; not for line 4, the baseline or step 3.

## Notes for the Engineer

- N1's fix (compare rows whose `ObjectKey` is the object) holds with the measured columns; filtering on `ObjectType = TABLE` and the object's own key is enough for a view.
- Should-fix 5 in the review (a reader principal's extra `SELECT`) compounds N1: both need a direct-rows read of the object's key.
