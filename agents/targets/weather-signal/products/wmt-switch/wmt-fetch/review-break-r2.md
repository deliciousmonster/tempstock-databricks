# wmt-fetch: break_change, round 2

Branch `wmt-fetch` at `469fc41` (fix round on `a3f37b3`), read and run on a detached scratch worktree
(removed after), the Engineer's Connect venv read-only with `PYTHONPATH` on the scratch `src`. No
vendor call, fake bodies only, no Databricks write, no `backfill`; PID 55737 was alive and untouched.
Probes are in `wmt-fetch/repro-r2/` (`probe_r2.py`, run from the worktree root; `mut2.sh`, which
needs its scratch paths repointed).

## Must-fix

None. M1 and M2 close; no real-shaped body that should land was refused in the probes.

## Round 1 closure (measured)

- M1: `repro-r1/repro_validate.py` at `469fc41`: null close on 1998-11-30 -> `ok=False, "1 sessions
  missing or null, first 1998-11-30"`; all null -> refused; Saturday bar -> `"bar on 1995-07-01, not
  a session"`; SPY body from 1993-01-04 against 1993-01-29 -> refused; a 50% step after a null is
  still refused by the split guard (5b). Control full body `ok=True`.
- M2: `pytest tests/unit`: 483 passed. Mutants on the full unit suite, each fails: `src.fetch(ticker,
  HISTORY_START, end)` 1 failed (`test_a_full_history_lands_once_under_its_span`);
  `validate.history(..., HISTORY_START)` 8 failed; start check removed 2 failed (first
  `test_a_body_from_before_the_requested_start_is_refused`); off-session check removed
  1 failed. Round 1 had both fetch mutants surviving at 59 passed.

## Tried to break the fix; the refusals did not fire on these

All `validate.history`, start 1991-01-01, seed calendar, fixed `fetched_at`:

| Body | Verdict |
|---|---|
| WMT first bar 1991-01-02 (period1 1991-01-01), full sessions | ok |
| fetched 2026-11-18 16:00Z mid-session, last bar today with a partial close | ok |
| same, today's close null | ok (`last` clamps to the latest closed session) |
| same, extra live bar stamped 16:00Z on today | ok |
| bar stamps 00:00Z, 04:00Z, 13:30Z, 14:30Z, 21:00Z (same UTC date) | ok |
| fetched Sunday 2026-11-22, last bar Friday | ok |
| `adjclose` present beside `close` | ok; only `quote[0].close` is read, as before |

The existing fixtures give `close` only (`tests/unit/test_history_command.py:19-23@469fc41`), and the
contract fixture `tests/fixtures/yahoo-cdw-daily.json` carries both; neither is refused for shape.

## Should-fix

### S1. A null-close bar on a non-session day is refused like a data bar

`src/weather_signal/ingest/validate.py:227-229@469fc41` (`_shape`) puts every bar, null or not, into
the off-session test. Measured: a null-close bar on Good Friday 2015-04-03 -> `ok=False, "bar on
2015-04-03, not a session"`; the same with a close is also refused (intended). A null row carries no
data, so refusing it costs a landing for nothing. If Yahoo emits null rows on exchange holidays for
1991-2012, WMT stalls at three calls a day until held, and the landing is final only once it succeeds.
Whether Yahoo does this was not measured (no vendor calls). Ask: count only non-null bars in the
off-session test, or decide on the record that a null row is a refusal.

### S2. The tail is unchecked, and a partial last bar lands final

`validate.py:200@469fc41`: `last = min(bars[-1][0], latest_closed)`. `prices` (`:177-185`) allows a
newest bar two sessions behind, so a body missing the last two closed sessions passes (measured: ok),
and `history.step` never refetches a landed ticker. A body fetched mid-session lands today's partial
close the same way (measured: ok). Both were true at `a3f37b3`; neither costs quota. Whether silver
reads the last bar from this landing was not checked. Ask: say in the plan that the daily prices flow
owns the newest sessions, or require the last bar to be the latest closed session.

### S3. Carried from round 1, unchanged

Round 1 S1, S3 and S6 are not touched by this round (S2 and S4 were not must-fix; S4 and S5 are now
in `docs/design.md`). `BENCHMARK_FIRST` XLP 1998-12-22 is still unverified against Yahoo; a wrong date
is one `invalid` a day with no Open-Meteo cost.

## What ran and found nothing

- `pytest tests/unit` at `469fc41`: 483 passed.
- UPSTREAM-PRACTICE.md: the target folder records none, so no target review check applied.
