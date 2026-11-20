"""Throwaway: tonight's gate and calls, rebuilt locally from the archive bootstrap seeds.

Read-only on ~/Developer/tempstock/data (manifest.json and raw/). With `--yahoo DIR` the three
full Yahoo histories saved there (`<T>.body.json`, `<T>.meta.json`) stand in for catch-up's
fetch; nothing here touches the network. The pipeline's transforms run in local Spark in batch,
then the package's own walk, gate, train tags, champion and score frame run on the result.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

os.environ["TZ"] = "UTC"
time.tzset()

import pandas as pd  # noqa: E402

from weather_signal import config  # noqa: E402
from weather_signal.deploy import seed  # noqa: E402
from weather_signal.ingest import envelope, price_bars, validate  # noqa: E402
from weather_signal.ingest.fetch import RawResponse  # noqa: E402
from weather_signal.ingest.sources import YAHOO, YahooChartDaily  # noqa: E402
from weather_signal.ingest.yahoo_history import start_for  # noqa: E402
from weather_signal.sessions import load as load_calendar  # noqa: E402
from weather_signal.signal import backtest, gate, score, train  # noqa: E402
from weather_signal.asof import live_as_of  # noqa: E402
from weather_signal.signal.champion import NoChampion, from_tags  # noqa: E402
from weather_signal.signal.features import Tables  # noqa: E402
from weather_signal.signal.model import BaseSignalModel  # noqa: E402

ROOT = Path.home() / "Developer/tempstock/data"
P_HOURS = 30  # databricks.yml var.p_hours default


def archive_only(keep: list[seed.Entry], now: datetime) -> None:
    rows = []
    for e in keep:
        if e.path.split("/", 1)[0] in seed.PRICE_SOURCES:
            env = json.loads(gzip.decompress((ROOT / "raw" / e.path).read_bytes()))
            req = env["request"]
            for b in price_bars.from_envelope(env["source"], req["endpoint"], req["params"],
                                              env["body_text"]):
                rows.append((b.ticker, pd.Timestamp(b.trade_date), b.close))
    px = pd.DataFrame(rows, columns=["ticker", "trade_date", "close"])
    print(f"[archive only] {config.PRIMARY} rows: {(px.ticker == config.PRIMARY).sum()}; "
          f"sessions {len(backtest.sessions(px, now))}")
    try:
        train.require_complete(px, load_calendar(), now)
    except train.TrainRefused as err:
        print(f"[archive only] train refuses: {err}")


def yahoo_envelopes(src_dir: Path, out: Path) -> list[Path]:
    """Each saved response as catch-up would land it: validated, then built by `envelope`."""
    cal, paths = load_calendar(), []
    for t in config.TICKERS:
        meta = json.loads((src_dir / f"{t}.meta.json").read_text())
        body = (src_dir / f"{t}.body.json").read_bytes()
        fetched = datetime.fromisoformat(meta["fetched_at"])
        resp = RawResponse(int(meta["status"]), {}, body, fetched)
        start = start_for(t)
        v = validate.history(body, fetched, cal, start)
        print(f"yahoo {t}: requested {meta['requested_at']} status {meta['status']} "
              f"bytes {len(body)} validate.history ok={v.ok} {v.reason or ''}")
        end = datetime.fromisoformat(meta["requested_at"]).date()
        slot = f"{start.isoformat()}..{end.isoformat()}"
        url = YAHOO.format(ticker=t)
        params = YahooChartDaily(None).params(start, end)  # type: ignore[arg-type]
        env = envelope.build("yahoo", url, params, slot, resp, host=url.split("/")[2])
        p = out / f"yahoo-{t}.json.gz"
        p.write_bytes(envelope.encode(env))
        paths.append(p)
    return paths


def envelopes(spark, paths: list[str]):  # noqa: ANN001, ANN201
    from pyspark.sql import functions as F

    from weather_signal.pipeline import transforms as tr

    df = spark.read.schema(tr.ENVELOPE_SCHEMA).json(paths)
    env = tr.raw(df, F.input_file_name()).where("sha_ok AND http_status = 200").cache()
    print("envelopes kept:", {r["source"]: r["count"] for r in env.groupBy("source").count().collect()})
    return env


def observed_days(env, metros):  # noqa: ANN001, ANN201
    """ERA5 days, their first sighting, and `weather_observed_daily` as its SCD1 keeps it."""
    from pyspark.sql import functions as F

    from weather_signal.pipeline import transforms as tr

    days = tr.era5_days(env.where("source = 'open-meteo-era5'"), metros)
    observed = tr.keep_by_sequence(
        days.where("t_mean IS NOT NULL").drop("slot"), ["cbsa_code", "date"], F.col("fetched_at")
    ).where("t_mean BETWEEN -60 AND 60 AND (t_min IS NULL OR t_max IS NULL OR t_min <= t_max)")
    return tr.era5_first_seen(days), observed


def prices_table(spark, env, sess):  # noqa: ANN001, ANN201
    """`prices_raw` through the package's bar parser, then `prices_daily` and its expectations."""
    from weather_signal.pipeline import transforms as tr

    bars = []
    for r in env.where("source IN ('alphavantage', 'yahoo')").select(
        "source", "fetched_at", "request.endpoint", "request.params", "body_text"
    ).collect():
        for b in price_bars.from_envelope(r["source"], r["endpoint"], dict(r["params"] or {}),
                                          r["body_text"]):
            bars.append((r["source"], b.ticker, b.trade_date, b.close, b.high, b.low,
                         r["fetched_at"]))
    praw = spark.createDataFrame(
        bars, "source string, ticker string, trade_date date, close double, high double, "
        "low double, fetched_at timestamp").where("close > 0 AND low <= close AND close <= high")
    prices = tr.prices_daily(praw, sess).cache()
    bad = prices.where(f"NOT ({tr.SPLIT_OK}) OR NOT ({tr.PRICE_KNOWN_AT_OK}) OR close_utc IS NULL")
    print("prices_daily expect_or_fail violations:",
          [(r["ticker"], str(r["trade_date"])) for r in bad.limit(10).collect()], "of", bad.count())
    print("prices_daily no_revision/sources_agree warnings:",
          prices.where("revisions > 0 OR disagreements > 0").count())
    return prices


