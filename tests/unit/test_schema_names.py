"""The schemas are raw, daily, signals, app and ops; no code path names the old medallion three."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = re.compile(r"(?i)(?<![a-z])(bronze|silver|gold)(?![a-z])")
CODE = (
    "src", "app", "pipelines", "resources", "dashboards", "genie", "notebooks", "schemas", "tests",
    ".claude/hooks", "databricks.yml", "pyproject.toml",
)  # fmt: skip
SELF = "tests/unit/test_schema_names.py"


def _tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--", *CODE], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [p for p in out.splitlines() if p != SELF and (ROOT / p).is_file()]


def test_no_code_path_names_an_old_schema():
    hits = []
    for p in _tracked():
        text = (ROOT / p).read_text(encoding="utf-8", errors="ignore")
        hits += [f"{p}:{text.count(chr(10), 0, m.start()) + 1}" for m in OLD.finditer(text)]
    assert hits == []


def test_no_code_path_is_named_after_an_old_schema():
    assert [p for p in _tracked() if OLD.search(p)] == []


def test_the_bundle_declares_the_five_schemas():
    text = (ROOT / "resources/catalog.yml").read_text(encoding="utf-8")
    for s in ("raw", "daily", "signals", "app", "ops"):
        assert f"name: ${{var.schema_prefix}}{s}\n" in text
