# Repro, build r3 (skeptic, round 3)

Target: `weather-signal` at `bce323e`, fresh `git clone` of `~/Developer/databricks/weather-signal` and checkout in a new directory under the session scratchpad (`skeptic-ui-r3-<pid>/wt`), `uv sync`, no edits. `.worktrees/ui` was not touched. Snapshot: `tests/ui/export_fixture.document()` dumped to `snap.json` and passed with `--from`. No Databricks call, no commits. Only paths under that directory were created or deleted. Source read first: `export.py:_guard` returns `list(json.loads(marker))` unchecked; `write` unlinks `out / rel` for every entry not rewritten, and writes with `write_bytes`, which follows symlinks.

Round number for `reviewRounds`: 3 (this skeptic pass over review-build-r3).

## M1: reproduced (measured on darwin), 4 of 4 legs

| Leg | Command | Output |
|---|---|---|
| Marker, relative | marker `["../victim/important.txt"]` in `t/f1`; `ui-export --from snap.json --out t/f1` | exit 0; `ls t/victim` empty, `important.txt` gone |
| Marker, absolute | marker `["<abs>/t/abs.txt"]` in `t/f2`; same command | exit 0; `t/abs.txt` gone |
| Symlinked `index.html` | export to `t/ok`, replace `ok/index.html` with a symlink to `t/v4/target.txt`, re-export | exit 0; `target.txt` (was `ORIG`) now starts `<!doctype html>` |
| Symlinked `static/vendor` | replace `ok/static/vendor` with a symlink to `t/v5`, re-export | exit 0; `t/v5` holds `uPlot.iife.min.js uPlot.LICENSE uPlot.min.css` |

Each leg ends with exit 0 and no warning. Scratch directory: `/private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/skeptic-ui-r3-99724`.

## Verdict: must-fix

Reach is narrow: the marker or symlink has to be planted in a folder the operator later exports into, and the act is limited to what that user can delete or overwrite. It is still a destructive act driven by unvalidated file content with a success exit, which is the class r2 M1 was bound on, and the first fix introduced the marker as a new trusted input. The fix is a few lines (entries must be relative strings that resolve under `out.resolve()`; refuse a symlink in the destination chain) with two tests (forged marker, symlinked `static`). I would not downgrade it. The one leg that could reasonably be should-fix is the symlink pair if the owner scopes the tool to a trusted folder; the marker deletion stays must-fix either way.

Not run: S1 to S5 of the review (should-fix, not in this brief).
