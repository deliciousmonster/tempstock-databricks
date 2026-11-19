"""Phase agent: an OAuth secret for `weather-signal-agent` in its CLI profile, then the LaunchAgent.

The secret goes from the create call's captured stdout straight into the profile file, written to
a temporary name at mode 0600 and renamed into place; it is never in argv, a line said, or an error.
"""

from __future__ import annotations

import configparser
import json
import os
import plistlib
from typing import Any

from weather_signal.agent import launchd
from weather_signal.bootstrap import preflight
from weather_signal.bootstrap.cli import Stop, Unknown
from weather_signal.bootstrap.context import Ctx

PROFILE = launchd.PROFILES[0]
MANUAL = (
    "the workspace would not create a secret for weather-signal-agent (exit {rc}); in Settings > "
    "Identity and access > Service principals > weather-signal-agent > Secrets, generate one and "
    "add [{p}] with host, client_id and client_secret to {cfg}, then rerun"
)


def _sections(ctx: Ctx) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None)
    if ctx.cfg_file.exists():
        cp.read(ctx.cfg_file, encoding="utf-8")
    return cp


def _host(ctx: Ctx) -> str:
    cp = _sections(ctx)
    host = (
        cp.get(ctx.scope.profile, "host", fallback="") if cp.has_section(ctx.scope.profile) else ""
    )
    if not host:
        raise Stop(2, f"[{ctx.scope.profile}] in {ctx.cfg_file} has no host")
    return host.rstrip("/")


def _profile(ctx: Ctx) -> dict[str, str] | None:
    cp = _sections(ctx)
    return dict(cp[PROFILE]) if cp.has_section(PROFILE) else None


def _complete(ctx: Ctx, sec: dict[str, str]) -> bool:
    return (
        sec.get("client_id") == ctx.principals["agent"]
        and bool(sec.get("client_secret"))
        and sec.get("host", "").rstrip("/") == _host(ctx)
    )


def _installed(ctx: Ctx) -> bool:
    path = launchd.plist_path(ctx.home)
    if not path.is_file():
        return False
    doc: dict[str, Any] = plistlib.loads(path.read_bytes())
    env = doc.get("EnvironmentVariables") or {}
    if (doc.get("ProgramArguments") or [""])[0] != ctx.python:
        return False
    if env.get("WEATHER_SIGNAL_PROFILE") != PROFILE:
        return False
    if env.get("WEATHER_SIGNAL_SCHEMA_PREFIX") != ctx.scope.prefix:
        return False
    loaded = ctx.run(["launchctl", "print", f"gui/{os.getuid()}/{launchd.LABEL}"])
    return loaded.rc == 0


def done(ctx: Ctx) -> bool:
    if not ctx.goes_live():
        ctx.say(
            f"agent: skipped on {ctx.scope.target}"
            + (" without --live" if ctx.scope.target == "prod" else "")
        )
        return True
    sec = _profile(ctx)
    if sec is None or not _complete(ctx, sec):
        return False
    me = ctx.run(["databricks", "current-user", "me", "--profile", PROFILE, "-o", "json"])
    if me.rc != 0:
        raise Unknown(
            f"current-user me as {PROFILE}: exit {me.rc}; check its secret in {ctx.cfg_file}"
        )
    return _installed(ctx)


def _sp_id(ctx: Ctx) -> str:
    rows = ctx.cli("service-principals", "list") or []
    ids = [str(r["id"]) for r in rows if r.get("applicationId") == ctx.principals["agent"]]
    if len(ids) != 1:
        raise Unknown(f"{len(ids)} principals with the agent's application id")
    return ids[0]


def _create_secret(ctx: Ctx) -> str:
    argv = ["databricks", "service-principal-secrets-proxy", "create", _sp_id(ctx)]
    r = ctx.run([*argv, "--profile", ctx.scope.profile, "-o", "json"])
    if r.rc != 0:
        raise Stop(2, MANUAL.format(rc=r.rc, p=PROFILE, cfg=ctx.cfg_file))
    try:
        secret = json.loads(r.out).get("secret")
    except (json.JSONDecodeError, AttributeError) as err:
        raise Stop(1, "the secret create answered with no JSON; nothing was written") from err
    if not secret:
        raise Stop(1, "the secret create answered with no secret; nothing was written")
    return str(secret)


def _append_profile(ctx: Ctx, host: str, secret: str) -> None:
    """The file as it was plus one section, published by rename; nothing else in it changes."""
    cfg = ctx.cfg_file
    text = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
    block = f"\n[{PROFILE}]\nhost = {host}\nclient_id = {ctx.principals['agent']}\n"
    tmp = cfg.with_name(cfg.name + ".weather-signal.tmp")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text.rstrip("\n") + "\n" + block + f"client_secret = {secret}\n")
    os.replace(tmp, cfg)


def run(ctx: Ctx) -> None:
    if not ctx.importable("claude_agent_sdk"):
        raise Stop(2, preflight.connect_line(ctx, "the agent extra (claude_agent_sdk)"))
    sec = _profile(ctx)
    if sec is not None and not _complete(ctx, sec):
        raise Stop(
            2,
            f"[{PROFILE}] in {ctx.cfg_file} is not this workspace's agent; remove it and rerun",
        )
    if sec is None:
        host = _host(ctx)
        _append_profile(ctx, host, _create_secret(ctx))
        ctx.say(
            f"agent: created a secret for weather-signal-agent into [{PROFILE}] of {ctx.cfg_file}"
        )
    argv = [ctx.python, "-m", "weather_signal.agent", "install", "--profile", PROFILE]
    r = ctx.run([*argv, "--schema-prefix", ctx.scope.prefix, "--yes"])
    if r.rc != 0:
        raise Stop(1, f"agent install failed (exit {r.rc}):\n{r.tail()}")
