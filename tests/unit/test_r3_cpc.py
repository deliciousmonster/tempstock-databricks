import struct
import zipfile
from pathlib import Path

import numpy as np
import pytest

from weather_signal.research import r3_cpc as rc


def _shp(polys: list[list[list[tuple[float, float]]]]) -> bytes:
    recs = b""
    for i, rings in enumerate(polys, 1):
        pts = [p for r in rings for p in r]
        parts, at = [], 0
        for r in rings:
            parts.append(at)
            at += len(r)
        body = struct.pack("<i4d2i", 5, 0, 0, 0, 0, len(rings), len(pts))
        body += struct.pack(f"<{len(parts)}i", *parts)
        body += b"".join(struct.pack("<2d", *p) for p in pts)
        recs += struct.pack(">2i", i, len(body) // 2) + body
    head = struct.pack(">i", 9994) + b"\0" * 20 + struct.pack(">i", (100 + len(recs)) // 2)
    head += struct.pack("<2i", 1000, 5) + b"\0" * 64
    return head + recs


def _dbf(rows: list[tuple[str, float, str]]) -> bytes:
    fields = [(b"Fcst_Date", b"D", 8), (b"Prob", b"F", 13), (b"Cat", b"C", 10)]
    size = 1 + sum(f[2] for f in fields)
    head_len = 32 + 32 * len(fields) + 1
    out = bytes([3, 126, 11, 23]) + struct.pack("<IHH", len(rows), head_len, size) + b"\0" * 20
    for name, kind, n in fields:
        out += name.ljust(11, b"\0") + kind + b"\0" * 4 + bytes([n, 0]) + b"\0" * 14
    out += b"\x0d"
    for d, p, c in rows:
        out += b" " + d.encode() + f"{p:13.5e}".encode() + c.encode().ljust(10)
    return out


def _square(x0: float, y0: float, s: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x0, y0 + s), (x0 + s, y0 + s), (x0 + s, y0), (x0, y0)]


def _zip(tmp_path: Path, polys, rows) -> Path:
    p = tmp_path / "610temp_20200102.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("610temp_20200102.shp", _shp(polys))
        z.writestr("610temp_20200102.dbf", _dbf(rows))
    return p


def test_read_zip_gives_polygons_with_category_and_probability(tmp_path: Path) -> None:
    p = _zip(tmp_path, [[_square(0, 0, 10)], [_square(2, 2, 4)]],
             [("20200102", 33.0, "Above"), ("20200102", 50.0, "Above")])  # fmt: skip
    polys, dates = rc.read_zip(p)
    assert [(q.cat, q.prob) for q in polys] == [("above", 33.0), ("above", 50.0)]
    assert dates == {"20200102"}
    assert polys[0].rings[0].shape == (5, 2)


def test_inside_counts_holes_out() -> None:
    outer, hole = np.array(_square(0, 0, 10)), np.array(_square(4, 4, 2))
    assert rc.inside([outer], 1, 1)
    assert not rc.inside([outer, hole], 5, 5)
    assert rc.inside([outer, hole], 3, 5)
    assert not rc.inside([outer], 11, 5)


def test_nested_bands_take_the_highest_and_outside_is_equal_chances() -> None:
    polys = [rc.Polygon("below", 33.0, [np.array(_square(0, 0, 10))]),
             rc.Polygon("below", 60.0, [np.array(_square(2, 2, 4))])]  # fmt: skip
    assert rc.locate(polys, 3, 3).prob == 60.0
    assert rc.locate(polys, 1, 1).prob == 33.0
    assert rc.locate(polys, 20, 20) is None


def test_above_and_below_together_is_refused() -> None:
    sq = [np.array(_square(0, 0, 10))]
    with pytest.raises(ValueError):
        rc.locate([rc.Polygon("above", 40, sq), rc.Polygon("below", 40, sq)], 1, 1)


def test_probs_follow_cpcs_convention() -> None:
    assert rc.probs("above", 50.0) == (50.0, pytest.approx(16.67))
    assert rc.probs("below", 80.0) == (rc.FLOOR, 80.0)
    assert rc.probs("normal", 40.0) == (0.0, 0.0)
    assert rc.probs(None, 0.0) == (0.0, 0.0)


def test_tilt_weights_metros_and_counts_equal_chances() -> None:
    polys = [rc.Polygon("above", 50.0, [np.array(_square(0, 0, 10))]),
             rc.Polygon("below", 40.0, [np.array(_square(20, 0, 10))])]  # fmt: skip
    t, ec = rc.tilt(polys, np.array([1.0, 21.0, 50.0]), np.array([1.0, 1.0, 1.0]),
                    np.array([0.5, 0.25, 0.25]))  # fmt: skip
    want = 0.5 * (50 - 16.67) + 0.25 * (26.67 - 40)
    assert t == pytest.approx(want)
    assert ec == 1
