# Genie rehearsal, 2026-11-22 about 9:10 am MST

Space `dev_weather-signal` on the rebuilt dev (proof-4), asked in Chrome as the owner, in the order
`presentation/demo-script.md` gives. Answers paraphrased.

1. "What did the agent call for each of the next seven days?" Hold on all seven days, 2026-11-22 to
   2026-11-28 (horizons 0 to 6), matching the signal's action. Matches claims row 6e and 50c: no
   `@champion`, so every target holds.
2. "What is the outlook?" The same seven holds, signal hold, no agent downgrade on any day. Matches
   row 6e on the action; Genie did not surface the score's hold reason (`no_champion`), which lives in
   the outlook's reason column, so the presenter should ask "why" as a follow-up if it matters.
3. "Which agent runs failed in the last 48 hours, and why?" Two runs crashed, at 13:40 and 14:40 UTC
   on 2026-11-22 (6:40 and 7:40 am MST), route `none`, no finish time and no detail; the other 14 runs
   in the window finished `ok` through `databricks-gateway` in about 8 to 10 minutes. No claims row
   covers this. The two crashes fall inside the App compute stop logged in `state/findings.md`
   (found at 8:42 am MST), which suggests the same workspace status cut both; not verified.

Not done: the App screenshots. The App's front door now asks for OAuth consent ("Permission
Requested" for dev-weather-signal-ui), which is the owner's to grant; nothing was clicked.
