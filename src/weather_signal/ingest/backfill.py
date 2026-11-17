"""The Mac's Open-Meteo backfill: chunks, a weighted budget under the free ceilings, resume by key."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from weather_signal.ingest.om_cost import weighted_cost
from weather_signal.ingest.om_ledger import Ceilings, Ledger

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
    ) -> int:
        """Send every chunk not already landed; returns the number sent."""
        sent = 0
        for c in work:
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
