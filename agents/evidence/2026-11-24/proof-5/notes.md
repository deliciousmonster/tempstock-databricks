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
