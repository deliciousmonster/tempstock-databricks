"""Backfill send mode (F8): chunk-shaped validation, put_if_absent by span key, resume, the ledger file."""

import json
from datetime import date, datetime, timedelta

import pytest

from tests.conftest import utc
from tests.unit.fakes import FakeClock, FakeStore
from weather_signal import cli
from weather_signal.http import RawResponse
from weather_signal.ingest import backfill as bf
from weather_signal.ingest import envelope
from weather_signal.ingest.om_ledger import append_local
from weather_signal.ingest.sources import DAILY_VARS, HOURLY_VARS

ROOT = "/Volumes/workspace/dev_bronze/raw"
ERA5_YEAR = bf.Chunk("open-meteo-era5", date(1991, 1, 1), date(1991, 12, 31), 3)
PREV_14 = bf.Chunk("open-meteo-previous-runs", date(2021, 3, 24), date(2021, 4, 6), 8)


def era5_body(c: bf.Chunk, days: int | None = None) -> bytes:
    n = c.days if days is None else days
    times = [(c.start + timedelta(days=i)).isoformat() for i in range(n)]
    loc = {"daily": {"time": times, **{v: [1.0] * n for v in DAILY_VARS}}}
    return json.dumps([loc] * 50).encode()


def prev_body(c: bf.Chunk, edge: bool = False, lead0: float | None = 1.0) -> bytes:
    n = c.days * 24
    t0 = datetime.combine(c.start, datetime.min.time())
    times = [(t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(n)]
    hourly = {"time": times, **{v: [1.0] * n for v in HOURLY_VARS}, "temperature_2m": [lead0] * n}
    if edge:
        for lead in range(1, 8):
            hourly[f"temperature_2m_previous_day{lead}"][: lead * 24] = [None] * (lead * 24)
    return json.dumps([{"hourly": hourly}] * 50).encode()


class Server:
    """Open-Meteo stand-in: a body per chunk start, every request recorded."""

    def __init__(self, clock, bodies):
        self.clock, self.bodies, self.calls = clock, bodies, []

    def __call__(self, url, params, timeout):
        self.calls.append(params["start_date"])
        body = self.bodies[params["start_date"]]
        return RawResponse(200, {"X-RateLimit-Cost": "50"}, body, self.clock.now())


def _bodies(*chunks, **override):
    out = {}
    for c in chunks:
        good = era5_body(c) if c.source == "open-meteo-era5" else prev_body(c)
        out[c.start.isoformat()] = override.get(c.start.isoformat(), good)
    return out


def _send(store, server, clock, work, ledger, limit=None):
    return bf.send(store, ROOT, server, work, clock.now, clock.sleep, ledger, limit=limit)


def test_lands_a_year_of_era5_and_two_weeks_of_previous_runs(tmp_path):
    clock, store = FakeClock(utc(2026, 11, 18, 1)), FakeStore()
    server = Server(clock, _bodies(ERA5_YEAR, PREV_14))
    rep = _send(store, server, clock, [ERA5_YEAR, PREV_14], tmp_path / "l.jsonl")
    assert rep.landed == 2 and rep.invalid == 0
    for c in (ERA5_YEAR, PREV_14):
        path = bf.landing(ROOT, c)
        assert path.startswith(f"{ROOT}/{c.source}/{c.start:%Y/%m/%d}/00/")
        env = envelope.decode(store.files[path])
        assert env["slot"] == c.slot and env["source"] == c.source
        assert "start_date" in env["request"]["params"]


def test_the_archive_edge_lands_flagged_and_an_empty_body_does_not(tmp_path):
    clock, store = FakeClock(utc(2026, 11, 18, 1)), FakeStore()
    edge = {"2021-03-24": prev_body(PREV_14, edge=True)}
    rep = _send(store, Server(clock, _bodies(PREV_14, **edge)), clock, [PREV_14], tmp_path / "l")
    env = envelope.decode(store.files[bf.landing(ROOT, PREV_14)])
    assert rep.landed == 1 and env["flag"] == "interior_null"
    empty = {"2021-03-24": prev_body(PREV_14, lead0=None)}
    store = FakeStore()
    rep = _send(store, Server(clock, _bodies(PREV_14, **empty)), clock, [PREV_14], tmp_path / "m")
    assert rep.invalid == 1 and store.files == {}


def test_resume_sends_only_chunks_not_landed(tmp_path):
    clock, store = FakeClock(utc(2026, 11, 18, 1)), FakeStore()
    work = [ERA5_YEAR, PREV_14]
    server = Server(clock, _bodies(*work))
    first = _send(store, server, clock, work, tmp_path / "l.jsonl", limit=1)
    second = _send(store, server, clock, work, tmp_path / "l.jsonl")
    assert (first.landed, second.landed, second.present) == (1, 1, 1)
    assert server.calls == ["1991-01-01", "2021-03-24"]


def test_unknown_presence_sends_nothing_for_that_chunk(tmp_path):
    clock, store = FakeClock(utc(2026, 11, 18, 1)), FakeStore()
    store.unknown_heads.add(bf.landing(ROOT, ERA5_YEAR))
    server = Server(clock, _bodies(ERA5_YEAR, PREV_14))
    rep = _send(store, server, clock, [ERA5_YEAR, PREV_14], tmp_path / "l.jsonl")
    assert server.calls == ["2021-03-24"] and rep.unknown == 1


def test_an_invalid_chunk_lands_nothing_spends_its_cost_and_is_sent_next_run(tmp_path):
    clock, store, ledger = FakeClock(utc(2026, 11, 18, 1)), FakeStore(), tmp_path / "l.jsonl"
    short = {"1991-01-01": era5_body(ERA5_YEAR, days=14)}
    rep = _send(store, Server(clock, _bodies(ERA5_YEAR, **short)), clock, [ERA5_YEAR], ledger)
    assert rep.invalid == 1 and store.files == {}
    rows = [json.loads(x) for x in ledger.read_text().splitlines()]
    assert [r["cost"] for r in rows] == [pytest.approx(ERA5_YEAR.cost)]
    rep = _send(store, Server(clock, _bodies(ERA5_YEAR)), clock, [ERA5_YEAR], ledger)
    assert rep.landed == 1


def test_the_ledger_file_holds_the_next_run_under_the_day_ceiling(tmp_path):
    clock, store, ledger = FakeClock(utc(2026, 11, 18, 20)), FakeStore(), tmp_path / "l.jsonl"
    for i in range(23):
        append_local(ledger, utc(2026, 11, 18, 0) + timedelta(minutes=50 * i), 300.0, "earlier")
    server = Server(clock, _bodies(ERA5_YEAR))
    _send(store, server, clock, [ERA5_YEAR], ledger)
    assert clock.now() >= utc(2026, 11, 19, 0)


def test_cli_send_mode_and_history_command_parse():
    ap = cli.parser()
    a = ap.parse_args(["backfill", "--send", "--source", "open-meteo-era5", "--limit", "1"])
    assert a.send and a.limit == 1 and a.source == "open-meteo-era5"
    assert ap.parse_args(["backfill", "--plan"]).plan
    for bad in (["backfill"], ["backfill", "--plan", "--send"]):
        with pytest.raises(SystemExit):
            ap.parse_args(bad)
    h = ap.parse_args(["history", "--state", "/tmp/s.json"])
    assert str(h.state) == "/tmp/s.json"


def test_plan_chunks_are_the_send_order():
    work = bf.plan(date(2026, 11, 18))
    assert bf.select(work, "open-meteo-previous-runs")[0].start == date(2021, 3, 24)
    assert all(c.source == "open-meteo-era5" for c in bf.select(work, "open-meteo-era5"))
    assert bf.select(work, None) == work
