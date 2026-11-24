"""Read-only check: manifest.json rows section against rows/ on disk."""
import hashlib, json, subprocess, sys
from collections import Counter
from pathlib import Path
data = Path(sys.argv[1])
m = json.loads((data / "manifest.json").read_text())
old = json.loads(subprocess.run(["git", "-C", str(data), "show", "HEAD:manifest.json"], capture_output=True, check=True).stdout)
errs = []
if m.get("schema_version") != 1: errs.append(f"manifest schema_version {m.get('schema_version')}")
if m["files"] != old["files"]: errs.append("raw files list differs from HEAD")
disk = {p.relative_to(data).as_posix(): p for p in sorted((data / "rows").rglob("*.json")) if not p.name.startswith(".")}
listed = {e["path"]: e for e in m["rows"]}
if set(disk) != set(listed): errs.append(f"unlisted {sorted(set(disk)-set(listed))} missing {sorted(set(listed)-set(disk))}")
keys_order = ["schema_version", "source", None, "fetched_at", "span", "units", "rows"]
fam, nrows = Counter(), Counter()
for rel, p in disk.items():
    b = p.read_bytes(); e = listed.get(rel, {}); d = json.loads(b)
    if hashlib.sha256(b).hexdigest() != e.get("sha256"): errs.append(f"sha256 {rel}")
    if d["schema_version"] != 1: errs.append(f"schema {rel}")
    k = list(d); want = [x if x else ("symbol" if "symbol" in d else "metros") for x in keys_order]
    if k != want: errs.append(f"key order {rel}: {k}")
    if e.get("span") != d["span"] or e.get("source") != d["source"]: errs.append(f"span/source {rel}")
    rs = d["rows"]
    if rs and (rs[0]["date"] != d["span"]["from"] or rs[-1]["date"] != d["span"]["to"]): errs.append(f"span vs rows {rel}")
    if rs != sorted(rs, key=lambda r: (r["date"], r.get("metro", ""))): errs.append(f"unsorted {rel}")
    if not d["fetched_at"].endswith("Z"): errs.append(f"fetched_at {rel}")
    fam[d["source"]] += 1; nrows[d["source"]] += len(rs)
for s in sorted(fam): print(f"{s}: {fam[s]} files, {nrows[s]} rows")
print(f"rows entries {len(listed)}, files on disk {len(disk)}, raw entries {len(m['files'])}")
print("FAIL\n" + "\n".join(errs) if errs else "manifest check: pass")
sys.exit(1 if errs else 0)
