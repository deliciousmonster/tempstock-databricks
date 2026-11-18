"""The App bundle: no run_as anywhere, variables equal to the main bundle's per target, six views, the backtest view and the volume."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from weather_signal.ui import views

ROOT = Path(__file__).resolve().parents[3]
SHARED = ("catalog", "schema_prefix", "warehouse_id")


def load(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def values(doc: dict, target: str | None, names: tuple[str, ...]) -> dict:
    out = {k: v.get("default") for k, v in doc.get("variables", {}).items()}
    if target is not None:
        out.update(doc["targets"][target].get("variables") or {})
    return {k: out.get(k) for k in names}


def main_bundle() -> dict:
    doc = load("databricks.yml")
    ui = load("resources/ui.yml")
    doc["variables"] = {**doc["variables"], **ui["variables"]}
    return doc


@pytest.mark.parametrize("target", [None, *load("app/databricks.yml")["targets"]])
def test_shared_variables_agree_per_target(target):
    assert values(load("app/databricks.yml"), target, SHARED) == values(
        main_bundle(), target, SHARED
    )


def test_no_target_sets_run_as():
    app = load("app/databricks.yml")
    assert "run_as" not in app and all("run_as" not in t for t in app["targets"].values())


@pytest.mark.parametrize("target", [None, "dev"])
def test_app_name_is_valid(target):
    app = load("app/databricks.yml")
    v = values(app, target, ("app_prefix",))
    name = app["resources"]["apps"]["ui_app"]["name"].replace(
        "${var.app_prefix}", v["app_prefix"] or ""
    )
    assert re.fullmatch(r"[a-z0-9-]{2,30}", name), name


def test_resources_are_the_warehouse_the_volume_and_the_views_read_only():
    res = load("app/databricks.yml")["resources"]["apps"]["ui_app"]["resources"]
    gold = "${var.catalog}.${var.schema_prefix}gold."
    tables = {
        r["uc_securable"]["securable_full_name"]
        for r in res
        if r.get("uc_securable", {}).get("securable_type") == "TABLE"
    }
    assert tables == {gold + v for v in (*views.VIEWS, views.BACKTEST_VIEW)}
    perms = {
        (r["uc_securable"]["securable_type"], r["uc_securable"]["permission"])
        for r in res
        if "uc_securable" in r
    }
    assert perms == {("TABLE", "SELECT"), ("VOLUME", "READ_VOLUME")}
    assert [r["sql_warehouse"]["permission"] for r in res if "sql_warehouse" in r] == ["CAN_USE"]
    assert len(res) == 1 + 1 + len(views.VIEWS) + 1
