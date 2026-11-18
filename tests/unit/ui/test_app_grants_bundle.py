"""Review build r1 S3: the App principal's grants live in the main bundle per target, never left to a deploy order."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
RUNNER = "${var.runner}"


def load(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def test_gold_and_ui_grants_come_from_the_variables():
    assert (
        load("resources/catalog.yml")["resources"]["schemas"]["gold"]["grants"]
        == "${var.gold_grants}"
    )
    assert (
        load("resources/ui.yml")["resources"]["volumes"]["ui"]["grants"]
        == "${var.ui_volume_grants}"
    )


def test_dev_adds_its_app_and_the_default_is_the_runner_alone():
    ui = load("resources/ui.yml")
    for var, app_priv in (("gold_grants", ["USE_SCHEMA"]), ("ui_volume_grants", ["READ_VOLUME"])):
        default = ui["variables"][var]["default"]
        assert [g["principal"] for g in default] == [RUNNER]
        dev = ui["targets"]["dev"]["variables"][var]
        assert dev[0] == default[0]
        assert dev[1:] == [{"principal": "${var.ui_app_dev}", "privileges": app_priv}]


def test_every_app_target_has_its_app_in_the_main_bundles_grants():
    """Review build r2 S1: an App target whose principal the main bundle omits loses its grants on the next main deploy."""
    ui = load("resources/ui.yml")
    for target in load("app/databricks.yml")["targets"]:
        tv = (ui.get("targets", {}).get(target) or {}).get("variables") or {}
        for var, priv in (("gold_grants", "USE_SCHEMA"), ("ui_volume_grants", "READ_VOLUME")):
            apps = [
                g for g in tv.get(var, []) if g["principal"] != RUNNER and priv in g["privileges"]
            ]
            assert apps, (
                f"app target {target}: no App principal with {priv} in targets.{target}.variables.{var}"
            )
