# Editor r5: confirm read of the presentation

2026-11-20. Read against branch `presentation` at `73d4983`; line numbers are that commit's. Read only; nothing edited and nothing run.

r4 is closed. There are no new must-fix and 2 should-fix.

## r4, closed

- **N4:** the files now use one baseline, the traded days with a fresh input, everywhere.
  - deck.md:59 states the before and after once: 50.7% vs 50.2% over every session, then 50.2% vs 49.8% over 7,651 days, band 47.6% to 50.1%, all before 2007.
  - "the frozen buys were all of that lift" is gone.
  - Row 6h now says the traded-days lift sits in 1991 to 2006. Row 6g drops the every-session figures.
  - These agree with each other and with the `traded-days baseline` blocks in `wmt-backtest-staleness.txt`. Closed.
- **S5:** demo-script.md:32-33 no longer repeat each other. Closed.
- **S6:** the opening names the remaining lift. Closed, but see S8.
- **S7:** row 6 is marked "measured". Closed.

No em or en dash in the four files.

## Should-fix

**S8. "The only lift, 0.4 points, is in 1991 to 2006" puts two figures in one phrase (deck.md:13; demo-script.md:11).** The 0.4 points is the whole run's lift on traded days (50.16% vs 49.78%). The 1991 to 2006 slice on its own reads 48.8% vs 47.6%, a 1.2-point gap inside its band (row 6h). A reviewer who later sees 48.8 vs 47.6 will take the 0.4 for a mistake. The wording came from my r4 suggestion. Rewrite: "the whole run's only lift, 0.4 points, comes from 1991 to 2006, the years the normals were drawn from."

**S9. Slide 5's notes give 50.7% vs 50.2% twice in a row (deck.md:59).** The caption sentence gives it, then "Before the drop, the whole run read 50.7% against 50.2% over every session" gives it again. Cut the second to: "With the frozen buys dropped and always-buy and the random band taken over the days the model traded with a fresh input, it reads 50.2% against 49.8% ..."
