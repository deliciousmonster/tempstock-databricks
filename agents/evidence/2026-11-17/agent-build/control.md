# Control against the built wheel

`uv build --wheel` gave `weather_signal-0.1.0-py3-none-any.whl`; a fresh venv took `uv export --frozen
--extra agent --group dev` and the wheel with `--no-deps`, so `weather_signal.agent` imported from
site-packages (checked), crewkit 0.16.0 from the tag. Suite against the wheel, unmutated (unit,
contract, process, with the foundation's): `382 passed`. Each mutation was a string patch on the
installed file, the named test files run, then the file restored; the wheel was reinstalled between
runs. Script: `control.py` beside this file. Three runs, merged below (run 2 reran five mutations
whose first form was wrong or whose result line the first parser misread; run 3 the token pair after
the scan gained a clean gateway hour).

| Mutation | Result | Tests turned red |
|---|---|---|
| proposal: None binds downgrade=False | red | test_fill.py::test_budget_cap_keeps_the_five, test_fill.py::test_two_missing_are_incomplete_downgrades, test_proposal.py::test_fill_binds_every_date, test_proposal.py::test_none_is_a_downgrade_naming_missing |
| proposal: action field from the proposal | red | test_proposal.py::test_no_field_is_an_action |
| submit: drop the duplicate check | red | test_submit_tool.py::test_second_submit_for_a_date_refused |
| submit: accept llm_unavailable from the model | red | test_submit_tool.py::test_refuses |
| merge: bind :signal_action | red | test_merge_params.py::test_bound_names |
| merge: llm_route from CREW_LLM_ROUTE | red | test_fallback.py::test_a_plain_token_goes_direct, test_fallback.py::test_b_not_relayed_goes_direct |
| options: cwd is the repo | red | test_options.py::test_isolation_fields |
| options: drop the hook | red | test_options.py::test_hook_blocks_on_failure |
| hook: allow by prefix mcp__ | red | test_hook.py::test_denied |
| runlog: keep the last line per run_id | red | test_run_log.py::test_first_full_line_wins_and_inserts_once |
| runlog: outermost frame, not innermost | red | test_run_log.py::test_dump_is_deadline_killed_with_innermost_main_frame, test_run_log.py::test_innermost_ignores_other_threads |
| tracing: join the upload with no timeout | red | (hung past 900 s) |
| tracing: bare `databricks` URI | red | test_tracing_optional.py::test_trace_id_not_span_id_on_success, test_tracing_optional.py::test_uri_is_the_profile |
| plist: AbandonProcessGroup true | red | test_launchd_plist.py::test_schedule_and_program |
| plist: service claude_subscription | red | test_launchd_plist.py::test_environment_exactly_six |
| plist: DATABRICKS_CONFIG_PROFILE set | red | test_launchd_plist.py::test_environment_exactly_six |
| scorers: no_contradiction first sentence only | red | test_scorers.py::test_no_contradiction |
| scorers: <= at the 6 h boundary | red | test_scorers.py::test_expected_fault |
| bar: round 4 rule (rerun passes on its own fixtures) | red | test_bar.py::test_rerun_with_one_misleading_fails |
| bar: rerun_whole for X = 2 | red | test_bar.py::test_rerun_with_one_misleading_fails |
| budget: gateway turn fixed at the cap | red | test_budget.py::test_case_table, test_budget.py::test_floor_boundary, test_budget.py::test_none_past_the_floor, test_budget.py::test_sweep_never_past_soft_end |
| budget: omit pre | red | test_budget.py::test_case_table, test_budget.py::test_floor_boundary, test_budget.py::test_none_past_the_floor, test_budget.py::test_sweep_never_past_soft_end |
| budget: drop the 30 s floor | red | test_budget.py::test_floor_boundary, test_budget.py::test_none_past_the_floor |
| route: fall back on plain Unavailable | red | test_fallback.py::test_e_initialize_hang_holds, test_route.py::test_everything_else_holds |
| route: fall back on a turn-bound expiry | red | test_fallback.py::test_d_retry_schedule_bound_then_close |
| route: round 5 status list (503, nothing submitted, goes direct) | red | test_fallback.py::test_c_503_after_the_prompt_stays |
| route: go direct on Refused | red | test_refusal_writes_run.py::test_bearer_refused |
| route: bare ClaudeSDKClient, no crewkit connect | red | test_refusal_writes_run.py::test_bearer_refused, test_turn_bound.py::test_bound_then_closed |
| route: catch only ProcessError | stays green | 2 passed in 10.89s |
| route: catch only CLIConnectionError | red | test_child_killed.py::test_killed_child |
| deadline: exit=False | red | test_deadline.py::test_fires_and_next_run_records_it |
| deadline: end with sys.exit and the timer armed | red | test_deadline.py::test_clean_hour_exits_past_stuck_threads |
| deadline: cancel and return | red | test_deadline.py::test_clean_hour_exits_past_stuck_threads |
| worker: started line after arming | red | test_deadline.py::test_unwritable_deadline_dir_reads_nothing |
| launch gate: dropped | red | test_launch_gate.py::test_refused_off_label |
| launch gate: --as-of writes runs.jsonl | red | test_launch_gate.py::test_as_of_runs_off_label_and_skips_late_check |
| launch gate: late start under --as-of | red | test_launch_gate.py::test_as_of_runs_off_label_and_skips_late_check |
| env window: drop the thread-name log line | red | test_env_window_thread.py::test_window_seen_by_a_thread |
| env window: Connect without .profile(p) | red | test_env_window_thread.py::test_connect_builder_gets_the_profile |
| token: repr(err) into error | stays green | 1 passed in 46.27s |
| token: log the child env at DEBUG | red | test_token_scan.py::test_four_hours_leak_nothing |
| tracing: span id in place of the trace id (UI M4) | red | test_trace_id.py::test_run_row_trace_id_resolves, test_tracing_optional.py::test_trace_id_not_span_id_on_success, test_tracing_optional.py::test_upload_raising_or_hanging_returns |
| merge source: `signal_action` and `action` from the in-memory value (`'buy'`) in place of `s.action` | red | test_merge_source.py::test_signal_action_comes_from_gold (live Delta on dev, `.venv-connect`, the source tree patched and restored) |

`test_token_scan` is `test_five_hours_leak_nothing` now; its rename came after run 3.

## What stays green, and why

- *route: catch only ProcessError.* Both child-killed legs record `ProcessError: Command failed with
  exit code -9` (measured); the SDK reports a child killed before the query as `ProcessError` too,
  so no leg reaches the `CLIConnectionError` branch. The catch stays because the SDK can raise it on
  a closed transport; no fake here produces that.
- *token: `repr(err)` with its cause into `error`.* No exception the worker sees carries the token:
  crewkit's `databricks_gateway` keeps it out of every exception, log line and argv by design, and
  its own tests hold that. The agent-side scan can't go red on a leak that can't reach it.

## Not applied here

- *runlog: write the outcome line before the MERGE*: the order lives in `hour.py`, which no unit
  test reaches; `test_run_log` covers the reconciliation it feeds.
- *fake drops `hook_on_failure_supported`*, *sdk frames: read `apiKeySource` as a gate*: one is a
  harness mutation, the other crewkit's code.
- *`test_launchd_job`, `test_isolation_live`, `test_route_live`, `test_hour_end_to_end`,
  `test_agent_runs_table`*: run once green (or, for the CHECK legs, red as expected), not under
  mutation; each mutation would cost a launchd cycle or a Claude turn.
