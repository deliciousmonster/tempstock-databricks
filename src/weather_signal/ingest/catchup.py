"""The ingest job's catch-up: each source from its newest landed slot to now, inside a budget.

The raw volume may hold a seeded archive that ends days or months back. A catch-up run reads the
newest envelope per source (per ticker for Yahoo) and fetches the gap after it: ERA5 and Previous
Runs in backfill's chunks under a weighted budget, Yahoo as one full history per stale ticker.
A weather source with nothing landed is left to the data folder's fetch; a ticker with no history
gets its full one. Alpha Vantage keeps its own ledger.
"""

from __future__ import annotations

import gzip
import json
import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol

from weather_signal import config
from weather_signal.ingest import backfill, hourly, yahoo_history
from weather_signal.ingest.fetch import Transport
from weather_signal.ingest.files import Outcome, Presence, Unreadable
from weather_signal.ingest.om_budget import Ledger
from weather_signal.sessions import Calendar

log = logging.getLogger(__name__)
# Weighted Open-Meteo units per catch-up run; one ERA5 year is ~391, the free day is 7000.
BUDGET = 2000.0
ERA5_LAG = timedelta(days=8)
PREVIOUS_RUNS_LAG = timedelta(days=2)
# More sessions than this with the newest close unsettled since the last landing: broken.
SETTLE_SESSIONS = 3


class Volume(Protocol):
    def put_if_absent(self, path: str, data: bytes) -> Outcome: ...
    def exists(self, path: str) -> Presence: ...
    def read(self, path: str) -> bytes | None: ...
    def list(self, path: str) -> list[tuple[str, bool]]: ...
    def delete(self, path: str) -> bool: ...


def slot_end(slot: str) -> date:
    """The last day a slot holds: `a..b` is b; a steady slot (a day or an hour) holds the day before."""
    if ".." in slot:
        return date.fromisoformat(slot.split("..", 1)[1])
    return date.fromisoformat(slot[:10]) - timedelta(days=1)


def _leaves(vol: Volume, path: str, depth: int) -> Iterator[str]:
    """Dated folders `yyyy/mm/dd/hh` under `path`, newest first."""
    if depth == 0:
        yield path
        return
    for name, is_dir in sorted(vol.list(path), reverse=True):
        if is_dir:
            yield from _leaves(vol, f"{path}/{name}", depth - 1)


def newest(vol: Volume, root: str, source: str, ticker: str | None = None) -> date | None:
    """The latest slot end in the newest folder holding a matching envelope; None when none does."""
    for leaf in _leaves(vol, f"{root}/{source}", 4):
        ends = []
        for name, is_dir in vol.list(leaf):
            data = None if is_dir else vol.read(f"{leaf}/{name}")
            if data is None:
                continue
            env: dict[str, Any] = json.loads(gzip.decompress(data))
            url = str((env.get("request") or {}).get("endpoint") or "")
            if ticker is None or url.rstrip("/").rsplit("/", 1)[-1] == ticker:
                ends.append(slot_end(str(env["slot"])))
        if ends:
            return max(ends)
    return None


def weather_plan(ends: dict[str, date | None], today: date) -> list[backfill.Chunk]:
    """The chunks after each source's newest end, oldest first, cut to `BUDGET`."""
    out, spent = [], 0.0
    for c in weather_gap(ends, today):
        if spent + c.cost > BUDGET:
            break
        out.append(c)
        spent += c.cost
    return out


def weather_gap(ends: dict[str, date | None], today: date) -> list[backfill.Chunk]:
    """Every chunk after each source's newest end, oldest first; a source with nothing landed has none."""
    work: list[backfill.Chunk] = []
    era5, prev = ends.get("open-meteo-era5"), ends.get("open-meteo-previous-runs")
    if era5 is not None:
        work += backfill.chunks(
            "open-meteo-era5", era5 + timedelta(days=1), today - ERA5_LAG, 365, 3
        )
    if prev is not None:
        start = prev + timedelta(days=1)
        work += backfill.chunks("open-meteo-previous-runs", start, today - PREVIOUS_RUNS_LAG, 14, 8)
    return sorted(work, key=lambda c: c.start)


