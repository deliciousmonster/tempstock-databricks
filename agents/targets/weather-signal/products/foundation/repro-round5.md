# Round 5 reproduction: R5-1 and R5-2

Round number for `reviewRounds`: 5. Both items reproduced. Scripts written from `plan.md` text (ledger paragraph, "Owed tickers"), not from the reviewer's; arithmetic only, measured by simulation, no network.
Scripts: `scratch/repro5/r51.py`, `scratch/repro5/r52.py` (run `python3 -I <file>`).

## R5-1: spacing rule vs fixed `:05` cron — reproduced

Rule as written: a claim is refused unless at least 24 h 5 min after the same slot's claim the day before. The cron fires every 24 h at `HH:05`, so consecutive claims are 24 h plus the difference of two start jitters. Passing needs a 300 s difference; jitter of seconds gives 23.9988 to 24.0013 h.
Per slot over 60 days (200 seeds each, start jitter up to 5, 30, 120 and 290 s, call latency 0.2 to 4 s):
- refused claim leaves no record: 30 of 60 go through (day 1, then every second day, since the gap to the last recorded claim is then 48 h).
- refused claim is recorded (the plan's "claim older than 5 min", create-if-absent file exists): 1 of 60 (day 1 only; every later claim is 24 h after a recorded one).
Either way the plan's "22 CDW + SPY + XLK" is 12 to 24 calls a day lower than stated (every slot loses 30 to 59 of 60 calls). Spacing compared on previous day's claim; `sent_at` adds only latency, so the result does not change.

## R5-2: owed rule on a summer day and a half day — reproduced

Counts per UTC day (CDW / SPY / XLK), serving lag 0 and 1 h give the same result:
| day | plan as written | owed only after its own slot passed |
|---|---|---|
| summer normal (close 20:00 UTC) | 21 / 2 / 1 (slot 21 carries SPY, slot 22 calls SPY again) | 22 / 1 / 1 |
| summer half (close 17:00 UTC) | 20 / 2 / 2 (slots 18, 19 carry; 22, 23 repeat) | 22 / 1 / 1 |
| winter half (close 18:00 UTC) | 20 / 2 / 2 (slots 19, 20 carry) | 22 / 1 / 1 |
| winter normal (close 21:00 UTC), control | 22 / 1 / 1 | 22 / 1 / 1 |
Cause: the owed test is true as soon as close + 15 min has passed, before the ticker's own fixed slot (`22` SPY, `23` XLK) runs, and the fixed slot calls again even when the bar has landed. The total stays 24, so there is no 25th call; the cost is 1 to 2 CDW hours and 1 duplicate SPY or XLK call a day on every summer day and every half day. Expected, not measured: that Alpha Vantage serves the bar by the carried call.
