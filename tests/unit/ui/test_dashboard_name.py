"""The dashboard is titled TempStock on dev, and the bundle and the proof agree on each title."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from weather_signal.deploy import proof_checks as pc
from weather_signal.deploy import scope

ROOT = Path(__file__).resolve().parents[3]


def _load(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def test_the_dashboard_takes_its_title_from_the_target():
    doc = _load("resources/weather_signal.dashboard.yml")
    assert doc["resources"]["dashboards"]["ui_dashboard"]["display_name"] == "${var.dashboard_name}"


@pytest.mark.parametrize(
    ("target", "prefix", "title"),
    [
        ("dev", None, "TempStock"),
        ("prod", None, "TempStock (prod)"),
        ("scratch", "t9_", "t9_TempStock"),
    ],
)
def test_bundle_and_scope_name_the_same_dashboard(target, prefix, title):
    s = scope.build("p", target, prefix, "workspace")
    declared = _load("databricks.yml")["targets"][target]["variables"]["dashboard_name"]
    assert s.dashboard_name == title
    assert declared.replace("${var.schema_prefix}", s.prefix) == title


def test_the_guard_takes_dev_s_dashboard_and_refuses_prod_s():
    dev = scope.build("p", "dev", None, "workspace")
    for name, refused in (("TempStock", False), ("TempStock (prod)", True), ("dev_x", True)):
        state = {"resources.dashboards.ui_dashboard": {"state": {"display_name": name}}}
        assert bool(pc.destroy_refusals({"state": state}, dev)) is refused, name
