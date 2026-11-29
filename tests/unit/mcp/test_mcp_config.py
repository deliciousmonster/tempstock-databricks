"""The project `.mcp.json`: the managed dbsql server as the reader, with no secret in the file."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / ".mcp.json"


def _entry() -> dict[str, str]:
    doc = json.loads(CONFIG.read_text(encoding="utf-8"))
    entry: dict[str, str] = doc["mcpServers"]["databricks-sql"]
    return entry


def test_entry_is_the_managed_dbsql_server_over_http() -> None:
    e = _entry()
    assert e["type"] == "http"
    assert re.fullmatch(r"https://[a-z0-9.-]+/ai-gateway/mcp-services/system\.ai\.dbsql", e["url"])


def test_header_comes_from_the_reader_helper_in_a_venv() -> None:
    helper = _entry()["headersHelper"]
    assert re.fullmatch(r"/\S+/\.venv/bin/python -m weather_signal\.deploy\.reader headers", helper)


def test_no_secret_in_the_file() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    assert set(_entry()) == {"type", "url", "headersHelper"}
    for pattern in (r"Bearer", r"dapi[0-9a-f]", r"dose[0-9a-f]", r"eyJ", r"(?i)secret|token"):
        assert not re.search(pattern, text), pattern
