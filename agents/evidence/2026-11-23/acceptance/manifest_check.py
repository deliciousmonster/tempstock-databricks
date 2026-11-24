"""Read-only: every `manifest.json` file entry's size and sha256 against `raw/`, and what is unlisted.

    python3 -I manifest_check.py ~/Developer/tempstock/data
"""

import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]).expanduser()
m = json.loads((root / "manifest.json").read_text())
ok = bad = missing = 0
for f in m["files"]:
    p = root / f["path"]
    if not p.is_file():
        missing += 1
        print("missing", f["path"])
        continue
    if p.stat().st_size == int(f["bytes"]) and hashlib.sha256(p.read_bytes()).hexdigest() == f["sha256"]:
        ok += 1
    else:
        bad += 1
        print("mismatch", f["path"])
listed = {f["path"] for f in m["files"]}
on_disk = {str(p.relative_to(root)) for p in (root / "raw").rglob("*") if p.is_file() and p.name != ".DS_Store"}
print(f"manifest generated_at {m['generated_at']}; files {len(m['files'])}: match {ok}, mismatch {bad}, missing {missing}")
print(f"raw/ files on disk {len(on_disk)}; unlisted {len(on_disk - listed)}; listed, not on disk {len(listed - on_disk)}")
for x in sorted(on_disk - listed)[:10]:
    print("  unlisted", x)
print(f"rows entries in manifest {len(m.get('rows') or [])}; rows/ exists {(root / 'rows').is_dir()}")
