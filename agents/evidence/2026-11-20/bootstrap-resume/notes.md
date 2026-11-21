# bootstrap-resume (2026-11-20, from main 37f9cb1)

proof-3's rebuild took four resumes (`../proof-3/bootstrap-resume-*.log`). Three of the stops
were bootstrap's own; the fourth (the agent extra missing from `.venv-connect`) was the docs'
sync line, which now carries `--extra agent`.

## Fix 1: a code-only change redeploys

`bundle plan` never compares wheel bytes. Every job named
`artifacts/.internal/weather_signal-0.1.0-py3-none-any.whl`, so a code-only change planned as no
change and `bundle: done` skipped the deploy. Community reports say serverless can also keep an
environment built from a wheel at an unchanged path (read, not measured here).

- `deploy/wheel.py`: `tag(repo)`, the first 12 hex of a sha256 over `pyproject.toml` and every
  file under `src/` (the wheel and the pipeline's synced files), `app/` and `aibi/`. It skips
  `__pycache__`, `.pyc` and `.DS_Store`, matched on the path below the repo root (review r1).
- The `app` phase: an App whose deployment SUCCEEDED still redeploys when `app/`'s digest
  differs from `<state_dir>/app-<target>-<prefix>.digest`. `app_run` writes that stamp after a
  good `bundle run ui_app`. With no stamp (another machine, or the first run after this change),
  the App redeploys once. That costs a deployment against Free Edition's daily App limit, not data.
- `Ctx.bundle` passes `--var wheel_tag=<tag>` on every bundle command, computed once per run.
- `databricks.yml`: a `wheel_tag` variable (default `manual`) and
  `workspace.artifact_path: ${workspace.root_path}/artifacts/${var.wheel_tag}`.

Changed code gives a new upload folder and a new library path, so the plan shows it and the
`bundle` phase deploys. The same code plans as before. The plan stays the one signal, and no stamp
file can drift from what's deployed.

Rejected: `dynamic_version: true`. It stamps the version from the wheel file's mtime, so each
build gets a new name. If `bundle plan` sees that name, the phase would never settle to done; if it
doesn't, the plan stays blind. Neither could be checked without a live plan. A local hash stamp
would leave serverless the same path.

Measured: `bundle validate` on dev, scratch (`t9_`) and prod resolves `artifact_path` to
`<root>/artifacts/<tag>`, with 0 warnings. Expected, not measured: a live `bundle plan` with a new
tag lists `update` on every job and on the pipeline that names the wheel. Each code change leaves
one old wheel folder under the bundle root; `--destroy` removes the root.

## Fix 2: seed keeps a landed copy of the same request

A raw file's name is `landing_key`: sha256 of source, endpoint, params without credentials, and
slot (`ingest/envelope.py`). Two fetches of one request share the path, while their bodies can
differ by bytes. When a landed file differs in size from the archive's, `seed.same_request` reads
it back. The file is kept with a `seed: kept <path>` line, once per path, only when both copies:

- decode as envelopes,
- recompute to the key in the name,
- name the path's source, and
- carry a `body_sha256` that matches their `body_text`.

Anything else at the path still stops the seed with the remove line, and nothing is overwritten.
That includes a bit-flipped gzip, whose `zlib.error` is now caught (review r1). A valid envelope
with a 500 status or an empty body is still kept; the pipeline's body check screens it downstream.
A read-back that does not answer is Unknown. Measured: all 220 files in
`~/Developer/tempstock/data/raw` recompute to their names. Not run against the dev volume.

## Fix 3: gitfolder skips a GitHub link without access

`repos create` or `repos update` answering "The link to your GitHub account does not have access"
now sets `ctx.git_folder_skip`. The recheck prints `gitfolder: skipped: <reason>` and bootstrap
exits 0, as with no credential. Any other Repos write failure still stops with exit 1. The skip
holds for one run; the next run tries again.

## Tests

`tests/unit/deploy/test_bootstrap_resume.py`, 13 tests. Control on 37f9cb1, with only the unwired
`wheel.py` copied in so the file collects: 9 fail. Those include all three named regressions:
the code-only redeploy, the kept landed copy, and the create skip. The four that pass on base:
the tag unit test, the same-code control, and the two stop cases whose message base already holds.
`tests/integration/test_pipeline_dev.py` now names the tagged wheel path (not run; it's live).

Review r1 added 6 tests to the file: the tag over each shipped tree (3 cases), the skip rule
under a `x__pycache__/c.pyc` root with `.DS_Store`, the App edit redeploy, and the bit-flipped
gzip. All 6 fail on ae5b690 and the 13 earlier ones pass there. That control ran with a shim:
`APP` and `digest` (returning the old `tag`) appended to ae5b690's `wheel.py` so the shared
conftest imports. The deploy conftest now stamps the App as deployed, so a done workspace stays
done.
