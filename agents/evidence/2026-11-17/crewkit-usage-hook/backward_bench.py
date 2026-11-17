# First Stop with no state: find the last window holding the skill's marker by reading backward, then parse from there.
import json, sys, time
from pathlib import Path

from crewkit import usage

WIN = 8 << 20


def last_start(path: Path, skill: str):
    marks = (f"<command-name>/{skill}".encode(), f'"/{skill}'.encode())
    size = path.stat().st_size
    t0 = time.perf_counter(); windows = 0
    with open(path, "rb") as f:
        hi = size
        while hi > 0:
            lo = max(0, hi - WIN)
            f.seek(lo); data = f.read(hi - lo)
            cut = data.find(b"\n") + 1 if lo else 0  # start on a row boundary
            body = data[cut:]; windows += 1
            if any(m in body for m in marks):
                start = None; pos = lo + cut
                for raw in body.split(b"\n"):
                    try:
                        p = usage.prompt(json.loads(raw)) or ""
                    except ValueError:
                        p = ""
                    if f"<command-name>/{skill}" in p or p.startswith(f"/{skill}"):
                        start = pos
                    pos += len(raw) + 1
                if start is not None:
                    return round(time.perf_counter() - t0, 3), windows, start, size
            hi = lo + cut if lo else 0
    return round(time.perf_counter() - t0, 3), windows, None, size


def parse_from(path: Path, start: int):
    t0 = time.perf_counter(); n = 0
    with open(path, "rb") as f:
        f.seek(start)
        for raw in f:
            try:
                json.loads(raw); n += 1
            except ValueError:
                pass
    return round(time.perf_counter() - t0, 3), n


for p, skill in zip(sys.argv[1::2], sys.argv[2::2]):
    t, w, start, size = last_start(Path(p), skill)
    tail = parse_from(Path(p), start) if start is not None else (0, 0)
    print(size >> 20, "MB", skill, "backward s", t, "windows", w,
          "cycle bytes", None if start is None else (size - start) >> 20, "MB; parse rest s, rows", tail)
