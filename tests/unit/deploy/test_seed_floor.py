"""A bootstrap with `--ledger-from` restores each catch-up floor at no less than data/'s newest end
for its source. A proof's old floor let the catch-up fetch holes inside a newer data/'s span."""

import gzip
import json
from datetime import UTC, date, datetime, timedelta

from tests.unit.test_catchup import faked
from tests.unit.test_train import cal_of
from weather_signal import config
from weather_signal.deploy import phases, seed
from weather_signal.ingest import catchup

NOW = datetime(2026, 11, 20, 23, 5, tzinfo=UTC)
ERA5, PREV = "open-meteo-era5", "open-meteo-previous-runs"
CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{}"
# data/: ERA5 lacks 1986 and ends 2026-11-12, newer than the proof's floor of 1985-12-31.
SLOTS = [
    (ERA5, "1961-01-01..1985-12-31", "https://x/v1/archive", "a"),
    (ERA5, "1987-01-01..2026-11-12", "https://x/v1/archive", "b"),
    (PREV, "2021-03-24..2026-11-18", "https://x/v1/archive", "c"),
] + [("yahoo", "1999-01-04..2026-11-20", CHART.format(t), t) for t in config.TICKERS]


def data_folder(root):
    for source, slot, endpoint, name in SLOTS:
        leaf = root / "raw" / source / slot[:4] / slot[5:7] / slot[8:10] / "00"
        leaf.mkdir(parents=True, exist_ok=True)
        env = {"source": source, "slot": slot, "request": {"endpoint": endpoint}}
        (leaf / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(env).encode()))
    (root / "manifest.json").write_text('{"files": []}', encoding="utf-8")
    return root


def proof_ledger(root, floor):
    (root / catchup.FLOOR).mkdir(parents=True)
    (root / catchup.FLOOR / ERA5).write_text(f"{floor}\n", encoding="utf-8")
    return root


def bootstrap(ctx, tmp_path, floor):
    ctx.seed_from = data_folder(tmp_path / "newer-data")
    ctx.seed, _ = seed.load(ctx.seed_from)
    ctx.ledger_from = proof_ledger(tmp_path / "ledger", floor)
    phases.seed_run(ctx)
    return f"{ctx.scope.names.ledger}/{catchup.FLOOR}/{ERA5}"


def test_an_old_restored_floor_is_raised_to_data_s_end_and_nothing_inside_it_is_fetched(
    ctx, tmp_path, monkeypatch
):
    path = bootstrap(ctx, tmp_path, "1985-12-31")
    assert ctx.store.files[path] == b"2026-11-12\n"
    fetched, _ = faked(monkeypatch, NOW)
    rep = catchup.run(ctx.store, ctx.scope.names, None, cal(), NOW, lambda: NOW, lambda w: None)
    assert [c for c in fetched if c.start <= date(2026, 11, 12)] == []
    assert f"{ERA5} 1986-01-01..1986-12-31: {catchup.FROM_DATA}" in rep.unavailable


def test_a_restored_floor_newer_than_data_s_end_is_kept(ctx, tmp_path):
    path = bootstrap(ctx, tmp_path, "2026-11-15")
    assert ctx.store.files[path] == b"2026-11-15\n"


def cal():
    return cal_of(sorted(date(2026, 11, 20) - timedelta(days=i) for i in range(5)))
