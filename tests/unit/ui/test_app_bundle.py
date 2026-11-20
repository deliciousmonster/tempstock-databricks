"""The App in the main bundle: dev and scratch only, no run_as there, the warehouse and the volume."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
APP_TARGETS = ("dev", "scratch")


def load(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def app(target: str) -> dict:
    return load("resources/weather_signal_ui.app.yml")["targets"][target]["resources"]["apps"]["ui_app"]


def test_only_the_targets_without_run_as_carry_the_app():
    assert set(load("resources/weather_signal_ui.app.yml")["targets"]) == set(APP_TARGETS)
    targets = load("databricks.yml")["targets"]
    assert all("run_as" not in targets[t] for t in APP_TARGETS)
    assert "run_as" in targets["prod"]
    assert not (ROOT / "app" / "databricks.yml").exists()


@pytest.mark.parametrize("prefix", ["dev-", "t1-", "t999-"])
def test_app_name_is_valid(prefix):
    name = app("dev")["name"].replace("${var.app_prefix}", prefix)
    assert re.fullmatch(r"[a-z0-9-]{2,30}", name), name


def test_scratch_is_the_same_app_as_dev():
    assert app("scratch") == app("dev")


def test_resources_are_the_warehouse_and_the_volume_read_only():
    res = app("dev")["resources"]
    assert [r["sql_warehouse"] for r in res if "sql_warehouse" in r] == [
        {"id": "${var.warehouse_id}", "permission": "CAN_USE"}
    ]
    assert [r["uc_securable"] for r in res if "uc_securable" in r] == [
        {
            "securable_full_name": "${resources.volumes.ui.catalog_name}."
            "${resources.volumes.ui.schema_name}.${resources.volumes.ui.name}",
            "securable_type": "VOLUME",
            "permission": "READ_VOLUME",
        }
    ]
