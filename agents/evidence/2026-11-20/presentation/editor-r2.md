# Editor r2: confirm read of the presentation

2026-11-20. Read against branch `presentation` at `fdfc505`; line numbers are that commit's. Read only; nothing edited. To check the "week-old weather" claim, three read-only SQL statements ran on dev (warehouse `5614ef5d495acf76`, profile `weather-signal`) against `workspace.dev_signals.signal_backtest`. They're quoted below.

All seven r1 must-fix are closed as written. The rewrites for M1 and M2 carry a claim the data contradicts, so there are 2 new must-fix and 6 should-fix.

## r1 must-fix, closed

- M1, deck.md:13: the notes now state the measured result. Closed.
- M2, deck.md:51, :120, demo-script.md:11: "no edge" and "says so on the History page" are gone. Closed, but see N1.
- M3, deck.md:55, :58; claims.md:18 (row 6d): the normals peek is stated, and the rerun is marked pending. Closed. The 2007-on slice is clean of it. Normals drawn from sessions before 2006-03-03 are past data at every refit from 2007, so a 2007 call sees nothing it couldn't have known.
- M4, architecture.md:20, :56; demo-script.md:24, :28; deck.md:58: Outlook is `@champion` and History is `threshold_wf`, said before the numbers. Closed.
- M5, demo-script.md:32; deck.md:58; claims.md:12: "placed on random days" and "normal approximation". Closed.
- M6, deck.md:89 and M7, deck.md:79: as written. Closed.

## New must-fix

**N1. "Week-old weather" is false for 1,369 calls.** It appears at deck.md:13, :54, :120, demo-script.md:11, :33 and claims.md:20 (row 6f). The backtest's observed input is the latest ERA5 day known by the session (`docs/design.md:165-168`). Through the 2008 to mid-2013 ERA5 gap, that day stayed 2007-12-27. Measured today:

- `SELECT input_kind, action, count(*), min(target_date), max(target_date), max(datediff(target_date, to_date(get_json_object(features,'$.observed_date')))) FROM workspace.dev_signals.signal_backtest WHERE datediff(...) > 30 GROUP BY 1,2` returned one row: `observed, buy, 1369, 2008-01-28, 2013-07-03, 2015`.
- Per year, 2009 to 2012 each carry a single distinct anomaly, 1.1548 °C. Every session is a buy (`2009 buy 252`, `2010 buy 252`, `2011 buy 252`, `2012 buy 250`). A 2010-06-01 row's features read `"observed_date": "2007-12-27"`.

So 1,369 of the 6,646 observed-input calls (20.6%) trade on a value up to 2,015 days old, and every one is a buy. "95% of the whole-run calls trade on the weather of about a week earlier" doesn't hold. Measured counts: 6,646 observed-input calls, of which 1,369 are more than 30 days stale, leaving 5,277 (75.6% of 6,977) on a recent observed anomaly.

Rewrite deck.md:54: "Real forecasts, 331 calls: 51.7% against 52.7% always-buy. The rest trade on past observed weather: about a week old for 5,277 calls, and frozen at 2007-12-27 for 1,369 buys through the 2008 to 2013 ERA5 gap." Put the same correction into deck.md:13, :120, demo-script.md:11 and :33, where "past observed weather" replaces "week-old weather". Rewrite row 6f with the query as its source, saved to an evidence file.

**N2. The 2007-on headline slice is 31% one frozen input (deck.md:51, :53; demo-script.md:31; claims.md:15).** Of the slice's 4,367 calls, the 1,369 stale buys run from 2008-01-28 to 2013-07-03. They're always-buy by construction, so the slice compares always-buy with itself for five and a half years. "No overlap with the normals" is true, but a reviewer who opens History and sees an unbroken run of buy dots from 2008 to 2013 will ask. Either remeasure the slice with the stale stretch excluded (`observed_date` within 30 days of the session; `measure._moves` pairs adjacent sessions, so drop the stale trades after pairing rather than before), or keep the numbers and add a bullet: "1,369 of these, 2008 to mid-2013, are buys on one 2007 anomaly while the ERA5 gap is fetched."

For the Lead, not the deck: the backtest has no staleness bound on its observed input, while the live path calls a forecast stale after 30 hours (`README.md:116-118`). That looks like a defect in `signal_backtest`. `docs/design.md:159` also says 2013 holds entirely, which was true of the CDW run. On WMT, 2013 has 179 buys, 49 sells and 24 holds (measured above). Rerunning after the 2008 to 2013 fetch lands would remove the stale stretch.

## Should-fix

**R1. deck.md:51** "51.75% against 52.4%" mixes precisions, and 51.75% sits next to the forecast slice's 51.7%, which reads as a near-duplicate. Use "51.8% against 52.4%" in the headline and the bullet; claims row 6a carries the exact values.

**R2. demo-script.md:11, deck.md:13** "the small lift over the whole run comes from week-old weather, in years the normals were drawn from" (and "includes years ..."). The 1991 to 2006 slice wasn't measured. The 2007-on slice showing no lift makes it likely the whole-run lift sits in 1991 to 2006, but that's inferred. Measure the 1991 to 2006 slice with the same script, or reword: "the whole run's half-point lift doesn't appear from 2007 on, where the normals don't overlap".

**R3. Stale "from empty" and normals wording.** architecture.md:44 still labels the edge `builds from empty`. claims.md:53 (row 39) says "torn down and rebuilt from empty", which row 42a and the deck now contradict. claims.md:39 (row 25) states "1961 to 1990 normals end before the first scored session" for deck 4's notes, but those notes no longer say it. Label it as design intent, or drop the second half. Suggested edge label: `rebuilds dev_ from repo + data`.

**R4. demo-script.md:28-36** gives the History beat 90 s for the model caveat, five bullets and twelve numbers. Too dense to say aloud. Keep the model caveat, the 2007-on line (with N2's caveat) and the forecast line. Fold the whole run and the normals into one sentence: "Over the whole run there's a half-point lift, but it's in the years the normals overlap, and it's gone from 2007." That leaves 20 to 30 s for a question.

**R5. claims.md:18** Row 6d's source for a measured number is the Editor's report, which quotes the query, not a stored result. Save the query and its output under `agents/evidence/2026-11-20/presentation/`, as the two measure scripts are, and cite that file. Do the same for N1's queries.

**R6. Pre-demo tasks still open from r1 (S15, S16), outside this lane.** Retake the three App screenshots on the current dev, and write down the exact `databricks apps deploy` command with its workspace path. demo-script.md:82 and :84 flag both correctly; they need the owner's Chrome and a Databricks read, so they belong on the Lead's checklist before the slot, not in the files.

## Rechecked and holding

claims rows 3, 4, 5, 6, 6a, 6b, 6c, 6e, 22, 31, 32, 42, 42a, 50a, 50b and 50c match their sources. Row 6a matches `wmt-backtest-measure-2007on.txt` (4,367; 0.5175; 0.5236; 0.5022 to 0.5261; 0.2952). The demo's marks sum to 8:45 with slack after. Five tabs are listed. No em or en dash in the four files.
