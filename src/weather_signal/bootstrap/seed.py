"""Phase seed: the archive `agents/tools/archive-bronze.py` writes, verified and uploaded to raw (B4, B5).

The manifest lists `files[]` with `path` (`raw/<source>/...`), `bytes` and `sha256`. Price envelopes
for a ticker outside `config.TICKERS` stay in the archive and are not uploaded.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from weather_signal import config
from weather_signal.bootstrap.cli import Stop, Unknown
from weather_signal.ingest.files import Store

PRICE_SOURCES = ("yahoo", "alphavantage")
ListVolume = Callable[[str], Mapping[str, int]]


@dataclass(frozen=True)
class Entry:
    path: str  # relative to the raw volume: <source>/yyyy/mm/dd/hh/<key>.json.gz
    size: int
    sha256: str


def load(root: Path) -> list[Entry]:
    """Every manifest file, checked locally; any difference is Stop(2) naming up to ten."""
    try:
        doc = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        files = [
            Entry(f["path"].removeprefix("raw/"), int(f["bytes"]), f["sha256"])
            for f in doc["files"]
        ]
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise Stop(2, f"{root}/manifest.json is not an archive manifest: {err}") from err
    problems = []
    for e in files:
        p = root / "raw" / e.path
        if not p.is_file():
            problems.append(f"missing raw/{e.path}")
        elif p.stat().st_size != e.size or _sha256(p) != e.sha256:
            problems.append(f"bytes differ raw/{e.path}")
    listed = {e.path for e in files}
    for p in sorted((root / "raw").rglob("*")):
        rel = p.relative_to(root / "raw").as_posix()
        if p.is_file() and rel not in listed:
            problems.append(f"unlisted raw/{rel}")
    if problems:
        raise Stop(2, f"archive {root} does not verify: " + "; ".join(problems[:10]))
    return files


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ticker(env: Mapping[str, Any]) -> str:
    """The ticker a price envelope asked for, from its recorded request; Unknown when absent."""
    req = env.get("request") or {}
    if env.get("source") == "alphavantage":
        sym = (req.get("params") or {}).get("symbol")
    else:
        sym = str(req.get("endpoint") or "").rstrip("/").rsplit("/", 1)[-1]
    if not sym:
        raise Unknown(f"cannot read the ticker of a {env.get('source')} envelope")
    return str(sym)


def kept(
    root: Path, files: Iterable[Entry], tickers: tuple[str, ...] = config.TICKERS
) -> tuple[list[Entry], Counter[str]]:
    """The entries to seed, and per ticker the price envelopes left out for naming another stock."""
    out: list[Entry] = []
    skipped: Counter[str] = Counter()
    for e in files:
        if e.path.split("/", 1)[0] in PRICE_SOURCES:
            try:
                env = json.loads(gzip.decompress((root / "raw" / e.path).read_bytes()))
            except (OSError, ValueError) as err:
                raise Unknown(f"cannot read raw/{e.path}") from err
            t = ticker(env)
            if t not in tickers:
                skipped[t] += 1
                continue
        out.append(e)
    return out, skipped


def skipped_line(skipped: Counter[str]) -> str:
    if not skipped:
        return "no price envelope skipped"
    names = ", ".join(sorted(skipped))
    return f"{sum(skipped.values())} price envelopes for tickers outside config skipped: {names}"


def missing(want: Iterable[Entry], have: Mapping[str, int], volume: str) -> list[Entry]:
    """Entries absent from the volume; one present at another size is Stop(1), nothing overwritten."""
    out = []
    for e in want:
        size = have.get(e.path)
        if size is None:
            out.append(e)
        elif size != e.size:
            raise Stop(
                1,
                f"{volume}/{e.path} holds {size} bytes, the archive {e.size}; nothing overwritten. "
                f"Remove it with `databricks fs rm dbfs:{volume}/{e.path}`, then rerun.",
            )
    return out


def upload(root: Path, todo: Iterable[Entry], store: Store, volume: str) -> int:
    n = 0
    for e in todo:
        out = store.put_if_absent(f"{volume}/{e.path}", (root / "raw" / e.path).read_bytes())
        if out == "unknown":
            raise Unknown(f"upload of {e.path} did not answer")
        n += out == "created"
    return n


def list_volume_sdk(profile: str) -> ListVolume:
    """Sizes of every file under a volume folder, keyed by the path below it (Files API listing)."""

    def run(root: str) -> dict[str, int]:
        from databricks.sdk import WorkspaceClient
        from databricks.sdk.errors import NotFound

        w, out, todo = WorkspaceClient(profile=profile), {}, [root]
        while todo:
            d = todo.pop()
            try:
                for f in w.files.list_directory_contents(d):
                    if f.is_directory:
                        todo.append(str(f.path).rstrip("/"))
                    else:
                        out[str(f.path).removeprefix(root + "/")] = int(f.file_size or 0)
            except NotFound:
                if d != root:
                    raise Unknown(f"{d} vanished while it was listed") from None
            except Exception as err:
                raise Unknown(f"listing {d}: {type(err).__name__}") from err
        return out

    return run
