# Check

Runs what CI runs (`.github/workflows/ci.yml`), offline: no workspace, no secret, no Chrome.

**Tools:** `Bash`, `Read`, `Grep`

1. Install exactly the lock: `uv sync --locked`. Add `--extra agent` to run the agent's layers too;
   without it those tests skip.
2. Lint: `uv run --no-sync ruff check src app tests`.
3. Typecheck: `uv run --no-sync mypy`.
4. The suite: `uv run --no-sync pytest -q -m "not integration and not live" tests/unit tests/contract tests/spark tests/app tests/process`.
   `tests/spark` needs Java 17.
5. Report each step's exit code and every failing test by node id, with its first assertion line.
   Fix nothing unless asked.
