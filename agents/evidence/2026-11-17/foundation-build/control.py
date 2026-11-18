"""Control against the built wheel: tests import the installed wheel, never `src/`.

Run: python3 control.py <worktree> <venv> <outdir>
Step 0 runs unit, contract and spark against the wheel built from the worktree (green).
Step 1 runs them with no wheel installed (the base has none: every test must fail).
Then each mutation is applied to a copy of the source, built, installed and its named test run.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WT, VENV, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
PY = VENV / "bin" / "python"
LAYERS = ["tests/unit", "tests/contract", "tests/spark"]

MUTATIONS = [
    ("visible-lt-gt", "src/weather_signal/asof.py",
     'df["known_at"], utc=True) <= pd.Timestamp', 'df["known_at"], utc=True) >= pd.Timestamp',
     "tests/unit/test_no_lookahead.py"),
    ("no-freshness-rule", "src/weather_signal/model.py",
     "    reasons = freshness(x)\n", "    reasons = ()\n", "tests/unit/test_signal_model.py"),
    ("landing-key-keeps-credentials", "src/weather_signal/ingest/envelope.py",
     '"params": strip_credentials(params)', '"params": dict(params)',
     "tests/unit/test_landing_key.py"),
    ("put-overwrites", "src/weather_signal/ingest/files.py",
     '"?overwrite=false"', '"?overwrite=true"', "tests/unit/test_files_put.py"),
    ("409-is-unknown", "src/weather_signal/ingest/files.py",
     'return "exists" if status == 409 else "unknown"', 'return "unknown"',
     "tests/unit/test_files_put.py"),
    ("no-retry-429", "src/weather_signal/http.py",
     "return status == 429 or status >= 500", "return status >= 500",
     "tests/unit/test_http_retry.py"),
    ("index-keeps-partial-days", "src/weather_signal/index.py",
     "N_METROS = 50", "N_METROS = 49", "tests/unit/test_index.py"),
    ("skip-pending-act-match", "src/weather_signal/guard/check.py",
     "            _match_pending(cat, name, tid, row.checked_version)\n", "            pass\n",
     "tests/unit/test_guard_repair.py"),
    ("restore-unmatched-closes", "src/weather_signal/guard/repair.py",
     'if act.status != "complete":', "if False:", "tests/unit/test_guard_repair.py"),
    ("drop-liquid-tagging", "src/weather_signal/guard/rules.py",
     '"OPTIMIZE", "LIQUID TAGGING", ', '"OPTIMIZE", ', "tests/unit/test_table_guard.py"),
    ("drop-append-only", "src/weather_signal/setup_ddl.py",
     '    "delta.appendOnly": "true",\n', "", "tests/unit/test_setup_ddl.py"),
    ("sequence-by-plus-fetched", "src/weather_signal/transform.py",
     'return -F.unix_timestamp("fetched_at")', 'return F.unix_timestamp("fetched_at")',
     "tests/spark/test_forecast_first_sighting.py"),
    ("price-bound-15-to-0", "src/weather_signal/transform.py",
     '"INTERVAL 15 MINUTES"', '"INTERVAL 0 MINUTES"', "tests/spark/test_silver_known_at_bounds.py"),
    ("split-guard-50pct", "src/weather_signal/transform.py",
     "SPLIT_GUARD = 0.4", "SPLIT_GUARD = 0.5", "tests/spark/test_silver_transforms.py"),
    ("yahoo-reads-adjclose", "src/weather_signal/ingest/price_bars.py",
     'q["close"]', 'doc["chart"]["result"][0]["indicators"]["adjclose"][0]["adjclose"]',
     "tests/contract/test_price_payloads.py"),
    ("chunk-steady-shape", "src/weather_signal/ingest/backfill.py",
     "validate.era5_chunk(body, start=c.start, end=c.end)", "validate.era5_steady(body)",
     "tests/unit/test_backfill_send.py"),
    ("ignore-landed-keys", "src/weather_signal/ingest/backfill.py",
     'return seen != "absent"', "return False", "tests/unit/test_backfill_send.py"),
    ("unknown-head-is-absent", "src/weather_signal/ingest/backfill.py",
     'return seen != "absent"', 'return seen == "present"', "tests/unit/test_backfill_send.py"),
    ("ledger-file-ignored", "src/weather_signal/ingest/backfill.py",
     "Driver(Ledger.load([], ledger_path), now, sleep)", "Driver(Ledger(), now, sleep)",
     "tests/unit/test_backfill_send.py"),
    ("chunk-steady-null-rule", "src/weather_signal/ingest/validate.py",
     'return Verdict(True, flag="interior_null") if any(None in c for c in cols) else OK',
     'return Verdict(False, "null") if any(None in c for c in cols) else OK',
     "tests/unit/test_backfill_send.py"),
    ("unknown-landing-is-landed", "src/weather_signal/ingest/history.py",
     'if put == "unknown":', "if False:", "tests/unit/test_history_command.py"),
    ("no-yahoo-summary", "src/weather_signal/ingest/history.py",
     "    write_summary(files, n, state, now)\n", "", "tests/unit/test_history_command.py"),
    ("setup-rebaselines-a-drop", "src/weather_signal/setup.py",
     "if row is not None and (not present or cat.table_id(spec.name) != row.table_id):",
     "if False:", "tests/unit/test_setup_ddl.py"),
    ("any-registry-error-holds", "src/weather_signal/jobs.py",
     'if getattr(err, "error_code", None) == MISSING:', "if True:", "tests/unit/test_champion.py"),
    ("av-landed-without-put", "src/weather_signal/ingest/job.py",
     'if put == "unknown":', "if False:", "tests/unit/test_av_landing.py"),
    ("adopt-undropped-stranger", "src/weather_signal/guard/repair.py",
     "if got != row.table_id:", "if False:", "tests/unit/test_guard_repair.py"),
    ("failed-undrop-leaves-name-empty", "src/weather_signal/guard/repair.py",
     "        _put_back(cat, name, moved, live)\n        raise RepairRefused(_no_undrop",
     "        raise RepairRefused(_no_undrop", "tests/unit/test_guard_repair.py"),
    ("hold-view-min-ignores-null", "src/weather_signal/setup.py",
     '"CASE WHEN count(*) = count(post_verified_as_of) THEN min(post_verified_as_of) END "',
     '"min(post_verified_as_of) "', "tests/spark/test_guard_hold_view.py"),
    ("era5-backfill-known-at-fetch", "src/weather_signal/transform.py",
     'F.when(slot.contains(".."), backfill)', "F.when(F.lit(False), backfill)",
     "tests/spark/test_backfill_known_at.py"),
    ("missing-guard-state-raises", "src/weather_signal/guard/check.py",
     "except (Unreadable, NotFound) as err:", "except Unreadable as err:",
     "tests/unit/test_table_guard.py"),
    ("backfill-retries-in-one-entry", "src/weather_signal/ingest/backfill.py",
     "transport, policy=ONE_SHOT)", "transport)", "tests/unit/test_backfill_send.py"),
    ("invalid-chunk-resent-first", "src/weather_signal/ingest/backfill.py",
     "return fresh + [c for _, c in sorted(retry, key=lambda x: x[0])]", "return list(work)",
     "tests/unit/test_backfill_send.py"),
    ("raising-check-crashes", "src/weather_signal/ingest/validate.py",
     "except (KeyError, IndexError, TypeError, ValueError, AttributeError) as err:",
     "except ZeroDivisionError as err:", "tests/unit/test_backfill_send.py"),
    ("column-length-unchecked", "src/weather_signal/ingest/validate.py",
     "if not isinstance(block[col], list) or len(block[col]) != len(times):",
     "if not isinstance(block[col], list):", "tests/unit/test_validate_backfill_chunk.py"),
    ("span-dates-unchecked", "src/weather_signal/ingest/validate.py",
     "if (datetime.fromisoformat(times[0]), datetime.fromisoformat(times[-1])) != (first, last):",
     "if False:", "tests/unit/test_validate_backfill_chunk.py"),
    ("empty-lead-accepted", "src/weather_signal/ingest/validate.py",
     'return Verdict(False, f"{col} null at every location")', "pass",
     "tests/unit/test_validate_backfill_chunk.py"),
    ("no-sender-lock", "src/weather_signal/ingest/lock.py",
     "fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)", "pass",
     "tests/unit/test_backfill_send.py tests/unit/test_history_command.py"),
    ("history-state-one-target", "src/weather_signal/ingest/history.py",
     "state = run(path, tickers, now, attempt, target=n.raw,",
     "state = run(path, tickers, now, attempt,", "tests/unit/test_history_command.py"),
    ("history-saved-at-end", "src/weather_signal/ingest/history.py",
     "        save(path, state, target)\n    return state", "    save(path, state, target)\n    return state",
     "tests/unit/test_history_command.py"),
    ("history-exit-always-0", "src/weather_signal/ingest/history.py",
     "return 0 if all(", "return 0 if True or all(", "tests/unit/test_history_command.py"),
    ("history-no-jitter", "src/weather_signal/ingest/history.py",
     "(1 + rng.uniform(0, 0.1))", "1", "tests/unit/test_history_backfill.py"),
    ("tail-moves-daily", "src/weather_signal/ingest/backfill.py",
     "ERA5_TAIL_GRID_DAYS = 7", "ERA5_TAIL_GRID_DAYS = 1", "tests/unit/test_backfill_send.py"),
    ("era5-known-at-session-zone", "src/weather_signal/transform.py",
     "backfill = utc_midnight(day, ERA5_BACKFILL_DELAY.days)",
     'backfill = day.cast("timestamp") + F.expr("INTERVAL 8 DAYS")', "tests/spark/test_backfill_known_at.py"),
    ("previous-runs-tail-on-grid", "src/weather_signal/ingest/backfill.py",
     "today - timedelta(days=2), 14, 8)", "today - timedelta(days=2), 14, 8, 7)",
     "tests/unit/test_backfill_send.py"),
    ("invalid-never-held", "src/weather_signal/ingest/backfill.py",
     "stuck = [] if retry_held else [c for c in held(work, last) if absent(c)]", "stuck = []",
     "tests/unit/test_backfill_send.py"),
    ("migration-drops-backoff", "src/weather_signal/ingest/history.py",
     'own = every.get(target, every.get("untargeted", {}))', "own = every.get(target, {})",
     "tests/unit/test_history_command.py"),
    ("landed-not-checked", "src/weather_signal/ingest/history.py",
     'files.exists(st.landed_path) != "absent"', "True", "tests/unit/test_history_command.py"),
    ("unknown-landing-refetched", "src/weather_signal/ingest/history.py",
     'files.exists(st.landed_path) != "absent"', 'files.exists(st.landed_path) == "present"',
     "tests/unit/test_history_command.py"),
    ("valid-time-session-zone", "src/weather_signal/transform.py",
     'return F.to_timestamp(F.concat(text, F.lit("Z")), pattern + "X")', "return F.to_timestamp(text)",
     "tests/spark/test_backfill_known_at.py"),
    ("era5-bound-session-zone", "src/weather_signal/transform.py",
     'return F.col("known_at") >= utc_midnight(F.col(date_col), 5)',
     'return F.col("known_at") >= F.col(date_col).cast("timestamp") + F.expr("INTERVAL 5 DAYS")',
     "tests/spark/test_backfill_known_at.py"),
    ("era5-from-1991", "src/weather_signal/ingest/backfill.py",
     "ERA5_START = HISTORY_START", "ERA5_START = date(1991, 1, 1)",
     "tests/unit/test_backfill_send.py tests/unit/test_backfill_driver.py"),
    ("normals-average-one-year", "src/weather_signal/index.py",
     'out["n_years"] >= MIN_NORMAL_YEARS', 'out["n_years"] >= 1', "tests/unit/test_index.py"),
    ("spark-normals-average-one-year", "src/weather_signal/transform.py",
     'F.col("n_years") >= MIN_NORMAL_YEARS', 'F.col("n_years") >= 1',
     "tests/spark/test_gold_views.py"),
    ("forecast-day-session-zone", "src/weather_signal/transform.py",
     'return F.date_from_unix_date(F.floor(F.unix_timestamp("valid_time") / 86400))',
     'return F.to_date("valid_time")',
     "tests/spark/test_backfill_known_at.py"),
    ("held-even-when-landed", "src/weather_signal/ingest/backfill.py",
     "[c for c in held(work, last) if absent(c)]", "held(work, last)",
     "tests/unit/test_backfill_send.py"),
    ("held-exits-1", "src/weather_signal/ingest/backfill.py",
     "return HELD_EXIT if rep.held else 0", "return 1 if rep.held else 0",
     "tests/unit/test_backfill_send.py"),
    ("no-normal-is-stale", "src/weather_signal/model.py",
     'return "no_normal" if f.get(NO_NORMAL) else "stale_forecast"', 'return "stale_forecast"',
     "tests/unit/test_signal_model.py tests/unit/test_features_parity.py"),
    ("no-normal-not-flagged", "src/weather_signal/features.py",
     "bool(vis[\"quarantined\"].iloc[0]) else NO_NORMAL", "bool(vis[\"quarantined\"].iloc[0]) else \"unused_flag\"",
     "tests/unit/test_features_parity.py"),
    ("quarantine-misses-six", "src/weather_signal/transform.py",
     'runs = _equal_runs(landed).where(F.col("run") >= FILL_RUN)',
     'runs = _equal_runs(landed).where(F.col("run") > FILL_RUN)',
     "tests/spark/test_silver_known_at_bounds.py"),
    ("quarantine-not-dropped", "src/weather_signal/transform.py",
     '[*FILL_KEY, "valid_time"], "left_anti"', '[*FILL_KEY, "valid_time"], "left_semi"',
     "tests/spark/test_silver_known_at_bounds.py"),
    ("index-needs-every-metro", "src/weather_signal/transform.py",
     "kept = share >= MIN_FORECAST_WEIGHT", "kept = share >= 0.9999",
     "tests/spark/test_silver_known_at_bounds.py"),
    ("index-floor-by-count", "src/weather_signal/transform.py",
     "kept = share >= MIN_FORECAST_WEIGHT", 'kept = F.col("n_metros") >= 45',
     "tests/spark/test_silver_known_at_bounds.py"),
    ("quarantined-cell-not-flagged", "src/weather_signal/transform.py",
     "flagged = ~kept & (share + q_share >= MIN_FORECAST_WEIGHT)", "flagged = ~kept & F.lit(False)",
     "tests/spark/test_silver_known_at_bounds.py"),
    ("any-short-cell-flagged", "src/weather_signal/transform.py",
     "flagged = ~kept & (share + q_share >= MIN_FORECAST_WEIGHT)", "flagged = ~kept & (q_share > 0)",
     "tests/spark/test_silver_known_at_bounds.py"),
    ("alert-metros-6", "src/weather_signal/check_report.py",
     "FILL_ALERT_METROS = 5", "FILL_ALERT_METROS = 6", "tests/unit/test_check_report.py"),
    ("alert-window-30d", "src/weather_signal/check_report.py",
     "FILL_ALERT_WINDOW = timedelta(days=7)", "FILL_ALERT_WINDOW = timedelta(days=30)",
     "tests/unit/test_check_report.py"),
    ("alert-window-1d", "src/weather_signal/check_report.py",
     "FILL_ALERT_WINDOW = timedelta(days=7)", "FILL_ALERT_WINDOW = timedelta(days=1)",
     "tests/unit/test_check_report.py"),
    ("naive-not-utc", "src/weather_signal/check_report.py",
     "return t.replace(tzinfo=UTC) if t.tzinfo is None else t", "return t",
     "tests/unit/test_check_report.py"),
    ("metrics-collects-naive", "src/weather_signal/jobs.py",
     '| {"fetched_at": datetime.fromtimestamp(r["fetched_s"], UTC)}',
     '| {"fetched_at": datetime.fromtimestamp(r["fetched_s"])}',
     "tests/spark/test_fill_alert.py"),
    ("lead-not-filled-halts", "pipelines/weather_signal.py",
     '@dlt.expect("lead_not_filled"', '@dlt.expect_or_fail("lead_not_filled"',
     "tests/spark/test_pipeline_graph.py"),
    ("fill-one-metro-halts", "pipelines/weather_signal.py",
     '@dlt.expect("fill_one_metro"', '@dlt.expect_or_fail("fill_one_metro"',
     "tests/spark/test_pipeline_graph.py"),
    ("fill-one-metro-50", "pipelines/weather_signal.py",
     'f"n_metros < {check_report.FILL_ALERT_METROS}"', '"n_metros < 50"',
     "tests/spark/test_fill_alert.py"),
    ("quarantine-reads-as-no-normal", "src/weather_signal/model.py",
     "    if f.get(QUARANTINED):", "    if False:",
     "tests/unit/test_signal_model.py tests/unit/test_features_parity.py"),
    ("fill-alert-off", "src/weather_signal/check_report.py",
     "if recent and int(r[\"n_metros\"]) >= FILL_ALERT_METROS:", "if False:",
     "tests/unit/test_check_report.py"),
    ("floor-0.90", "src/weather_signal/index.py", "MIN_FORECAST_WEIGHT = 0.97",
     "MIN_FORECAST_WEIGHT = 0.90", "tests/spark/test_silver_known_at_bounds.py"),
    ("floor-0.95", "src/weather_signal/index.py", "MIN_FORECAST_WEIGHT = 0.97",
     "MIN_FORECAST_WEIGHT = 0.95", "tests/spark/test_silver_known_at_bounds.py"),
    ("floor-0.99", "src/weather_signal/index.py", "MIN_FORECAST_WEIGHT = 0.97",
     "MIN_FORECAST_WEIGHT = 0.99", "tests/spark/test_silver_known_at_bounds.py"),
    ("hourly-halts", "pipelines/weather_signal.py",
     'expect_all_or_drop={"temp_bounds": "temp_c BETWEEN -60 AND 60"}',
     'expect_all_or_fail={"temp_bounds": "temp_c BETWEEN -60 AND 60"}',
     "tests/spark/test_pipeline_graph.py"),
    ("fill-runs-view-halts", "pipelines/weather_signal.py",
     '@dlt.view(name="v_forecast_fill_runs")',
     '@dlt.view(name="v_forecast_fill_runs")\n@dlt.expect_or_fail("x", "max_run < 6")',
     "tests/spark/test_pipeline_graph.py"),
    ("index-halts", "pipelines/weather_signal.py",
     '@dlt.table(name=fq("gold", "forecast_index"))',
     '@dlt.table(name=fq("gold", "forecast_index"))\n@dlt.expect_or_fail("y", "n_metros >= 49")',
     "tests/spark/test_pipeline_graph.py"),
    ("as-utc-local", "src/weather_signal/check_report.py",
     "return t.replace(tzinfo=UTC) if t.tzinfo is None else t", "return t.astimezone(UTC)",
     "tests/unit/test_check_report.py"),
    ("alerted-ignored", "src/weather_signal/check_report.py",
     'for r in (r for r in summary if r["path"] not in alerted):', "for r in summary:",
     "tests/unit/test_check_report.py tests/spark/test_fill_alert.py"),
    ("alerts-not-recorded", "src/weather_signal/jobs.py",
     "    if new:\n", "    if False:\n", "tests/spark/test_fill_alert.py"),
]


ENV = {**os.environ, "PYSPARK_PYTHON": str(PY), "PYSPARK_DRIVER_PYTHON": str(PY)}


def run(cmd, cwd, log):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False, env=ENV)
    log.write(f"$ {' '.join(map(str, cmd))}\n{r.stdout[-3000:]}{r.stderr[-1500:]}\n")
    return r


def stage(tmp: Path, src: Path) -> Path:
    """A test tree with no `src/`, so imports resolve to the installed wheel."""
    t = tmp / "t"
    shutil.copytree(WT / "tests", t / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    for d in ("seed", "resources", "schemas", "pipelines"):
        shutil.copytree(WT / d, t / d)
    shutil.copy(WT / "databricks.yml", t / "databricks.yml")
    (t / "pytest.ini").write_text("[pytest]\naddopts = -p no:cacheprovider -q\n"
                                  "markers = integration: dev workspace\n")
    return t


def install(src: Path, tmp: Path, log) -> None:
    out = tmp / "dist"
    shutil.rmtree(out, ignore_errors=True)
    assert run(["uv", "build", "--wheel", "-o", str(out)], src, log).returncode == 0
    whl = next(out.glob("*.whl"))
    assert run(["uv", "pip", "install", "-q", "--python", str(PY), "--no-deps", "--reinstall",
                str(whl)], src, log).returncode == 0


def pytest(t: Path, targets, log):
    return run([str(PY), "-m", "pytest", "-W", "ignore::FutureWarning", *targets], t, log)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = []
    with tempfile.TemporaryDirectory() as d, open(OUT / "control.log", "w") as log:
        tmp = Path(d)
        t = stage(tmp, WT)
        build = tmp / "build"
        shutil.copytree(WT, build, ignore=shutil.ignore_patterns(
            ".venv*", "dist", "__pycache__", ".git", "tests", ".databricks", "spark-warehouse"))
        install(build, tmp, log)
        r = pytest(t, LAYERS, log)
        summary.append(f"wheel, all layers: {r.stdout.strip().splitlines()[-1]}")
        run(["uv", "pip", "uninstall", "-q", "--python", str(PY), "weather-signal"], t, log)
        r = pytest(t, LAYERS, log)
        summary.append(f"no wheel (base): {r.stdout.strip().splitlines()[-1]}")
        for name, rel, old, new, test in MUTATIONS:
            f = build / rel
            text = f.read_text()
            assert text.count(old) >= 1, (name, "anchor not found")
            f.write_text(text.replace(old, new))
            if rel.startswith("pipelines/"):  # tests read the staged pipeline, not the wheel
                (t / rel).write_text(text.replace(old, new))
            try:
                install(build, tmp, log)
                r = pytest(t, test.split(), log)
                last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
                verdict = "RED" if r.returncode != 0 else "green (missing test)"
                summary.append(f"{name}: {verdict} - {test}: {last}")
            finally:
                f.write_text(text)
                if rel.startswith("pipelines/"):
                    (t / rel).write_text(text)
    (OUT / "control-summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
