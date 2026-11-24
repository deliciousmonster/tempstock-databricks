"""Phase appread: on dev, `weather-signal-agent` gets CAN_READ on the bundle's `files/app` folder.

The agent's hourly check starts a stopped App, and the start redeploys from `files/app` as the
agent. The grant is a folder ACL added with `update-permissions`, never a target-wide permission,
which would also reach the secret scope. It runs after the bundle phase, so a deploy that
recreates the folder gets the grant back on the same run. Other targets have no agent on the App.
"""

from __future__ import annotations

import json
from typing import Any

from weather_signal.deploy.artifacts import BUNDLE
from weather_signal.deploy.cli import Stop, Unknown
from weather_signal.deploy.context import Ctx
from weather_signal.deploy.scope import FIXED_PREFIX

LEVEL = "CAN_READ"
READS = frozenset({"CAN_READ", "CAN_RUN", "CAN_EDIT", "CAN_MANAGE"})


def applies(ctx: Ctx) -> bool:
    return ctx.scope.target == "dev" and ctx.scope.prefix == FIXED_PREFIX["dev"]


def folder(ctx: Ctx) -> str:
    """dev's `files/app`, as databricks.yml roots the bundle under the deploying user."""
    me = str((ctx.cli("current-user", "me") or {}).get("userName") or "")
    if not me or "/" in me:
        raise Unknown(f"no bundle root for user {me!r}")
    return f"/Workspace/Users/{me}/.bundle/{BUNDLE}/dev/files/app"


def _agent(ctx: Ctx) -> str:
    agent = ctx.principals.get("agent", "")
    if not agent:
        raise Unknown("the agent principal's application id is not known")
    return agent


def _folder_id(ctx: Ctx) -> str:
    path = folder(ctx)
    doc = ctx.cli("workspace", "get-status", path) or {}
    if doc.get("object_type") != "DIRECTORY" or not doc.get("object_id"):
        raise Unknown(f"{path} is not a folder after the bundle phase")
    return str(doc["object_id"])


def _reads(acl: Any, agent: str) -> bool:
    rows = acl.get("access_control_list") if isinstance(acl, dict) else None
    return any(
        r.get("service_principal_name") == agent
        and any(p.get("permission_level") in READS for p in r.get("all_permissions") or [])
        for r in rows or []
        if isinstance(r, dict)
    )


def done(ctx: Ctx) -> bool:
    if not applies(ctx):
        ctx.say(f"appread: skipped on {ctx.scope.target}; only dev's App has the agent")
        return True
    oid = _folder_id(ctx)
    return _reads(ctx.cli("workspace", "get-permissions", "directories", oid), _agent(ctx))


def run(ctx: Ctx) -> None:
    """Adds the one entry; `update-permissions` keeps the rest of the folder's ACL."""
    oid, agent = _folder_id(ctx), _agent(ctx)
    body = {"access_control_list": [{"service_principal_name": agent, "permission_level": LEVEL}]}
    argv = ["databricks", "workspace", "update-permissions", "directories", oid]
    r = ctx.run([*argv, "--json", json.dumps(body), "--profile", ctx.scope.profile, "-o", "json"])
    if r.rc != 0:
        raise Stop(
            1, f"workspace update-permissions directories {oid} failed (exit {r.rc}):\n{r.tail()}"
        )
    ctx.say(f"appread: weather-signal-agent can read {folder(ctx)}")
