"""The Genie space, made after `setup`: Genie refuses a space over views that do not exist yet.

As a bundle resource it was created at the first deploy, before any view, and failed (measured on
dev, 2026-11-19: 403 "Table ... v_ui_agent_runs does not exist"). It is found again by its title.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from weather_signal.bootstrap.cli import Stop
from weather_signal.bootstrap.context import Ctx

SPACE = "genie/space.json"
LIST_WAIT_S, LIST_EVERY_S = 60.0, 3.0  # a new space lists some seconds after its create
DESCRIPTION = "Ask the weather-signal views in plain words. Personal demo, not investment advice."


def title(ctx: Ctx) -> str:
    return f"{ctx.scope.prefix}weather-signal"


def serialized(repo: Path, app_schema: str) -> str:
    """genie/space.json with its tables in `catalog.schema`, compact as the API stores it."""
    text = (
        (repo / SPACE).read_text(encoding="utf-8").replace("${catalog}.${app_schema}", app_schema)
    )
    return json.dumps(json.loads(text), separators=(",", ":"), sort_keys=True)


def spaces(ctx: Ctx) -> list[dict[str, Any]]:
    """Every space the caller sees, page by page; a page that does not answer is Unknown."""
    out: list[dict[str, Any]] = []
    token = ""
    while True:
        page = ctx.cli("genie", "list-spaces", *(["--page-token", token] if token else [])) or {}
        out += page.get("spaces") or []
        token = page.get("next_page_token") or ""
        if not token:
            return out


def found(ctx: Ctx) -> list[str]:
    return [str(s["space_id"]) for s in spaces(ctx) if s.get("title") == title(ctx)]


def create(ctx: Ctx) -> None:
    body = {
        "warehouse_id": ctx.warehouse_id,
        "serialized_space": serialized(ctx.repo, ctx.scope.names.schema("app")),
        "title": title(ctx),
        "description": DESCRIPTION,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as f:
        json.dump(body, f)
        f.flush()
        argv = ["databricks", "genie", "create-space", "--json", f"@{f.name}"]
        r = ctx.run([*argv, "--profile", ctx.scope.profile])
    if r.rc != 0:
        raise Stop(1, f"genie create-space failed (exit {r.rc}):\n{r.tail()}")
    waited = 0.0
    while not found(ctx):
        if waited >= LIST_WAIT_S:
            raise Stop(1, f"genie: {title(ctx)} created but not listed after {LIST_WAIT_S:.0f} s")
        ctx.sleep(LIST_EVERY_S)
        waited += LIST_EVERY_S
