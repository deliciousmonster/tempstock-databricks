# Editor r3: confirm read of the presentation

2026-11-20. Read against branch `presentation` at `4859926`; line numbers are that commit's. Read only; nothing edited and nothing run against Databricks this round. The new figures come from `wmt-backtest-staleness.txt`, which the Lead reran with identical output.

r2's two must-fix are closed. There is 1 new must-fix and 4 should-fix.

## r2 must-fix, closed

- **N1, "week-old weather":** gone from deck.md:13, :120 and demo-script.md:11, :31-32. Row 6f now carries the lag distribution from `wmt-backtest-staleness.txt`: lag 8 on 7,258 of 8,641; median 8; 1,369 buys from 2008-01-28 to 2013-07-03 on one reading, up to 2,015 days old; 10 more at 15 to 30 days. These match my r2 queries. `src/weather_signal/signal_backtest.py:84-94` has no age bound on the observed input (read from the source), which backs deck.md:56 "no staleness limit". Closed.
- **N2, the 2007-on slice:** remeasured with observed inputs older than 14 days dropped. The drop runs after pairing (stale trades set to hold, `wmt-backtest-staleness.py:27-29`), as r2 asked. The figures trace to `wmt-backtest-staleness.txt`: 2,988 calls; 0.5131; 0.5236; band 0.4931 to 0.5265; share 0.357. Closed.

r2's should-fixes are closed as well. Precision is now 51.3%. The 1991 to 2006 slice is measured (row 6h). The `builds from empty` edge, row 39 and row 25 are corrected. The History beat is down to three bullets. Row 6d cites the saved normals query.

Every number in deck.md and demo-script.md now traces through claims.md to saved output: 51.3, 52.4, 49.3 to 52.7, 2,988, 1,369, 50.2 vs 50.2 over 5,598, 48.8 vs 47.6 over 2,609, about 6%, and 7,258 of 8,641.

## New must-fix

**N3. The History page will contradict the speaker (demo-script.md:28-33).** The App still measures the unadjusted run. Its caption (`app/static/app.js:265-269`) will print "6,977 buy or sell days matched the next close's direction 50.7% against 50.2% for always buying (random band 48.3% to 50.4%), above the random band". The chart will show an unbroken run of buy dots from 2008 to mid-2013. The script now has the presenter say 51.3% and 50.2% vs 50.2% without pointing at either. A reviewer reading the screen sees "above the random band" while hearing "no lift". Add to the History beat, before the numbers:

"The caption is the App's measure of the whole run as stored: 50.7% against 50.2%, above the random band. It includes the 1,369 buys from 2008 to 2013 you can see as one solid run of dots, all made on a single 2007 reading while the ERA5 gap is fetched. With those dropped, the whole run is 50.2% against 50.2%."

Put the same sentence in slide 5's speaker notes, since a reviewer may open the App after the talk.

## Should-fix

**S1. "Nothing else did either" is true of the whole run only (deck.md:13, :121; demo-script.md:11).** The 1991 to 2006 slice, stale dropped, hit 48.8% against 47.6% always-buy (row 6h). That beats always-buy by 1.2 points. It sits inside its random band (45.4% to 49.2%, share 0.058) and in the years the normals overlap. Rewrite deck.md:13 and demo-script.md:11: "calls made from real forecasts did no better than always buying, and once calls on stale observed weather are dropped, neither did the whole run." Rewrite deck.md:121: "calls from forecasts did no better than always buying, nor did the whole run once stale inputs were dropped; no costs were measured."

**S2. The "half a point ... costs" line no longer has a referent (demo-script.md:35; deck.md:59; claims.md:14, row 6).** Once stale calls are dropped there's no half-point lift, so "half a point of hit rate is unlikely to survive costs" and "'Too small to survive costs' is expected" describe a lift the talk now says isn't there. Cut both. Keep "hit rate only; no return or cost was measured". Change row 6 to the before-and-after arithmetic alone.

**S3. Two phrases in slide 5's notes misread `wmt-backtest-staleness.txt` (deck.md:59).**
- "the rest are a day or two either way or frozen": the lag histogram has no value below 8. The 1,383 others are 4 calls at 11 to 14 days, 10 at 15 to 30, and 1,369 frozen. Rewrite: "the rest are 14 calls at 11 to 30 days across holiday gaps and the 1,369 frozen buys".
- "the 1,369 frozen buys were most of that lift": dropping them took the whole run from 50.67% to 50.16% against an always-buy of 50.23%. That's all of the lift and more. Rewrite: "the 1,369 frozen buys were all of that lift".

**S4. The stale-dropped baselines include the days the model sat out (claims row 6g; deck.md:51, :54; demo-script.md:31).** `measure._stats` takes always-buy and the random band over every session in the slice (`app/ws_ui/measure.py:55-60,68`). After the drop, the model's 2,988 trades fall outside 2008-01-28 to 2013-07-03, while always-buy's 52.4% and the band still count those days. The comparison is fair only if WMT's up-day share over those days matches the rest; it wasn't measured. Either recompute always-buy and the band over the sessions where a non-stale input existed, or add to row 6g and slide 5's notes: "always-buy and the random band are taken over all sessions in the slice, including the 2008 to 2013 stretch the model sits out."

## docs/design.md:236

"no OAuth secret exists for either principal, so `test_agent_contract.py` skips" is stale for the agent principal. For the runner it is correct as far as the code shows.

- **Agent:** bootstrap's `agent` phase creates the secret (`src/weather_signal/bootstrap/agent.py:1,109-111`; `README.md:102-105`). The proof recorded it working: `agents/evidence/2026-11-19/proof-2/verify.md`, "agent secret profile | current-user me exit 0, is the agent: True". The line also contradicts `docs/design.md:231` as corrected at `4859926`.
- **Runner:** no code in `src/weather_signal/bootstrap/` creates a secret for the runner (read from the source, by grep).
- **The skip:** `tests/integration/test_agent_contract.py:45-50` skips only when the `[weather-signal-agent]` profile is missing. The proof wrote that profile, so on this Mac the test should no longer skip. That is expected, not run.
- **The tamper tests:** they still run as the owner, and nothing in the record shows them rerun as either principal.

Suggested rewrite: "The tamper tests run as the owner, not the runner principal, which has no OAuth secret. The agent principal's secret is created by bootstrap's `agent` phase, so `test_agent_contract.py` runs where that profile exists; the agent's refusal with `check` unable to read is not exercised."

No em or en dash in the four files or the changed design.md lines.
