# ui-axes: owner's two-axis chart spec

Commits on `ui`: b45aef0 (axis titles, reasons as phrases, dashboard displayNames), 5930fbe (two-axis
history and outlook charts with trigger dots), b8741b6 (date axis in the page's text colour; it was
black on the dark theme), 0b6ecd4 (only triggers draw as dots).

- `dev-history.png`, `dev-outlook.png`: the dev App at 0b6ecd4 through the local auth proxy,
  headless Chrome, dark scheme. `dev-*.html` are the DOM dumps; the `<pre id="probe">` at the end
  holds each chart's axes and series as uPlot holds them.
  Measured: x "Date (UTC)" in the page text colour, left temp scale in #c2621a, right usd scale in
  #3a5f9a; history has 394 anomaly points and 277 closes. Every dot series has 0 points, because dev
  has one horizon-0 call and it is a hold, and every outlook model signal is a hold.
- `fixture-history.png`, `fixture-outlook.png`: the static export of the test fixture
  (`tests/ui/export_fixture.py`, last close 210), which shows the dots: filled for an agent call,
  ring for a model signal.
- `fails-on-b45aef0.log`, `fails-on-5930fbe.log`, `fails-on-b8741b6.log`: the new browser checks on
  each base (6, 3 and 2 failed).
- `gates.log`, `gates-2.log`: comments, lengths, duplication vs foundation-r2, pass.
- `deploy-dev-2.log`: main bundle, ui_snapshot run, App deploys. The App principal still holds only
  USE_SCHEMA on workspace.dev_gold and READ_VOLUME on workspace.dev_gold.ui (read 2026-11-18).

Not checked in a browser: the Lakeview dashboard's axis titles (displayNames in the JSON).
