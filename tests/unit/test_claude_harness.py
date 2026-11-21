"""The crew rendered into .claude/ is current with crew/, and the check catches drift."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("crewkit")

ROOT = Path(__file__).resolve().parents[2]


def _renderer():
    spec = importlib.util.spec_from_file_location("crew_render", ROOT / "crew" / "render.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


render = _renderer()


def test_rendered_tree_is_current():
    assert render.stale(ROOT, render.render()) == []


def test_crew_passes_crewkit_lint():
    assert render.problems() == []


def test_rendered_files_are_tracked_not_ignored():
    paths = sorted(render.render())
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", *paths], cwd=ROOT, capture_output=True, text=True
    )
    assert ignored.stdout == ""
    probe = subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", ".claude/worktrees/lane/x.py"], cwd=ROOT
    )
    assert probe.returncode == 0, ".claude/worktrees/ must stay ignored"


def test_no_home_path_in_rendered_text():
    for rel, text in render.render().items():
        assert "/Users/" not in text and "/home/" not in text, rel


@pytest.fixture
def tree(tmp_path):
    expected = render.render()
    render.write(tmp_path, expected)
    (tmp_path / ".claude" / "worktrees" / "lane").mkdir(parents=True)
    (tmp_path / ".claude" / "worktrees" / "lane" / "keep.md").write_text("x", encoding="utf-8")
    (tmp_path / ".claude" / "hooks").mkdir()
    (tmp_path / ".claude" / "hooks" / "sql_gate.py").write_text("x", encoding="utf-8")
    assert render.stale(tmp_path, expected) == []
    return tmp_path, expected


def test_check_fails_on_an_edited_file(tree):
    root, expected = tree
    path = root / ".claude" / "agents" / "ws-reviewer.md"
    path.write_text(path.read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
    assert render.stale(root, expected) == ["stale: .claude/agents/ws-reviewer.md"]


def test_check_fails_on_a_missing_or_extra_file(tree):
    root, expected = tree
    (root / ".claude" / "skills" / "deploy" / "SKILL.md").unlink()
    (root / ".claude" / "agents" / "ws-old-role.md").write_text("x", encoding="utf-8")
    assert render.stale(root, expected) == [
        "missing: .claude/skills/deploy/SKILL.md",
        "extra: .claude/agents/ws-old-role.md",
    ]


def test_check_fails_when_crew_source_changes(tmp_path):
    crew = tmp_path / "crew"
    shutil.copytree(ROOT / "crew", crew)
    role = crew / "roles" / "reviewer.md"
    role.write_text(role.read_text(encoding="utf-8") + "\n- One more rule.\n", encoding="utf-8")
    assert render.stale(ROOT, render.render(crew)) == ["stale: .claude/agents/ws-reviewer.md"]


def test_write_leaves_worktrees_and_hooks_alone(tree):
    root, expected = tree
    (root / ".claude" / "agents" / "ws-old-role.md").write_text("x", encoding="utf-8")
    render.write(root, expected)
    assert render.stale(root, expected) == []
    assert (root / ".claude" / "worktrees" / "lane" / "keep.md").read_text(encoding="utf-8") == "x"
    assert (root / ".claude" / "hooks" / "sql_gate.py").is_file()


def test_lint_names_a_tool_the_role_lacks(tmp_path):
    crew = tmp_path / "crew"
    shutil.copytree(ROOT / "crew", crew)
    check = crew / "skills" / "check.md"
    text = check.read_text(encoding="utf-8").replace("`Bash`, ", "`Bash`, `Write`, ")
    check.write_text(text, encoding="utf-8")
    found = render.problems(crew)
    assert len(found) == 1 and "reviewer" in found[0] and "Write" in found[0]
