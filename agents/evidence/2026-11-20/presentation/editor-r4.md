# Editor r4: confirm read of the presentation

2026-11-20. Read against branch `presentation` at `26bc5e1`; line numbers are that commit's. Read only; nothing edited and nothing run. The figures come from the `traded-days baseline` blocks at the end of `wmt-backtest-staleness.txt`.

r3 is closed. There is 1 new must-fix: the switch to a traded-days baseline left two sentences that contradict it. There are 3 should-fix.

## r3, closed

- **N3:** demo-script.md:32 and deck.md:59 now say what the History caption shows (50.7% against 50.2%, above the band) and what the solid run of buy dots from 2008 to 2013 is. Closed.
- **S1:** deck.md:13, :121 and demo-script.md:11 now limit "nothing did either" to 2007 on, which the data supports. Closed.
- **S2:** the costs line is cut from demo-script.md:36 and deck.md:59. Closed.
- **S3:** "a day or two either way" is replaced with "14 calls at 11 to 30 days ... and the 1,369 frozen buys", which matches the histogram (4 at 11 to 14, 10 at 15 to 30). Closed. The other half, "all of that lift", is closed but now conflicts with the new baseline (N4).
- **S4:** `wmt-backtest-staleness.py:34-51` pairs adjacent sessions first, then drops the stale pairs from both days and trades. Closed.
- **docs/design.md:236-238:** the rewrite matches the source and the proof evidence. Closed.

Every new number traces to saved output:

- Whole run, traded-days: 7,651 days; 5,598 calls; 0.5016 vs 0.4978; band 0.4759 to 0.5010; share 0.0209. The deck rounds these to 50.2% vs 49.8%, 47.6% to 50.1%, about 2%.
- 2007 on: 3,623 days; 2,988 calls; 0.5131 vs 0.5222; band 0.4930 to 0.5254; share 0.328. The deck rounds these to 51.3% vs 52.2%, 49.3% to 52.5%.
- 1991 to 2006 is unchanged (no stale days in that span): 48.8% vs 47.6%; band 45.4% to 49.2%; share 0.058.

No em or en dash in the four files or the changed design.md lines.

## New must-fix

**N4. Where the whole-run lift sits is stated three ways that don't agree (deck.md:59; claims.md:22, row 6h).** The cause is that two baselines are in use:

- Over every session (stale days kept as days), the stale-dropped whole run is 50.16% vs 50.23%. On that baseline the frozen buys were all of the earlier lift.
- Over the days the model traded, it's 50.16% vs 49.78%, a 0.4-point lift just outside the band. That lift sits in 1991 to 2006.

Slide 5's notes now use the traded-days figures ("a 0.4-point lift ... all of it falls before 2007"). Later in the same paragraph they say "the 1,369 frozen buys were all of that lift". Row 6h says the earlier lift "came from the frozen buys, not this slice". The notes also say the 1991 to 2006 slice "is all of the whole-run lift". Read aloud, the presenter says there's a lift, then that the frozen buys were all of it, then that 1991 to 2006 is all of it.

Rewrite deck.md:59's before-and-after sentence: "Before the drop, the whole run read 50.7% against 50.2% over every session. With the frozen buys dropped and always-buy taken over the days the model traded, it reads 50.2% against 49.8%, and that 0.4 points is all before 2007, in the years the normals overlap." Rewrite row 6h's last clause: "the stale-dropped whole-run lift on traded days (50.16% vs 49.78%) is all in this slice, since 2007 on shows none; on an every-session baseline there is none (50.16% vs 50.23%)".

## Should-fix

**S5. The History beat repeats itself (demo-script.md:32-33).** Both bullets give the 1,369 frozen buys and the stale-dropped whole run of 50.2% vs 49.8% before 2007. In a 90-second beat, merge them. Keep bullet 32, which explains the caption, and cut bullet 33 down to its last sentence on the normals rerun. The same repetition is in deck.md:59: "50.2% against 49.8%" appears twice, and the baseline is explained twice. Keep one of each.

**S6. The opening leaves out the one lift the data shows (deck.md:13; demo-script.md:11).** "nothing from 2007 on did either" is accurate. The whole run still shows 0.4 points just outside its band, about 2% of random placements (row 6g), and the slide 5 notes say so. Leading with the clean slice is defensible. But a reviewer who reaches the notes' 2% after an opening that sounded like a flat null may read the opening as selective. Rewrite: "... and once calls on stale observed weather are dropped, nothing from 2007 on did either; the only lift, 0.4 points, is in 1991 to 2006, the years the normals were drawn from."

**S7. claims.md:14 (row 6)** is still marked "measured / expected", though the expected half was cut in r3. Mark it "measured".
