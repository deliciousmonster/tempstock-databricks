"""Equivalent, left out: widening the price window past the session, since `build` filters on known_at.
Mutants of signal_backtest.py and backtest_fit.py; each must turn tests/unit/test_signal_backtest.py red.
usage: control.py <worktree>   (restores the file after each mutant)"""
import subprocess, sys
from pathlib import Path
wt = Path(sys.argv[1])
M = {  # (file, old, new)
 "observed-unfiltered": ("signal_backtest.py", 'np.flatnonzero(self.obs_known <= limit)', 'np.arange(len(self.obs_known))'),
 "observed-a-day-late": ("signal_backtest.py", '.tz_localize(None).to_datetime64()\n', '.tz_localize(None).to_datetime64() + np.timedelta64(1, "D")\n'),
 "observed-first-not-latest": ("signal_backtest.py", 'self.obs.iloc[seen[-1]]', 'self.obs.iloc[seen[0]]'),
 "decide-next-day": ("signal_backtest.py", '    as_of = asof.backtest_as_of(day)\n', '    as_of = asof.backtest_as_of(day + timedelta(days=1))\n'),
 "observed-overrides-forecast": ("signal_backtest.py", '    if kind == NO_INPUT and idx.use_observed', '    if idx.use_observed'),
 "kind-from-rows-not-visibility": ("signal_backtest.py", 'kind = FORECAST if "forecast_known_at" in f.extra else NO_INPUT', 'kind = FORECAST if len(idx.tables(day).forecast) else NO_INPUT'),
 "sessions-ignore-now": ("signal_backtest.py", ' and asof.backtest_as_of(d) <= now', ''),
 "fit-reads-unknown-labels": ("backtest_fit.py", 'if e.known_at <= as_of]', ']'),
 "fit-only-buys-warm": ("backtest_fit.py", 'for coef in (1.0, -1.0):', 'for coef in (1.0,):'),
 "fit-ignores-min-trades": ("backtest_fit.py", 'if n >= MIN_TRADES and', 'if'),
 "learn-before-deciding": ("signal_backtest.py", 'year, m = day.year, backtest_fit.fit(seen, asof.backtest_as_of(day))', 'year, m = day.year, backtest_fit.fit(seen, asof.backtest_as_of(day) + timedelta(days=400))'),
 "sessions-ignore-start": ("signal_backtest.py", 'if d >= start and', 'if'),
}
red = 0
try:
    for name, (fn, a, b) in M.items():
        f = wt / "src/weather_signal" / fn; orig = f.read_text()
        assert a in orig, name
        f.write_text(orig.replace(a, b, 1))
        r = subprocess.run(["uv", "run", "--no-sync", "pytest", "-q", "-p", "no:cacheprovider", "tests/unit/test_signal_backtest.py"], cwd=wt, capture_output=True, text=True, env={**__import__("os").environ, "TZ": "UTC"})
        ok = r.returncode != 0; red += ok
        f.write_text(orig)
        print(f"{name}: {'red' if ok else 'GREEN'} :: {r.stdout.strip().splitlines()[-1]}")
finally:
    f.write_text(orig)
print(f"{red}/{len(M)} red")
