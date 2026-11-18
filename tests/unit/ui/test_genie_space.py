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


def test_the_next_seven_days_include_today():
    """Review build r1 S5: Genie answered the sample with `target_date > CURRENT_DATE`, dropping horizon 0."""
    space = json.loads((ROOT / "genie" / "space.json").read_text(encoding="utf-8"))
    text = "".join(space["instructions"]["text_instructions"][0]["content"])
    assert "today (horizon 0)" in text and "target_date > CURRENT_DATE" in text
    samples = {q for s in space["config"]["sample_questions"] for q in s["question"]}
    examples = {
        e["question"][0]: "".join(e["sql"]) for e in space["instructions"]["example_question_sqls"]
    }
    for q in samples & examples.keys():
        assert "CURRENT_DATE" not in examples[q]
    assert "What did the agent call for each of the next seven days?" in examples
