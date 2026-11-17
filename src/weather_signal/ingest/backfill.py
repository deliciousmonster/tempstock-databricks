"""The Mac's Open-Meteo backfill: chunks, a weighted budget under the free ceilings, resume by key."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from weather_signal.http import FetchFailed, RawResponse, Transport
from weather_signal.ingest import envelope, job, sources, validate
from weather_signal.ingest.files import Store
from weather_signal.ingest.om_cost import weighted_cost
from weather_signal.ingest.om_ledger import Ceilings, Ledger, append_local

log = logging.getLogger(__name__)
LEDGER_PATH = Path.home() / ".local/state/weather-signal/om-ledger.jsonl"
SOURCES = ("open-meteo-era5", "open-meteo-previous-runs")

ERA5_START = date(1991, 1, 1)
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


def chunks(source: str, start: date, end: date, span_days: int, variables: int) -> Iterator[Chunk]:
    d = start
    while d <= end:
        e = min(end, d + timedelta(days=span_days - 1))
        yield Chunk(source, d, e, variables)
        d = e + timedelta(days=1)


def plan(today: date) -> list[Chunk]:
    era5 = chunks("open-meteo-era5", ERA5_START, today - timedelta(days=8), 365, 3)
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
        return validate.era5_steady(body, days=c.days)
    return validate.previous_runs_backfill(body, hours=c.days * 24)


@dataclass
class Report:
    landed: int = 0
    present: int = 0
    unknown: int = 0
    invalid: int = 0
    failed: int = 0


def _fetch_checked(
    c: Chunk, transport: Transport, rep: Report
) -> tuple[RawResponse, str | None] | None:
    """The chunk's response and its flag when it fetched and validated; None, counted, otherwise."""
    endpoint, params = request(c)
    try:
        resp = sources.open_meteo(endpoint, params, transport)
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
) -> Report:
    """Send what is not landed under the ceilings; every call is in the ledger file before it goes."""
    rep = Report()

    def exists(c: Chunk) -> bool:
        seen = files.exists(landing(root, c))
        if seen == "present":
            rep.present += 1
        elif seen == "unknown":
            rep.unknown += 1
        return seen != "absent"

    def one(c: Chunk) -> bool:
        append_local(ledger_path, now(), c.cost, f"backfill {c.source} {c.slot}")
        got = _fetch_checked(c, transport, rep)
        if got is None:
            return False
        endpoint, params = request(c)
        put = job.land(files, root, c.source, endpoint, params, c.slot, _slot_time(c), *got)
        rep.landed += put == "created"
        rep.present += put == "exists"
        rep.unknown += put == "unknown"
        return put == "created"

    driver = Driver(Ledger.load([], ledger_path), now, sleep)
    driver.run(work, exists, one, limit)
    return rep
