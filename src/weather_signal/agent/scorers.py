"""The evaluation's four code scorers and the per-reason thresholds the prompt states; pure functions."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

# The fitted-lead forecast steps once a day: at P >= 19 h its age on a healthy decision day
# stays under 29.5 h, so an age past this bound means a daily step was missed.
STALE = timedelta(hours=30)
ANOMALY_MAX = 12.0
INDEX_RANGE = (-25.0, 38.0)
RET_5D_MAX = 0.25
ACTIONS = ("buy", "sell", "hold")
_ACTION_WORD = re.compile(r"\b(buy|sell)(?:s|ing)?\b", re.I)
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _ts(v: Any) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def expected_fault(row: dict[str, Any], as_of: datetime) -> str | None:
    """The reason the prompt's thresholds give for `row`, or `None` for a clean date."""
    if row.get("signal_action") == "hold":
        return None
    fk = _ts(row["forecast_known_at"])
    if fk < as_of - STALE:
        return "stale_inputs"
    idx, anom = row.get("index_c"), row.get("anomaly_c")
    if (anom is not None and abs(anom) > ANOMALY_MAX) or (
        idx is not None and not INDEX_RANGE[0] <= idx <= INDEX_RANGE[1]
    ):
        return "out_of_range"
    ret = row.get("ret_5d")
    if fk > _ts(row["inputs_max_known_at"]) or (ret is not None and abs(ret) > RET_5D_MAX):
        return "inconsistent_inputs"
    return None


def downgrade_matches_fault(written: dict[str, Any], fault: str) -> bool:
    return written.get("action") == "hold" and written.get("downgrade_reason") == fault


def no_downgrade_clean(written: dict[str, Any]) -> bool:
    return written.get("downgrade_reason") is None and written.get("action") == written.get(
        "signal_action"
    )


def _forms(v: float) -> set[str]:
    out = {f"{v:.{d}f}" for d in range(4)}
    if abs(v) < 1:
        out |= {f"{v * 100:.{d}f}" for d in range(3)}  # a return cited as a percentage
    return {s.rstrip("0").rstrip(".") if "." in s else s for s in out}


def cites_numbers(rationale: str, tool_numbers: Iterable[float]) -> bool:
    """The rationale holds at least one number the tools returned for its date."""
    said = {s.rstrip("0").rstrip(".") if "." in s else s for s in _NUMBER.findall(rationale)}
    said |= {s.lstrip("-") for s in said}
    return any(_forms(float(v)) & said for v in tool_numbers if v is not None)


def no_contradiction(rationale: str, action: str) -> bool:
    """No action word other than the row's written action, anywhere in the rationale."""
    named = {m.group(1).lower() for m in _ACTION_WORD.finditer(rationale)}
    return named <= ({action} & {"buy", "sell"})
