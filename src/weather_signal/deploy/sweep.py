"""What a destroy leaves in the workspace: a scratch target's bundle root, and the home folder of an
App principal the destroy removed. Each goes only after a read shows nothing still owns it; a read
that does not answer deletes nothing."""

from __future__ import annotations

import re

from weather_signal.deploy import artifacts
from weather_signal.deploy.cli import Unknown
from weather_signal.deploy.context import Ctx
from weather_signal.deploy.scope import SCRATCH_PREFIX

# An App principal's client id, which names its home folder under /Users (measured).
CLIENT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def files_below(ctx: Ctx, path: str) -> list[str] | None:
    """Every non-folder object under `path`; None when `path` is absent."""
    rows = artifacts.listing(ctx, path)
    if rows is None:
        return None
    found: list[str] = []
    for x in rows:
        if x.get("object_type") == "DIRECTORY":
            found += files_below(ctx, str(x.get("path"))) or []
        else:
            found.append(str(x.get("path")))
    return found


def _delete(ctx: Ctx, path: str, what: str) -> str:
    r = ctx.run(["databricks", "workspace", "delete", path, "--recursive",
                 "--profile", ctx.scope.profile])  # fmt: skip
    return f"{what}: removed {path}" if r.rc == 0 else (
        f"{what}: {path} not removed (exit {r.rc}): {r.tail(1)}")  # fmt: skip


def bundle_root(ctx: Ctx) -> list[str]:
    """A destroyed scratch target's `.bundle/weather-signal/scratch-tN_`, once it holds only folders:
    `bundle destroy` leaves an empty `files/` behind and nothing recreates or reads it."""
    s = ctx.scope
    if s.target != "scratch" or not SCRATCH_PREFIX.fullmatch(s.prefix):
        return []
    try:
        me = str((ctx.cli("current-user", "me") or {}).get("userName") or "")
        root = artifacts.root(ctx, me).removesuffix("/artifacts")
        left = files_below(ctx, root)
    except Unknown as err:
        return [f"bundle root: left: {err}"]
    if left is None:
        return []
    if left:
        return [f"bundle root: {root} left, it still holds {len(left)} files: {left[0]}"]
    return [_delete(ctx, root, "bundle root")]


def app_principal(ctx: Ctx) -> str:
    """The deployed App's principal client id, read before a destroy removes the App; "" if none."""
    try:
        app = ctx.app()
    except Unknown:
        return ""
    cid = str((app or {}).get("service_principal_client_id") or "")
    return cid if CLIENT_ID.fullmatch(cid) else ""


def app_home(ctx: Ctx, client_id: str) -> list[str]:
    """`/Users/<client id>` of an App principal the destroy removed, once no principal has that id.
    The folder holds the App's deployment snapshots, which nothing reads once the App is gone."""
    if not CLIENT_ID.fullmatch(client_id):
        return []
    try:
        sps = ctx.cli("service-principals", "list") or []
        if not isinstance(sps, list):
            raise Unknown("service-principals list: not a list")
        if any(isinstance(x, dict) and x.get("applicationId") == client_id for x in sps):
            return [f"app home: /Users/{client_id} left, its principal still exists"]
        if artifacts.listing(ctx, f"/Workspace/Users/{client_id}") is None:
            return []
    except Unknown as err:
        return [f"app home: /Users/{client_id} left: {err}"]
    return [_delete(ctx, f"/Workspace/Users/{client_id}", "app home")]
