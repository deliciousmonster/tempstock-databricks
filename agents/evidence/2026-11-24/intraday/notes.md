# REQ-013 intraday, 2026-11-24 9:20 am MST

The App's `#/intraday` page in Chrome, after the 9:17 am redeploy (deployment 01f1e8224d52, SUCCEEDED): WMT hourly closes for the last five sessions, 11-17 to 11-23, with the horizon-0 calls drawn on the same chart as dots (all hold, no_champion, last close $127.95). Screenshot: `intraday.jpg`. No model input reads the bars table (tests/unit, the acceptance lane's 2026-11-23 read).
