# TASK-038 public release, staged

Staged on 2026-11-21 from `main` 18b9040 plus the branch `public-release` (synthetic price fixtures).
Nothing was created, pushed or published: no GitHub repository, no visibility change.

## The tree

- Staging folder (scratch, not durable): `/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/public-release/tree`, a git repository with one commit by the noreply author `2762604+deliciousmonster@users.noreply.github.com` (the address `decisions.md` records for crewkit commits).
- Rebuild it with `stage.py` (here), which reads the worktree's files and applies the redactions below. File list: `file-list.txt`, 409 files.
- In: `src` (115), `app` (15), `aibi` (2), `resources` (9), `tests` (248), `docs` (4), `scripts` (2), `presentation` (4, redacted), the README, `LICENSE`, `pyproject.toml`, `uv.lock`, `databricks.yml`, `.python-version`, `.gitignore`, `.github/workflows/ci.yml`, `.claude/hooks/sql_gate.py`, and a `.crewkit-allow`.
- Out: `agents/` (204 tracked files), the rest of `.claude/`, every untracked and ignored file, `dist/`, `.venv`, all evidence and archives.
- Beyond the REQ-036 list, the build needs the root files, the CI workflow and the SQL gate (a test and `docs/operations.md` use it). The owner can strike any of them.

## Changes made for the public tree (stage only, not in the worktree)

- README row for `agents/` removed; links and path citations into `agents/` in `docs/`, `src/weather_signal/deploy/seed.py`, `tests/unit/test_app_resource_edges.py` and `.gitignore` reworded to "the private build record".
- Deck: `presentation/deck.md` slide 1 no longer names the owner or the employer; "PLAN.md" becomes "the project plan (private)". Every `agents/...` path in the four presentation files becomes "the private run record", the SQL warehouse id is dropped, and `claims.md` carries a line saying so. Redacted copies are in `deck-redacted/`.
- `.crewkit-allow` allows three false positives: two sample addresses and a decorator in a vendor schema fixture and a test.

## Fixtures (in the worktree, branch `public-release`)

- `av-wmt-compact.json`, `av-spy-compact.json`, `yahoo-wmt-recent.json` and `yahoo-wmt-daily.json` keep their recorded dates and document shape; every price and volume is a seeded random walk from `tests/fixtures/synthetic_prices.py`. The Yahoo recent closes equal the Alpha Vantage closes on shared dates, as the contract tests need.
- `stooq-pow.html` lost its recorded challenge string and nonce.
- Two assertions in `tests/contract/test_price_payloads.py` took the synthetic values (2.98 and 59.78); a provenance comment and one test name no longer say "real".
- Real closes against synthetic: 3 equal values by chance across 283 closes, no run of 3 shared in any file (measured against `main`'s fixtures).
- Weather fixtures (`era5-*`, `prevruns-*`) stay: Open-Meteo data under CC BY 4.0, credited, no price row.

## Scan results (`scan.sh`, output in `scan-output.txt`)

| Check | Result |
|---|---|
| Commits | 1, noreply author and committer |
| Secrets, tokens, keys (key, bearer, JWT, PEM, cloud and GitHub token patterns) | none |
| The Alpha Vantage key file's value | in 0 files, 0 lines of the commit |
| Emails | none outside `example.*` and noreply, apart from 3 sample addresses in the vendor `bundle-schema.json` doc strings and one `@dlt.table` decorator, allowed in `.crewkit-allow` |
| Absolute home paths | none; `/Users/someone` in a plist test and two schema doc examples are dummies |
| Workspace host, org and warehouse ids | none; `example.cloud.databricks.com` is a test double |
| Names (`crewkit denylist --dir`), structural | 0 hits |
| Names, terms file (never printed) | 334 hits on terms 3, 4, 5 and 11 of the list; by context they land on the project's own name, its parent folder and repository name, a counterparty and a company named in the README and claims. No person or employer name remains (own grep for the owner's names and the employer: 0). |
| Real price rows | none by comparison with `main`'s fixtures |

The term hits are the owner's call, not a defect found: term 4 alone covers 310 lines because it matches the product's name in every file, so the public repository cannot pass the list as written without a ruling on what it is for.

## Credit and secret rules

- REQ-026 credit "Weather data by Open-Meteo.com (CC BY 4.0)" is in `README.md` line 8, the App's `app/static/index.html` footer and `app/ws_ui/main.py` `NOTICE`, and deck slide 3. Read from the files; no test asserts it.
- REQ-027: the secret scan above, and `.github/workflows/ci.yml` uses no secret.

## Checks in the worktree

- `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process`: 1539 passed, 9 warnings.
- `developer gates all --profile python --dir . --base main`: pass.
- The staged tree's own suite (without `tests/ui`, which drives the Mac's Chrome): 1507 passed (`stage-tests.txt`).

## What the owner names

1. The repository name. It sets `GIT_FOLDER_URL` (`src/weather_signal/config.py:22`, now `deliciousmonster/tempstock-databricks.git`), the README CI badge (two URLs, line 6) and `pyproject.toml` `Repository` (line 32). `test_gitfolder.py` uses `example/tempstock-databricks` and needs no change. Those lines stay as they are until he names it.
2. `GIT_FOLDER_URL` itself, which the workspace Git folder clones; it must point at the public repository.
3. Whether the terms list applies here, and what to do with the hits above.
4. The noreply address, if `2762604+deliciousmonster@users.noreply.github.com` is not the one.

## Risks

- The README, `docs/operations.md`, `docs/known-issues.md` and the CI comment say `crewkit` is a private package; REQ-037 says it is public at v0.16.2. The statements are stale and not edited here; CI still skips the agent's layers on that basis.
- The public `claims.md` no longer points to evidence, so REQ-028 ("every claim names its run") holds only in the private repository.
- `docs/` and the README still describe `~/Developer/tempstock/data` and the private fetch; they are `~/` paths, not leaks, but the data folder is not in the tree.
- The scratch staging folder does not survive a reboot; `stage.py` rebuilds it from the branch.

## Rebuild 2026-11-21 after the owner's rulings

- Rulings: the product name may appear; terms 3, 5 and 11 (parent folder, a counterparty, a company the README names) are reworded; the public repository is `deliciousmonster/tempstock-databricks`; no `agents/` path or citation anywhere.
- `stage.py` now also rewords those terms, drops `tests/unit/test_claude_harness.py` and the README and `docs/operations.md` text on the private `crew/` harness, fixes the crewkit "private" lines (public, v0.16.2 to v0.17.1), and writes `.crewkit-allow`. The test data-folder default and example names changed in the staged copy only.
- Tree commit e0ec39a (restaged from main 7f88543, metro result in the deck), 411 files; scan: `scan-output.txt`. `agents/` paths and references: 0 and 0.
- Remaining term 3 hits: 3 lines (README badge, `pyproject.toml` Repository, `GIT_FOLDER_URL`), which ruling 2 requires to carry the repository name. `.crewkit-allow` cannot allow a term hit.
