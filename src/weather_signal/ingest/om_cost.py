"""Open-Meteo's weighted call cost, as its X-RateLimit headers measured it."""

from __future__ import annotations


def weighted_cost(locations: int, days: int, variables: int) -> float:
    return locations * max(1.0, days / 14 * variables / 10)
