"""Old upload folders: each code change deploys under a new `artifacts/<tag>`, and nothing else
removes the last one. After a dev or scratch deploy, the tag folders under this bundle's own
artifacts path go, but for this deploy's, the newest other one, which a run started before the
deploy may still install from, and any a job or pipeline still names. Anything that is not plainly
a tag folder is left alone; prod is never pruned."""

from __future__ import annotations

import json
import re
from typing import Any

from weather_signal.deploy.cli import Unknown, not_found
from weather_signal.deploy.context import Ctx
from weather_signal.deploy.scope import FIXED_PREFIX, SCRATCH_PREFIX

BUNDLE = "weather-signal"
# wheel.tag's digest, or the default a hand `bundle deploy` passes.
TAG = re.compile(r"[0-9a-f]{12}|manual")


def root(ctx: Ctx, me: str) -> str:
    """The deployed `artifact_path` without its tag, as databricks.yml roots each target."""
    s = ctx.scope
    folder = "dev" if s.target == "dev" and FIXED_PREFIX["dev"] == s.prefix else None
    if s.target == "scratch" and SCRATCH_PREFIX.fullmatch(s.prefix):
        folder = f"scratch-{s.prefix}"
    if folder is None or not me or "/" in me:
        raise Unknown(
            f"no artifacts path for target {s.target!r}, prefix {s.prefix!r}, user {me!r}"
        )
    return f"/Workspace/Users/{me}/.bundle/{BUNDLE}/{folder}/artifacts"


def listing(ctx: Ctx, path: str) -> list[dict[str, Any]] | None:
    """A folder's direct children; None when the folder is absent."""
    r = ctx.run(["databricks", "workspace", "list", path, "--profile", ctx.scope.profile,
                 "-o", "json"])  # fmt: skip
    if not_found(r):
        return None
    if r.rc != 0:
        raise Unknown(f"workspace list {path}: exit {r.rc}: {r.tail(1)}")
    try:
        rows = json.loads(r.out or "null")
    except json.JSONDecodeError as err:
        raise Unknown(f"workspace list {path}: output is not JSON") from err
    return [x for x in rows if isinstance(x, dict)] if isinstance(rows, list) else []


def wheel_age(ctx: Ctx, folder: str) -> int | None:
    """The newest upload time under `<tag>/.internal`; a folder's own row carries none (measured
    2026-12-01). None when it holds no file, so nothing can install from it."""
    rows = listing(ctx, f"{folder}/.internal") or []
    ages = [x.get("modified_at") for x in rows if x.get("object_type") != "DIRECTORY"]
    if any(not isinstance(a, int) or isinstance(a, bool) for a in ages):
        raise Unknown(f"workspace list {folder}/.internal: a file has no modified_at")
    return max((a for a in ages if isinstance(a, int)), default=None)


def referenced(ctx: Ctx, base: str) -> set[str]:
    """The tag folders under `base` that any job or pipeline in the workspace installs from."""
    docs = [ctx.cli("jobs", "list")]
    for x in ctx.cli("pipelines", "list-pipelines") or []:
        docs.append(ctx.cli("pipelines", "get", str(x["pipeline_id"])))
    text = json.dumps(docs)
    return set(re.findall(re.escape(base.removeprefix("/Workspace")) + r"/([^/\"]+)/", text))


def stale(ctx: Ctx, base: str, current: str) -> list[str]:
    """The tag folders directly under `base` that no job or pipeline names, but for `current` and
    the newest other, which a run started before the deploy may still install from."""
    rows = listing(ctx, base)
    if rows is None:
        return []
    # The API may answer a /Workspace path without that prefix.
    inside = base.removeprefix("/Workspace") + "/"
    names = {
        str(x.get("path")).removeprefix("/Workspace").removeprefix(inside)
        for x in rows
        if x.get("object_type") == "DIRECTORY"
        and str(x.get("path")).removeprefix("/Workspace").startswith(inside)
    }  # fmt: skip
    if current not in names:
        raise Unknown(f"{base} does not list the folder this deploy uploaded ({current})")
    other = sorted(n for n in names if n != current and TAG.fullmatch(n))
    if not other:
        return []
    used = referenced(ctx, base)
    ages = {n: wheel_age(ctx, f"{base}/{n}") for n in other}
    aged = {n: a for n, a in ages.items() if a is not None}
    keep = max(aged, key=lambda n: (aged[n], n), default=None)
    return [f"{base}/{n}" for n in other if n != keep and n not in used]


def prune(ctx: Ctx) -> list[str]:
    """Delete the old tag folders after a deploy; a probe that does not answer deletes nothing."""
    current = ctx.wheel_tag
    if ctx.scope.target == "prod":
        return []
    try:
        if not TAG.fullmatch(current) or current == "manual":
            raise Unknown(f"deploy tag {current!r} is not a digest")
        me = str((ctx.cli("current-user", "me") or {}).get("userName") or "")
        base = root(ctx, me)
        old = stale(ctx, base, current)
    except Unknown as err:
        return [f"artifacts: old upload folders left: {err}"]
    lines = []
    for path in old:
        r = ctx.run(["databricks", "workspace", "delete", path, "--recursive",
                     "--profile", ctx.scope.profile])  # fmt: skip
        lines.append(f"artifacts: removed {path}" if r.rc == 0 else
                     f"artifacts: {path} not removed (exit {r.rc}): {r.tail(1)}")  # fmt: skip
    return lines
