"""The export writes the pages and `window.WS_SNAPSHOT`, and writes nothing for a document that fails its check."""

from __future__ import annotations

import json

import pytest

from tests.ui.export_fixture import document
from weather_signal import cli
from weather_signal.ui import export


def test_writes_the_pages_and_the_snapshot(tmp_path):
    doc = document()
    src = tmp_path / "snapshot.json"
    src.write_text(json.dumps(doc), encoding="utf-8")
    out = tmp_path / "out"
    assert cli.main(["ui-export", "--out", str(out), "--from", str(src)]) == 0
    assert (out / "index.html").is_file() and (out / "static" / "app.js").is_file()
    assert (out / "static" / "integrity.js").is_file() and (
        out / "static" / "vendor" / "uPlot.iife.min.js"
    ).is_file()
    js = (out / "snapshot.js").read_text(encoding="utf-8")
    assert (
        js.startswith("window.WS_SNAPSHOT = ") and json.loads(js[21:].rstrip().rstrip(";")) == doc
    )
    html = (out / "index.html").read_text(encoding="utf-8")
    assert html.index("integrity.js") < html.index("snapshot.js") < html.index("app.js")


def test_a_tampered_snapshot_writes_nothing(tmp_path):
    doc = document()
    doc["payload"]["outlook"][0]["shown_action"] = "buy"
    with pytest.raises(export.ExportError, match="sha256"):
        export.write(doc, tmp_path / "out")
    assert not (tmp_path / "out").exists()
