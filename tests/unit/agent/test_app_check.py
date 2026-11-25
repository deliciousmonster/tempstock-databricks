"""The dev App's restart after each hourly run, against a fake SDK; it never touches prod or raises."""

import logging
from types import SimpleNamespace

import pytest
from databricks.sdk.errors import PermissionDenied
from databricks.sdk.service.apps import (
    App,
    AppDeployment,
    AppDeploymentState,
    AppDeploymentStatus,
    ApplicationState,
    ApplicationStatus,
    ComputeState,
    ComputeStatus,
)

from weather_signal.agent import app_check, worker
from weather_signal.agent.app_check import DEV_APP, check, run

SOURCE = "/Workspace/Users/owner/.bundle/weather-signal/dev/files/app"


FAILED_MSG = (
    "Error downloading source code. Error: error listing files (legacy names): no files found. "
    "Please check if app Service Principal has access to the source code folder."
)


def app(
    state: str, *, deployed: bool, dep: str = "SUCCEEDED", status: str = "RUNNING", msg: str = ""
) -> App:
    """`deployed` gives an active deployment in state `dep`; `status` is the App's app_status."""
    active = AppDeployment(
        deployment_id="d2",
        status=AppDeploymentStatus(state=AppDeploymentState(dep), message=msg or None),
    )
    return App(
        name=DEV_APP,
        compute_status=ComputeStatus(state=ComputeState(state)),
        app_status=ApplicationStatus(state=ApplicationState(status), message="App has status"),
        active_deployment=active if deployed else None,
    )


class FakeApps:
    """`get` answers the scripted states in turn and then repeats the last; every call is recorded."""

    def __init__(self, states, deployments=()):
        self.states = list(states)
        self.deployments = list(deployments)
        self.calls = []

    def get(self, name):
        self.calls.append(("get", name))
        return self.states.pop(0) if len(self.states) > 1 else self.states[0]

    def start(self, name):
        self.calls.append(("start", name))

    def list_deployments(self, app_name):
        self.calls.append(("list_deployments", app_name))
        return iter(self.deployments)

    def deploy(self, app_name, app_deployment):
        self.calls.append(("deploy", app_name, app_deployment.source_code_path))

    def names(self):
        return [c[0] for c in self.calls]


def ws(fake):
    return SimpleNamespace(apps=fake)


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run_check(fake, wait_s=300.0):
    c = Clock()
    return check(ws(fake), DEV_APP, wait_s=wait_s, sleep=c.sleep, clock=c)


def test_stopped_is_started_and_left_deployed():
    fake = FakeApps(
        [
            app("STOPPED", deployed=False),
            app("STARTING", deployed=False),
            app("ACTIVE", deployed=True),
        ]
    )
    line = run_check(fake)
    assert fake.names() == ["get", "start", "get", "get"]
    assert "STOPPED, start sent; ACTIVE, deployed" in line


def test_no_deployment_after_start_deploys_from_last_source():
    older = AppDeployment(source_code_path="/old/app", create_time="2026-11-18T16:52:00Z")
    newest = AppDeployment(source_code_path=SOURCE, create_time="2026-11-21T22:10:00Z")
    fake = FakeApps(
        [app("STOPPED", deployed=False), app("ACTIVE", deployed=False)], [older, newest]
    )
    line = run_check(fake)
    assert ("start", DEV_APP) in fake.calls
    assert fake.calls[-1] == ("deploy", DEV_APP, SOURCE)
    assert line.endswith(f"no active deployment, deploy sent from {SOURCE}")


def test_no_deployment_and_none_earlier_sends_no_deploy():
    fake = FakeApps([app("STOPPED", deployed=False), app("ACTIVE", deployed=False)])
    line = run_check(fake)
    assert "deploy" not in fake.names()
    assert "none earlier to deploy from" in line


def test_not_active_within_the_wait_sends_no_deploy():
    fake = FakeApps([app("STOPPED", deployed=False), app("STARTING", deployed=False)])
    line = run_check(fake, wait_s=30.0)
    assert "deploy" not in fake.names() and "list_deployments" not in fake.names()
    assert "not ACTIVE after 30 s" in line


def test_running_and_deployed_is_left_alone():
    fake = FakeApps([app("ACTIVE", deployed=True)])
    assert run_check(fake) == f"{DEV_APP} compute ACTIVE, deployed"
    assert fake.names() == ["get"]


def test_failed_active_deployment_warns_and_sends_no_deploy(caplog):
    # 2026-11-23 soak: compute ACTIVE, app_status UNAVAILABLE, active deployment FAILED.
    up = app("ACTIVE", deployed=True, dep="FAILED", status="UNAVAILABLE", msg=FAILED_MSG)
    fake = FakeApps([up])
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        line = run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert fake.names() == ["get"]
    assert line == (
        f"app check: {DEV_APP} deployment d2 FAILED: {FAILED_MSG[:120]}; "
        "redeploy by hand: rerun bootstrap (see docs/known-issues.md)"
    )
    assert [(r.levelname, r.message) for r in caplog.records] == [("WARNING", line)]


def test_succeeded_deployment_stays_quiet(caplog):
    fake = FakeApps([app("ACTIVE", deployed=True, dep="SUCCEEDED", status="RUNNING")])
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert [r.levelname for r in caplog.records] == ["INFO"]
    assert "deploy" not in fake.names()


@pytest.mark.parametrize("status", ["UNAVAILABLE", "CRASHED"])
def test_unavailable_app_status_warns_even_with_a_succeeded_deployment(caplog, status):
    fake = FakeApps([app("ACTIVE", deployed=True, dep="SUCCEEDED", status=status)])
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        line = run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert f"app_status {status}" in line and "redeploy by hand" in line
    assert [r.levelname for r in caplog.records] == ["WARNING"]
    assert "deploy" not in fake.names()


