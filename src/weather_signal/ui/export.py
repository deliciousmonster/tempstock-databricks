"""`weather-signal ui-export`: the pages and one snapshot in a folder that opens from `file://`."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from weather_signal.ui import snapshot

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


def _guard(out: Path, static: Path, force: bool) -> list[str]:
    """What the last export wrote here; refuses a folder the export did not make (review build r2 M1)."""
    src, dst = static.resolve().parent, out.resolve()
    if dst == src or src in dst.parents or dst in src.parents:
        raise ExportError(f"{out} overlaps the page source {src}")
    marker = out / MARKER
    if marker.is_file():
        return list(json.loads(marker.read_text(encoding="utf-8")))
    if out.exists() and any(out.iterdir()) and not force:
        raise ExportError(
            f"{out} is not empty and has no {MARKER}; name an empty folder or pass --force"
        )
    return []


def write(
    doc: dict[str, Any], out: Path, static: Path = APP_STATIC, *, force: bool = False
) -> Path:
    """Checks the document, then writes index.html, static/ and snapshot.js under `out`.

    Only the export's own files are written or removed; anything else in `out` is left alone.
    """
    if not snapshot.verify(doc):
        raise ExportError("snapshot failed its sha256 or schema check")
    if not (static / "app.js").is_file():
        raise ExportError(f"{static} has no app.js; run from the repository checkout")
    before = _guard(out, static, force)
    files = _files(static)
    out.mkdir(parents=True, exist_ok=True)
    for rel, src in files.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(src.read_bytes())
    body = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    (out / "snapshot.js").write_text(f"window.WS_SNAPSHOT = {body};\n", encoding="utf-8")
    wrote = [*files, "snapshot.js"]
    for rel in set(before) - set(wrote):
        if (out / rel).is_file():
            (out / rel).unlink()
    (out / MARKER).write_text(json.dumps(sorted(wrote), indent=1) + "\n", encoding="utf-8")
    return out / "index.html"
