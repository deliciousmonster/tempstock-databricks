"""Spans a source answered well-formed but empty: one ledger entry each, rechecked on a schedule.

An entry is `<ledger>/unavailable/<source>/<slot>.json`. Catch-up skips the span until
RECHECK_AFTER has passed since the last check, refetches it at most RECHECKS times, and after
that leaves it unavailable for good. A recheck that lands deletes the entry.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from weather_signal.ingest.catchup import Volume

RECHECK_AFTER = timedelta(days=7)
RECHECKS = 3


@dataclass(frozen=True)
class Mark:
    source: str
    slot: str
    reason: str
    marked: str  # the day it was first found empty
    last_checked: str
    rechecks: int = 0

    def due(self, today: date) -> bool:
        """A recheck is owed: fewer than RECHECKS so far and RECHECK_AFTER since the last check."""
        waited = today - date.fromisoformat(self.last_checked)
        return self.rechecks < RECHECKS and waited >= RECHECK_AFTER

    def describe(self) -> str:
        final = "; unavailable for good" if self.rechecks >= RECHECKS else ""
        return (
            f"{self.source} {self.slot}: {self.reason} (marked {self.marked}, rechecked "
            f"{self.rechecks} of {RECHECKS}, last {self.last_checked}{final})"
        )


class Unwritten(Exception):
    """A mark whose write did not land: the span would be refetched or counted wrong."""


def _root(ledger: str, source: str) -> str:
    return f"{ledger}/unavailable/{source}"


def marks(vol: Volume, ledger: str, sources: tuple[str, ...]) -> dict[tuple[str, str], Mark]:
    """Every mark for `sources`, by (source, slot); an entry that does not parse is skipped."""
    out: dict[tuple[str, str], Mark] = {}
    for source in sources:
        root = _root(ledger, source)
        for name, is_dir in vol.list(root):
            data = None if is_dir else vol.read(f"{root}/{name}")
            try:
                m = Mark(**json.loads(data)) if data is not None else None
            except (TypeError, ValueError):
                continue
            if m is not None:
                out[(m.source, m.slot)] = m
    return out


def record(
    vol: Volume, ledger: str, prior: Mark | None, found: tuple[str, str, str], today: date
) -> Mark:
    """Write the mark for `found` (source, slot, reason): a new one, or `prior` one recheck on."""
    source, slot, reason = found
    if prior is None:
        m = Mark(source, slot, reason, today.isoformat(), today.isoformat())
    else:
        m = replace(
            prior, reason=reason, last_checked=today.isoformat(), rechecks=prior.rechecks + 1
        )
    path = f"{_root(ledger, source)}/{slot}.json"
    if prior is not None and not vol.delete(path):
        raise Unwritten(path)
    if vol.put_if_absent(path, json.dumps(asdict(m)).encode()) != "created":
        raise Unwritten(path)
    return m


def clear(vol: Volume, ledger: str, m: Mark) -> None:
    """The span landed on a recheck; its mark goes. One left behind is moot: the landing covers it."""
    vol.delete(f"{_root(ledger, m.source)}/{m.slot}.json")
