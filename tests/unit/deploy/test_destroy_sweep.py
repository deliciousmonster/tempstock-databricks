"""What a destroy left behind on Free Edition (workspace cleanup, 2026-12-01): each scratch run's
empty bundle root, and the home folder of each App principal the destroy removed."""

from tests.unit.deploy.proof_world import p  # noqa: F401
from weather_signal.deploy import destroy, proof, scope

BUNDLE = "/Workspace/Users/owner@example.com/.bundle/weather-signal"
CID = "5b739af8-6d4f-4c71-a120-a9835a3b77e2"
HOME = f"/Workspace/Users/{CID}"
DIR, FILE = {"object_type": "DIRECTORY"}, {"object_type": "FILE"}


def roots(*prefixes: str) -> dict[str, dict]:
    """Bundle roots as `bundle destroy` leaves them: an empty `files/` and nothing else (measured)."""
    held: dict[str, dict] = {}
    for x in prefixes:
        held[f"{BUNDLE}/{x}"] = DIR
        held[f"{BUNDLE}/{x}/files"] = DIR
    return held


def app_home() -> dict[str, dict]:
    """An App principal's home: platform folders and the App's deployment snapshots."""
    return {HOME: DIR, f"{HOME}/.db_internal": DIR, f"{HOME}/src": DIR,
            f"{HOME}/src/01f1/app.py": FILE, f"{HOME}/src/01f1": DIR}  # fmt: skip


def deletes(ws) -> list[str]:
    return [c[3] for c in ws.writes() if c[1:3] == ["workspace", "delete"]]


def scratch(ctx, ws, held):
    ctx.scope = scope.build("p", "scratch", "t1_", "workspace")
    ws.app = {**ws.app, "name": "t1-weather-signal-ui", "service_principal_client_id": CID}
    ws.artifacts = held
    return destroy.destroy(ctx)


def test_a_scratch_destroy_removes_its_own_empty_bundle_root(ctx, ws):
    held = roots("scratch-t1_", "scratch-t2_", "dev") | {f"{BUNDLE}/dev/state/x.json": FILE}
    assert scratch(ctx, ws, held) == 0
    assert f"{BUNDLE}/scratch-t1_" in deletes(ws)
    assert not any(k.startswith(f"{BUNDLE}/scratch-t1_") for k in ws.artifacts)
    assert all(k in ws.artifacts for k in roots("scratch-t2_", "dev"))


def test_a_bundle_root_that_still_holds_a_file_is_left(ctx, ws):
    held = roots("scratch-t1_") | {f"{BUNDLE}/scratch-t1_/files/x.py": FILE}
    assert scratch(ctx, ws, held) == 0
    assert f"{BUNDLE}/scratch-t1_" not in deletes(ws)
    assert any("still holds 1 files" in x for x in ctx.lines)


def test_a_scratch_destroy_removes_the_home_of_the_app_principal_it_removed(ctx, ws):
    assert scratch(ctx, ws, roots("scratch-t1_") | app_home()) == 0
    assert HOME in deletes(ws)
    assert not any(k.startswith(HOME) for k in ws.artifacts)


def test_a_home_whose_principal_still_exists_is_left(ctx, ws):
    ws.principals.append({"displayName": "t1-app", "applicationId": CID, "id": "99"})
    assert scratch(ctx, ws, roots("scratch-t1_") | app_home()) == 0
    assert HOME not in deletes(ws)
    assert any("its principal still exists" in x for x in ctx.lines)


def test_residue_sweeps_nothing(ctx, ws):
    ws.schemas = ["t1_signals"]
    assert scratch(ctx, ws, roots("scratch-t1_") | app_home()) == 1
    assert deletes(ws) == []


def test_a_principal_read_that_does_not_answer_leaves_the_home(ctx, ws):
    ws.broken.add("service-principals list")
    assert scratch(ctx, ws, roots("scratch-t1_") | app_home()) == 0
    assert HOME not in deletes(ws)


def test_the_dev_proof_removes_the_home_of_the_app_principal_it_destroyed(p, ws, tmp_path):  # noqa: F811
    ws.app = ws.built = {**ws.app, "service_principal_client_id": CID}
    ws.artifacts = app_home()
    lines = proof.teardown(p, destroy_state=True)
    assert HOME in deletes(ws)
    assert f"app home: removed {HOME}" in lines


def test_the_dev_proof_keeps_its_bundle_root(p, ws):  # noqa: F811
    ws.artifacts = roots("dev")
    proof.teardown(p, destroy_state=True)
    assert deletes(ws) == []
