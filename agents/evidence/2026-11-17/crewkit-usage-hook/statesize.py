"""Size, load and rewrite time of a stopline state for one session's whole-session cycle. Read-only on the transcript."""
import hashlib, json, os, re, statistics, sys, tempfile, time
from pathlib import Path

lead = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(exist_ok=True)
sub = lead.with_suffix("") / "subagents"
pat = re.compile(rb'"id":"(msg_[A-Za-z0-9_]+)"')
keys, files = set(), {}
for p in [lead] + sorted(sub.glob("agent-*.jsonl")):
    with open(p, "rb") as f:
        tail = b""
        while chunk := f.read(8 << 20):
            buf = tail + chunk
            keys.update(m.decode() for m in pat.findall(buf))
            tail = buf[-200:]
    st = p.stat()
    files[p.name] = {"dev": st.st_dev, "ino": st.st_ino, "offset": st.st_size, "hash": hashlib.sha256(b"x").hexdigest(),
                     "tokens": 123456789, "nanos": 1234567890123, "toolUseId": "toolu_01" + "A" * 22,
                     "parentAgentId": None, "spawnDepth": 1}
state = {"files": files, "seen": sorted(keys), "start_at": 598792, "other_at": None, "checked_at": 322981333}
blob = json.dumps(state, separators=(",", ":")).encode()
print(f"files={len(files)} keys={len(keys)} bytes={len(blob)}")
loads, writes = [], []
for _ in range(20):
    target = out / "s-developer.json"
    t = time.perf_counter()
    fd, tmp = tempfile.mkstemp(dir=out, prefix="s-developer.json.", suffix=".tmp")
    with os.fdopen(fd, "wb") as f:
        f.write(json.dumps(state, separators=(",", ":")).encode())
    os.replace(tmp, target)
    writes.append(time.perf_counter() - t)
    t = time.perf_counter()
    s = json.loads(target.read_bytes()); set(s["seen"])
    loads.append(time.perf_counter() - t)
q = lambda xs: f"median {statistics.median(xs)*1e3:.1f} ms, max {max(xs)*1e3:.1f} ms"
print("load+set:", q(loads)); print("serialise+mkstemp+write+replace:", q(writes))
