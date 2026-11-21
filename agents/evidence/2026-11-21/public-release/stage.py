"""Build the public staging tree from the worktree's tracked files, then redact the deck and links."""
import re, shutil, subprocess, sys
from pathlib import Path

SRC = Path("/Users/jrepp/Developer/tempstock/databricks/.claude/worktrees/public-release")
OUT = Path(sys.argv[1])
INCLUDE_DIRS = ("src", "app", "aibi", "resources", "tests", "docs", "scripts", "presentation", ".github")
INCLUDE_FILES = ("README.md", "LICENSE", "pyproject.toml", "uv.lock", "databricks.yml", ".python-version", ".gitignore", ".claude/hooks/sql_gate.py")

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=SRC, capture_output=True, text=True, check=True).stdout.split("\n")
for f in filter(None, files):
    if f in INCLUDE_FILES or f.split("/")[0] in INCLUDE_DIRS:
        (OUT / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / f, OUT / f)

def sub(path, old, new, count=1):
    p = OUT / path
    s = p.read_text()
    assert old in s, (path, old[:40])
    p.write_text(s.replace(old, new, count))

# links into the private record
sub("README.md", "| `agents/` | the developer crew's record of how this was built; start at [agents/history.md](agents/history.md) |\n", "")
sub("docs/design.md", "The plan and its reviews are summarised in\n[agents/history.md](../agents/history.md).", "The plan and its reviews are kept in the private build record.")
s = (OUT / "docs/known-issues.md").read_text()
s = s.replace("(`agents/state/decisions.md`) or the open items in `agents/state/state.md`", "or the open items of the private build record")
(OUT / "docs/known-issues.md").write_text(s)
s = (OUT / "docs/design.md").read_text()
s = s.replace("(`agents/evidence/2026-11-20/parity/workato-definitions.md`)", "(private build record)")
(OUT / "docs/design.md").write_text(s)
s = (OUT / "docs/operations.md").read_text()
s = s.replace("The design is in\n`agents/targets/weather-signal/products/bootstrap/spec.md`.", "")
s = s.replace("--out agents/evidence/<date>/proof", "--out <report folder>/proof")
(OUT / "docs/operations.md").write_text(s)
s = (OUT / "src/weather_signal/deploy/seed.py").read_text()
s = s.replace("the archive `agents/tools/archive-raw.py` writes", "the raw-archive folder the fetch writes")
(OUT / "src/weather_signal/deploy/seed.py").write_text(s)
s = (OUT / "tests/unit/test_app_resource_edges.py").read_text()
s = s.replace(" (`agents/evidence/2026-11-19/clean-run/bootstrap.log`)", "")
(OUT / "tests/unit/test_app_resource_edges.py").write_text(s)

# redacted deck
PATH = re.compile(r"`?agents/[A-Za-z0-9_./*<>-]+`?")
for name in ("deck.md", "claims.md", "architecture.md", "demo-script.md"):
    p = OUT / "presentation" / name
    s = p.read_text()
    s = s.replace("- Jaxon, for the Lovelytics forward-deployed engineer role", "- A walkthrough of the method for a technical audience")
    s = s.replace("The framing comes from PLAN.md.", "The framing comes from the project plan (private).")
    s = s.replace("warehouse `5614ef5d495acf76`", "the dev SQL warehouse").replace("5614ef5d495acf76", "the dev SQL warehouse")
    s = PATH.sub("the private run record", s)
    p.write_text(s)

s = (OUT / ".gitignore").read_text()
s = s.replace("# one repo, code at the root (agents/tools/fold-repo.sh)\n", "").replace("\n# Proof and teardown archives: data copies, kept on disk, not in git (manifests stay tracked)\nagents/evidence/**/archive/\n", "\n")
(OUT / ".gitignore").write_text(s.rstrip("\n") + "\n")

# owner rulings 2026-11-21: only the product name stays; reword the other flagged terms
def rep(path, pairs):
    p = OUT / path
    s = p.read_text()
    for old, new in pairs:
        assert old in s, (path, old[:50])
        s = s.replace(old, new)
    p.write_text(s)

