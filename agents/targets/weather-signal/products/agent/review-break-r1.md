---
slug: agent
task: break_change
round: 1
read_against: ee139d9 (branch agent) vs ui e3cbd47
written: 2026-11-18
---

# agent, break_change round 1

## Ran

- Detached scratch worktree at `ee139d9` (removed after). `uv sync --frozen`, then `uv run --frozen --extra agent pytest tests/unit tests/contract tests/process tests/spark -q`: 736 passed. Measured on darwin.
- Without `--extra agent` the same command gives 667 passed, 4 skipped, and `tests/process/agent` and `tests/contract/agent` are skipped whole by `importorskip` (`tests/process/agent/conftest.py:3`). A reviewer or CI leg that runs the default sync sees a green suite with the deadline, fallback and token-scan tests unrun. Should-fix S5.
- Not run: `tests/integration` (macos-local, needs Databricks), launchd, any LLM call. Read from source only: `store.py` Spark paths (`run_ids_present` list parameter, `insert_run` CASTs).

## Must-fix

### M1. A run with `CREW_LLM_ROUTE` unset is written as `direct_fallback` with no fallback

`src/weather_signal/agent/route.py:142@ee139d9` maps every verdict route other than `databricks-gateway` to `direct_fallback`. The first attempt passes `route=None`, so crewkit reads the environment, and an unset variable resolves to `direct` (`crewkit/agent_sdk.py:88`, crewkit 0.16.0). The row then carries `llm_route = direct_fallback` on every recommendation and `route = direct_fallback` on the run, with `fallback_reason` NULL, though nothing fell back. Both CHECKs accept it. Under the launchd plist the route is pinned, so the hourly job does not reach this; a manual `--as-of` run (the documented dev path) does.

Reproduce (fake `connect` that calls crewkit's real `resolve_route`; no network, no LLM):

```
cd <worktree at ee139d9> && uv sync --frozen --extra agent
env -u CREW_LLM_ROUTE uv run --frozen --extra agent python repro_route.py
```

`repro_route.py` replaces `crewkit.agent_sdk.connect` with a context manager yielding `SimpleNamespace(route=resolve_route("plan", asked_backend=True, route=kw["route"]), backend="plan")`, stubs `route.run_turn`, and prints `route._session(None, "p", 5.0, key_file=None, route=None)`'s `route, fallback_reason`. Output: `direct_fallback None`. The script is `scratch/repro_break_r1_route.py` in this folder. Fix: label `direct_fallback` only when the session was opened with `route="direct"` by the fallback branch, and refuse (or name `none`) a first attempt that resolved to `direct`.

## Not reproduced / no finding

- Recommendation without a signal: the MERGE source is `FROM gold.signal s WHERE as_of, target_date`; an empty source inserts nothing. `merge_sql` refuses any target other than the two names. `bind` supplies no action. No path found.
- Guard repair dropping rows: `spark_catalog.py:136` wraps each CHECK in `coalesce(.., false)`, and `llm_route IS NULL OR ..` is true for a NULL route; `tests/spark/test_repair_llm_route.py` passes at `ee139d9` (it fails at `8e29103`, per the Engineer's control). Confirmed on the real Spark leg.
- Deadline: `faulthandler.dump_traceback_later(1260, exit=True)` armed before Connect, never cancelled, SIGKILL watchdog at +15 s; `tests/process/agent/test_deadline.py` and `test_budget.py` pass. Turn bound `min(cap, 1200-E-pre-75)` read against `budget.py`; no end past 1200 s for the gateway path.
- Secrets: watchdog argv is pid and seconds; the plist carries six names and no token; `error_text` keeps class and first 200 chars; `test_token_scan.py` passes.
- Outcome and route values written by the code (`classify`, `worker`, `runlog._from_started`, `hour.run_hour`) are all within `AGENT_OUTCOMES` and `LLM_ROUTES`; no value outside the CHECKs found.
- Fresh `setup` on empty schemas: `CREATE TABLE IF NOT EXISTS` carries `llm_route` and every `agent_runs` column; `reconcile_plan` adds the CHECKs by ALTER; `test_fresh_setup_creates_with_constraints_by_alter_and_records_id`, `test_agent_runs_*` pass. The Engineer's flag that setup adds no column to an older table is moot on the fresh set: confirmed. On an older table `ALTER ... ADD CONSTRAINT` fails loudly on the missing column; it does not pass silently.

## Should-fix

- S1. `recommendations_eval` is created nowhere (`docs/agent.md:88` says so); `evals/agent/run_eval.py:153` refuses cleanly, so the stage 5 evaluation cannot start until the foundation adds it. No effect on the hour.
- S2. `src/weather_signal/ui/views.py:107@ee139d9` still selects `detail`; the run writer now puts every field in its own column, so `detail` is NULL for every hour and the UI cannot show `fallback_reason`, `error` or `api_error_status`. Read from source, not run.
- S3. `src/weather_signal/agent/route.py:80-81@ee139d9`: a turn that bound or ended in error after every date was submitted is classed `partial`, though every row carries a model rationale. Conservative label, not unsafe; read, not run.
- S4. `src/weather_signal/agent/hour.py:205@ee139d9`: `store.insert_run(r)` in `_reconcile` is not guarded, so one stale row the table rejects ends each later hour as `crashed` before it reads inputs. No such row was produced; read, not run.
- S5. The default `uv sync` skips the agent layers silently (above); name `--extra agent` in the suite command the gates and README use.
- S6. r6 nit 2 (deadline file deleted after the run row and `runs.jsonl` sync) is still open: a kill in that window records `deadline_killed` over a written row on the next run. Read, not run.

## Review checks

`UPSTREAM-PRACTICE.md` is not recorded for this target (own product, no upstream); no check applied.
