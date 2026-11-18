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


# After the page settles, copy what each uPlot chart was given into the DOM for --dump-dom.
PROBE = (
    "<script>setTimeout(function () { var p = document.createElement('pre'); p.id = 'probe';"
    " p.textContent = JSON.stringify((window.WS_CHARTS || []).map(function (u) { return {"
    " x: u.axes[0].label, y: u.axes[1].label, xt: u.axes[0]._values, yt: u.axes[1]._values,"
    " series: u.series.map(function (s) { return s.label; }) }; }));"
    " document.body.appendChild(p); }, 1500);</script>"
)


def render(out: Path, now: str, route: str = "#/outlook") -> str:
    assert CHROME.is_file(), "Google Chrome is needed for the browser layer"
    page = (out / "index.html").read_text(encoding="utf-8")
    seam = f'<script>window.WS_NOW = "{now}";</script>\n<script src="static/app.js">'
    page = page.replace("</body>", PROBE + "</body>")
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
        (out / "seam.html").as_uri() + route,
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


def probe(dom: str) -> list[dict]:
    import json

    m = re.search(r'<pre id="probe">([^<]*)</pre>', dom)
    assert m, "the probe did not run"
    return json.loads(html.unescape(m.group(1)))


def test_every_chart_titles_both_axes_with_units_and_readable_ticks(tmp_path):
    """Owner, 2026-11-18: "the ui charts have no labels on the axis"."""
    export.write(document(), tmp_path)
    charts = probe(render(tmp_path, "2026-11-18T12:20:00Z", "#/history"))
    assert [(c["x"], c["y"]) for c in charts] == [
        ("Date (UTC)", "CDW close (USD)"),
        ("Date (UTC)", "Anomaly (\u00b0C)"),
    ]
    for c in charts:
        assert c["xt"] and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", t) for t in c["xt"]), c["xt"]
    assert all(re.fullmatch(r"\$\d+", t) for t in charts[0]["yt"]), charts[0]["yt"]
    assert all(re.fullmatch(r"[+-]?\d+\.\d \u00b0C", t) for t in charts[1]["yt"]), charts[1]["yt"]
    assert all(len(c["series"]) == 2 for c in charts)  # one series each: no legend needed


def test_each_hold_shows_its_reason_in_plain_words(tmp_path):
    """The App never showed signal.reasons (open UI item)."""
    export.write(document(), tmp_path)
    text = html.unescape(render(tmp_path, "2026-11-18T12:20:00Z"))
    assert "hold reason: no climate normal for this date" in text
    assert "hold reason: forecast quarantined by the guard; prices not available in time" in text
    assert "hold reason: the model's own call, inputs complete" in text
    assert text.count("hold reason:") == 3
    call = html.unescape(
        render(tmp_path, "2026-11-18T12:20:00Z", "#/call/2026-11-18T10:30:00Z/2026-11-22")
    )
    assert "<dt>hold reason</dt><dd>no climate normal for this date</dd>" in call
