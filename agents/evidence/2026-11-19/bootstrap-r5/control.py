"""Control for lane 3 (bootstrap), round 5: each mutation undoes one rule; the named tests must fail.

Usage: python control.py <worktree> <scratch>. Copies the worktree per mutation (no .venv, dist),
applies one text replacement, runs the named tests with the copy's src first on sys.path, and
records pass/fail. Exit 0 when every mutation fails its tests and the unmutated copy passes.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

WT, SCRATCH = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
PY = WT / ".venv/bin/python"
B = "tests/unit/bootstrap/"
C = "tests/unit/test_catchup.py"
G = "tests/unit/bootstrap/test_genie.py"
R = "tests/unit/bootstrap/test_r5_live_findings.py"
MUTATIONS = [
    # (layer, file, old, new, tests)
    ("unit", "src/weather_signal/bootstrap/command.py",
     'tracking_uri=f"databricks://{profile}", registry_uri=f"databricks-uc://{profile}"', "",
     [R + "::test_the_champion_probe_addresses_unity_catalog_on_the_profile"]),
    ("unit", "src/weather_signal/bootstrap/preflight.py", "        if ctx.needs_connect:\n            raise Stop(2, CONNECT)",
     "        if False:\n            raise Stop(2, CONNECT)",
     [R + "::test_a_run_without_databricks_connect_stops_at_preflight_naming_the_venv"]),
    ("unit", "src/weather_signal/bootstrap/genie.py", "    while not found(ctx):", "    while False:",
     [R + "::test_a_new_space_that_lists_a_few_seconds_late_is_waited_for"]),
    ("unit", "src/weather_signal/bootstrap/genie.py", "        if waited >= LIST_WAIT_S:", "        if False:",
     [R + "::test_a_space_that_never_lists_stops_after_a_bounded_wait"]),
    ("unit", "src/weather_signal/bootstrap/cli.py", "parts = [\"\\n\".join(errors)] if errors else []", "parts = []",
     [B + "test_cli_errors.py::test_a_stop_keeps_the_error_line_that_scrolled_above_the_progress_lines"]),
    ("unit", "src/weather_signal/bootstrap/cli.py", 'for name, text in (("stderr", self.err), ("stdout", self.out)):',
     'for name, text in (("stdout", self.err or self.out),):',
     [B + "test_cli_errors.py::test_a_stop_keeps_the_error_line_that_scrolled_above_the_progress_lines"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     'Phase("genie", "checked", lambda ctx: _is(bool(genie.found(ctx))), genie.create),',
     'Phase("genie", "checked", lambda ctx: State.DONE, genie.create),',
     [G + "::test_a_workspace_without_the_space_gets_one_over_the_app_views"]),
    ("unit", "src/weather_signal/bootstrap/genie.py", 'if s.get("title") == title(ctx)]', "]",
     [G + "::test_destroy_trashes_the_scratch_space_it_made"]),
    ("unit", "src/weather_signal/bootstrap/genie.py", '.replace("${catalog}.${app_schema}", app_schema)', "",
     [G + "::test_space_json_renders_into_any_scope", G + "::test_a_workspace_without_the_space_gets_one_over_the_app_views"]),
    ("unit", "src/weather_signal/bootstrap/genie.py", 'raise Stop(1, f"genie create-space failed', 'print(f"genie create-space failed',
     [G + "::test_a_refused_create_names_the_cli_error"]),
    ("unit", "src/weather_signal/bootstrap/destroy.py", 'trash-space", space,', 'trash-space", "none",',
     [G + "::test_destroy_trashes_the_scratch_space_it_made"]),
    ("config", "resources/ui.yml", "  jobs:\n", "  genie_spaces:\n    g: {title: x}\n  jobs:\n",
     ["tests/unit/test_bundle_schema.py::test_the_bundle_declares_no_genie_space"]),
    ("unit", "src/weather_signal/bootstrap/plan.py",
     "p.action in DESTRUCTIVE and p.type not in SAFE_TYPES", "False",
     [B + "test_plan_parse.py", B + "test_phases.py::test_a_denied_plan_entry_deploys_nothing"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     'r = ctx.run([*argv, "--profile", ctx.scope.profile], stdin=value)',
     'r = ctx.run([*argv, value, "--profile", ctx.scope.profile])',
     [B + "test_phases.py::test_the_key_goes_over_stdin_never_argv"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     'if p.kind == "checked" and p.done(ctx) is not State.DONE:',
     "if False:",
     [B + "test_phases.py::test_a_bundle_still_changing_after_deploy_is_exit_1"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     "raise Unknown(\"snapshot.json presence did not answer\")", "pass",
     [B + "test_phases.py::test_an_unknown_snapshot_presence_stops"]),
    ("unit", "src/weather_signal/bootstrap/baseline.py",
     'if any(n == "path" for n, _ in cols):', "if False:",
     [B + "test_baseline.py::test_a_path_outside_the_volume_fails_the_compare_naming_the_table"]),
    ("unit", "src/weather_signal/bootstrap/destroy.py",
     'if target != "scratch" or not SCRATCH_PREFIX.fullmatch(prefix or ""):', "if False:",
     [B + "test_destroy_scope.py"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", "elif size != e.size:", "elif False:",
     [B + "test_seed.py::test_a_file_at_another_size_is_exit_1_with_the_remove_line"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", "if t not in tickers:", "if False:",
     [B + "test_seed.py::test_price_envelopes_of_tickers_outside_config_are_left_out"]),
    ("unit", "src/weather_signal/bootstrap/preflight.py", "if OLD_COMMIT in r.out:", "if False:",
     [B + "test_preflight.py::test_dev_state_recording_the_old_commit_is_exit_2"]),
    ("unit", "src/weather_signal/bootstrap/scope.py", 'TARGETS = ("dev", "scratch")',
     'TARGETS = ("dev", "scratch", "prod", "accept")', [B + "test_scope.py"]),
    ("unit", "src/weather_signal/train.py",
     "if all(have.get(k) == want[k] for k in COMPARED):", "if False:",
     ["tests/unit/test_train.py::test_an_equal_champion_is_left_alone"]),
    ("unit", "src/weather_signal/train.py",
     "if reg.predict(name, version, values) != actions(built, values):", "if False:",
     ["tests/unit/test_train.py::test_a_pyfunc_that_disagrees_with_its_tags_gets_no_alias"]),
    # Round 2: review r1, the rename, the data split, normals and the partial seed.
    ("unit", "src/weather_signal/bootstrap/cli.py", '"doesn\'t exist", ', "",
     [B + "test_preflight.py::test_doesnt_exist_is_the_cli_wording_of_absent"]),
    ("unit", "src/weather_signal/bootstrap/preflight.py", "raise Stop(2, NO_SEED)", "pass",
     [B + "test_preflight.py::test_no_data_folder_refuses_before_any_fetch"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", "skipped[t] += 1", "pass",
     [B + "test_seed.py::test_price_envelopes_of_tickers_outside_config_are_left_out"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", "absent.append(e.path)", "raise Stop(2, e.path)",
     [B + "test_seed.py::test_a_partial_archive_loads_what_is_there_and_says_what_is_not"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", "a <= spans[-1][1] + timedelta(days=1)", "False",
     [B + "test_seed.py::test_coverage_merges_slots_into_spans_per_source"]),
    ("unit", "src/weather_signal/train.py", "days[len(days) // 2]", "days[-1]",
     ["tests/unit/test_train.py::test_the_split_is_the_middle_session_with_both_a_close_and_an_index"]),
    ("unit", "src/weather_signal/train.py", "{_day(d) for d in px} & {_day(d) for d in wx}",
     "{_day(d) for d in px}",
     ["tests/unit/test_train.py::test_the_split_is_the_middle_session_with_both_a_close_and_an_index"]),
    ("spark", "src/weather_signal/transform.py", '(F.col("complete") | ~F.col("has_half"))',
     'F.lit(True)',
     ["tests/spark/test_signals_views.py::test_normals_without_the_window_come_from_the_training_half_and_agree_with_pandas"]),
    ("unit", "src/weather_signal/setup.py", "{n.schema('app')}.{BACKTEST_VIEW}",
     "{n.schema('signals')}.{BACKTEST_VIEW}",
     ["tests/unit/test_setup_ddl.py::test_setup_creates_the_backtest_view_after_its_table"]),
    ("spark", "src/weather_signal/ui/views.py", 'f"SELECT c.* FROM {app}.v_ui_calls c "',
     'f"SELECT c.* FROM {signals}.v_ui_calls c "', ["tests/spark/test_ui_views.py"]),
    ("config", "resources/catalog.yml", "name: ${var.schema_prefix}daily", "name: ${var.schema_prefix}silver",
     ["tests/unit/test_schema_names.py"]),
    ("config", "databricks.yml", "  warehouse_id:\n", "  warehouse_id:\n    default: 0123456789abcdef\n",
     [B + "test_no_pinned_ids.py"]),
    ("config", "databricks.yml", "  app_prefix:\n", '    default: ""\n  app_prefix:\n',
     [B + "test_no_pinned_ids.py"]),
    ("config", "resources/app.yml",
     '        - {principal: "${resources.apps.ui_app.service_principal_client_id}", privileges: [USE_SCHEMA]}\n',
     "", ["tests/unit/ui/test_app_grants_bundle.py"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "if spent + c.cost > BUDGET:", "if False:",
     [C + "::test_the_plan_stops_at_the_budget_and_skips_a_source_with_nothing_landed"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "return date.fromisoformat(slot[:10]) - timedelta(days=1)",
     "return date.fromisoformat(slot[:10])", [C + "::test_a_slot_ends_where_its_data_does"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "era5 + timedelta(days=1), today - ERA5_LAG",
     "era5 + timedelta(days=1), era5 + timedelta(days=14)",
     [C + "::test_a_seeded_gap_is_fetched_through_now"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "if end is not None and end >= due:", "if True:",
     [C + "::test_a_seeded_gap_is_fetched_through_now"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "for name, is_dir in sorted(vol.list(path), reverse=True):",
     "for name, is_dir in sorted(vol.list(path)):",
     [C + "::test_the_newest_end_is_read_from_the_newest_folder_per_source_and_ticker"]),
    ("unit", "src/weather_signal/ingest/catchup.py", "rep.deferred = len(weather_gap(ends, now.date())) - len(work)",
     "rep.deferred = 0", [C + "::test_a_gap_past_the_budget_is_deferred_not_failed"]),
    ("unit", "src/weather_signal/bootstrap/phases.py", 'ctx.bundle_run("ingest", "--params", "catch_up=true")',
     'ctx.bundle_run("ingest")',
     [B + "test_phases.py::test_the_catch_up_runs_the_ingest_job_after_the_seed_and_before_the_pipeline"]),
    ("unit", "src/weather_signal/bootstrap/seed.py", 'if str(f["path"]).startswith("raw/")', "if True",
     [B + "test_seed.py::test_only_raw_and_the_manifest_are_read"]),
    ("config", "resources/jobs.yml", '--catch-up, "{{job.parameters.catch_up}}"]', '--catch-up, "true"]',
     ["tests/unit/test_bundle_schema.py::test_the_ingest_job_takes_catch_up_as_a_job_parameter_off_by_default"]),
    ("unit", "src/weather_signal/agent/store.py", 'self.signals = names.schema("signals")',
     'self.signals = names.schema("gold")', ["tests/unit/test_schema_names.py"]),
]


def copy(dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(WT, dst, ignore=shutil.ignore_patterns(".venv", "dist", ".git", "__pycache__", "agents"))
    (dst / ".git").write_text((WT / ".git").read_text())  # git ls-files works in the copy


def run(dst: Path, tests: list[str]) -> int:
    env = {"PYTHONPATH": f"{dst / 'src'}:{dst}", "PATH": "/usr/bin:/bin", "HOME": str(Path.home()),
           "JAVA_HOME": os.environ.get("JAVA_HOME", ""), "PYSPARK_PYTHON": str(PY)}
    p = subprocess.run([str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", *tests],
                       cwd=dst, env=env, capture_output=True, text=True, check=False)
    return p.returncode


def main() -> int:
    dst = SCRATCH / "control-copy"
    copy(dst)
    all_tests = sorted({t for *_, ts in MUTATIONS for t in ts})
    base = run(dst, all_tests)
    print(f"unmutated: rc={base} (want 0) over {len(all_tests)} test ids")
    bad = base != 0
    for layer, f, old, new, tests in MUTATIONS:
        copy(dst)
        text = (dst / f).read_text()
        if old not in text:
            print(f"[{layer}] {f}: mutation text not found; control broken")
            bad = True
            continue
        (dst / f).write_text(text.replace(old, new, 1))
        rc = run(dst, tests)
        print(f"[{layer}] {f}: {old.strip()[:60]!r} -> {new.strip()[:30]!r}: rc={rc} (want 1) {' '.join(tests)}")
        bad |= rc == 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