def test_failed_deployment_after_a_start_warns_and_sends_no_deploy(caplog):
    fake = FakeApps(
        [
            app("STOPPED", deployed=True, dep="FAILED", status="UNAVAILABLE"),
            app("ACTIVE", deployed=True, dep="FAILED", status="UNAVAILABLE", msg=FAILED_MSG),
        ]
    )
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        line = run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert fake.names() == ["get", "start", "get"]
    assert "start sent; ACTIVE but deployment d2 FAILED" in line
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_pending_in_progress_counts_as_deployed():
    up = app("ACTIVE", deployed=False, status="DEPLOYING")
    up.pending_deployment = AppDeployment(
        deployment_id="d3", status=AppDeploymentStatus(state=AppDeploymentState.IN_PROGRESS)
    )
    fake = FakeApps([up])
    assert run_check(fake) == f"{DEV_APP} compute ACTIVE, deployed"
    assert "deploy" not in fake.names()


@pytest.mark.parametrize("state", ["STARTING", "STOPPING", "UPDATING", "ERROR"])
def test_other_states_are_left_alone(state):
    fake = FakeApps([app(state, deployed=False)])
    run_check(fake)
    assert fake.names() == ["get"]


def test_prod_and_scratch_are_never_touched(caplog):
    made = []
    for prefix in ("", "t3_"):
        line = run(prefix, "weather-signal-agent", 10.0, make_client=made.append)
        assert line.startswith("app check skipped")
    assert made == []


def test_no_profile_is_never_a_default_client():
    made = []
    assert "no profile" in run("dev_", "", 10.0, make_client=made.append)
    assert made == []


def test_too_late_in_the_hour_is_skipped():
    made = []
    assert "before the deadline" in run("dev_", "p", 1200.0, make_client=made.append)
    assert made == []


def test_permission_denied_logs_one_line_and_returns(caplog):
    fake = FakeApps([app("STOPPED", deployed=False)])

    def denied(*_a):
        raise PermissionDenied("User does not have CAN_MANAGE on app dev-weather-signal-ui")

    fake.start = denied
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        line = run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert line.startswith("app check failed for dev-weather-signal-ui: PermissionDenied")
    assert [r.message for r in caplog.records] == [line]


def test_one_line_when_nothing_to_do(caplog):
    fake = FakeApps([app("ACTIVE", deployed=True)])
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert [r.message for r in caplog.records] == [f"app check: {DEV_APP} compute ACTIVE, deployed"]


def test_bound_ends_before_the_deadline():
    seen = {}

    def bound(fn, seconds, name):
        seen.update(seconds=seconds, name=name)
        raise TimeoutError("app-check still running")

    line = run("dev_", "p", 900.0, make_client=lambda _p: None, bound=bound)
    assert seen == {"seconds": 1260.0 - 60.0 - 900.0, "name": "app-check"}
    assert line.startswith("app check failed")


def test_worker_hook_survives_any_error(monkeypatch, caplog):
    def boom(*_a, **_k):
        raise RuntimeError("anything")

    monkeypatch.setattr(app_check, "run", boom)
    h = SimpleNamespace(budget=SimpleNamespace(elapsed=lambda: 5.0))
    with caplog.at_level(logging.WARNING, logger="weather_signal.agent"):
        worker._app_check(h)  # type: ignore[arg-type]
    assert "app check failed: RuntimeError: anything" in caplog.text


def test_client_names_the_profile_and_short_retries(monkeypatch):
    import databricks.sdk
    import databricks.sdk.config

    monkeypatch.setattr(databricks.sdk.config, "Config", lambda **kw: kw)
    monkeypatch.setattr(databricks.sdk, "WorkspaceClient", lambda config: config)
    assert app_check.client("p") == {
        "profile": "p",
        "http_timeout_seconds": 30,
        "retry_timeout_seconds": 30,
    }


@pytest.mark.parametrize(
    ("hourly", "dry_run", "checked"),
    [(True, False, True), (True, True, False), (False, False, False)],
)
def test_only_an_hourly_writing_run_checks_and_its_code_stands(
    monkeypatch, hourly, dry_run, checked
):
    seen = []
    monkeypatch.setattr(worker, "_guarded", lambda _h: 7)
    monkeypatch.setattr(worker, "_app_check", seen.append)
    h = SimpleNamespace(hourly=hourly, args=SimpleNamespace(dry_run=dry_run))
    assert worker._hour_then_app(h) == 7  # type: ignore[arg-type]
    assert bool(seen) is checked


@pytest.mark.parametrize("status", ["UNAVAILABLE", "CRASHED"])
def test_unavailable_just_after_a_start_logs_info_that_the_app_is_coming_up(caplog, status):
    # 2026-11-25 06:50Z and 13:50Z: UNAVAILABLE right after the start, RUNNING minutes later.
    fake = FakeApps(
        [
            app("STOPPED", deployed=True),
            app("ACTIVE", deployed=True, dep="SUCCEEDED", status=status),
        ]
    )
    with caplog.at_level(logging.INFO, logger="weather_signal.agent"):
        line = run("dev_", "weather-signal-agent", 10.0, make_client=lambda _p: ws(fake))
    assert f"start sent; ACTIVE; app_status {status}, the App is coming up" in line
    assert "redeploy by hand" not in line
    assert [r.levelname for r in caplog.records] == ["INFO"]
    assert "deploy" not in fake.names()
