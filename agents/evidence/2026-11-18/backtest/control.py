"""Equivalent, left out: widening the price window past the session, since `build` filters on known_at.
Mutants of signal_backtest.py; each must turn tests/unit/test_signal_backtest.py red.
usage: control.py <worktree>   (restores the file after each mutant)"""
import subprocess, sys
from pathlib import Path
wt = Path(sys.argv[1]); f = wt / "src/weather_signal/signal_backtest.py"; orig = f.read_text()
M = {
 "observed-unfiltered": ('np.flatnonzero(self.obs_known <= limit)', 'np.arange(len(self.obs_known))'),
 "observed-a-day-late": ('.tz_localize(None).to_datetime64()\n', '.tz_localize(None).to_datetime64() + np.timedelta64(1, "D")\n'),
 "observed-first-not-latest": ('self.obs.iloc[seen[-1]]', 'self.obs.iloc[seen[0]]'),
 "decide-next-day": ('    as_of = asof.backtest_as_of(day)\n', '    as_of = asof.backtest_as_of(day + timedelta(days=1))\n'),
 "observed-overrides-forecast": ('    if kind == NO_INPUT and idx.use_observed', '    if idx.use_observed'),
 "kind-from-rows-not-visibility": ('kind = FORECAST if "forecast_known_at" in f.extra else NO_INPUT', 'kind = FORECAST if len(idx.tables(day).forecast) else NO_INPUT'),
 "sessions-ignore-now": (' and asof.backtest_as_of(d) <= now', ''),
 "sessions-ignore-start": ('if d >= start and', 'if'),
}
red = 0
try:
    for name, (a, b) in M.items():
        assert a in orig, name
        f.write_text(orig.replace(a, b, 1))
        r = subprocess.run(["uv", "run", "--no-sync", "pytest", "-q", "-p", "no:cacheprovider", "tests/unit/test_signal_backtest.py"], cwd=wt, capture_output=True, text=True, env={**__import__("os").environ, "TZ": "UTC"})
        ok = r.returncode != 0; red += ok
        print(f"{name}: {'red' if ok else 'GREEN'} :: {r.stdout.strip().splitlines()[-1]}")
finally:
    f.write_text(orig)
print(f"{red}/{len(M)} red")