def forecast_table(env, metros, norms):  # noqa: ANN001, ANN201
    """`forecast_hourly` as its SCD1 keeps it, the fill quarantine, and `forecast_index`."""
    from pyspark.sql import functions as F

    from weather_signal.pipeline import transforms as tr

    pts = tr.forecast_points(env.where("source = 'open-meteo-previous-runs'"), metros)
    landed = tr.landed_forecast(pts, P_HOURS)
    hourly = tr.keep_by_sequence(
        landed.withColumn("seq", tr.first_sighting_sequence()), tr.FORECAST_KEY, F.col("seq")
    ).drop("seq").where("temp_c BETWEEN -60 AND 60")
    q = tr.fill_quarantine(landed)
    fdaily = tr.forecast_daily(tr.drop_quarantined(hourly, q))
    return tr.forecast_index(fdaily, metros, norms, tr.quarantined_days(hourly, q)).cache()


def pipeline(spark, paths: list[str]):  # noqa: ANN001, ANN201
    """The declarative pipeline's tables in batch, streaming CDC replaced by its SCD1 keep."""
    from pyspark.sql import functions as F

    from weather_signal.pipeline import transforms as tr

    seed_dir = Path(config.__file__).parent / "seed"
    m = pd.read_csv(seed_dir / "metros.csv", dtype={"cbsa_code": str})
    metros = spark.createDataFrame(m).select("rank", "cbsa_code", "weight")
    sess = tr.sessions(spark.createDataFrame(pd.read_csv(seed_dir / "sessions.csv")))
    env = envelopes(spark, paths)
    first_seen, observed = observed_days(env, metros)
    prices = prices_table(spark, env, sess)
    idx = tr.temp_index_daily(observed, metros).cache()
    norms = tr.normals(idx, prices.where(F.col("ticker") == config.PRIMARY)).cache()
    print("normals period:", [r["period"] for r in norms.select("period").distinct().collect()],
          "null normals:", norms.where("normal_c IS NULL").count())
    return idx, norms, first_seen, prices, forecast_table(env, metros, norms)


def inputs(idx, norms, first_seen, prices, fidx) -> backtest.Inputs:  # noqa: ANN001
    """`jobs.backtest.backtest_inputs`' three queries over the local tables."""
    from pyspark.sql import functions as F

    since = (backtest.START - pd.Timedelta(days=40)).isoformat()

    def pdf(df):  # noqa: ANN001, ANN202
        out = df.withColumn("known_s", F.unix_timestamp("known_at")).drop("known_at").toPandas()
        out["known_at"] = pd.to_datetime(out.pop("known_s"), unit="s", utc=True)
        return out

    fc = pdf(fidx.where(f"lead_days = {backtest.LEAD}").select(
        "target_date", "lead_days", "anomaly_c", "quarantined", "known_at"))
    px = pdf(prices.where(f"trade_date >= DATE'{since}' AND known_at IS NOT NULL").select(
        "ticker", "trade_date", "close", "known_at"))
    obs = pdf(idx.alias("t").join(first_seen.alias("e"), "date")
              .join(norms.alias("m"), F.dayofyear("t.date") == F.col("m.day_of_year"), "left")
              .where(f"t.date >= DATE'{since}'")
              .select("date", (F.col("t.index_c") - F.col("m.normal_c")).alias("anomaly_c"),
                      F.col("e.known_at").alias("known_at")))
    return backtest.Inputs(fc, px, obs)


