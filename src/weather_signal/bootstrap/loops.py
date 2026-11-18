"""The quota-bound loads of an unseeded run: backfill and history, driven by their exit codes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta

from weather_signal.bootstrap.cli import Stop
from weather_signal.ingest.backfill import HELD_EXIT

BUSY = 75
FAIL_SLEEP_S = 600
HISTORY_MINUTE = 20

Command = Callable[[Sequence[str]], int]


def backfill(cmd: Command, sleep: Callable[[float], None], passes: int = 6) -> None:
    """0 done; 65 retries held chunks once at once; 75 stops; 1 sleeps, at most `passes` times."""
    retried = False
    for _ in range(passes):
        rc = cmd(["backfill", "--send", "--retry-held"] if retried else ["backfill", "--send"])
        if rc == 0:
            return
        if rc == BUSY:
            raise Stop(BUSY, "backfill: another sender holds the Open-Meteo ledger lock")
        if rc == HELD_EXIT:
            if retried:
                raise Stop(1, "backfill: chunks held twice; read the held list and decide")
            retried = True
            continue
        sleep(FAIL_SLEEP_S)
    raise Stop(1, f"backfill: not done after {passes} passes")


def next_history_pass(now: datetime) -> datetime:
    at = now.replace(minute=HISTORY_MINUTE, second=0, microsecond=0)
    return at if at > now else at + timedelta(hours=1)


def history(
    cmd: Command,
    now: Callable[[], datetime],
    sleep: Callable[[float], None],
    deadline: timedelta = timedelta(hours=72),
) -> None:
    """One pass each :20 UTC until every ticker has landed, or the deadline."""
    end = now() + deadline
    while True:
        rc = cmd(["history"])
        if rc == 0:
            return
        if rc == BUSY:
            raise Stop(BUSY, "history: another pass holds its state lock")
        t = now()
        nxt = next_history_pass(t)
        if nxt > end:
            raise Stop(1, "history: not every ticker landed before the deadline")
        sleep((nxt - t).total_seconds())
