# Break r2 fixes, foundation-r2 (47c3330 tests, f62c67f fix), 2026-11-17

Measured on darwin: 23 new tests fail on 8265e9e (fails-on-8265e9e.log); 285 pass on f62c67f, wheel
and editable; gates against main pass; mypy clean; control 43 of 43 mutations red (control/).
Fakes only: no network, no Databricks, ~/.local/state/weather-signal/ not read or written.

Not fixed, by choice or out of scope:
- `--limit` still counts every call, invalid ones included, so a pass never spends past N calls; an
  invalid chunk goes after the fresh ones instead of being free of the limit (review asked the latter).
- Steady jobs on Databricks still retry inside one envelope, counted once in their ledger (read, not run).
- A history.json written before this change is kept under `untargeted` and not honoured: the next
  `history` pass refetches each ticker once (3 Yahoo calls) and lands a copy with a new slot end.
- The tail chunks the running chain landed with daily ends are new keys under the weekly grid: about
  one ERA5 and one Previous Runs resend (~400 weighted) the first pass after the fast-forward.
- S-3, S-4, S-7, S-9 untouched.
