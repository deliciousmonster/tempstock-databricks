"""The unseeded loads, driven by their exit codes alone."""

from datetime import UTC, datetime, timedelta

import pytest

from weather_signal.bootstrap import loops
from weather_signal.bootstrap.cli import Stop


def scripted(codes):
    calls = []

    def cmd(args):
        calls.append(list(args))
        return codes.pop(0)

    return cmd, calls


def test_backfill_retries_held_once_then_finishes():
    cmd, calls = scripted([65, 0])
    loops.backfill(cmd, lambda s: None)
    assert calls == [["backfill", "--send"], ["backfill", "--send", "--retry-held"]]


def test_backfill_held_twice_is_exit_1():
    cmd, _ = scripted([65, 65])
    with pytest.raises(Stop) as e:
        loops.backfill(cmd, lambda s: None)
    assert e.value.code == 1


def test_backfill_busy_is_exit_75_without_sleeping():
    cmd, _ = scripted([75])
    slept = []
    with pytest.raises(Stop) as e:
        loops.backfill(cmd, slept.append)
    assert e.value.code == 75 and slept == []


def test_backfill_failures_sleep_and_give_up_after_six_passes():
    cmd, calls = scripted([1] * 6)
    slept = []
    with pytest.raises(Stop):
        loops.backfill(cmd, slept.append)
    assert len(calls) == 6 and slept == [600] * 6


@pytest.mark.parametrize(
    ("now", "nxt"),
    [((10, 5), (10, 20)), ((10, 20), (11, 20)), ((10, 59), (11, 20))],
)
def test_history_passes_fall_on_minute_20(now, nxt):
    t = datetime(2026, 11, 18, *now, tzinfo=UTC)
    assert loops.next_history_pass(t) == datetime(2026, 11, 18, *nxt, tzinfo=UTC)


def test_history_stops_at_its_deadline():
    clock = [datetime(2026, 11, 18, 10, 0, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=s)

    cmd, calls = scripted([1] * 100)
    with pytest.raises(Stop) as e:
        loops.history(cmd, lambda: clock[0], sleep, deadline=timedelta(hours=3))
    assert e.value.code == 1 and len(calls) == 4  # 10:00, 10:20, 11:20, 12:20
