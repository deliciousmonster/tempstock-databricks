"""The export from `file://` in headless Chrome: each card's badge is the Python rule's label at WS_NOW."""

from __future__ import annotations

import html
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.ui.export_fixture import document
from tests.unit.ui.test_integrity import integrity
from weather_signal.ui import export

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
pytestmark = pytest.mark.skipif(
    sys.platform != "darwin", reason="the browser layer runs on the Mac (plan: macos-local)"
)


def render(out: Path, now: str) -> str:
    assert CHROME.is_file(), "Google Chrome is needed for the browser layer"
    page = (out / "index.html").read_text(encoding="utf-8")
    seam = f'<script>window.WS_NOW = "{now}";</script>\n<script src="static/app.js">'
    (out / "seam.html").write_text(
        page.replace('<script src="static/app.js">', seam), encoding="utf-8"
    )
    args = [
        str(CHROME),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--virtual-time-budget=3000",
        f"--user-data-dir={out / '.chrome'}",
        "--dump-dom",
        (out / "seam.html").as_uri() + "#/outlook",
    ]
    return subprocess.run(args, capture_output=True, text=True, timeout=60, check=True).stdout


def badges(dom: str) -> list[tuple[str, str]]:
    found = re.findall(
        r'<span class="badge ([a-z_]+)">([^<]*)</span><span class="at-read">([^<]*)</span>', dom
    )
    return [(cls, html.unescape(text)) for cls, text, _ in found]


@pytest.mark.parametrize("now", ["2026-11-18T12:20:00Z", "2026-11-18T14:00:00Z"])
def test_cards_show_the_rule_at_the_viewer_clock(tmp_path, now):
    doc = document()
    export.write(doc, tmp_path)
    dom = render(tmp_path, now)
    status = doc["payload"]["status"]
    want = []
    for c in sorted(doc["payload"]["outlook"], key=lambda c: c["horizon_days"]):
        key = integrity.state({**c, **status}, now)
        want.append((key, integrity.label(key, status["read_at"])))
    assert badges(dom) == want and len(want) == 7
    assert {k for k, _ in want} == ({"verified"} if now.endswith("12:20:00Z") else {"stale"})
    assert "at snapshot, 12:15 UTC: verified" in html.unescape(dom)
    assert "Static snapshot built 2026-11-18T12:15:00Z" in dom
    assert "<img" not in dom.split("<main", 1)[1]


def test_without_the_seam_the_real_clock_is_used(tmp_path):
    export.write(document(), tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "WS_NOW" not in page
