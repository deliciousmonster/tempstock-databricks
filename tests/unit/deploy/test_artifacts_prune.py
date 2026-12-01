"""Each code change deploys under a new artifacts/<tag>; after a deploy the bundle's own older tag
folders go, and nothing outside that path does (bootstrap-resume review r1)."""

import pytest

from tests.unit.deploy.conftest import ok
from weather_signal.deploy import phases, scope
from weather_signal.deploy.cli import Result

USER = "/Workspace/Users/owner@example.com/.bundle/weather-signal"
NOW_TAG, OLD, OLDER = "0123456789ab", "ba9876543210", "aaaaaaaaaaaa"
WHL = ".internal/weather_signal-0.1.0-py3-none-any.whl"
# Each wheel's modified_at (ms): OLDER's is the newest other, though its name sorts first.
AGES = {NOW_TAG: 400, OLDER: 300, OLD: 200, "manual": 100}


def world(root: str, *, api_prefix: str = "/Workspace", ages=AGES) -> dict[str, dict]:
    """The listing rows as measured 2026-12-01: a folder's row has no modified_at; its wheel's has."""
    base = api_prefix + root.removeprefix("/Workspace")
    held: dict[str, dict] = {
        f"{base}/.internal": {"object_type": "DIRECTORY"},  # the untagged upload; not a tag folder
        f"{base}/cafecafecafe": {"object_type": "FILE", "modified_at": 50},
        f"{base}/notes": {"object_type": "DIRECTORY"},
    }
    for tag in (NOW_TAG, OLD, OLDER, "manual"):
        held[f"{base}/{tag}"] = {"object_type": "DIRECTORY"}
        held[f"{base}/{tag}/.internal"] = {"object_type": "DIRECTORY"}
        wheel = {"object_type": "FILE"} | ({"modified_at": ages[tag]} if tag in ages else {})
        held[f"{base}/{tag}/{WHL}"] = wheel
    return held


def deployed(ctx, ws, held):
    ctx.wheel_tag = NOW_TAG
    ws.artifacts = held
    phases.bundle_run(ctx)
    return [c[3] for c in ws.writes() if c[1:3] == ["workspace", "delete"]]


def uses(root: str, tag: str) -> dict:
    """A job's environment as `jobs list` prints it (measured 2026-12-01)."""
    return {"environments": [{"spec": {"dependencies": [f"{root}/{tag}/{WHL}"]}}]}


def test_a_deploy_removes_the_older_tag_folders_under_its_own_artifacts_path(ctx, ws):
    root = f"{USER}/dev/artifacts"
    prod = {f"{USER}/prod/artifacts/{OLD}": {"object_type": "DIRECTORY"}}
    deleted = deployed(ctx, ws, {**world(root), **prod})
    assert deleted == [f"{root}/{OLD}", f"{root}/manual"]
    kept = {k.removeprefix(root + "/").split("/")[0] for k in ws.artifacts if k.startswith(root)}
    assert kept == {NOW_TAG, OLDER, ".internal", "cafecafecafe", "notes"}
    assert f"{USER}/prod/artifacts/{OLD}" in ws.artifacts
    assert f"artifacts: removed {root}/{OLD}" in ctx.lines


def test_folder_rows_without_an_age_still_prune_by_their_wheels_age(ctx, ws):
    """Live folders carry no modified_at, so the age check refused every prune and four old wheel
    folders piled up on dev (workspace cleanup, 2026-12-01)."""
    root = f"{USER}/dev/artifacts"
    held = world(root)
    assert all("modified_at" not in v for k, v in held.items() if v["object_type"] == "DIRECTORY")
    assert deployed(ctx, ws, held) == [f"{root}/{OLD}", f"{root}/manual"]
    assert not any("old upload folders left" in x for x in ctx.lines)


def test_a_folder_a_job_still_names_is_kept(ctx, ws):
    root = f"{USER}/dev/artifacts"
    ws.rc["jobs list"] = ok([{"job_id": 1, "settings": {"name": "x", **uses(root, OLD)}}])
    assert deployed(ctx, ws, world(root)) == [f"{root}/manual"]


