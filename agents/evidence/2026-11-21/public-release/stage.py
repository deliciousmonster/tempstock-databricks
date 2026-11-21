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
