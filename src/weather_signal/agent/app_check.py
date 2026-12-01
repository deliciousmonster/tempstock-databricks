"""After the hour's run row, start the dev App if Databricks stopped its compute, and warn when its
deployment failed, which needs bootstrap by hand (docs/known-issues.md). Dev only; one line, never raises.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from weather_signal.agent.budget import HARD_S
from weather_signal.agent.route import error_text
from weather_signal.agent.tracing import bounded
from weather_signal.deploy.scope import Scope

log = logging.getLogger("weather_signal.agent")

DEV_PREFIX = "dev_"
DEV_APP = Scope("", "dev", DEV_PREFIX).app_name
WAIT_S = 300.0  # a start took 2 to 3 min on 2026-11-22 and 2026-11-23
POLL_S = 10.0
MARGIN_S = 60.0  # left between the check's bound and the hard deadline
FLOOR_S = 30.0
HTTP_S = 30


def app_for(prefix: str) -> str | None:
    """The App this check may touch: the dev App on the dev names, and nothing on any other target."""
    return DEV_APP if prefix == DEV_PREFIX else None


def client(profile: str) -> Any:
    """A workspace client on the named profile, with retries short enough to fit the bound."""
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.config import Config

    cfg = Config(profile=profile, http_timeout_seconds=HTTP_S, retry_timeout_seconds=HTTP_S)
    return WorkspaceClient(config=cfg)


def _state(app: Any) -> str:
    s = getattr(getattr(app, "compute_status", None), "state", None)
    return "UNKNOWN" if s is None else str(getattr(s, "value", s))


BAD_APP = ("UNAVAILABLE", "CRASHED")
BY_HAND = "redeploy by hand: rerun bootstrap (see docs/known-issues.md)"


class Warn(str):
    """A line `run` logs at WARNING: the App is up with no working deployment."""


def _value(status: Any) -> str:
    s = getattr(status, "state", None)
    return "UNKNOWN" if s is None else str(getattr(s, "value", s))


def _ok(dep: Any, *, pending: bool) -> bool:
    s = _value(getattr(dep, "status", None))
    return s == "SUCCEEDED" or (pending and s == "IN_PROGRESS")


def _failure(app: Any) -> str:
    for dep in (app.active_deployment, app.pending_deployment):
        if dep is not None and _value(dep.status) == "FAILED":
            return f"deployment {dep.deployment_id} FAILED: {(dep.status.message or '')[:120]}"
    found = getattr(app, "app_status", None)
    return f"app_status {_value(found)}: {(getattr(found, 'message', None) or '')[:120]}"


def _failed(app: Any) -> bool:
    deps = (app.active_deployment, app.pending_deployment)
    return any(d is not None and _value(d.status) == "FAILED" for d in deps)


def _verdict(
    w: Any, name: str, said: str, head: str, app: Any, *, started: bool = False
) -> str:
    """`said` and "deployed", a deploy for an App never deployed, or a `Warn` led by `head`.
    Just after a start, only a FAILED deployment warns: the App reads UNAVAILABLE while it comes up."""
    active, pending = app.active_deployment, app.pending_deployment
    if active is None and pending is None:
        return _deploy(w, name, said)
    up = (active is not None and _ok(active, pending=False)) or (
        pending is not None and _ok(pending, pending=True)
    )
    status = _value(getattr(app, "app_status", None))
    if up and status not in BAD_APP:
        return f"{said}, deployed"
    if started and not _failed(app):
        return f"{said}; app_status {status}, the App is coming up; checked again next hour"
    return Warn(f"{head} {_failure(app)}; {BY_HAND}")


def _last_source(w: Any, name: str) -> str | None:
    """The newest deployment's `source_code_path`, or `None` when the App has never been deployed."""
    found = [d for d in w.apps.list_deployments(name) if d.source_code_path]
    if not found:
        return None
    return max(found, key=lambda d: d.create_time or "").source_code_path


def _await_active(
    w: Any, name: str, wait_s: float, sleep: Callable[[float], None], clock: Callable[[], float]
) -> Any | None:
    """The App once its compute is ACTIVE, or `None` when `wait_s` passes first."""
    end = clock() + wait_s
    while True:
        app = w.apps.get(name)
        if _state(app) == "ACTIVE":
            return app
        left = end - clock()
        if left <= 0:
            return None
        sleep(min(POLL_S, left))


def _deploy(w: Any, name: str, said: str) -> str:
    # Reached only for an App never deployed; the deploy needs the agent's read on files/app,
    # which bootstrap's appread phase grants on dev.
    from databricks.sdk.service.apps import AppDeployment

    source = _last_source(w, name)
    if source is None:
        return f"{said}; no active deployment and none earlier to deploy from"
    w.apps.deploy(name, AppDeployment(source_code_path=source))  # sent, not waited on
    return f"{said}; no active deployment, deploy sent from {source}"


def check(
    w: Any,
    name: str,
    *,
    wait_s: float = WAIT_S,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> str:
    """What was found and done, as the line to log; SDK errors propagate to `run`."""
    app = w.apps.get(name)
    state = _state(app)
    if state == "ACTIVE":
        return _verdict(w, name, f"{name} compute ACTIVE", name, app)
    if state != "STOPPED":
        return f"{name} compute {state}; left alone"
    w.apps.start(name)  # a Wait; the poll below is bounded instead
    said = f"{name} compute was STOPPED, start sent"
    app = _await_active(w, name, wait_s, sleep, clock)
    if app is None:
        return f"{said}; not ACTIVE after {wait_s:.0f} s, deployment checked next hour"
    return _verdict(w, name, f"{said}; ACTIVE", f"{said}; ACTIVE but", app, started=True)


def _skip(prefix: str, profile: str, limit: float) -> str | None:
    if app_for(prefix) is None:
        return f"prefix {prefix!r} is not dev"
    if not profile:
        return "no profile named"  # a bare client would sign as the default profile
    if limit < FLOOR_S:
        return f"{limit:.0f} s left before the deadline"
    return None


def run(
    prefix: str,
    profile: str,
    elapsed_s: float,
    *,
    make_client: Callable[[str], Any] = client,
    bound: Callable[[Callable[[], Any], float, str], Any] = bounded,
) -> str:
    """The check under a bound that ends `MARGIN_S` before the deadline; logs one line, never raises."""
    limit = HARD_S - MARGIN_S - elapsed_s
    skip = _skip(prefix, profile, limit)
    if skip is not None:
        line = f"app check skipped: {skip}"
        log.info(line)
        return line
    name = DEV_APP
    wait_s = max(0.0, min(WAIT_S, limit - 4 * HTTP_S))
    try:
        found = bound(lambda: check(make_client(profile), name, wait_s=wait_s), limit, "app-check")
        line = "app check: " + found
        (log.warning if isinstance(found, Warn) else log.info)(line)
    except Exception as err:  # noqa: BLE001 - the App is a side task; the hour's row is already written
        line = f"app check failed for {name}: {error_text(err)}"
        log.warning(line)
    return line
