"""research-1's walk: `threshold_wf`'s rule, refit each calendar year, vectorised for the shuffles.

A row is a decision on `date` with feature `x` (NaN holds), return `ret` and the date its label was
known (`label_end`). The fit mirrors `signal/backtest_fit`: the (coef, threshold) pair with the most
gross return over the rows known at the refit, at least `min_trades` trades, gross above 0; else
hold. Here a threshold is `k` times the training rows' standard deviation (ddof 0).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from weather_signal.signal import gate

KS = (0.0, 0.25, 0.5, 1.0, 1.5)
COEFS = (1.0, -1.0)


@dataclass(frozen=True)
class Rows:
    date: np.ndarray  # datetime64[D], ascending
    x: np.ndarray
    ret: np.ndarray
    label_end: np.ndarray  # datetime64[D]

    def __len__(self) -> int:
        return len(self.date)

    @property
    def year(self) -> np.ndarray:
        return self.date.astype("datetime64[Y]").astype(int) + 1970

    def take(self, mask: np.ndarray) -> Rows:
        return Rows(self.date[mask], self.x[mask], self.ret[mask], self.label_end[mask])

    def with_x(self, x: np.ndarray) -> Rows:
        return Rows(self.date, x, self.ret, self.label_end)


def positions(x: np.ndarray, coef: float, t: float) -> np.ndarray:
    """+1 where coef * x > t, -1 where below -t, else 0; NaN holds."""
    s = coef * np.nan_to_num(x, nan=0.0)
    pos = np.where(s > t, 1, np.where(s < -t, -1, 0))
    return np.where(np.isnan(x), 0, pos)


def fit_thresholds(
    x: np.ndarray, ret: np.ndarray, thresholds: Sequence[float], min_trades: int
) -> tuple[float, float]:
    """`backtest_fit._fit` over these thresholds: (coef, t), or (0.0, thresholds[0]) to hold."""
    best, best_pnl = (0.0, float(thresholds[0])), 0.0
    for coef in COEFS:
        for t in thresholds:
            pos = positions(x, coef, t)
            pnl, n = float(pos @ ret), int(np.count_nonzero(pos))
            if n >= min_trades and pnl > best_pnl:
                best, best_pnl = (coef, float(t)), pnl
    return best


def fit(
    x: np.ndarray, ret: np.ndarray, ks: Sequence[float], min_trades: int
) -> tuple[float, float]:
    """The fit with thresholds `k * sd(x)` over the present rows."""
    ok = ~np.isnan(x)
    x, ret = x[ok], ret[ok]
    if len(x) < min_trades:
        return 0.0, 0.0
    sd = float(x.std())
    return fit_thresholds(x, ret, [k * sd for k in ks], min_trades)


@dataclass(frozen=True)
class Walk:
    pos: np.ndarray
    refits: list[dict[str, float]]


def walk(r: Rows, ks: Sequence[float] = KS, min_trades: int = 30) -> Walk:
    """Positions from a refit at the first row of each calendar year on labels known by then."""
    pos = np.zeros(len(r), dtype=int)
    years = r.year
    refits = []
    for y in np.unique(years):
        rows = np.flatnonzero(years == y)
        seen = r.label_end <= r.date[rows[0]]
        coef, t = fit(r.x[seen], r.ret[seen], ks, min_trades)
        refits.append({"year": int(y), "coef": coef, "t": t, "n_train": int(seen.sum())})
        if coef:
            pos[rows] = positions(r.x[rows], coef, t)
    return Walk(pos, refits)


def net(pos: np.ndarray, ret: np.ndarray, cost: float) -> float:
    """Sum of `gate.pnl` over the rows."""
    return float(pos @ ret - cost * np.count_nonzero(pos))


def net_per_side(
    pos: np.ndarray, ret: np.ndarray, side: float = 0.0005, round_trips: bool = False
) -> float:
    """Net with `side` per unit change of position, entry and exit both charged. With
    `round_trips`, each traded row is its own entry and exit (events apart in time)."""
    if round_trips:
        return float(pos @ ret - 2 * side * np.abs(pos).sum())
    p = np.concatenate([[0], pos, [0]])
    return float(pos @ ret - side * np.abs(np.diff(p)).sum())


def block_index(years: np.ndarray, all_years: Sequence[int], order: Sequence[int]) -> np.ndarray:
    """Row indices that lay the year blocks of `all_years` out in `order`, as the gate does."""
    blocks = [np.flatnonzero(years == y) for y in all_years]
    return np.concatenate([blocks[j] for j in order]) if len(years) else np.array([], dtype=int)


@dataclass(frozen=True)
class Candidate:
    name: str
    rows: Rows
    cost: float
    min_trades: int
    round_trips: bool = False


@dataclass(frozen=True)
class Search:
    real: dict[str, float]
    null: dict[str, np.ndarray]  # candidate -> its 200 shuffle totals
    null_max: np.ndarray

    @property
    def best(self) -> str:
        return max(self.real, key=lambda k: self.real[k])


def search(cands: Sequence[Candidate], ks: Sequence[float] = KS, shuffles: int = gate.SHUFFLES,
           seed: int = gate.SEED) -> Search:  # fmt: skip
    """Every candidate's walk, then the whole grid rerun on each year-block shuffle of the x's."""
    years = sorted(set().union(*(set(c.rows.year.tolist()) for c in cands)))

    def total(c: Candidate, rows: Rows) -> float:
        return net(walk(rows, ks, c.min_trades).pos, rows.ret, c.cost)

    real = {c.name: total(c, c.rows) for c in cands}
    null = {c.name: np.empty(shuffles) for c in cands}
    for i, order in enumerate(gate.block_orders(len(years), shuffles=shuffles, seed=seed)):
        for c in cands:
            idx = block_index(c.rows.year, years, order)
            null[c.name][i] = total(c, c.rows.with_x(c.rows.x[idx]))
    null_max = np.max(np.stack(list(null.values())), axis=0)
    return Search(real, null, null_max)


def p_value(real: float, null: np.ndarray) -> float:
    return float((1 + (null >= real).sum()) / (1 + len(null)))


def share_below(real: float, null: np.ndarray) -> float:
    return float(100 * (null < real).mean())
