"""The seed: the archive verifies locally, uploads create only, a different size is never overwritten."""

import gzip
import hashlib
import json

import pytest

from tests.unit.fakes import FakeStore
from weather_signal.bootstrap import seed
from weather_signal.bootstrap.cli import Stop, Unknown

VOL = "/Volumes/workspace/dev_bronze/raw"


def envelope(source, ticker):
    req = (
        {"endpoint": "https://www.alphavantage.co/query", "params": {"symbol": ticker}}
        if source == "alphavantage"
        else {
            "endpoint": f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
            "params": {},
        }
    )
    return gzip.compress(json.dumps({"source": source, "request": req}).encode())


def archive(tmp_path, files):
    out = []
    for rel, data in files.items():
        p = tmp_path / "raw" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        out.append(
            {"path": f"raw/{rel}", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        )
    (tmp_path / "manifest.json").write_text(json.dumps({"files": out}), encoding="utf-8")
    return tmp_path


FILES = {
    "open-meteo/2026/11/01/00/a.json.gz": b"weather",
    "yahoo/2026/11/01/00/aaa.json.gz": envelope("yahoo", "AAA"),
    "yahoo/2026/11/01/00/wmt.json.gz": envelope("yahoo", "WMT"),
    "alphavantage/2026/11/01/00/spy.json.gz": envelope("alphavantage", "SPY"),
    "alphavantage/2026/11/01/00/xlp.json.gz": envelope("alphavantage", "XLP"),
}


def test_a_verified_archive_loads_with_paths_below_the_volume(tmp_path):
    got = seed.load(archive(tmp_path, FILES))
    assert {e.path for e in got} == set(FILES)


@pytest.mark.parametrize("harm", ["missing", "changed", "unlisted"])
def test_an_archive_that_does_not_verify_is_exit_2(tmp_path, harm):
    root = archive(tmp_path, FILES)
    p = root / "raw" / "open-meteo/2026/11/01/00/a.json.gz"
    if harm == "missing":
        p.unlink()
    elif harm == "changed":
        p.write_bytes(b"weathe!")
    else:
        (root / "raw" / "stray.json.gz").write_bytes(b"x")
    with pytest.raises(Stop) as e:
        seed.load(root)
    assert e.value.code == 2 and {
        "missing": "missing",
        "changed": "bytes differ",
        "unlisted": "unlisted",
    }[harm] in str(e.value)


def test_price_envelopes_of_tickers_outside_config_are_left_out(tmp_path):
    root = archive(tmp_path, FILES)
    got, skipped = seed.kept(root, seed.load(root), tickers=("AAA", "SPY"))
    assert {e.path.rsplit("/", 1)[1] for e in got} == {"a.json.gz", "aaa.json.gz", "spy.json.gz"}
    assert skipped == {"WMT": 1, "XLP": 1}
    line = seed.skipped_line(skipped)
    assert line == "2 price envelopes for tickers outside config skipped: WMT, XLP"


def test_a_price_envelope_without_a_ticker_is_unknown():
    with pytest.raises(Unknown):
        seed.ticker({"source": "alphavantage", "request": {"params": {}}})


def test_only_the_missing_files_are_uploaded_and_none_overwritten(tmp_path):
    root = archive(tmp_path, FILES)
    want = seed.load(root)
    have = {"open-meteo/2026/11/01/00/a.json.gz": 7}
    todo = seed.missing(want, have, VOL)
    assert len(todo) == len(FILES) - 1
    store = FakeStore()
    assert seed.upload(root, todo, store, VOL) == len(todo)
    assert f"{VOL}/open-meteo/2026/11/01/00/a.json.gz" not in store.puts


def test_a_file_at_another_size_is_exit_1_with_the_remove_line(tmp_path):
    want = seed.load(archive(tmp_path, FILES))
    with pytest.raises(Stop) as e:
        seed.missing(want, {"open-meteo/2026/11/01/00/a.json.gz": 99}, VOL)
    assert e.value.code == 1 and "databricks fs rm dbfs:" in str(e.value)


def test_an_upload_that_does_not_answer_is_unknown(tmp_path):
    root = archive(tmp_path, FILES)
    store = FakeStore()
    store.unknown_puts.add(f"{VOL}/open-meteo/2026/11/01/00/a.json.gz")
    with pytest.raises(Unknown):
        seed.upload(root, seed.load(root), store, VOL)
