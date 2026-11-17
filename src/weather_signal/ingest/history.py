"""The one-time Yahoo histories (F7): per ticker, backed off across runs, retried until each lands."""

from __future__ import annotations

import json
import logging
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Literal

log = logging.getLogger(__name__)

FIRST_STEP = timedelta(minutes=10)
MAX_STEP = timedelta(hours=6)
INVALID_RETRY_AT = time(4, 20)
STATE_PATH = Path.home() / ".local/state/weather-signal/history.json"

Fetched = Literal["valid", "invalid", "throttled"]


@dataclass
class TickerState:
    status: str = "pending"
    next_at: str | None = None
    step_s: float = 0.0
    throttled: int = 0
    invalid: int = 0
    invalid_logged: bool = False
    pending_since: str | None = None
    last_reason: str = ""


def load(path: Path) -> dict[str, TickerState]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: TickerState(**v) for k, v in raw.items()}


def save(path: Path, state: dict[str, TickerState]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: asdict(v) for k, v in state.items()}, indent=1), encoding="utf-8")
    tmp.replace(path)


def next_invalid_retry(now: datetime) -> datetime:
    at = datetime.combine(now.date(), INVALID_RETRY_AT, tzinfo=UTC)
    return at if at > now else at + timedelta(days=1)


def step(
    st: TickerState,
    ticker: str,
    now: datetime,
    attempt: Callable[[str], tuple[Fetched, str]],
    rng: random.Random,
) -> TickerState:
    """One attempt for one ticker when it is due; a landed ticker is never fetched again."""
    if st.status == "landed":
        return st
    if st.pending_since is None:
        st.pending_since = now.isoformat()
    if st.next_at is not None and now < datetime.fromisoformat(st.next_at):
        return st
    outcome, reason = attempt(ticker)
    st.last_reason = reason
    if outcome == "valid":
        st.status, st.next_at = "landed", None
        return st
    if outcome == "invalid":
        st.invalid += 1
        if not st.invalid_logged:
            log.warning("history_invalid %s: %s", ticker, reason)
            st.invalid_logged = True
        st.next_at = next_invalid_retry(now).isoformat()
        return st
    st.throttled += 1
    step_s = FIRST_STEP.total_seconds() if st.step_s == 0 else st.step_s * 2
    st.step_s = min(step_s, MAX_STEP.total_seconds())
    st.next_at = (now + timedelta(seconds=st.step_s * (1 + rng.uniform(0, 0.1)))).isoformat()
    return st


def run(
    path: Path,
    tickers: tuple[str, ...],
    now: datetime,
    attempt: Callable[[str], tuple[Fetched, str]],
    rng: random.Random | None = None,
) -> dict[str, TickerState]:
    state = load(path)
    rng = rng or random.Random()
    for t in tickers:
        state[t] = step(state.get(t, TickerState()), t, now, attempt, rng)
    save(path, state)
    return state


def summary(state: dict[str, TickerState], now: datetime) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for t, s in state.items():
        days = 0.0
        if s.status != "landed" and s.pending_since:
            days = (now - datetime.fromisoformat(s.pending_since)).total_seconds() / 86400
        out[t] = {
            "status": s.status,
            "pending_days": round(days, 2),
            "throttled": s.throttled,
            "invalid": s.invalid,
        }
    return out
