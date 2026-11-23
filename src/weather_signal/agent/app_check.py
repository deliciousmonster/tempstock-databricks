"""After the hour's run row, start the dev App if Databricks stopped its compute, and deploy it again
if it comes up with nothing deployed (docs/known-issues.md). Dev only; it logs one line and never raises.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from weather_signal.agent.budget import HARD_S
from weather_signal.agent.route import error_text
from weather_signal.agent.tracing import bounded

log = logging.getLogger("weather_signal.agent")

DEV_PREFIX = "dev_"
DEV_APP = "dev-weather-signal-ui"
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


def _deployed(app: Any) -> bool:
    return app.active_deployment is not None or app.pending_deployment is not None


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
        return f"{name} compute ACTIVE, deployed" if _deployed(app) else _deploy(w, name, name)
    if state != "STOPPED":
        return f"{name} compute {state}; left alone"
    w.apps.start(name)  # a Wait; the poll below is bounded instead
    said = f"{name} compute was STOPPED, start sent"
    app = _await_active(w, name, wait_s, sleep, clock)
    if app is None:
        return f"{said}; not ACTIVE after {wait_s:.0f} s, deployment checked next hour"
    return f"{said}; ACTIVE, deployed" if _deployed(app) else _deploy(w, name, said)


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
        line = "app check: " + bound(
            lambda: check(make_client(profile), name, wait_s=wait_s), limit, "app-check"
        )
        log.info(line)
    except Exception as err:  # noqa: BLE001 - the App is a side task; the hour's row is already written
        line = f"app check failed for {name}: {error_text(err)}"
        log.warning(line)
    return line
