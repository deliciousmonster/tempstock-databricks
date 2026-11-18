"""The Open-Meteo budget ledger: landed envelopes plus a local file of failed and fallback calls."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)


@dataclass(frozen=True)
class Ceilings:
    minute: float = 400
    hour: float = 4000
    day: float = 7000


@dataclass
class Ledger:
    records: list[tuple[datetime, float]] = field(default_factory=list)

    @classmethod
    def load(cls, envelopes: Iterable[Mapping[str, Any]], local: Path | None) -> Ledger:
        recs = [
            (datetime.fromisoformat(e["fetched_at"]), float(e.get("ratelimit_cost") or 1.0))
            for e in envelopes
            if e.get("source", "").startswith("open-meteo")
        ]
        if local is not None and local.exists():
            for line in local.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    recs.append((datetime.fromisoformat(r["at"]), float(r["cost"])))
        return cls(sorted(recs))

    def add(self, at: datetime, cost: float) -> None:
        self.records.append((at, cost))
        self.records.sort()

    def spent(self, start: datetime, end: datetime) -> float:
        return sum(c for t, c in self.records if start < t <= end)

    def day_spent(self, now: datetime) -> float:
        midnight = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        return sum(c for t, c in self.records if midnight <= t <= now)

    def _slide(self, now: datetime, window: timedelta, cap: float, cost: float) -> datetime:
        t = now
        for at, _ in self.records:
            if self.spent(t - window, t) + cost <= cap:
                return t
            if at + window > t:
                t = at + window
        return t

    def earliest_send(self, now: datetime, cost: float, caps: Ceilings) -> datetime:
        """The first instant at which sending `cost` stays under every ceiling."""
        t = now
        for _ in range(4):
            t = max(t, self._slide(t, MINUTE, caps.minute, cost))
            t = max(t, self._slide(t, HOUR, caps.hour, cost))
            if self.day_spent(t) + cost > caps.day:
                t = (t.astimezone(UTC) + timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
        return t


def append_local(path: Path, at: datetime, cost: float, why: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": at.isoformat(), "cost": cost, "why": why}) + "\n")
