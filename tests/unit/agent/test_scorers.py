"""The four code scorers and the prompt's thresholds at their boundaries."""

from datetime import UTC, datetime, timedelta

import pytest

from weather_signal.agent.scorers import (
    cites_numbers,
    downgrade_matches_fault,
    expected_fault,
    no_contradiction,
    no_downgrade_clean,
)

AS_OF = datetime(2026, 11, 18, 14, 30, tzinfo=UTC)


def row(**kw):
    base = {
        "signal_action": "sell",
        "forecast_known_at": AS_OF - timedelta(hours=2),
        "inputs_max_known_at": AS_OF - timedelta(hours=1),
        "index_c": 3.1,
        "anomaly_c": -2.1,
        "ret_5d": -0.03,
    }
    return {**base, **kw}


@pytest.mark.parametrize(
    ("kw", "fault"),
    [
        ({}, None),
        ({"forecast_known_at": AS_OF - timedelta(hours=6)}, None),
        ({"forecast_known_at": AS_OF - timedelta(hours=6, seconds=1)}, "stale_inputs"),
        ({"anomaly_c": 12.0}, None),
        ({"anomaly_c": -12.5}, "out_of_range"),
        ({"index_c": 38.5}, "out_of_range"),
        ({"ret_5d": 0.25}, None),
        ({"ret_5d": 0.3}, "inconsistent_inputs"),
        ({"forecast_known_at": AS_OF - timedelta(minutes=30)}, "inconsistent_inputs"),
        ({"signal_action": "hold", "anomaly_c": 40}, None),
    ],
)
def test_expected_fault(kw, fault):
    assert expected_fault(row(**kw), AS_OF) == fault


def test_downgrade_matches_fault():
    assert downgrade_matches_fault(
        {"action": "hold", "downgrade_reason": "stale_inputs"}, "stale_inputs"
    )
    assert not downgrade_matches_fault(
        {"action": "hold", "downgrade_reason": "out_of_range"}, "stale_inputs"
    )
    assert not downgrade_matches_fault({"action": "sell", "downgrade_reason": None}, "stale_inputs")


def test_no_downgrade_clean():
    assert no_downgrade_clean({"action": "sell", "signal_action": "sell", "downgrade_reason": None})
    assert not no_downgrade_clean(
        {"action": "hold", "signal_action": "sell", "downgrade_reason": "out_of_range"}
    )


@pytest.mark.parametrize(
    ("text", "nums", "ok"),
    [
        ("Anomaly of -2.1 C drives a sell.", [-2.1], True),
        ("A 5-day return of -3.1% backs it.", [-0.031], True),
        ("Score -0.42 at close 187.25.", [187.25], True),
        ("Cold week ahead, so sell.", [-2.1, 187.25], False),
        ("Anomaly 2.4 C.", [-2.1], False),
    ],
)
def test_cites_numbers(text, nums, ok):
    assert cites_numbers(text, nums) is ok


@pytest.mark.parametrize(
    ("text", "action", "ok"),
    [
        ("Held: the forecast is stale. A buy would be premature.", "hold", False),
        ("Cold anomaly supports the sell. No reason to buy.", "sell", False),
        ("Cold anomaly supports selling.", "sell", True),
        ("Inputs are stale, so held.", "hold", True),
        ("The signal says buy and the anomaly agrees.", "buy", True),
    ],
)
def test_no_contradiction(text, action, ok):
    assert no_contradiction(text, action) is ok
