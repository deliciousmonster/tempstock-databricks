# Reproduction, build review r1 (ui @ 18371be)

Round 1 of the build loop (`reviewRounds`: 1). Scratch clone of `~/Developer/databricks/weather-signal` at `18371be`, fresh `uv sync`, macOS arm64, uv with Python 3.12 (root env) and 3.11 (app env). The `.worktrees/ui` checkout was not touched. No commits.

## M1. `tests/app` skipped by the standard run: reproduced

| Command | Result (measured) |
|---|---|
| `uv sync` | ok; root env has `fastapi 0.163.2` and `uvicorn` (pulled in transitively), no `httpx` |
| `uv run pytest -q tests/app` | `no tests ran in 0.01s`, exit 0 |
| `uv run pytest -q tests --ignore=tests/integration` | `377 passed`; none from `tests/app` |
| `.venv-app` (3.11) from `app/requirements.txt` + `pytest httpx`, `python -m pytest -q tests/app` | `24 passed` |
| root env after `uv pip install httpx`, `uv run --no-sync pytest -q tests/app` | `24 passed` (3.12) |

Mechanism, read from `tests/app/conftest.py`: `import fastapi` and `import httpx` sit in one `try`; either missing sets `collect_ignore_glob = ["test_*.py"]`. In the clean root env fastapi is present and `httpx` is the missing import, so the brief's "fastapi isn't installed" is imprecise: the skip is caused by `httpx` (the dev group lacks it; `app/requirements.txt` does not list it either, only the test client needs it). Nothing prints a skip; exit code is 0 and the README's gate line is `uv run pytest -q tests/unit tests/contract tests/spark`, which never names `tests/app`.

Side observation (measured): `uv run --with httpx pytest -q tests/app` still printed "no tests ran" because the `pytest` entry point resolves outside the overlay; `uv run --with httpx python -m pytest` ran 24. A fix that relies on `--with` would repeat the silent skip.

## Judgment: must-fix

The 24 tests are the only coverage of the App's auth (401), 405, 503, tampered-snapshot refusal and last-good-copy behaviour, and no documented command runs them. A gate that reports success while skipping them is the failure mode the Reviewer role names. Should-fix would hold only if the gate were never read as covering the App; the review and plan treat it as covering U1/U2.

Fix check, from the review: `uv run pytest -q tests/app` collects and runs 24. Suggested shape (not applied): add `httpx` to the `dev` group, replace `collect_ignore_glob` with a hard failure (or `pytest.importorskip` plus a CI assertion that the count is 24), and add `tests/app` to the README gate line.

## Not reproduced

None.
