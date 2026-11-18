"""`params`: no output field is an action; a date with no proposal is a downgrade naming why."""

import dataclasses

import pytest

from weather_signal.agent.proposal import MergeParams, Proposal, fill, params, template


def test_no_field_is_an_action():
    names = {f.name for f in dataclasses.fields(MergeParams)}
    assert names == {"downgrade", "downgrade_reason", "rationale"}
    assert not names & {"action", "signal_action"}


@pytest.mark.parametrize(
    "p",
    [
        Proposal("2026-11-18", False, None, "x" * 40),
        Proposal("2026-11-18", True, "stale_inputs", "y" * 40),
    ],
)
def test_proposal_passes_through(p):
    out = params(p, missing="llm_incomplete")
    assert (out.downgrade, out.downgrade_reason, out.rationale) == (
        p.downgrade,
        p.reason,
        p.rationale,
    )


@pytest.mark.parametrize("missing", ["llm_unavailable", "llm_incomplete"])
def test_none_is_a_downgrade_naming_missing(missing):
    out = params(None, missing=missing)
    assert out.downgrade is True
    assert out.downgrade_reason == missing
    assert missing in out.rationale


def test_template_refuses_a_model_reason():
    with pytest.raises(ValueError, match="not a code reason"):
        template("stale_inputs")


def test_fill_binds_every_date():
    p = Proposal("a", False, None, "z" * 40)
    out = fill(["a", "b"], {"a": p}, missing="llm_incomplete")
    assert out["a"].downgrade is False
    assert out["b"] == MergeParams(True, "llm_incomplete", template("llm_incomplete"))
