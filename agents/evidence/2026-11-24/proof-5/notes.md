# Proof-5 notes (2026-11-24)

The owner's ruling (decisions.md, 2026-11-24) was to rebuild dev from data/ in one pass. The run
used main at b5cf18f with `--fresh-ledger` and profile `weather-signal`. Times are MST. "Measured"
means CLI or Files API output read today; "read" means code.

## Run (measured)

- plan 12:25: 0 refusals; every resource dev_ or dev-, plus the Genie space.
- pause: no schedule was unpaused (the ced5ff2 bootstrap had left them paused); no active runs;
  agent unloaded.
- archive 12:43: 138 raw and 262 ledger files, five signals tables; recount unchanged.
- destroy 12:51:44 to 12:52:16: `bundle destroy` exit 0, Genie space trashed, no dev_ residue.
- bootstrap 12:52:16 to 13:21:47, exit 1. preflight, principals, bundle (deployed paused),
  secret and seed (221 of 221 files, ledger empty) ran. It stopped at catchup.
- catch-up: ingest run 1125144770369445, ONE_TIME, 12:59 to 13:21, FAILED. The ingest task ran
  twice (task runs 673088725496575 and 1112824927964084), and both raised `catch-up: 2 failed`.
- `proof finish` was not run; see "Stopped" below.

`destroy-bundle.log` had the workspace user's address in the bundle path; it reads `<user>` here.

## 1. Verify against proof-4's 38

Not reached. verify.md records FAIL on bootstrap phases (exit 1), with no line for catchup or
any later phase. 0 of proof-4's 38 checks ran.

## 2. Catch-up report (measured, from get-run-output)

First attempt: ends ERA5 2026-11-10, Previous Runs 2026-11-16, Yahoo WMT/SPY/XLP 2026-11-21.
Planned 5, landed 3, failed 2; holes []; absent []. Unavailable: "open-meteo-previous-runs
2024-01-10..2024-01-23: not in the data folder; history comes only from there, never fetched".
Second attempt: the Yahoo ends were now 2026-11-24, planned 2, landed 0, failed 2, with the same
unavailable line.

The two failures, both HTTP 429 from Open-Meteo on both attempts:
- `backfill open-meteo-era5 2026-11-11..2026-11-16`. It starts after data/'s 2026-11-10.
- `backfill open-meteo-previous-runs 2026-11-17..2026-11-22`. It starts before data/'s
  2026-11-19, so this check fails for Previous Runs. Nothing was fetched, because the request
  was refused.
- The steady Previous Runs hour also got 429 on both attempts.

The 2024-01-10..23 gap was reported unavailable and was never planned (pass).

Why Previous Runs reads as 2026-11-16 (read and measured): data/'s newest Previous Runs file is
a steady hour, `raw/open-meteo-previous-runs/2026/11/17/21/6f386f9a...json.gz`, with slot
`2026-11-17T21:00:00+00:00`. `catchup.spans` counts a non-00 hour folder as the single day
before its folder, which is 2026-11-16. The preflight archive line reads the same file's body
times and reports 2026-11-19. The two disagree, and catch-up would fetch from 11-17.

## 3. Yahoo envelopes in the raw volume (measured)

The volume now holds seven files.
- data/'s four, byte-identical paths: `1991/01/01`, `1993/01/29`, `1998/12/22`, `2013/06/27`.
- Three tails under `2026/11/21/00`, one each for WMT, SPY and XLP. Each has slot
  `2026-11-21..2026-11-24`, was fetched 13:09, and holds the closes from 2026-11-23 to
  2026-11-24 (2 rows; 11-21 and 11-22 fall on a weekend).

No envelope's first close is before 2026-11-22 apart from data/'s files (pass on rows). The tail
request and its folder start at data/'s end day, 2026-11-21, since the tail runs from the last
landed day. The pre-fix full histories (WMT 1991, SPY 1993, XLP 1998, fetched 11-23 20:12) are
gone.

## 4. App and jobs

Not reached. The App was not deployed (the app phase never ran). The bundle deployed the jobs
paused, and the live phase never ran.

## 5. First scheduled hourly ingest

Not reached: the schedules are paused, so none has run.

## Stopped

