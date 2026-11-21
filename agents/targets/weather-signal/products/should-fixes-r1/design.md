# Should-fixes from the 2026-11-20 reviews

Branch from main b8f2be8, for the 2026-11-21 teardown and rebuild. Each fix has a test that fails on
b8f2be8; the run against b8f2be8's `src/` (via `git archive`, `PYTHONPATH`) gave 15 failed of the new tests,
listed below, and two guard tests that pass on both.

## Catch-up unavailable marks (`src/weather_signal/ingest/unavailable.py`, `catchup.py`)

1. An existing mark at write time is success. `record` now settles an `exists` answer: a mark that
   parses for the same span is kept as the other run wrote it; one that does not parse is deleted
   and rewritten; a delete or put that fails, or a read that is `Unreadable`, is still `Unwritten`
   (a failure). Tests: `test_a_mark_that_does_not_parse_is_rewritten_not_failed_every_run`,
   `test_a_mark_an_overlapping_run_wrote_first_is_kept_as_success[False|True]`.
2. A `last_checked` that does not parse makes the mark due now (`Mark.due`); a mark whose fields
   have the wrong type (a string `rechecks`, a null date) is not a mark, so the span is refetched and
   its mark rewritten by fix 1. Tests: `test_a_mark_whose_last_check_does_not_parse_or_is_in_the_future_is_due_now[*]`,
   `test_a_mark_with_a_field_of_the_wrong_type_is_not_a_mark`.
3. A hole or tail chunk whose landing answers `unknown` counts in `failed` and names itself in
   `left`. Test: `test_a_hole_whose_landing_does_not_answer_fails_the_run` (`test_catchup_holes.py`).
   `exists` still counts as neither: another writer landed the same key.

Round 2 (break review of 64ad523, `scratchpad/should-fixes-review-r1.md`): a `last_checked` in the
future is due now (`test_a_mark_whose_last_check_does_not_parse_or_is_in_the_future_is_due_now[2999-01-01]`); an `unknown` landing is checked
once with `exists`, present counts as landed, absent or unknown as failed
(`test_a_landing_that_lost_its_reply_is_checked_once[*]`).

Not fixed: review r1 should-fix 3 (an all-null column from a transient glitch is marked and skipped
for 7 days, surfaced only in the ingest report). By design of that change.

## Proof records (`src/weather_signal/deploy/proof.py`, `proof_verify.py`)

4. `_set_aside` renames the log before the json. A stop between the two leaves `bootstrap.json`
   in place, so the next set-aside picks the same number and completes the pair. Test:
   `test_a_stop_between_the_set_aside_renames_keeps_the_first_attempts_log`.
5. `bootstrap` writes `bootstrap.json` with `rc` and `ended` null before the bootstrap starts and
   replaces it at exit. `verify` on a started record stops with "began ... and recorded no exit"
   instead of "no bootstrap record"; the next `finish` sets it aside as `bootstrap-<n>.*` with its
   log. Test: `test_a_finish_killed_during_its_bootstrap_leaves_a_started_record`.

## Old upload folders (`src/weather_signal/deploy/artifacts.py`, called from `phases.bundle_run`)

6. After `bundle deploy` exits 0, `artifacts.prune` lists
   `/Workspace/Users/<me>/.bundle/weather-signal/<dev|scratch-tN_>/artifacts` and deletes each
   direct child folder whose name is a tag (12 hex, or `manual`), keeping this deploy's and the
   newest other by `modified_at`, which a run started before the deploy may still install from.
   Prod is never pruned (round 2). The root is built only for dev with prefix `dev_` and scratch
   with a `tN_` prefix; a user name with `/` is refused. It deletes nothing when the deploy's tag is
   not a digest, the listing does not answer or is not JSON, a tag folder has no integer
   `modified_at`, or the listing lacks this deploy's own folder. A failed prune never fails the phase; it says one line. Left alone: the pre-tag
   `artifacts/.internal`, files, and any other name. The listing compares paths with and without
   the `/Workspace` prefix, since which form the API returns was not measured. Tests:
   `tests/unit/deploy/test_artifacts_prune.py` on the fake world (`conftest.Workspace.artifacts`).
   Expected, not measured: that `workspace delete --recursive` removes a tag folder on the live
   workspace; no live call was made beyond `bundle validate`.

## Item 7: the ingest task ran twice in one catch-up (read only, no fix)

Run 748066321588478 is the Jobs service's retry of 941963720812776 inside the same job run
511975971160441: its output metadata has `attempt_number: 1`, `trigger: RETRY` and
`original_attempt_run_id: 941963720812776` (measured, `scratchpad/out-748066321588478.json`).
Bootstrap started it once. The `catchup` phase is `reconcile`, so `drive` runs `catchup_run` once
and never rechecks it (`phases.py`, `drive`); `catchup_run` issues one `bundle run ingest`; there is
no `catchup_done`. `ingest.job.yml` sets no `max_retries`, and the task runs on serverless, whose
auto-optimization retries a failed task unless `disable_auto_optimization` is set (the bundle schema
of CLI v1.26.0 has that field; the retry policy itself is read from Databricks docs, not measured).

Spend: not doubled on every bootstrap. A catch-up that succeeds is not retried. One that fails is
run again with a fresh `om_budget.Ledger`, skips what landed, and may spend up to another `BUDGET`
(2000 weighted units), so a failing catch-up costs up to twice the per-run cap. In proof-3 the retry
landed the 13 deferred spans and failed the same unavailable span again. The same retry applies to a
failed hourly ingest run. Disabling it is one line per task (`disable_auto_optimization: true`, or
`max_retries: 0` if that overrides), left for the Lead to decide since the behaviour change was not
measured and the retry did useful work in proof-3.
