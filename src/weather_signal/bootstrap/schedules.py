"""The deployed pause state of the bundle's scheduled jobs, so a rerun keeps it (break r1 S6)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from weather_signal.bootstrap.cli import Stop, Unknown
from weather_signal.bootstrap.context import Ctx

PAUSE_VAR = "pause_status: ${var.schedule_pause}"
JOB_NAME = re.compile(r"^\s+name: \$\{var\.schema_prefix\}([\w-]+)\s*$", re.MULTILINE)
Deployed = Literal["live", "paused", "absent"]


def scheduled_jobs(repo: Path) -> list[str]:
    """The unprefixed names of the jobs whose schedule takes the pause variable, read from resources/."""
    names = []
    for f in sorted((repo / "resources").glob("*.yml")):
        text = f.read_text(encoding="utf-8")
        heads = list(JOB_NAME.finditer(text))
        for i, m in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            if PAUSE_VAR in text[m.end() : end]:
                names.append(m.group(1))
    return names


def deployed(ctx: Ctx) -> Deployed:
    """`live` when every deployed schedule is UNPAUSED; a mix is refused, since one deploy sets all."""
    found: dict[str, str] = {}
    for name in scheduled_jobs(ctx.repo):
        full = f"{ctx.scope.prefix}{name}"
        rows = ctx.cli("jobs", "list", "--name", full) or []
        if not isinstance(rows, list):
            raise Unknown(f"jobs list --name {full}: not a list")
        for r in rows:
            status = ((r.get("settings") or {}).get("schedule") or {}).get("pause_status")
            found[f"{full} ({r.get('job_id')})"] = str(status)
    states = set(found.values())
    if not states:
        return "absent"
    if states == {"UNPAUSED"}:
        return "live"
    if states == {"PAUSED"}:
        return "paused"
    lines = ", ".join(f"{k} {v}" for k, v in sorted(found.items()))
    raise Stop(
        2, f"the deployed schedules disagree ({lines}); pause or unpause them all, then rerun"
    )
