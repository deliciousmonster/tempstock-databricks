"""The wheel's tag: a digest of what `uv build --wheel` packs, which names its upload folder.

`bundle plan` never compares a wheel's bytes, so a code-only change left every job pointing at the
same `artifacts/.internal/weather_signal-0.1.0-py3-none-any.whl` and nothing redeployed; serverless
can also keep an environment built from a wheel of the same path. With the tag in
`workspace.artifact_path`, changed code is a changed library path, which the plan shows.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

# What the wheel is built from: hatch's `packages` and the project metadata.
SOURCES = ("pyproject.toml", "src/weather_signal")
SKIP = ("__pycache__", ".pyc")
LENGTH = 12


def _files(repo: Path) -> list[Path]:
    out = []
    for name in SOURCES:
        p = repo / name
        found = sorted(p.rglob("*")) if p.is_dir() else [p]
        out += [f for f in found if f.is_file() and not any(s in f.as_posix() for s in SKIP)]
    return out


def tag(repo: Path) -> str:
    """The same tree gives the same tag; any changed, added or removed file gives another."""
    h = hashlib.sha256()
    for f in _files(repo):
        h.update(f.relative_to(repo).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()[:LENGTH]