def session(work: Path):  # noqa: ANN201
    from pyspark.sql import SparkSession

    spark = (SparkSession.builder.master("local[4]").appName("gate-dryrun")
             .config("spark.sql.shuffle.partitions", "8").config("spark.ui.enabled", "false")
             .config("spark.sql.session.timeZone", "UTC").config("spark.driver.memory", "6g")
             .config("spark.sql.autoBroadcastJoinThreshold", "-1")
             .config("spark.sql.warehouse.dir", str(work / "warehouse"))
             .config("spark.driver.extraJavaOptions", f"-Dderby.system.home={work}")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def walk_and_train(inp: backtest.Inputs, now: datetime) -> BaseSignalModel:
    """The backtest job's walk and gate, then train's refit and the champion it would set."""
    t1, cal = time.monotonic(), load_calendar()
    w = backtest.walk(backtest.sessions(inp.prices, now), inp, cal, now)
    s = backtest.summary(w.rows)
    print("backtest summary:", s)
    try:
        backtest.check_missing(s)
        print("backtest.check_missing: ok")
    except backtest.TooManyMissing as err:
        print(f"backtest.check_missing: TooManyMissing (backtest job would fail): {err}")
    g = w.verdict
    print(f"GATE total={g.total:.6f} p95={g.p95} n={g.n} trades={g.trades} passed={g.passed}")
    print("sides:", gate.sides(w.days))
    print(f"walk {time.monotonic() - t1:.1f} s")
    try:
        model, tags = train.deployed(inp, cal, now)
    except train.TrainRefused as err:
        print(f"train refuses: {err}")
        return NoChampion()
    print("train tags:", json.dumps(tags, sort_keys=True))
    print(f"latest refit: coef={model.coef} threshold={model.threshold}")
    champ = (from_tags(tags, "dev_signals.stock_signal", "local")
             if tags.get("gate_pass") == "true" else NoChampion())
    print("champion:", type(champ).__name__)
    return champ


def today_calls(prices, fidx, champ: BaseSignalModel, now: datetime) -> None:  # noqa: ANN001
    """The score job's `load_tables` and `score.frame` at this hour's live as_of."""
    from pyspark.sql import functions as F

    as_of = live_as_of(now)
    since = (as_of - pd.Timedelta(days=40)).date().isoformat()
    fc = fidx.where(F.col("target_date") >= F.lit(as_of.date())).select(
        "target_date", "lead_days", "anomaly_c", "known_at", "quarantined").toPandas()
    px = prices.where(f"trade_date >= DATE'{since}'").select(
        "ticker", "trade_date", "close", "known_at").toPandas()
    fc["known_at"] = pd.to_datetime(fc["known_at"], utc=True)
    px["known_at"] = pd.to_datetime(px["known_at"], utc=True)
    print(f"score as_of {as_of.isoformat()}; forecast rows from as_of's date: {len(fc)}")
    for r in score.frame(as_of, P_HOURS, Tables(fc, px), load_calendar(), champ, now):
        print(f"  target {r['target_date']} k={r['horizon_days']} action={r['action']} "
              f"reasons={r.get('reasons')} est_price={r.get('est_price')} "
              f"est_reason={r.get('est_reason')} est_basis={r.get('est_basis')}")


def seeded(now: datetime) -> list[seed.Entry]:
    files, notes = seed.load(ROOT)
    print("seed.load notes:", notes or "none")
    keep, skipped = seed.kept(ROOT, files)
    print("seed.kept:", seed.skipped_line(skipped))
    print("absent tickers after seed:", seed.absent_tickers(ROOT, keep, config.TICKERS))
    for line in seed.coverage(ROOT, keep):
        print("  coverage", line)
    archive_only(keep, now)
    return keep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yahoo", type=Path, help="folder of the three saved Yahoo responses")
    ap.add_argument("--work", type=Path, help="scratch folder for built envelopes")
    a = ap.parse_args()
    t0, now = time.monotonic(), datetime.now(UTC)
    print(f"now {now.isoformat()}  archive {ROOT}")
    keep = seeded(now)
    if a.yahoo is not None:
        a.work.mkdir(parents=True, exist_ok=True)
        paths = [str(ROOT / "raw" / e.path) for e in keep] + [
            str(p) for p in yahoo_envelopes(a.yahoo, a.work)]
        spark = session(a.work)
        tables = pipeline(spark, paths)
        inp = inputs(*tables)
        print(f"inputs: forecast {len(inp.forecast)} prices {len(inp.prices)} "
              f"observed {len(inp.observed)} "
              f"(observed {inp.observed.date.min()}..{inp.observed.date.max()})")
        today_calls(tables[3], tables[4], walk_and_train(inp, now), now)
        spark.stop()
    print(f"runtime {time.monotonic() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
