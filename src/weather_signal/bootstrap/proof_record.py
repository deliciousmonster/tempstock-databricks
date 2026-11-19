"""The run record `run.json`: what a run archived, written before it destroys anything, so a
`--resume` binds to that run and to nothing else.
"""

from __future__ import annotations

import json
import uuid
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from weather_signal.bootstrap.proof import Proof
    from weather_signal.bootstrap.proof_archive import Archived

MANIFEST = "run.json"


def write(p: Proof, got: Archived) -> None:
    """Bind the folder to this run: its scope, its data folder, and every ledger file archived."""
    s = p.ctx.scope
    doc = {
        "run_id": uuid.uuid4().hex,
        "profile": s.profile,
        "prefix": s.prefix,
        "seed_from": str(p.seed_from),
        "archived_at": p.ctx.now().isoformat(),
        "ledger": {k: len(v) for k, v in sorted(got.files.get("ledger", {}).items())},
        "destroyed_at": None,
    }
    p.write(MANIFEST, json.dumps(doc, indent=1) + "\n")


def _load(p: Proof) -> dict[str, Any] | None:
    try:
        doc = json.loads((p.out / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def destroyed(p: Proof) -> None:
    """Record that this run's destroy finished with no dev residue."""
    doc = _load(p) or {}
    doc["destroyed_at"] = p.ctx.now().isoformat()
    p.write(MANIFEST, json.dumps(doc, indent=1) + "\n")


def was_destroyed(p: Proof) -> bool:
    return bool((_load(p) or {}).get("destroyed_at"))


def _verified(p: Proof) -> bool:
    try:
        doc = json.loads((p.out / "verify.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and doc.get("verdict") == "PASS"


def resume_refusals(p: Proof) -> list[str]:
    """Why this folder cannot be resumed: not a run's record, another scope or data folder, a
    ledger file it lists that is not on disk, or a run that already passed verify."""
    doc = _load(p)
    if doc is None:
        return [f"{p.out} holds no {MANIFEST}: no run archived there, nothing to resume"]
    s, out = p.ctx.scope, []
    want = {"profile": s.profile, "prefix": s.prefix, "seed_from": str(p.seed_from)}
    out += [
        f"{MANIFEST} names {k} {doc.get(k)!r}, not {v!r}"
        for k, v in want.items()
        if doc.get(k) != v
    ]
    ledger = p.out / "archive" / "ledger"
    for path, size in (doc.get("ledger") or {}).items():
        f = ledger / path
        if not f.is_file() or f.stat().st_size != size:
            out.append(f"archive/ledger/{path} is missing or not {size} bytes")
    if _verified(p):
        out.append(f"the run in {p.out} completed (verify passed); nothing to resume")
    return out