DATA = "~/Developer/tempstock/data"
rep("README.md", [
    ("on WMT (Walmart) from", "on the WMT ticker from"),
    ("A data folder, `" + DATA + "`", "A data folder, `<data folder>`"),
    ("--seed-from " + DATA, "--seed-from <data folder>"),
    ("The agent's layer needs `crewkit`, a private package for now, so its tests skip.",
     "The agent's layer needs the `agent` extra, which CI does not install, so its tests skip."),
    ("it needs `crewkit` (private) and runs only for its author today.",
     "it needs `crewkit` (public, tags v0.16.2 to v0.17.1) and runs only for its author today."),
])
rep("docs/operations.md", [
    ("by `tempstock-fetch` in `" + DATA + "/fetch`", "by a separate fetch tool in `<data folder>/fetch`"),
    ("which writes `" + DATA + "/raw`", "which writes `<data folder>/raw`"),
    ("--seed-from " + DATA, "--seed-from <data folder>"),
    ("since `crewkit` is a private\ngit dependency, so the agent's layers skip",
     "since the agent's layers need\nthe `agent` extra (`crewkit` is public), so they skip"),
    ("(needs the private crewkit)", "(needs `crewkit`, public on GitHub)"),
])
rep("docs/known-issues.md", [
    ("because `crewkit` is a private git dependency and the job\n  holds no secret.",
     "because the agent's layers need the Claude CLI signed in on\n  the Mac (`crewkit` itself is public)."),
])
rep(".github/workflows/ci.yml", [
    ("crewkit is a private git\n      # dependency, so the agent's layers skip here",
     "the agent's layers need the\n      # Claude CLI login, so they skip here"),
])
rep("src/weather_signal/deploy/preflight.py", [(DATA, "~/Developer/weather-signal-data")])
for f in ("docs/design.md", "src/weather_signal/signal/estimate.py", "src/weather_signal/signal/gate.py", "tests/unit/test_estimate.py"):
    s = (OUT / f).read_text()
    s = s.replace("Parity with Workato's definitions", "Parity with the reference definitions")
    s = s.replace("as Workato rounds them", "as the reference rounds them").replace("as Workato's", "as the reference's")
    s = s.replace("as_workato_rounds_it", "as_the_reference_rounds_it").replace("Workato's walk tests", "the reference's walk tests")
    s = s.replace("in Workato's words", "in the reference's words").replace("Workato's 1.00200075", "the reference's 1.00200075")
    s = s.replace("follow Workato's", "follow the reference's").replace("Workato's `", "the reference's `")
    (OUT / f).write_text(s)
rep("presentation/claims.md", [("`WMT` = Walmart.", "`WMT` is the ticker the signal calls.")])
rep("tests/unit/deploy/test_gitfolder.py", [
    ("\"/Workspace/Users/owner@example.com/tempstock-databricks\"", "\"/Workspace/Users/owner@example.com/\" + config.GIT_FOLDER_URL.rsplit(\"/\", 1)[1].removesuffix(\".git\")"),
    ("\"https://github.com/example/tempstock-databricks.git\"", "\"https://github.com/example/\" + PATH.rsplit(\"/\", 1)[1] + \".git\""),
])
rep("presentation/claims.md", [("(private `crewkit`)", "(the `agent` extra is not installed there)")])
rep("src/weather_signal/deploy/archive_export.py", [('"Developer/tempstock/data"', '"Developer/weather-signal-data"')])
rep("tests/unit/deploy/test_archive_export.py", [('"Developer/tempstock/data"', '"Developer/weather-signal-data"')])
rep("docs/operations.md", [("`~/Developer/tempstock/data/raw`", "`<data folder>/raw`"), ("`~/Developer/tempstock/data/exports/dev`", "`<data folder>/exports/dev`")])
(OUT / ".crewkit-allow").write_text("user@vendor\\.com\nalerts@system\\.io\ndlt\\.table\n")
s = (OUT / "docs/operations.md").read_text()
a, b = s.index("## The crew in Claude Code"), s.index("## Bundle targets")
(OUT / "docs/operations.md").write_text(s[:a] + s[b:])
s = (OUT / "README.md").read_text()
s = "".join(l for l in s.splitlines(True) if not l.startswith("| `crew/`, `.claude/` |"))
(OUT / "README.md").write_text(s)
rep(".gitignore", [("# Agent lanes. The rest of .claude/ is tracked: hooks/, and agents/ and skills/ from crew/render.py.\n", "# Agent lanes.\n")])
(OUT / "tests/unit/test_claude_harness.py").unlink()  # tests the private crew/ harness, not in the tree
