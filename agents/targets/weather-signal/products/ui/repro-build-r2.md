# Repro, build r2 (skeptic, round 2)

Target: `weather-signal` at `b0a0cdd` (`ui: App bundle tests, ...`), fresh `git clone` and checkout in the scratchpad (`.../scratchpad/r2`), `uv sync`, no edits. `.worktrees/ui` was not touched. Snapshot: `tests/ui/export_fixture.document()` dumped to `snap.json`, passed with `--from`; no Databricks call, no deploy.

## M1: reproduced (measured)

Source read first: `ui/export.py:write` does `shutil.rmtree(out/"static")` when it exists, `copytree`, then `shutil.move` of `index.html` over `out/index.html`. `cli.py:cmd_ui_export` passes `--out` through with no check.

### A. A user's directory

```
mkdir -p site/static; echo precious > site/static/mine.css
echo "<h1>mine</h1>" > site/index.html; echo keep > site/notes.txt
uv run --no-sync weather-signal ui-export --out ../site --from ../snap.json   # exit=0
ls site site/static
```

Output: `site` holds `index.html notes.txt snapshot.js static`; `site/static` holds `app.js integrity.js style.css vendor`. `mine.css` is gone, `index.html` is the export's (starts `<!doctype html>`), `notes.txt` survives. Exit 0, no warning, no prompt.

### B. `--out app`

```
uv run --no-sync weather-signal ui-export --out app --from ../snap.json
```

Exit 1, `FileNotFoundError: .../app/static` raised from `copytree` after the `rmtree`. `ls app/static`: no such directory. `git status --short`: seven tracked files deleted (`app.js`, `index.html`, `integrity.js`, `style.css`, `vendor/uPlot.*`). In the clone `git checkout -- app` restores them; uncommitted edits to the App source would not come back.

## Verdict: must-fix

The CLI deletes a directory the operator named, on unvalidated input, with exit 0 in case A. The README example is `--out <dir>`, so a typo or a reused folder reaches it. Case B is recoverable from git only for committed files. The fix is small and the review's fix check is sound: refuse a non-empty `out` without the export's own marker, and refuse an `out` whose `static` is `APP_STATIC`; a test that keeps a pre-existing `static/mine.css`.

One qualification: a reuse of a folder the export itself made (the intended path) must keep working, so the marker file is needed, not just "empty".

Round: 2. Reproduced: 1 of 1. Not reproduced: none.