def test_a_folder_a_pipeline_still_names_is_kept(ctx, ws):
    root = f"{USER}/dev/artifacts"
    ws.rc["pipelines list-pipelines"] = ok([{"pipeline_id": "pl-1", "name": "x"}])
    ws.rc["pipelines get"] = ok({"spec": {"environment": {
        "dependencies": [f"{root.removeprefix('/Workspace')}/manual/{WHL}"]}}})  # fmt: skip
    assert deployed(ctx, ws, world(root)) == [f"{root}/{OLD}"]


def test_a_tag_folder_without_a_wheel_goes_and_is_not_the_one_kept(ctx, ws):
    root = f"{USER}/dev/artifacts"
    held = {k: v for k, v in world(root).items() if not k.startswith(f"{root}/{OLDER}/")}
    assert deployed(ctx, ws, held) == [f"{root}/{OLDER}", f"{root}/manual"]


def test_a_listing_without_the_workspace_prefix_names_the_same_folders(ctx, ws):
    root = f"{USER}/dev/artifacts"
    deleted = deployed(ctx, ws, world(root, api_prefix=""))
    assert deleted == [f"{root}/{OLD}", f"{root}/manual"]


def test_a_scratch_deploy_prunes_only_its_own_prefix(ctx, ws):
    ctx.scope = scope.build("p", "scratch", "t3_", "workspace")
    mine, other = f"{USER}/scratch-t3_/artifacts", f"{USER}/scratch-t4_/artifacts"
    deleted = deployed(ctx, ws, {**world(mine), **world(other)})
    assert deleted == [f"{mine}/{OLD}", f"{mine}/manual"]
    assert all(k in ws.artifacts for k in world(other))


def test_nothing_is_removed_when_the_listing_lacks_this_deploys_folder(ctx, ws):
    root = f"{USER}/dev/artifacts"
    held = {k: v for k, v in world(root).items() if NOW_TAG not in k}
    assert deployed(ctx, ws, held) == []
    assert any("old upload folders left" in x for x in ctx.lines)


@pytest.mark.parametrize("answer", [Result(1, "", "Error: 500"), Result(0, "not json", "")])
def test_a_listing_that_does_not_answer_removes_nothing(ctx, ws, answer):
    ws.rc["workspace list"] = answer
    assert deployed(ctx, ws, world(f"{USER}/dev/artifacts")) == []
    assert any("old upload folders left" in x for x in ctx.lines)


@pytest.mark.parametrize("verb", ["jobs list", "pipelines list-pipelines"])
def test_a_reference_read_that_does_not_answer_removes_nothing(ctx, ws, verb):
    ws.broken.add(verb)
    assert deployed(ctx, ws, world(f"{USER}/dev/artifacts")) == []
    assert any("old upload folders left" in x for x in ctx.lines)


def test_the_newest_other_tag_folder_is_kept_for_a_run_started_before_the_deploy(ctx, ws):
    root = f"{USER}/dev/artifacts"
    full = world(root)
    two = {k: v for k, v in full.items() if f"/{OLDER}" not in k and "/manual" not in k}
    assert deployed(ctx, ws, two) == []
    three = {k: v for k, v in full.items() if "/manual" not in k}
    assert deployed(ctx, ws, three) == [f"{root}/{OLD}"]


def test_a_wheel_without_an_age_removes_nothing(ctx, ws):
    held = world(f"{USER}/dev/artifacts", ages={NOW_TAG: 400, OLDER: 300, "manual": 100})
    assert deployed(ctx, ws, held) == []
    assert any("has no modified_at" in x for x in ctx.lines)


def test_prod_is_never_pruned(ctx, ws):
    ctx.scope = scope.build("p", "prod", None, "workspace")
    assert deployed(ctx, ws, world(f"{USER}/prod/artifacts")) == []
    assert [c for c in ws.calls if c[1:3] == ["workspace", "list"]] == []


def test_a_hand_tag_removes_nothing(ctx, ws):
    ws.artifacts = world(f"{USER}/dev/artifacts")
    ctx.wheel_tag = "manual"
    phases.bundle_run(ctx)
    assert [c for c in ws.writes() if c[1:3] == ["workspace", "delete"]] == []


def test_a_failed_deploy_lists_and_removes_nothing(ctx, ws):
    ws.rc["bundle deploy"] = Result(1, "", "Error: boom")
    with pytest.raises(phases.Stop):
        deployed(ctx, ws, world(f"{USER}/dev/artifacts"))
    assert [c for c in ws.calls if c[1:3] in (["workspace", "list"], ["workspace", "delete"])] == []
