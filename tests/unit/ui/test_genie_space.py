"""The Genie space in resources/ui.yml is genie/space.json, and it reads only the six views."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from weather_signal.ui import views

ROOT = Path(__file__).resolve().parents[3]


def test_inline_space_equals_the_file_and_names_only_ui_views():
    ui = yaml.safe_load((ROOT / "resources" / "ui.yml").read_text(encoding="utf-8"))
    inline = json.loads(ui["resources"]["genie_spaces"]["ui_genie"]["serialized_space"])
    space = json.loads((ROOT / "genie" / "space.json").read_text(encoding="utf-8"))
    assert inline == space
    tables = [t["identifier"] for t in space["data_sources"]["tables"]]
    assert tables == sorted(tables)
    assert [t.rsplit(".", 1)[1] for t in tables] == sorted(views.VIEWS)
    assert all(t.startswith("${var.catalog}.${resources.schemas.gold.name}.") for t in tables)
