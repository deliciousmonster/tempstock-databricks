"""Phase appread: the agent reads dev's files/app through one folder ACL entry, and nothing else."""

import json

import pytest

from weather_signal.deploy import phases, scope
from weather_signal.deploy.cli import Result

FOLDER = "/Workspace/Users/owner@example.com/.bundle/weather-signal/dev/files/app"


def only(*names):
    return tuple(p for p in phases.PHASES if p.name in names)


@pytest.fixture
def known(ctx):
    ctx.principals = {"runner": "r-1", "agent": "a-1"}
    return ctx


def _grants(ws):
    return [c for c in ws.calls if c[1:3] == ["workspace", "update-permissions"]]


def test_a_missing_grant_is_not_done_and_the_run_adds_only_the_agents_read(known, ws):
    ws.app_acl = [r for r in ws.app_acl if r.get("service_principal_name") != "a-1"]
    owner = list(ws.app_acl)
    assert phases.drive(known, only("appread")) == 0
    assert "appread: ran" in known.lines
    (call,) = _grants(ws)
    assert call[3:5] == ["directories", "9001"]
    body = json.loads(call[call.index("--json") + 1])
    assert body == {
        "access_control_list": [{"service_principal_name": "a-1", "permission_level": "CAN_READ"}]
    }
    assert ws.app_acl[: len(owner)] == owner  # added to the ACL, not replacing it
    statuses = [c[3] for c in ws.calls if c[1:3] == ["workspace", "get-status"]]
    assert statuses and set(statuses) == {FOLDER}


def test_a_present_grant_is_done_and_writes_nothing(known, ws):
    assert phases.drive(known, only("appread")) == 0
    assert "appread: done" in known.lines and ws.writes() == []


def test_a_wider_read_already_there_counts(known, ws):
    ws.app_acl = [{"service_principal_name": "a-1", "all_permissions": [
        {"permission_level": "CAN_MANAGE", "inherited": True}]}]  # fmt: skip
    assert phases.drive(known, only("appread")) == 0 and ws.writes() == []


def test_another_principals_read_does_not_count(known, ws):
    ws.app_acl = [{"service_principal_name": "r-1", "all_permissions": [
        {"permission_level": "CAN_READ", "inherited": False}]}]  # fmt: skip
    assert phases.drive(known, only("appread")) == 0
    assert len(_grants(ws)) == 1


@pytest.mark.parametrize(
    ("target", "prefix", "live"),
    [("prod", None, False), ("prod", None, True), ("scratch", "t1_", False)],
)
def test_other_targets_are_untouched(known, ws, target, prefix, live):
    known.scope = scope.build("p", target, prefix, "workspace")
    known.live = live
    ws.app_acl = []
    assert phases.drive(known, only("appread")) == 0
    assert ws.calls == [] and ws.writes() == []
    assert f"appread: skipped on {target}; only dev's App has the agent" in known.lines


def test_a_missing_folder_stops_as_a_probe_with_nothing_written(known, ws):
    ws.app_acl = None
    assert phases.drive(known, only("appread")) == 1
    assert ws.writes() == []


def test_an_unanswered_acl_read_writes_nothing(known, ws):
    ws.app_acl = []
    ws.broken.add("workspace get-permissions")
    assert phases.drive(known, only("appread")) == 1
    assert ws.writes() == []


def test_a_refused_grant_stops_the_phase(known, ws):
    ws.app_acl = []
    ws.rc["workspace update-permissions"] = Result(1, "", "Error: PERMISSION_DENIED\n")
    assert phases.drive(known, only("appread")) == 1
    assert any(x.startswith("appread: stopped: workspace update-permissions") for x in known.lines)
