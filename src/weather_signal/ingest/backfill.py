"""The Mac's Open-Meteo backfill: chunks, a weighted budget under the free ceilings, resume by key."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from weather_signal.http import ONE_SHOT, FetchFailed, RawResponse, Transport
from weather_signal.ingest import envelope, job, sources, validate
from weather_signal.ingest.files import Store
from weather_signal.ingest.lock import Busy as Busy
from weather_signal.ingest.lock import sender_lock
from weather_signal.ingest.om_cost import weighted_cost
from weather_signal.ingest.om_ledger import Ceilings, Ledger, append_local

log = logging.getLogger(__name__)
LEDGER_PATH = Path.home() / ".local/state/weather-signal/om-ledger.jsonl"
SOURCES = ("open-meteo-era5", "open-meteo-previous-runs")
RETRY_LAST = ("invalid", "failed")
ERA5_TAIL_GRID_DAYS = 7
MAX_INVALID = 3
HELD_EXIT = 65

ERA5_START = date(1961, 1, 1)
# Anchored at slots already landed, so a landed chunk is never re-cut
ERA5_SEGMENTS = ((date(1991, 1, 1), date(2007, 12, 27)), (date(2007, 12, 28), date(2013, 6, 26)))
ERA5_RECENT_START = date(2013, 6, 27)
PREVIOUS_RUNS_START = date(2021, 3, 24)


@dataclass(frozen=True)
class Chunk:
    source: str
    start: date
    end: date
    variables: int
    locations: int = 50

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def cost(self) -> float:
        return weighted_cost(self.locations, self.days, self.variables)

    @property
    def slot(self) -> str:
        return f"{self.start.isoformat()}..{self.end.isoformat()}"


def chunks(
    source: str, start: date, end: date, span_days: int, variables: int, grid: int = 1
) -> Iterator[Chunk]:
    """Full spans, then a tail cut to whole `grid` days, so its key holds for `grid` days."""
    d = start
    while d <= end:
        e = d + timedelta(days=span_days - 1)
        if e > end:
            whole = ((end - d).days + 1) // grid
            if whole == 0:
                return
            e = d + timedelta(days=whole * grid - 1)
        yield Chunk(source, d, e, variables)
        d = e + timedelta(days=1)


def year_chunks(source: str, first: int, last: int, variables: int) -> Iterator[Chunk]:
    """One chunk per calendar year, `first` to `last` inclusive."""
    for y in range(first, last + 1):
        yield Chunk(source, date(y, 1, 1), date(y, 12, 31), variables)


def plan(today: date) -> list[Chunk]:
    """ERA5's tail (~350 weighted) moves weekly; Previous Runs' (50) daily, leaving no day unspanned."""
    src = "open-meteo-era5"
    era5 = [
        *year_chunks(src, ERA5_START.year, ERA5_SEGMENTS[0][0].year - 1, 3),
        *(c for start, end in ERA5_SEGMENTS for c in chunks(src, start, end, 365, 3)),
        *chunks(src, ERA5_RECENT_START, today - timedelta(days=8), 365, 3, ERA5_TAIL_GRID_DAYS),
    ]
    prev = chunks("open-meteo-previous-runs", PREVIOUS_RUNS_START, today - timedelta(days=2), 14, 8)
    return [*era5, *prev]


@dataclass
class Driver:
    ledger: Ledger
    now: Callable[[], datetime]
    sleep: Callable[[float], None]
    caps: Ceilings = Ceilings()

    def run(
        self,
        work: list[Chunk],
        exists: Callable[[Chunk], bool],
        send: Callable[[Chunk], bool],
        limit: int | None = None,
    ) -> int:
        """Send every chunk not already landed, at most `limit`; returns the number sent."""
        sent = 0
        for c in work:
            if limit is not None and sent >= limit:
                break
            if exists(c):
                continue
            at = self.ledger.earliest_send(self.now(), c.cost, self.caps)
            wait = (at - self.now()).total_seconds()
            if wait > 0:
                self.sleep(wait)
            send(c)
            self.ledger.add(self.now(), c.cost)
            sent += 1
        return sent


def select(work: list[Chunk], source: str | None) -> list[Chunk]:
    return [c for c in work if source is None or c.source == source]


def request(c: Chunk) -> tuple[str, dict[str, str]]:
    if c.source == "open-meteo-era5":
        return sources.ARCHIVE, sources.era5_params(sources.metros(), c.start, c.end)
    return sources.PREVIOUS_RUNS, sources.previous_runs_params(sources.metros(), c.start, c.end)


def _slot_time(c: Chunk) -> datetime:
    return datetime.combine(c.start, time(0), tzinfo=UTC)


def landing(root: str, c: Chunk) -> str:
    """The chunk's path: its source, its first day, and the key of its request and span."""
    endpoint, params = request(c)
    key = envelope.landing_key(c.source, endpoint, params, c.slot)
    return envelope.landing_path(root, c.source, _slot_time(c), key)


def check(c: Chunk, body: bytes) -> validate.Verdict:
    """Shaped to the chunk's span, not the steady 9 hourly or 14 daily days."""
    if c.source == "open-meteo-era5":
        return validate.guarded(lambda: validate.era5_chunk(body, start=c.start, end=c.end))
    return validate.guarded(lambda: validate.previous_runs_backfill(body, start=c.start, end=c.end))


