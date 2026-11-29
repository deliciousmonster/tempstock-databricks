"""Two verify failures on a healthy dev (evidence/2026-11-29/health-check/verify): a redeploy's old
process shutting down, and a bootstrap log older than the reader phases."""

from datetime import UTC, datetime, timedelta

from tests.unit.deploy.proof_world import verified
from weather_signal.deploy import phases
from weather_signal.deploy import proof_checks as pc

DEP = "01f1ec3580531c59958105efe2af0b21"
# A redeploy as dev logged it: the old process stops after `Starting deployment`, the new one starts.
REDEPLOY = f"""\
2026-11-29T20:22:47Z [APP] INFO:     10.0.0.1:0 - "GET /api/backtest HTTP/1.1" 200 OK
2026-11-29T20:43:19Z [BUILD] [INFO] Starting deployment {DEP}...
2026-11-29T20:43:19Z [APP] INFO:     Shutting down
2026-11-29T20:43:19Z [APP] INFO:     Waiting for application shutdown.
2026-11-29T20:43:19Z [APP] INFO:     Application shutdown complete.
2026-11-29T20:43:19Z [APP] INFO:     Finished server process [144]
2026-11-29T20:43:22Z [BUILD] [INFO] Starting app with command: [python -m ws_ui]
2026-11-29T20:43:22Z [APP] INFO:     Started server process [223]
2026-11-29T20:43:22Z [APP] INFO:     Waiting for application startup.
2026-11-29T20:43:22Z [APP] INFO:     Application startup complete.
2026-11-29T20:43:24Z [BUILD] [INFO] Deployment successful
2026-11-29T20:45:08Z [APP] INFO:     10.0.0.2:0 - "GET / HTTP/1.1" 200 OK
"""
LATER_SHUTDOWN = """\
2026-11-29T21:00:00Z [APP] INFO:     Waiting for application shutdown.
2026-11-29T21:00:00Z [APP] INFO:     Application shutdown complete.
"""


def test_the_old_process_shutting_down_in_a_redeploy_passes():
    check = pc.app_log_check(REDEPLOY, DEP)
    assert check.ok, check.detail
    assert "startup complete (2026-11-29T20:43:22Z)" in check.detail


def test_a_shutdown_after_the_new_startup_still_fails():
    check = pc.app_log_check(REDEPLOY + LATER_SHUTDOWN, DEP)
    assert not check.ok
    assert f"{DEP} shut down (2026-11-29T21:00:00Z)" in check.detail


def test_a_shutdown_with_no_startup_after_it_fails():
    head = REDEPLOY.split("2026-11-29T20:43:22Z [BUILD]")[0]
    assert not pc.app_log_check(head, DEP).ok


# proof-5's bootstrap began 2026-11-24T22:55:57Z and its log has no reader or readercheck line.
PROOF5_BEGAN = datetime(2026, 11, 24, 22, 55, 57, tzinfo=UTC)
OLD_LOG = [f"{x.name}: ran" for x in phases.PHASES if x.name not in ("reader", "readercheck")]
NAMES = [x.name for x in phases.PHASES]


def test_a_bootstrap_older_than_the_reader_phases_is_not_judged_on_them():
    check = pc.phases_check("\n".join(OLD_LOG), 0, NAMES, began=PROOF5_BEGAN)
    assert check.ok, check.detail
    assert "reader, readercheck added after this bootstrap began" in check.detail


def test_a_new_bootstrap_without_readercheck_fails():
    lines = [*OLD_LOG, "reader: ran"]
    began = pc.PHASE_SINCE["readercheck"] + timedelta(seconds=1)
    check = pc.phases_check("\n".join(lines), 0, NAMES, began=began)
    assert not check.ok
    assert "no line for readercheck" in check.detail


def test_a_bootstrap_between_the_two_phases_owes_reader_only():
    began = pc.PHASE_SINCE["reader"] + timedelta(minutes=1)
    assert not pc.phases_check("\n".join(OLD_LOG), 0, NAMES, began=began).ok
    check = pc.phases_check("\n".join([*OLD_LOG, "reader: ran"]), 0, NAMES, began=began)
    assert check.ok and "readercheck added after" in check.detail


def test_verify_passes_a_pre_reader_bootstrap_log(p, ws):
    """The proof world's bootstrap began 2026-11-18, before either reader phase existed."""
    rc, checks = verified(p, ws, OLD_LOG)
    assert checks["bootstrap phases"]["ok"], checks["bootstrap phases"]["detail"]
    assert rc == 0
