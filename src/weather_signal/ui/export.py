"""`weather-signal ui-export`: the pages and one snapshot in a folder that opens from `file://`."""

from __future__ import annotations

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from typing import Any

from weather_signal.ui import snapshot

BOUND_S = 60
# The pages live in the checkout's app/, not in the wheel; the export runs from the checkout.
APP_STATIC = Path(__file__).resolve().parents[3] / "app" / "static"


class ExportError(RuntimeError):
    """The snapshot could not be read in time or failed its check; nothing was written."""


def download(path: str, profile: str | None, bound_s: float = BOUND_S) -> dict[str, Any]:
    from databricks.sdk import WorkspaceClient

    def read() -> dict[str, Any]:
        resp = WorkspaceClient(profile=profile).files.download(path)
        if resp.contents is None:
            raise ExportError(f"{path}: empty response")
        return dict(json.loads(resp.contents.read()))

    pool = ThreadPoolExecutor(max_workers=1)
    try:
        return pool.submit(read).result(timeout=bound_s)
    except FutureTimeout as err:
        raise ExportError(f"{path}: no answer in {bound_s:.0f} s") from err
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def write(doc: dict[str, Any], out: Path, static: Path = APP_STATIC) -> Path:
    """Checks the document, then writes index.html, static/ and snapshot.js under `out`."""
    if not snapshot.verify(doc):
        raise ExportError("snapshot failed its sha256 or schema check")
    if not (static / "app.js").is_file():
        raise ExportError(f"{static} has no app.js; run from the repository checkout")
    out.mkdir(parents=True, exist_ok=True)
    if (out / "static").exists():
        shutil.rmtree(out / "static")
    shutil.copytree(static, out / "static")
    shutil.move(str(out / "static" / "index.html"), out / "index.html")
    body = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    (out / "snapshot.js").write_text(f"window.WS_SNAPSHOT = {body};\n", encoding="utf-8")
    return out / "index.html"