@dataclass
class Report:
    landed: int = 0
    present: int = 0
    unknown: int = 0
    invalid: int = 0
    failed: int = 0
    held: int = 0


Seen = dict[tuple[str, str], tuple[int, str, int]]


def outcomes(ledger_path: Path) -> Seen:
    """Each chunk's last outcome, the line it is on, and how many invalid outcomes end its run."""
    out: Seen = {}
    if not ledger_path.exists():
        return out
    for i, line in enumerate(ledger_path.read_text(encoding="utf-8").splitlines()):
        r = json.loads(line) if '"outcome"' in line else {}
        if "outcome" in r:
            key = (r["source"], r["slot"])
            run = out.get(key, (0, "", 0))[2] + 1 if r["outcome"] == "invalid" else 0
            out[key] = (i, r["outcome"], run)
    return out


def exit_code(rep: Report) -> int:
    """1 for anything a rerun may clear; HELD_EXIT (EX_DATAERR) when only held chunks remain."""
    if rep.failed + rep.invalid + rep.unknown:
        return 1
    return HELD_EXIT if rep.held else 0


def held(work: list[Chunk], last: Seen) -> list[Chunk]:
    """Chunks invalid on their last MAX_INVALID tries: they wait for `--retry-held`."""
    return [c for c in work if last.get((c.source, c.slot), (0, "", 0))[2] >= MAX_INVALID]


def order(work: list[Chunk], last: Seen) -> list[Chunk]:
    """Fresh chunks first in plan order; a chunk that last failed or was invalid after, oldest first."""
    seen = [last.get((c.source, c.slot), (-1, "", 0)) for c in work]
    fresh = [c for c, (_, o, _) in zip(work, seen, strict=True) if o not in RETRY_LAST]
    retry = [(i, c) for c, (i, o, _) in zip(work, seen, strict=True) if o in RETRY_LAST]
    return fresh + [c for _, c in sorted(retry, key=lambda x: x[0])]


def record(ledger_path: Path, at: datetime, c: Chunk, outcome: str) -> None:
    line = {"at": at.isoformat(), "cost": 0.0, "why": "outcome", "source": c.source}
    line |= {"slot": c.slot, "outcome": outcome}
    with ledger_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


def _todo(
    work: list[Chunk],
    ledger_path: Path,
    retry_held: bool,
    rep: Report,
    absent: Callable[[Chunk], bool],
) -> list[Chunk]:
    """Held chunks leave the pass; one now on the volume is not held and the driver counts it."""
    last = outcomes(ledger_path)
    stuck = [] if retry_held else [c for c in held(work, last) if absent(c)]
    for c in stuck:
        log.warning("backfill %s %s held: invalid %d times", c.source, c.slot, MAX_INVALID)
    rep.held = len(stuck)
    return [c for c in order(work, last) if c not in stuck]


def _fetch_checked(
    c: Chunk, transport: Transport, rep: Report
) -> tuple[RawResponse, str | None] | None:
    """The chunk's response and its flag when it fetched and validated; None, counted, otherwise."""
    endpoint, params = request(c)
    try:
        resp = sources.open_meteo(endpoint, params, transport, policy=ONE_SHOT)
    except FetchFailed as err:
        log.warning("backfill %s %s not fetched: %s", c.source, c.slot, err.reason)
        rep.failed += 1
        return None
    v = check(c, resp.body)
    if not v.ok:
        log.warning("backfill %s %s not landed: %s", c.source, c.slot, v.reason)
        rep.invalid += 1
        return None
    return resp, v.flag


def send(
    files: Store,
    root: str,
    transport: Transport,
    work: list[Chunk],
    now: Callable[[], datetime],
    sleep: Callable[[float], None],
    ledger_path: Path,
    *,
    limit: int | None = None,
    retry_held: bool = False,
) -> Report:
    """Send what is not landed under the ceilings; every call is in the ledger file before it goes.

    One attempt per call: a retry waits for a later pass and its pacing. Raises Busy while another
    sender holds the ledger."""
    rep = Report()

    def _seen(c: Chunk) -> str:
        return files.exists(landing(root, c))

    def exists(c: Chunk) -> bool:
        seen = _seen(c)
        if seen == "present":
            rep.present += 1
        elif seen == "unknown":
            rep.unknown += 1
        return seen != "absent"

    def one(c: Chunk) -> bool:
        before = rep.__dict__.copy()
        append_local(ledger_path, now(), c.cost, f"backfill {c.source} {c.slot}")
        got = _fetch_checked(c, transport, rep)
        if got is not None:
            endpoint, params = request(c)
            put = job.land(files, root, c.source, endpoint, params, c.slot, _slot_time(c), *got)
            rep.landed += put == "created"
            rep.present += put == "exists"
            rep.unknown += put == "unknown"
        moved = [k for k, v in rep.__dict__.items() if v != before[k]]
        record(ledger_path, now(), c, moved[0] if moved else "unknown")
        return rep.landed > before["landed"]

    with sender_lock(ledger_path):
        driver = Driver(Ledger.load([], ledger_path), now, sleep)
        todo = _todo(work, ledger_path, retry_held, rep, lambda c: _seen(c) == "absent")
        driver.run(todo, exists, one, limit)
    return rep
