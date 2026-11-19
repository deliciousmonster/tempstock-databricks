"""The one-time Yahoo histories (F7): per ticker, backed off across runs, retried until each lands."""

from __future__ import annotations

import json
import logging
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Literal

from weather_signal import config
from weather_signal.calendar import Calendar
from weather_signal.config import BENCHMARK_FIRST, HISTORY_START
from weather_signal.http import FetchFailed, Transport
from weather_signal.ingest import envelope, job, sources, validate
from weather_signal.ingest.files import Outcome, Store
from weather_signal.ingest.lock import Busy as Busy
from weather_signal.ingest.lock import sender_lock

log = logging.getLogger(__name__)

FIRST_STEP = timedelta(minutes=10)
MAX_STEP = timedelta(hours=6)
INVALID_RETRY_AT = time(4, 20)
STATE_PATH = Path.home() / ".local/state/weather-signal/history.json"

# `settling` is retried on the throttled backoff: the newest close is not in the source yet.
Fetched = Literal["valid", "invalid", "throttled", "settling"]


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
    landed_path: str | None = None


def _targets(path: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """State per target (volume root); a file from before targets is kept under `untargeted`."""
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw["targets"] if "targets" in raw else {"untargeted": raw}


def load(path: Path, target: str = "") -> dict[str, TickerState]:
    """A target's state; a new target adopts the old file's, whose landings carry no path to trust."""
    every = _targets(path)
    own = every.get(target, every.get("untargeted", {}))
    return {k: TickerState(**v) for k, v in own.items()}


def save(path: Path, state: dict[str, TickerState], target: str = "") -> None:
    every = _targets(path)
    every[target] = {k: asdict(v) for k, v in state.items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"targets": every}, indent=1), encoding="utf-8")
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
        st.status, st.next_at, st.landed_path = "landed", None, reason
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
    target: str = "",
    still_landed: Callable[[TickerState], bool] = lambda st: True,
) -> dict[str, TickerState]:
    """Saved after each ticker, so a later ticker's exception loses no earlier landing."""
    state = load(path, target)
    rng = rng or random.Random()
    for t in tickers:
        st = state.get(t, TickerState())
        if st.status == "landed" and not still_landed(st):
            log.warning("history %s: landing gone from the volume, fetching again", t)
            st = TickerState()
        state[t] = step(st, t, now, attempt, rng)
        save(path, state, target)
    return state


def exit_code(state: dict[str, TickerState], tickers: tuple[str, ...]) -> int:
    """Red until every ticker has landed, so a scheduler shows the load as unfinished."""
    return 0 if all(t in state and state[t].status == "landed" for t in tickers) else 1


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


def start_for(ticker: str) -> date:
    """The ticker's first session or HISTORY_START, whichever is later; its fetch, check and slot."""
    return max(HISTORY_START, BENCHMARK_FIRST.get(ticker, HISTORY_START))


def attempt_for(
    files: Store, n: config.Names, transport: Transport, cal: Calendar, now: datetime
) -> Callable[[str], tuple[Fetched, str]]:
    """One Yahoo call: 2xx and a full history lands; a fetch failure or unknown landing is throttled."""
    src = sources.YahooChartDaily(transport)
    end = now.astimezone(UTC).date()

    def attempt(ticker: str) -> tuple[Fetched, str]:
        start = start_for(ticker)
        slot = f"{start.isoformat()}..{end.isoformat()}"
        slot_time = datetime.combine(start, time(0), tzinfo=UTC)
        try:
            resp = src.fetch(ticker, start, end)
        except FetchFailed as err:
            return "throttled", err.reason
        v = validate.history(resp.body, resp.fetched_at, cal, start)
        if not v.ok:
            return ("settling" if v.flag == validate.SETTLING else "invalid"), v.reason
        url = sources.YAHOO.format(ticker=ticker)
        params = src.params(start, end)
        put = job.land(files, n.raw, "yahoo", url, params, slot, slot_time, resp)
        if put == "unknown":
            return "throttled", "landing unknown"
        key = envelope.landing_key("yahoo", url, params, slot)
        return "valid", envelope.landing_path(n.raw, "yahoo", slot_time, key)

    return attempt


def run_command(
    files: Store,
    n: config.Names,
    transport: Transport,
    cal: Calendar,
    path: Path,
    now: datetime,
    tickers: tuple[str, ...] = config.TICKERS,
) -> dict[str, TickerState]:
    """One pass over the due tickers, then the summary; raises Busy while another pass runs."""
    with sender_lock(path):
        attempt = attempt_for(files, n, transport, cal, now)
        state = run(path, tickers, now, attempt, target=n.raw, still_landed=_in(files))
        write_summary(files, n, state, now)
    return state


def _in(files: Store) -> Callable[[TickerState], bool]:
    """A landing with no path, or absent, is not trusted; unknown keeps it, since it sends nothing."""
    return lambda st: st.landed_path is not None and files.exists(st.landed_path) != "absent"


def write_summary(
    files: Store, n: config.Names, state: dict[str, TickerState], now: datetime
) -> Outcome:
    t = now.astimezone(UTC)
    body = json.dumps(summary(state, now), sort_keys=True).encode()
    return files.put_if_absent(f"{n.ledger}/yahoo/{t:%Y-%m-%d}/{t:%H}.json", body)
