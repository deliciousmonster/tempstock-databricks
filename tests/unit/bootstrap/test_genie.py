"""The Genie space comes after `setup`, by bootstrap, never in the first deploy (measured 403, 2026-11-19)."""

import json
from pathlib import Path

from tests.unit.bootstrap.conftest import REPO
from weather_signal.bootstrap import destroy, genie, phases, scope
from weather_signal.bootstrap.cli import Result
from weather_signal.ui import views


def only(*names):
    return tuple(p for p in phases.PHASES if p.name in names)


def test_the_space_is_made_after_setup_creates_the_views():
    names = [p.name for p in phases.PHASES]
    assert names.index("bundle") < names.index("setup") < names.index("genie")


def test_a_workspace_without_the_space_gets_one_over_the_app_views(ctx, ws):
    ctx.warehouse_id = "wh-1"
    ws.spaces = []
    assert phases.drive(ctx, only("genie")) == 0
    assert len(ws.created) == 1
    body = ws.created[0]
    assert body["title"] == "dev_weather-signal" and body["warehouse_id"] == "wh-1"
    tables = [
        t["identifier"] for t in json.loads(body["serialized_space"])["data_sources"]["tables"]
    ]
    assert tables == [f"workspace.dev_app.{v}" for v in sorted(views.VIEWS)]
    assert "${" not in body["serialized_space"]


def test_a_workspace_with_the_space_gets_no_second_one(ctx, ws):
    assert phases.drive(ctx, only("genie")) == 0
    assert ws.created == [] and ctx.lines[-1] == "genie: done"


def test_a_list_that_does_not_answer_stops_before_any_create(ctx, ws):
    ws.spaces = []
    ws.broken.add("genie list-spaces")
    assert phases.drive(ctx, only("genie")) == 1
    assert ws.writes() == []


def test_a_refused_create_names_the_cli_error(ctx, ws):
    ws.spaces = []
    ws.rc["genie create-space"] = Result(1, "", "Error: Table 'x' does not exist\n")
    assert phases.drive(ctx, only("genie")) == 1
    assert "Table 'x' does not exist" in ctx.lines[-1]


def test_destroy_trashes_the_scratch_space_it_made(ctx, ws):
    ctx.scope = scope.build("p", "scratch", "t9_", "workspace")
    ws.spaces = [
        {"space_id": "g-9", "title": "t9_weather-signal"},
        {"space_id": "g-1", "title": "x"},
    ]
    ws.rc["genie trash-space"] = Result(0, "", "")
    destroy.destroy(ctx)
    trashed = [a[3] for a in ws.writes() if a[1:3] == ["genie", "trash-space"]]
    assert trashed == ["g-9"]


def test_space_json_renders_into_any_scope():
    text = genie.serialized(Path(REPO), "cat.t9_app")
    tables = [t["identifier"] for t in json.loads(text)["data_sources"]["tables"]]
    assert all(t.startswith("cat.t9_app.v_ui_") for t in tables)
