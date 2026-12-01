"""Every name the workspace shows says TempStock, and the code that finds each object agrees."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from weather_signal.agent import app_check
from weather_signal.catalog import docs
from weather_signal.deploy import genie, proof_checks, schedules, scope

ROOT = Path(__file__).resolve().parents[3]
RESOURCES = sorted((ROOT / "resources").glob("*.yml"))


def _doc(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _of(kind: str) -> dict[str, dict]:
    """Each top-level resource of one kind, by key, across resources/."""
    out: dict[str, dict] = {}
    for f in RESOURCES:
        out |= (_doc(f).get("resources") or {}).get(kind) or {}
    return out


def _app() -> dict:
    return _doc(ROOT / "resources/weather_signal_ui.app.yml")["targets"]["dev"]["resources"][
        "apps"
    ]["ui_app"]


def test_every_job_is_named_tempstock_after_the_prefix():
    names = {k: j["name"] for k, j in _of("jobs").items()}
    assert names == {
        "ingest": "${var.schema_prefix}TempStock ingest",
        "score": "${var.schema_prefix}TempStock score",
        "train": "${var.schema_prefix}TempStock train",
        "backtest": "${var.schema_prefix}TempStock backtest",
        "ui_snapshot": "${var.schema_prefix}TempStock UI snapshot",
    }


def test_the_pipeline_app_and_experiments_say_tempstock():
    assert _of("pipelines")["weather_signal"]["name"] == "${var.schema_prefix}TempStock pipeline"
    app = _app()
    assert app["name"] == "${var.app_prefix}tempstock"
    assert app["description"].startswith("TempStock,")
    experiments = _of("experiments")
    assert {k: e["name"].rsplit("/", 1)[1] for k, e in experiments.items()} == {
        "agent_experiment": "TempStock agent",
        "train_experiment": "TempStock train",
    }
    for e in experiments.values():
        assert {"key": "project", "value": "TempStock"} in e["tags"]


def test_the_project_tag_is_tempstock_on_jobs_pipeline_and_catalog():
    assert _doc(ROOT / "databricks.yml")["presets"]["tags"]["project"] == "TempStock"
    assert docs.PROJECT == "TempStock"
    assert docs.tags("app", "v_ui_calls")[docs.PROJECT_TAG] == "TempStock"


@pytest.mark.parametrize(
    ("target", "prefix", "app", "genie_title", "score"),
    [
        ("dev", None, "dev-tempstock", "TempStock", "dev_TempStock score"),
        ("prod", None, "tempstock", "TempStock (prod)", "TempStock score"),
        ("scratch", "t9_", "t9-tempstock", "t9_TempStock", "t9_TempStock score"),
    ],
)
def test_scope_finds_what_the_bundle_names(target, prefix, app, genie_title, score, ctx):
    s = scope.build("p", target, prefix, "workspace")
    ctx.scope = s
    assert s.app_name == app == _app()["name"].replace("${var.app_prefix}", s.app_prefix)
    assert genie.title(ctx) == genie_title == s.dashboard_name
    assert s.job_name("score") == score
    assert s.job_name("score") == s.prefix + _of("jobs")["score"]["name"].split("}", 1)[1]


def test_schedules_read_the_spaced_job_names():
    assert schedules.scheduled_jobs(ROOT) == [
        "TempStock ingest",
        "TempStock score",
        "TempStock train",
        "TempStock UI snapshot",
    ]
    assert sorted(schedules.jobs(ROOT)) == sorted(
        n["name"].split("}", 1)[1] for n in _of("jobs").values()
    )


def test_the_agent_checks_the_app_the_bundle_deploys_on_dev():
    assert app_check.app_for("dev_") == "dev-tempstock"
    assert app_check.app_for("t9_") is None


def test_the_destroy_guard_takes_dev_s_renamed_objects():
    dev = scope.build("p", "dev", None, "workspace")
    state = {
        "resources.jobs.score": {"state": {"name": "dev_TempStock score"}},
        "resources.pipelines.weather_signal": {"state": {"name": "dev_TempStock pipeline"}},
        "resources.apps.ui_app": {"state": {"name": "dev-tempstock"}},
    }
    assert proof_checks.destroy_refusals({"state": state}, dev) == []
    prod = {"resources.apps.ui_app": {"state": {"name": "tempstock"}}}
    assert proof_checks.destroy_refusals({"state": prod}, dev)
