Headless Chrome (--headless=new --dump-dom, virtual time 8 s) over the dev App at bce323e, 2026-11-18 ~02:00Z,
through proxy.py on 127.0.0.1:8765, which adds the owner profile's Bearer header from a mode-600 file (deleted).
- #/outlook: 7 cards, every badge `stale` "unknown: integrity as of 2026-11-18T00:30:10Z" (snapshot read 00:30Z; dev schedule paused, so stale is the rule's answer); sources strip rendered.
- #/history: CDW close chart drawn (1 canvas, 277 closes 2025-10-13..2026-11-17); anomaly chart "No data in this range." (0 of 277 rows carry anomaly_c; ERA5 backfill still running).
- #/runs: rows rendered (agent runs incl. the 2014 test rows, S4 left by ruling).
- #/call/2026-11-17T23:30:00Z/2026-11-17: drill-in rendered, live, badge stale, "no agent call: no run recorded".
- No "Could not load" on any page. proxy.log: every /api route 200; /snapshot.js 404 (export-only script, absent in the App by design); /favicon.ico 404.
