"""research-3's CPC outlook tilt: read a 6-10 or 8-14 day temperature shapefile zip, locate each
metro's point in its polygons, and weight P(above) minus P(below) by population.

A zip holds one polygon shapefile (type 5, longitude and latitude) whose dbf has `Prob` (percent)
and `Cat` ("Above", "Below", "Normal"). Bands nest, so a point takes its highest-probability polygon;
in none it is equal chances. See agents/evidence/2026-11-23/research-3/prereg.md.
"""

from __future__ import annotations

import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

FLOOR = 3.33  # CPC's least probability for the opposite category


@dataclass(frozen=True)
class Polygon:
    cat: str  # "above", "below" or "normal"
    prob: float
    rings: list[np.ndarray]  # each (n, 2): longitude, latitude


def read_shp(body: bytes) -> list[list[np.ndarray]]:
    """Every record's rings from a polygon .shp; a null shape has none."""
    out: list[list[np.ndarray]] = []
    at = 100
    while at + 8 <= len(body):
        words = struct.unpack(">i", body[at + 4 : at + 8])[0]
        rec = body[at + 8 : at + 8 + 2 * words]
        at += 8 + 2 * words
        kind = struct.unpack("<i", rec[:4])[0]
        if kind == 0:
            out.append([])
            continue
        if kind not in (5, 15, 25):
            raise ValueError(f"shape type {kind} is not a polygon")
        n_parts, n_pts = struct.unpack("<ii", rec[36:44])
        parts = list(struct.unpack(f"<{n_parts}i", rec[44 : 44 + 4 * n_parts])) + [n_pts]
        start = 44 + 4 * n_parts
        pts = np.frombuffer(rec[start : start + 16 * n_pts], "<f8").reshape(n_pts, 2)
        out.append([pts[parts[i] : parts[i + 1]] for i in range(n_parts)])
    return out


def read_dbf(body: bytes) -> list[dict[str, str]]:
    """The dbf's records as stripped strings, deleted records dropped."""
    n, head, size = struct.unpack("<IHH", body[4:12])
    fields, at = [], 32
    while body[at] != 0x0D:
        fields.append((body[at : at + 11].split(b"\0")[0].decode(), body[at + 16]))
        at += 32
    rows = []
    for r in range(n):
        o = head + r * size
        if body[o : o + 1] == b"*":
            continue
        o += 1
        row = {}
        for name, length in fields:
            row[name.lower()] = body[o : o + length].decode("latin-1").strip()
            o += length
        rows.append(row)
    return rows


def read_zip(path: Path) -> tuple[list[Polygon], set[str]]:
    """The outlook's polygons and the distinct `Fcst_Date` values its records carry."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shp = z.read(next(n for n in names if n.lower().endswith(".shp")))
        dbf = z.read(next(n for n in names if n.lower().endswith(".dbf")))
    shapes, recs = read_shp(shp), read_dbf(dbf)
    if len(shapes) != len(recs):
        raise ValueError(f"{path.name}: {len(shapes)} shapes, {len(recs)} records")
    polys = [
        Polygon(r["cat"].lower(), float(r["prob"]), rings)
        for r, rings in zip(recs, shapes, strict=True)
        if rings
    ]
    return polys, {r.get("fcst_date", "") for r in recs}


def inside(rings: list[np.ndarray], lon: float, lat: float) -> bool:
    """Even-odd ray cast over every ring, so holes count out."""
    hit = False
    for ring in rings:
        x, y = ring[:, 0], ring[:, 1]
        x2, y2 = np.roll(x, -1), np.roll(y, -1)
        cross = (y > lat) != (y2 > lat)
        with np.errstate(divide="ignore", invalid="ignore"):
            xs = x + (lat - y) * (x2 - x) / (y2 - y)
        hit ^= bool(np.count_nonzero(cross & (lon < xs)) % 2)
    return hit


def probs(cat: str | None, p: float) -> tuple[float, float]:
    """(P(above), P(below)) in percent: the favored category's p, the opposite reduced as CPC
    does to a floor of 3.33; near normal and equal chances are even."""
    if cat == "above":
        return p, max(66.67 - p, FLOOR)
    if cat == "below":
        return max(66.67 - p, FLOOR), p
    return 0.0, 0.0


def locate(polys: list[Polygon], lon: float, lat: float) -> Polygon | None:
    """The highest-probability polygon holding the point; raises on above and below both."""
    hits = [q for q in polys if inside(q.rings, lon, lat)]
    if {"above", "below"} <= {q.cat for q in hits}:
        raise ValueError(f"point ({lon}, {lat}) in both above and below")
    return max(hits, key=lambda q: q.prob) if hits else None


def tilt(
    polys: list[Polygon], lon: np.ndarray, lat: np.ndarray, w: np.ndarray
) -> tuple[float, int]:
    """Weighted P(above) - P(below) in percentage points, and how many metros were equal chances."""
    total, ec = 0.0, 0
    for i in range(len(w)):
        q = locate(polys, float(lon[i]), float(lat[i]))
        a, b = probs(q.cat, q.prob) if q else (0.0, 0.0)
        ec += q is None
        total += float(w[i]) * (a - b)
    return total, ec
