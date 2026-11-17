# Byte prefilter: windows before a cycle start are scanned for the skill's markers and never parsed.
import sys, time
from pathlib import Path

WIN = 8 << 20


def scan(path: Path, skill: str):
    marks = (f"<command-name>/{skill}".encode(), f'"/{skill}'.encode())
    t0 = time.perf_counter(); off = 0; parsed = hits = 0
    with open(path, "rb") as f:
        while True:
            data = f.read(WIN)
            if not data:
                break
            end = data.rfind(b"\n") + 1
            while end == 0 and len(data) % WIN == 0:  # grow past a row with no newline
                more = f.read(WIN)
                if not more:
                    break
                data += more; end = data.rfind(b"\n") + 1
            chunk = data[:end]
            f.seek(off + end)
            if any(m in chunk for m in marks):
                hits += 1
                parsed += sum(1 for _ in chunk.split(b"\n"))
            off += end
    return round(time.perf_counter() - t0, 3), off, hits, parsed


for p, skill in [(sys.argv[1], s) for s in sys.argv[2:]]:
    print(Path(p).stat().st_size >> 20, "MB", skill, "seconds, offset, windows with a marker, rows such windows hold:", scan(Path(p), skill))
