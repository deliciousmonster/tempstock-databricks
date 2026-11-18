"""The Open-Meteo ledger is rebuilt from landed envelopes plus the local file of unlanded calls."""

from tests.conftest import utc
from weather_signal.ingest.om_ledger import Ceilings, Ledger, append_local


def _env(t, cost=50.0, source="open-meteo-previous-runs"):
    return {"source": source, "fetched_at": t.isoformat(), "ratelimit_cost": cost}


def test_local_file_counts_toward_the_day(tmp_path):
    local = tmp_path / "om.jsonl"
    append_local(local, utc(2026, 11, 18, 1), 3000.0, "fetch_failed")
    led = Ledger.load([_env(utc(2026, 11, 18, 0, 5))], local)
    assert led.day_spent(utc(2026, 11, 18, 2)) == 3050.0


def test_day_ceiling_defers_to_next_utc_midnight_with_local_spend(tmp_path):
    local = tmp_path / "om.jsonl"
    for h in range(2, 9):
        append_local(local, utc(2026, 11, 18, h), 990.0, "fallback")
    led = Ledger.load([], local)
    now = utc(2026, 11, 18, 12)
    assert led.earliest_send(now, 100.0, Ceilings()) == utc(2026, 11, 19)


def test_only_open_meteo_envelopes_count():
    led = Ledger.load([_env(utc(2026, 11, 18, 1), 999.0, "alphavantage")], None)
    assert led.day_spent(utc(2026, 11, 18, 2)) == 0
