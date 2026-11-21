# The local archive, complete (2026-11-21)

The data repo at `~/Developer/tempstock/data` (local git, no remote), main `eac126b`:

- `780b687`: the fetch's landings. ERA5 1961-01-01 to 2026-11-10 with no gaps (67 envelopes,
  including 1986, 2011-12-27 and 2012-12-26), 108 Previous Runs envelopes.
- `f73e774`, `3e00fd9`: rows-format, schema 1, rebased from `46befc7`; 109 tests passed.
- `be2d66d`: CDW and XLK dropped from raw and the manifest; tickers WMT, SPY, XLP.
- `eac126b`: README Coverage section. Manifest 221 files, 32,119,162 bytes.

Previous Runs 2024-01-10..23 is absent: Open-Meteo returns `temperature_2m_previous_day6` null at
every location, and dev's catch-up marks it unavailable at source.