@dataclass
class Report:
    ends: dict[str, str] = field(default_factory=dict)
    planned: int = 0
    landed: int = 0
    failed: int = 0
    deferred: int = 0  # chunks past the budget; the next 03:05 run starts from them
    left: list[str] = field(default_factory=list)
    settling: list[str] = field(default_factory=list)  # newest close not settled: no failure


def run(
    vol: Volume,
    n: config.Names,
    transport: Transport,
    cal: Calendar,
    now: datetime,
    clock: Callable[[], datetime],
    sleep: Callable[[float], None],
    tickers: tuple[str, ...] = config.TICKERS,
) -> Report:
    rep = Report()
    ends = {s: newest(vol, n.raw, s) for s in backfill.SOURCES}
    rep.ends = {s: str(e) for s, e in ends.items()}
    work = weather_plan(ends, now.date())
    rep.planned = len(work)
    rep.deferred = len(weather_gap(ends, now.date())) - len(work)
    driver = backfill.Driver(Ledger(), clock, sleep)

    def one(c: backfill.Chunk) -> bool:
        got = backfill.fetch_checked(c, transport, backfill.Report())
        if got is None:
            rep.failed += 1
            return False
        endpoint, params = backfill.request(c)
        slot_time = datetime.combine(c.start, datetime.min.time(), tzinfo=UTC)
        put = hourly.land(vol, n.raw, c.source, endpoint, params, c.slot, slot_time, *got)
        rep.landed += put == "created"
        return put == "created"

    driver.run(work, lambda c: vol.exists(backfill.landing(n.raw, c)) == "present", one)
    _prices(vol, n, transport, cal, now, tickers, rep)
    return rep


def _prices(
    vol: Volume, n: config.Names, transport: Transport, cal: Calendar, now: datetime,
    tickers: tuple[str, ...], rep: Report,
) -> None:  # fmt: skip
    """A full history for each ticker whose newest one ends before the last closed session.
    A volume that cannot be read fails that ticker alone."""
    due = cal.latest_closed_before(now)
    attempt = yahoo_history.attempt_for(vol, n, transport, cal, now)
    for t in tickers:
        try:
            end = newest(vol, n.raw, "yahoo", t)
            rep.ends[f"yahoo {t}"] = str(end)
            if end is not None and end >= due:
                continue
            rep.planned += 1
            got, why = attempt(t)
            if got == "valid":
                rep.landed += 1
            elif got == "settling" and unsettled_sessions(vol, n, t, end, due) <= SETTLE_SESSIONS:
                rep.settling.append(f"yahoo {t}: {why}")
            else:
                rep.failed += 1
                rep.left.append(f"yahoo {t}: {why}" + (f"; landed through {end}" if end else ""))
        except Unreadable as err:
            rep.failed += 1
            rep.left.append(f"yahoo {t}: {err} not readable")
        except Unwritten as err:
            rep.failed += 1
            rep.left.append(f"yahoo {t}: {err} not written")


class Unwritten(Exception):
    """A settling mark whose write neither landed nor found it there: the count cannot be trusted."""


def unsettled_sessions(
    vol: Volume, n: config.Names, ticker: str, end: date | None, due: date
) -> int:
    """Mark `due` as seen unsettled, then count the marked sessions after the last landing `end`.
    A stale seed counts one; a feed that never settles counts one more each session. Marks at or
    before `end` are deleted: a landing since then means they never count again."""
    root = f"{n.ledger}/settling/yahoo/{ticker}"
    if vol.put_if_absent(f"{root}/{due}", f"{due}\n".encode()) == "unknown":
        raise Unwritten(f"{root}/{due}")
    marks = _marks(vol, root)
    for name, d in marks.items():
        if end is not None and d <= end:
            vol.delete(f"{root}/{name}")  # one left behind is pruned at the next count
    return sum(end is None or d > end for d in marks.values())


def _marks(vol: Volume, root: str) -> dict[str, date]:
    """The sessions marked under `root`, by file name; a name that is not a date is not a mark."""
    out: dict[str, date] = {}
    for name, is_dir in vol.list(root):
        try:
            out |= {} if is_dir else {name: date.fromisoformat(name)}
        except ValueError:
            continue
    return out
