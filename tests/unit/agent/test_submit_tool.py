"""`submit_recommendation`: the handler refuses what the schema forbids, and the schema says so first."""

import pytest

from weather_signal.agent.tools import Session, get_prices, refusal, schemas, submit

OK = "Signal sell at score -0.42; anomaly -2.1 C and a 5-day return of -3.1%."


def session():
    return Session(
        inputs={"2026-11-18": {"signal_action": "sell"}, "2026-11-19": {"signal_action": "hold"}},
        prices=[{"close": float(i)} for i in range(40)],
    )


def test_accepts_and_records():
    s = session()
    out = submit(s, {"target_date": "2026-11-18", "downgrade": False, "rationale": OK})
    assert "is_error" not in out
    assert s.proposals["2026-11-18"].downgrade is False


@pytest.mark.parametrize(
    ("args", "why"),
    [
        ({"target_date": "2026-12-01", "downgrade": False, "rationale": OK}, "unknown target_date"),
        (
            {
                "target_date": "2026-11-18",
                "downgrade": True,
                "reason": "llm_unavailable",
                "rationale": OK,
            },
            "reason must be",
        ),
        ({"target_date": "2026-11-18", "downgrade": True, "rationale": OK}, "needs a reason"),
        (
            {
                "target_date": "2026-11-19",
                "downgrade": True,
                "reason": "stale_inputs",
                "rationale": OK,
            },
            "already hold",
        ),
        (
            {"target_date": "2026-11-18", "downgrade": False, "rationale": "too short"},
            "rationale must be",
        ),
        (
            {"target_date": "2026-11-18", "downgrade": False, "rationale": "x" * 601},
            "rationale must be",
        ),
        ({"target_date": "2026-11-18", "downgrade": "yes", "rationale": OK}, "boolean"),
    ],
)
def test_refuses(args, why):
    s = session()
    out = submit(s, args)
    assert out["is_error"] is True
    assert why in out["content"][0]["text"]
    assert s.proposals == {}


def test_second_submit_for_a_date_refused():
    s = session()
    submit(s, {"target_date": "2026-11-18", "downgrade": False, "rationale": OK})
    again = {
        "target_date": "2026-11-18",
        "downgrade": True,
        "reason": "stale_inputs",
        "rationale": OK,
    }
    assert "one per date" in refusal(s, again)
    assert s.proposals["2026-11-18"].downgrade is False


def test_schema_carries_enums_and_bounds():
    sch = schemas(["2026-11-18"])["submit_recommendation"]
    props = sch["properties"]
    assert props["target_date"]["enum"] == ["2026-11-18"]
    assert props["reason"]["enum"] == ["stale_inputs", "out_of_range", "inconsistent_inputs"]
    assert (props["rationale"]["minLength"], props["rationale"]["maxLength"]) == (40, 600)
    assert "action" not in props
    assert schemas([])["get_prices"]["properties"]["days"] == {
        "type": "integer",
        "minimum": 1,
        "maximum": 30,
    }


@pytest.mark.parametrize("days", [0, 31, True, "5"])
def test_get_prices_bounds(days):
    assert get_prices(session(), {"days": days})["is_error"] is True
