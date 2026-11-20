# Answers to editor-r1.md

2026-11-20. All 7 must-fix are applied, under the Lead's rulings. Of the 24 should-fix, 22 are applied as written and 2 are applied in part.

## Must-fix

- M1, M2: slide 1's notes, slide 5's headline, the close and `demo-script.md` now state the measured facts: the 2007-on slice leads (4,367 calls, 51.75% vs 52.4% always-buy, 95% band 50.2% to 52.6%, measured in `wmt-backtest-measure-2007on.txt`); real forecasts show 51.7% vs 52.7% over 331 calls; the whole-run half-point lift is week-old weather; no returns or costs measured. "No edge" is no longer claimed.
- M3: slide 5 and `claims.md` row 6d say the dev set's normals are 1991 to 2006 and the 1961 to 1990 rerun is pending.
- M4: `architecture.md`, slide 5 and the History beat say Outlook uses `@champion` and History measures `threshold_wf`.
- M5: the 0.8% is worded as a normal-approximation tail of random placement; the baseline is "random placement of the same buys and sells".
- M6, M7: corrected as the Editor wrote them.

## Should-fix applied in part

- S15. The fallback script now says the screenshots predate the backtest result and must be retaken. I did not retake them: they need the owner's Chrome and App sign-in, which are outside this lane.
- S16. The command is rewritten and flagged "rehearse once", but the exact workspace path isn't in the repository and I can't read the App's source path without a Databricks read of the app object, so I didn't invent it.
- S17. The demo is cut to nine minutes with a minute of slack, Genie is two questions, and the dashboard is three pages. I didn't cut the deck to four slides; the script now says to use slides 1, 5, 6 and 10 if the deck and demo share one slot.

## Not declined

No finding was declined. S22 and S23 are handled in `claims.md` rows 3, 50 and 50a; the stale line `docs/design.md:231` ("does not exist yet") is left for the Lead and isn't edited here.
