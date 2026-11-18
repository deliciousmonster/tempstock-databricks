"""`weather-signal ui-export`: the pages and one snapshot in a folder that opens from `file://`."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from weather_signal.ui import appcode, snapshot

BOUND_S = 60
# The pages live in the checkout's app/, not in the wheel; the export runs from the checkout.
APP_STATIC = Path(__file__).resolve().parents[3] / "app" / "static"


MARKER = ".weather-signal-export"


class ExportError(RuntimeError):
    """The snapshot could not be read in time, failed its check, or `out` is not the export's; nothing was written."""


def download(path: str, profile: str | None, bound_s: float = BOUND_S) -> dict[str, Any]:
    from databricks.sdk import WorkspaceClient

    def read() -> dict[str, Any]:
        resp = WorkspaceClient(profile=profile).files.download(path)
        if resp.contents is None:
            raise ExportError(f"{path}: empty response")
        return dict(json.loads(resp.contents.read()))

    box: dict[str, Any] = {}

    def run() -> None:
        try:
            box["doc"] = read()
        except BaseException as err:  # noqa: BLE001 - handed to the caller below
            box["err"] = err

    # A daemon thread, so a read still hung at the bound never holds the process open (r2 S2).
    t = threading.Thread(target=run, name="ui-export-download", daemon=True)
    t.start()
    t.join(bound_s)
    if t.is_alive():
        raise ExportError(f"{path}: no answer in {bound_s:.0f} s")
    if "err" in box:
        raise ExportError(f"{path}: {type(box['err']).__name__}: {box['err']}") from box["err"]
    return dict(box["doc"])


def _files(static: Path) -> dict[str, Path]:
    """Every file the export writes, by its path under `out`, and where it comes from."""
    out = {"index.html": static / "index.html"}
    for f in sorted(static.rglob("*")):
        if f.is_file() and f.name != "index.html" and "__pycache__" not in f.parts:
            out[f"static/{f.relative_to(static).as_posix()}"] = f
    return out


def _check_marker(out: Path, wrote: set[str]) -> None:
    """The marker may list only the export's own files; it never drives a removal (build r3 M1)."""
    try:
        listed = json.loads((out / MARKER).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise ExportError(f"{out / MARKER} is unreadable: {err}") from err
    if not isinstance(listed, list) or not all(isinstance(x, str) for x in listed):
        raise ExportError(f"{out / MARKER} is not a list of paths")
    if odd := sorted(set(listed) - wrote):
        raise ExportError(f"{out / MARKER} lists files this export does not write: {odd[:3]}")


def _no_links(out: Path, wrote: set[str]) -> None:
    """Refuses a symlink on any path the export writes, and anywhere under out/static."""
    for rel in (*wrote, MARKER):
        p = out
        for part in Path(rel).parts:
            p = p / part
            if p.is_symlink():
                raise ExportError(f"{p} is a symlink; the export writes through none")
    for root, dirs, files in os.walk(out / "static", followlinks=False):
        for name in dirs + files:
            if (Path(root) / name).is_symlink():
                raise ExportError(
                    f"{Path(root) / name} is a symlink; the export writes through none"
                )


def _guard(out: Path, static: Path, force: bool, wrote: set[str]) -> None:
    """Refuses a folder the export did not make, one overlapping the pages, and symlinks (r2, r3 M1)."""
    src, dst = static.resolve().parent, out.resolve()
    if dst == src or src in dst.parents or dst in src.parents:
        raise ExportError(f"{out} overlaps the page source {src}")
    if out.is_symlink() or (out.exists() and not out.is_dir()):
        raise ExportError(f"{out} is not a folder")
    if (out / MARKER).is_symlink():
        raise ExportError(f"{out / MARKER} is a symlink")
    if (out / MARKER).is_file():
        _check_marker(out, wrote)
    elif out.exists() and any(out.iterdir()) and not force:
        raise ExportError(
            f"{out} is not empty and has no {MARKER}; name an empty folder or pass --force"
        )
    _no_links(out, wrote)


def _age(doc: dict[str, Any], now: datetime | None, stale_ok: bool) -> None:
    """Refuses a snapshot built more than the App's MAX_AGE before `now` unless asked (build r3 S7)."""
    if now is None or stale_ok:
        return
    try:
        built = datetime.fromisoformat(str(doc["built_at"]).replace("Z", "+00:00"))
    except (KeyError, ValueError) as err:
        raise ExportError("snapshot has no readable built_at") from err
    bound = appcode.module("integrity").MAX_AGE
    if now - built > bound:
        mins = (now - built).total_seconds() / 60
        raise ExportError(
            f"snapshot is {mins:.0f} min old, over {bound}; pass --stale-ok to export it"
        )


def write(
    doc: dict[str, Any],
    out: Path,
    static: Path = APP_STATIC,
    *,
    force: bool = False,
    now: datetime | None = None,
    stale_ok: bool = False,
) -> Path:
    """Checks the document, then writes index.html, static/ and snapshot.js under `out`.

    Only the export's own files are written, never through a symlink; nothing is removed.
    """
    if not snapshot.verify(doc):
        raise ExportError("snapshot failed its sha256 or schema check")
    _age(doc, now, stale_ok)
    if not (static / "app.js").is_file():
        raise ExportError(f"{static} has no app.js; run from the repository checkout")
    files = _files(static)
    wrote = {*files, "snapshot.js"}
    _guard(out, static, force, wrote)
    body = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    try:
        out.mkdir(parents=True, exist_ok=True)
        for rel, src in files.items():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_bytes(src.read_bytes())
        (out / "snapshot.js").write_text(f"window.WS_SNAPSHOT = {body};\n", encoding="utf-8")
        (out / MARKER).write_text(json.dumps(sorted(wrote), indent=1) + "\n", encoding="utf-8")
    except OSError as err:
        raise ExportError(f"{out}: {err}") from err
    return out / "index.html"