Two things stand in the way of `proof finish --profile weather-signal --seed-from <data> --out
agents/evidence/2026-11-24/proof-5`. `--fresh-ledger` persists in run.json.
- Open-Meteo refused every request with 429. Whether this is the daily limit (it resets at 5 pm
  MST, 00:00 UTC) or a shorter window is not known.
- A finish fetches Previous Runs from 2026-11-17, which the owner's check 2 does not allow.

## Finish (measured)

The owner said "proceed" on 2026-11-24, so `proof finish --profile weather-signal --seed-from
<data> --out agents/evidence/2026-11-24/proof-5` ran from the main checkout at c4d5c30. run.json
had `fresh_ledger: true`, and the bootstrap argv had no `--ledger-from`. The first attempt's record
is now `bootstrap-1.json` and `.log`.

- finish 15:55:57 to 18:19:45, exit 0. The bootstrap ran 15:55:57 to 16:42:50, exit 0, and every
  phase printed `done` or `ran`. verify ran from then until 18:19.
- catch-up: ingest run 892768186089690, ONE_TIME, 15:59 to 16:17, SUCCESS. The first ingest task
  (63296215422373, 15:59 to 16:10) got HTTP 429 again on the steady Previous Runs hour and both
  backfills, and raised `catch-up: 2 failed`. The job's retry (923807411258718, 16:10 to 16:17)
  landed everything, so the catchup phase printed `ran`, and finish never stopped on a 429. No
  second finish was needed.
- `bootstrap.log` had the workspace user's address in the appread line; it reads `<user>` here.

## 1. Verify against proof-4's 38 (measured)

PASS, 38 of 38 checks, the same count as proof-4. App RUNNING, compute ACTIVE, deployment
SUCCEEDED, startup complete 16:25. Four scheduled jobs (ingest, score, train, ui-snapshot)
UNPAUSED; backtest has no schedule. The LaunchAgent is loaded, with this checkout's `.venv-connect`
Python, prefix `dev_` and profile `weather-signal-agent`. The first scheduled score run
(466666692811304, 17:30) ended SUCCESS; `signal` has 6 rows and the outlook has 6 of 6 calls,
all holds (no_champion 5, horizon_unavailable 1). `agent_runs` and `recommendations` were empty
at verify; verify-agent has not been run.

## 2. Catch-up report (measured, from get-run-output)

- Retry: ends ERA5 2026-11-10, Previous Runs 2026-11-23, Yahoo WMT/SPY/XLP 2026-11-24. Planned 2,
  landed 2, failed 0. Holes: Previous Runs 2026-11-20..2026-11-22.
- Fetched: `open-meteo-era5 2026-11-11..2026-11-16`, which starts after data/'s 11-10 (pass), and
  the Previous Runs hole 2026-11-20..2026-11-22. The first task had planned Previous Runs from
  11-17; the owner's 11-24 ruling allows that, and the 429 refused it anyway. The retry's steady
  hour landed first, which moved the end to 11-23, so the backfill shrank to the hole from 11-20.
- Yahoo: no fetch in this finish. The ends were already 11-24 from the first attempt's tails.
- Unavailable on both tasks: "open-meteo-previous-runs 2024-01-10..2024-01-23: not in the data
  folder; history comes only from there, never fetched". Never planned (pass).

## 3. Yahoo envelopes in the raw volume (measured)

Unchanged since section 3: seven files, data/'s four at the same paths and the three tails under
`2026/11/21/00`. Each tail has slot `2026-11-21..2026-11-24`, was fetched 13:09 by the first
attempt and holds the closes for 2026-11-23 and 2026-11-24. None is a history from before 11-21
(pass).

## 4. App and jobs (measured by verify)

As in 1: App RUNNING, all four scheduled jobs UNPAUSED, the Mac agent loaded.

## 5. First scheduled hourly ingest (measured)

Ingest run 301775855446112, PERIODIC, 17:05 to 17:08, SUCCESS. The ingest task logged
`{"previous_runs": "created", "alphavantage": {"ticker": "SPY", "carried": true, "outcome":
"landed"}}`, with no catch-up (it runs only at the ERA5 hour) and no Yahoo request. The intraday
task logged WMT `closed`. Tails only holds: nothing in it fetched a history. The 18:05 run also
ended SUCCESS; its output was not read.
