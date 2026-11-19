"""Control for lane 3 (bootstrap): each mutation undoes one rule; the named tests must fail.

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
MUTATIONS = [
    # (layer, file, old, new, tests)
    ("unit", "src/weather_signal/bootstrap/plan.py",
     "p.action in DESTRUCTIVE and p.type not in SAFE_TYPES", "False",
     [B + "test_plan_parse.py", B + "test_phases.py::test_a_denied_plan_entry_deploys_nothing"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     'r = ctx.run([*argv, "--profile", ctx.scope.profile], stdin=value)',
     'r = ctx.run([*argv, value, "--profile", ctx.scope.profile])',
     [B + "test_phases.py::test_the_key_goes_over_stdin_never_argv"]),
    ("unit", "src/weather_signal/bootstrap/phases.py",
     'if p.kind == "checked" and p.name not in SELF_DONE and p.done(ctx) is not State.DONE:',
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
     [B + "test_preflight.py::test_no_archive_and_no_no_seed_refuses_before_any_fetch"]),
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
