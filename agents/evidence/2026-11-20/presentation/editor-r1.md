# Editor r1: cold read of the presentation

2026-11-20. Read against branch `presentation` at `bd1f937` (worktree `.worktrees/presentation`); line numbers are that commit's. Read only; nothing edited. Two read-only SQL statements ran on dev (warehouse `5614ef5d495acf76`, profile `weather-signal`) to settle claims the record left open; both are quoted where used. Everything else was read from the cited files, not run.

7 must-fix, 24 should-fix.

## The backtest framing

The speaker notes on slide 5 are close to fair. The headlines around them aren't. Here is what the evidence (`agents/evidence/2026-11-20/presentation/wmt-backtest-measure.txt`, with `app/ws_ui/measure.py`) and two dev reads support:

- The whole run hit 50.67% over 6,977 calls against 50.23% always-buy. Its 95% random band (the run's own buy and sell counts dropped on random days, normal approximation, `measure.py:4-5,61,70`) tops out at 50.41%. The share at or above is 0.008. That's a lift a random placement rarely reaches, not "no edge"; it's small and it's measured on hit rate alone.
- The lift comes from the observed-input calls (6,646; 50.62% vs 50.12%, share at or above 0.0075). An observed input is the ERA5 anomaly of about 8 days earlier, "a persistence input, not a forecast" (`docs/design.md:165-168`).
- The 331 forecast-input calls, the thesis itself, hit 51.66% against 52.70% always-buy, inside a band of 47.9% to 56.0%, with 58% of random placements at or above. Forecasts show nothing.
- Measured today: `SELECT period, count(*) FROM workspace.dev_signals.normals GROUP BY period` returned `1991-2006 (training half)`, 366 rows. The anomaly that the significant slice trades on is taken against normals drawn from scored years. The archive that seeded the proof lacked 1978 to 1990 (`agents/evidence/2026-11-19/proof-2/bootstrap.log:4`), so `index.py:4-5` fell back. The deck states the opposite (M3).
- No return, Sharpe or cost was measured. `PLAN.md:144` committed to "a walk-forward backtest with costs against buy and hold". "Not tradeable" and "too small to trade" are judgements, so the deck has to label them that way.
- WMT is the second stock tried after a null on CDW (`agents/state/state.md:45` at `4f5eb3c`). A 0.8% tail on the second try is weaker than it reads on its own.

A fair one-line framing: forecast-driven calls show no edge; the whole run's half-point lift over always-buy comes from week-old weather, sits just outside a 95% random band, uses normals from the scored years, and has no return or cost measured. As drafted, slide 1's notes contradict the numbers (M1), and the History page doesn't say what slide 5's headline says it does (M2).

## Must-fix

**M1. deck.md:13** "Open by saying the result: the signal does not beat always-buying." Measured: 50.7% against 50.2%, so it does, on hit rate. This is the CDW-era sentence (CDW was 51.1% vs 53.3%).
Rewrite: "Open with the result: calls from forecasts did no better than always buying, and the half-point lift over the whole run comes from week-old weather, before any cost."

**M2. deck.md:50** "The backtest finds no edge worth trading, and it says so on the History page". The History caption is built by `app/static/app.js:249-269`. For this run it reads "50.7% against 50.2% for always buying (random band 48.3% to 50.4%), above the random band", followed by "so the whole run measures mostly the observed anomaly, not forecast skill". The page never says "no edge". The same overreach recurs at deck.md:118 and demo-script.md:9.
Rewrite headline: "Forecasts show no edge; week-old weather shows half a point, before costs". At deck.md:118: "Result first: no forecast edge on WMT, and a half-point lift nobody has costed". At demo-script.md:9: "State the result before showing anything: calls made from forecasts did no better than always buying."

**M3. deck.md:46** "the 1961 to 1990 normals end before the first scored session". Dev's `signals.normals` holds `1991-2006 (training half)` (read-only query above). The measured run's anomalies use normals from the years it scores. That's a peek, the exact thing the same note warns about, and it applies to the slice that clears the random band. Either rerun bootstrap and the backtest once the 1961 to 1990 ERA5 years land (the open item at `agents/state/state.md:18` at `4f5eb3c`) and remeasure, or say it.
Rewrite: "The design uses 1961 to 1990 normals, which end before the first scored session. The dev set measured here fell back to 1991 to 2006 normals because 1978 to 1990 hadn't landed, so its anomalies use a mean from scored years; the rerun on full normals is pending." Add the fact to claims.md with the query as its source.

**M4. deck.md:52, demo-script.md:15-33, architecture.md:20** The calls on the Outlook come from `@champion`, a ThresholdModel fit once on the first half of the history (`src/weather_signal/train.py:1`, `src/weather_signal/jobs.py:89-99`; "train split at 2006-03-03 ... champion v1", `agents/state/state.md:26` at `4f5eb3c`). History measures `threshold_wf` v1, refit every January (`docs/design.md:156-161`). The demo walks from Outlook to History as if the result applied to the calls just shown. A reviewer will ask whether the backtest measures the production model. The record says it doesn't.
Rewrite for the History talking point: "The backtest scores a walk-forward version of the same threshold model, refit each January. The live calls come from one fit on 1991 to 2006, registered as `@champion`." In the diagram, rename `threshold model v1` to `@champion threshold model`.

**M5. demo-script.md:33** "random calls match it 0.8% of the time". The measure is `share_random_at_or_above`, a normal-approximation tail (`measure.py:61`). It isn't a count of random runs, and "match" isn't "at or above". demo-script.md:29 and deck.md:53 say "random calls on the same days". They're the run's buy and sell counts dropped on random days among the same sessions (`measure.py:1-5`).
Rewrite: "the same number of buys and sells placed on random days reaches this hit rate about 0.8% of the time (normal approximation)". At :29 and deck.md:53: "random placement of the same buys and sells, mean 49.3%, 95% band 48.3% to 50.4%".

**M6. deck.md:87** "The first proof run stopped at destroy on a retention hold, and its verify checks mis-graded two items". Run 1 never reached verify. The mis-grades (/healthz, the agent graded before its first score) came in run 2 (`agents/state/state.md:19` at `4f5eb3c`). "Retention hold" also reads as a Unity Catalog feature. It was the bundle's `prevent_destroy` on the raw schema and volumes (`:21`).
Rewrite: "The first proof run stopped at destroy on the bundle's `prevent_destroy`; the second run's verify mis-graded two checks. Both were fixed and the checks rerun."

**M7. deck.md:77** "all seven outlook rows held on `stale_prices`" and "the rebuilt dev". The source (`agents/evidence/2026-11-19/app-check/report.md:6-7`) records h0 to h5 on `stale_prices` and h6 on `horizon_unavailable`. That check was at about 07:20Z on the 02:10Z set, not the proof rebuild that the deck calls "rebuilt dev" everywhere else.
Rewrite: "On 2026-11-19, the first look at a fresh dev set held h0 to h5 on `stale_prices`, because the newest WMT close wasn't yet knowable, and h6 on `horizon_unavailable`."

## Should-fix

**S1. deck.md:57, demo-script.md:33** "so it is not tradeable" and "That is too small to trade" read as measured. Only hit rate was measured; no return or cost was. `PLAN.md:144` promised costs. Rewrite: "Hit rate only; returns and costs weren't measured, and half a point of hit rate is unlikely to survive costs (expected, not measured)."

**S2. deck.md:54** "use the observed anomaly as a stand-in". A cold reader won't know that means weather from about 8 days earlier. Rewrite: "95% of those calls trade on the weather of about a week earlier, because no archived forecast was visible; the 331 forecast-input calls hit 51.7% against 52.7% always-buy, inside their random band."

**S3. deck.md:53, demo-script.md:29** "band" without a level. Say "95% band".

**S4. deck.md:55-57** No line says WMT is the second stock tried after CDW came up empty. A reviewer who learns that in Q&A will discount the 0.8%. Add to the notes: "WMT is the second stock; the 0.8% is one test on the second try."

**S5. deck.md:32, demo-script.md:62** "read the same six `v_ui_*` views" and "Genie reads the same six governed views as everything else". Genie and the dashboard read the same six (`genie/space.json:33-52`; the dashboard's datasets). The App also reads `v_ui_backtest`, which Genie can't see (`docs/design.md:176-180`). Rewrite: "The dashboard and the Genie space read the same six `v_ui_*` views; the App reads those and the backtest view."

**S6. deck.md:42** "CHECK constraints and a guard read each table's id, state and history". CHECK constraints don't read anything. Rewrite: "Signals and recommendations are append-only with CHECK constraints, and a guard reads each table's id, state and history before and after each score."

**S7. deck.md:43** "and read the rest". The agent principal has `USE SCHEMA`, `SELECT` and `EXECUTE` on signals only (`docs/agent.md:46-47`). Rewrite: "the agent can read and execute in `signals` and write only `recommendations` and `agent_runs`".

**S8. deck.md:65** "Each model call goes through the AI Gateway". A failed gateway pre-check goes direct to the subscription as `direct_fallback` (`docs/agent.md:9-11,73-75`). Rewrite: "Each model call goes through the AI Gateway and is logged in the workspace; only a failed gateway pre-check goes direct, recorded as `direct_fallback`."

**S9. deck.md:96** "Free Edition can stop the App's compute". The record says Databricks stopped it "due to workspace or account status" once and gives no cause (`docs/known-issues.md:38-41`). Rewrite: "Databricks stopped the App's compute once, on 2026-11-19 ('workspace or account status')".

**S10. architecture.md:62, deck.md:83, demo-script.md:66** "from an empty workspace" and "from empty". The proof destroyed the `dev_` set and its Genie space (`proof-2/destroy.txt`). Principals were reused ("principals: done", `bootstrap.log`), and the seed came from the Mac's data folder. Rewrite: "by destroying every `dev_` schema, job, App and Genie space and rebuilding them with one bootstrap from the repository and the local data folder".

**S11. architecture.md:50** "What the brief calls bronze, silver and gold". A cold reader has no brief. Rewrite: "In medallion terms, `raw`, `daily` and `signals` are bronze, silver and gold."

**S12. demo-script.md:48** "A quarantined forecast shows as a run quarantined, not a red failure, only when one metro at one lead was affected." No claims row backs it, it doesn't parse, and `docs/known-issues.md:49-50` gives a different rule (3 or 4 metros in a file older than 7 days reads as weather; 5 or more stays red). On the 2026-11-19 check, the chip showed 3 of 14,700 flagged red (`app-check/report.md:6`). Cut it, or source it and rewrite: "A forecast column that repeats lead 0 is quarantined for that metro alone, and the signal holds as `forecast_quarantined`."

**S13. demo-script.md:20** "If most rows are hold, that is the finding at work". Outlook holds come from input checks or the champion's threshold, not from the backtest finding. Rewrite: "If most rows are hold, name the reason shown: a stale input, the guard, or an anomaly under the model's threshold."

**S14. demo-script.md:3** says to open four tabs, but 8:30 shows both `verify.md` and `verify-agent.md`. Make it five, or one tab on `agents/evidence/2026-11-19/proof-2/`.

**S15. demo-script.md:81** The fallback screenshots predate the measure code. `history.jpg` shows "No measured result is recorded for backtest run h0:threshold_wf:1", and `outlook.jpg` shows every row on hold (`app-check/report.md:6-12`). Retake all three on the measured dev before the demo.

**S16. demo-script.md:79** "`databricks apps deploy` from the bundle's `files/app` path" isn't a command anyone can type under pressure. Write the full command with the workspace path and the profile, and rehearse it once.

**S17. demo-script.md, timing.** The sections sum to exactly 10:00, with no slack for the fallback, a slow Genie answer or a question. Genie gets 90 s for three questions, two of them never run (`:59-60`). The dashboard gets 90 s for five pages. Suggested cuts: Genie down to question 1 and whichever of the others answers in rehearsal; dashboard down to Sources, How calls firmed, and Agent and integrity. That frees about 45 s. Neither file says whether the 11-slide deck comes before the demo or replaces part of it. If both have to fit in one slot, the deck needs to come down to about 4 slides (1, 5, 6, 10).

**S18. deck.md:7** "An agent that makes calls on WMT from the weather, and tells you when they are worth nothing". The agent softens bad-input hours to hold; the backtest is what reports the result. Rewrite: "Hourly calls on WMT from the weather, built to show whether they're worth anything".

**S19. deck.md:13** The Open-Meteo CC BY 4.0 attribution sits only in the speaker notes. Put it on a visible slide (1 or 3).

**S20. Voice.** deck.md:79 "The last bullet is the useful one" and deck.md:101 "Offering the list is the credibility move" announce significance; cut both. The talking points and speaker notes carry no contractions (`check.py`: 0 per 1k in both files), though they're meant to be spoken. Use "doesn't", "it's", "wasn't" where a spoken sentence would. demo-script.md:11 "rigour": use one spelling throughout. deck.md:24 "worth more than one who found it later" doesn't parse. Rewrite: "A consultant who says 'nothing here' before the P&L does saves the client the loss."

**S21. Missing for a Databricks reviewer.** The deck never names the MLflow model in Unity Catalog (`stock_signal@champion`) or the train job, though a reviewer will look for both. It says nothing about how Claude's output is evaluated: `run_eval.py` refuses without `recommendations_eval`, which doesn't exist (`docs/agent.md:91-92`), and a downgrade has never been exercised (deck.md:68 says so only in the notes). Add one bullet to slide 6: "Evaluation of the agent's rationale isn't built; MLflow traces are kept per call." Keep two Q&A lines ready: the observed value is ERA5's latest revision, not as first seen (`docs/design.md:182-184`); and the fit pools observed and forecast inputs as one feature (`:184-185`).

**S22. claims.md:11** Row 3 cites the evidence file for run `h0:threshold_wf:1`, but that file has `"backtest_run_id": null` (the script never selected the column). The id is right. A read-only query today returned `h0:threshold_wf:1` for all 9,031 rows, created 2026-11-19T21:32:49Z. Cite `docs/design.md:155` and that query, or rerun the script with the column selected.

**S23. claims.md:58** Row 50 cites `docs/design.md:218-232` for "needs the principal's secret". That passage says the secret "does not exist yet" (`:231`), while deck.md:112 says bootstrap creates it. `README.md:102-105` and `proof-2/verify.md` ("agent secret profile ... is the agent: True") back the deck. Cite those, and send the stale design line to the Lead.

**S24. claims.md:10, :39** Line drift and a weak source. At `4f5eb3c` the Stage 1 row is `agents/state/state.md:64`, not `:62`. Row 31 cites `docs/design.md:210` for the schema names, and that line says the rename was "not done here". Cite `resources/catalog.yml:6-22` alone.

## Checked and holding

These checked out at their cited sources: rows 4 to 6 against the evidence; 7, 12, 15, 17 to 21, 23 to 28 and 30; 33 to 36 (dashboard page names, widget titles, the caption text and p50); 38; 39 to 41 against `proof-2/verify.md` (20 tables, 5 jobs with 3 `UNPAUSED`, App RUNNING, agent profile is the agent, first score SUCCESS) and `verify-agent.md:9-11`; 44; 46; 47. Row 45: `gh run view 44671924992` returned `success` on `4f5eb3c`. No em or en dash in any of the four files.
