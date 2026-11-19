# proof-destroy review, break round 1 (head 9286f0f vs main 5807da0)

Verdict: 0 must-fix. Happy path safe. 2 should-fix. Scratch copy: scratchpad/review-pd (detached 9286f0f); no Databricks write ran.

## 1. Can the var reach prod or dev be left unprotected
Measured (bundle validate, read-only, from review-pd; CLI v1.26.0):
- dev, default: schemas.raw, volumes.raw_files, volumes.ledger prevent_destroy true.
- dev, --var dev_holds=false: those three false (the intended lift).
- prod, default and --var dev_holds=false: all nine schemas/volumes true. Prod's holds are literals; the variable is not referenced under prod or scratch.
- Only src/weather_signal/bootstrap/proof.py:136 passes the var (HOLDS_OFF, in the dev teardown after _guard_state, the archive and the recount). Deploy and bootstrap build argv from scope.bundle_args, which has no dev_holds, so they leave the default true. destroy.py:49 (scratch destroy) does not pass it.
- Read from source: `BUNDLE_VAR_dev_holds=false` in the environment would lift dev's holds for any bundle command. That needs the operator to set it; should-fix S2, not must-fix.

## 2. Does the "nothing deleted" close misfire
_destroy_failed closes only when (a) the resources.json keys equal the starting keys and (b) the recount returns. Read from source:
- A deleted volume or schema: proof_archive.lost raises Stop ("does not exist, yet the dev state deploys it"), and a missing table gives count None != n, a Stop; both are caught, so the run stays resumable. Data loss through a volume or schema delete cannot close the run.
- Not caught by the recount: a file deleted from a volume that still exists (the recount flags only new or changed files). No destroy step does this on its own, so it takes a second fault.
- S1 (should-fix): if the engine leaves resources.json stale after a partial destroy (jobs, pipeline or App gone, state keys not yet rewritten), the run closes with its pointer removed although something was deleted. The data checks still passed, the archive is in $OUT, and the printed bootstrap --ledger-from redeploys, so no data is lost; it needs a stale state plus a partial delete. Not measured: engine is `direct`, which I expect to write state per resource, and I did not run a destroy. A test where the state keeps all keys while the destroy removes a job would show it.
- A resumed run has recount None, so it never closes; it stays resumable.

## 3. Earlier must-fix repros
The test_break_r*.py files in scratchpad/review-dh{,2,3,4} no longer exist (the folders are gone); nothing to port. Their regressions live in the repo's tests/unit/bootstrap. Suite, run once on review-pd: `uv run pytest -q tests/unit` gave 1022 passed, 2 skipped (102 s); the Engineer's evidence records 1243 passed over the full tree. `tests/integration/test_agent_contract.py` errors on a missing module in my scratch venv (environment, not the change); I did not chase it.

## 4. Happy path
Safe, read from source and the tests: with the pointer deleted, no _pending_refusal; a fresh --out passes _guard_state (dev state present), archives, recounts, then destroys with the lifted holds, dev_ guard first. The old run's archive stays in its folder and the live ledger is a superset, so nothing is lost. If the pointer is left, the run refuses and names the old --out, as designed.

## Should-fix
- S1 above (stale-state partial destroy closes the run).
- S2: `BUNDLE_VAR_dev_holds` in the environment lifts dev's holds for a plain destroy; consider a note in the README or a guard that rejects it.
