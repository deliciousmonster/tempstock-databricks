"""`weather-signal-ingest` at :05, and the Mac's :20 weather fallback: fetch, validate, land once."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from weather_signal import config
from weather_signal.calendar import Calendar
from weather_signal.calendar import load as load_calendar
from weather_signal.http import FetchFailed, RawResponse, RequestsTransport, Transport
from weather_signal.ingest import av_ledger as av
from weather_signal.ingest import envelope, sources, validate
from weather_signal.ingest.files import Files, Outcome, Store

log = logging.getLogger(__name__)
ERA5_HOUR = 3
ERA5_DAYS = 14


def land(
    files: Store,
    root: str,
    source: str,
    endpoint: str,
    params: Mapping[str, str],
    slot: str,
    slot_time: datetime,
    resp: RawResponse,
    flag: str | None = None,
) -> Outcome:
    env: dict[str, Any] = envelope.build(source, endpoint, params, slot, resp, host=_host(endpoint))
    if flag:
        env["flag"] = flag
    key = envelope.landing_key(source, endpoint, params, slot)
    return files.put_if_absent(
        envelope.landing_path(root, source, slot_time, key), envelope.encode(env)
    )


def _host(url: str) -> str:
    return url.split("/")[2]


def weather_hour(
    files: Files,
    n: config.Names,
    now: datetime,
    transport: Transport,
    p_hours: int,
    *,
    only_if_missing: bool = False,
) -> str:
    slot_time = now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    params = sources.previous_runs_params(sources.metros())
    slot = slot_time.isoformat()
    key = envelope.landing_key("open-meteo-previous-runs", sources.PREVIOUS_RUNS, params, slot)
    path = envelope.landing_path(n.raw, "open-meteo-previous-runs", slot_time, key)
    if only_if_missing and files.exists(path) == "present":
        return "present"
    try:
        resp = sources.open_meteo(sources.PREVIOUS_RUNS, params, transport)
    except FetchFailed as err:
        log.warning("previous runs not fetched: %s", err.reason)
        return "fetch_failed"
    v = validate.previous_runs(resp.body, resp.fetched_at, p_hours)
    if not v.ok:
        log.warning("previous runs not landed: %s", v.reason)
        return "invalid"
    return land(
        files,
        n.raw,
        "open-meteo-previous-runs",
        sources.PREVIOUS_RUNS,
        params,
        slot,
        slot_time,
        resp,
    )


def era5_day(files: Files, n: config.Names, now: datetime, transport: Transport) -> str:
    end = now.date() - timedelta(days=1)
    start = end - timedelta(days=ERA5_DAYS - 1)
    params = sources.era5_params(sources.metros(), start, end)
    day = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        resp = sources.open_meteo(sources.ARCHIVE, params, transport)
    except FetchFailed as err:
        log.warning("era5 not fetched: %s", err.reason)
        return "fetch_failed"
    v = validate.era5_steady(resp.body)
    if not v.ok:
        log.warning("era5 not landed: %s", v.reason)
        return "invalid"
    return land(
        files,
        n.raw,
        "open-meteo-era5",
        sources.ARCHIVE,
        params,
        day.date().isoformat(),
        day,
        resp,
        flag=v.flag,
    )


def _outcome(err: FetchFailed) -> av.CallOutcome:
    if err.reason == "timeout":
        return "timeout"
    if err.reason == "unreachable":
        return "unreachable"
    return "invalid"


def av_call(
    files: Files,
    n: config.Names,
    cal: Calendar,
    src: sources.AlphaVantageDaily,
    slot_time: datetime,
) -> Callable[[str], av.CallResult]:
    def call(ticker: str) -> av.CallResult:
        try:
            resp = src.fetch(ticker)
        except FetchFailed as err:
            log.warning("alphavantage %s: %s", ticker, err.reason)
            return av.CallResult(_outcome(err))
        doc = validate.parse_json(resp.body)
        v = validate.prices(resp.body, resp.fetched_at, cal)
        if not v.ok:
            note = isinstance(doc, dict) and bool({"Note", "Information"} & set(doc))
            log.warning("alphavantage %s not landed: %s", ticker, "rate note" if note else v.reason)
            return av.CallResult("rate_note" if note else "invalid")
        params = src.params(ticker)
        put = land(
            files,
            n.raw,
            "alphavantage",
            src.endpoint,
            params,
            slot_time.isoformat(),
            slot_time,
            resp,
        )
        if put == "unknown":
            log.warning("alphavantage %s fetched but not landed: the PUT was unknown", ticker)
            return av.CallResult("not_landed")
        dates = validate.price_dates(doc) or []
        return av.CallResult("landed", dates[-1] if dates else None)

    return call


def alpha_vantage_slot(
    files: Files, n: config.Names, cal: Calendar, key: str, transport: Transport, clock: av.Clock
) -> av.SlotReport:
    slot_time = clock.now().replace(minute=0, second=0, microsecond=0)
    src = sources.AlphaVantageDaily(key, transport)
    return av.run_slot(
        av.Ledger(n.ledger, files), cal, clock, av_call(files, n, cal, src, slot_time)
    )


class CatchUpFailed(RuntimeError):
    """A catch_up=true run with a failed chunk or ticker; the job run ends FAILED."""


def _secret(scope: str) -> str:
    from databricks.sdk import WorkspaceClient

    return WorkspaceClient().dbutils.secrets.get(scope, config.SECRET_KEY)


def main(argv: list[str] | None = None) -> int:
    import time

    ap = argparse.ArgumentParser(prog="weather-signal-ingest")
    ap.add_argument("--catalog", default="workspace")
    ap.add_argument("--schema-prefix", default="")
    ap.add_argument("--p-hours", type=int, default=config.P_PROVISIONAL_H)
    ap.add_argument("--secret-scope", default=config.SECRET_SCOPE)
    ap.add_argument("--skip-alphavantage", action="store_true")
    ap.add_argument(
        "--catch-up", choices=["true", "false"], default="false",
        help="fetch each source from its newest landed slot to now; also runs at ERA5_HOUR",
    )  # fmt: skip
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    n = config.Names(a.catalog, a.schema_prefix)
    files, transport, cal = Files.from_sdk(), RequestsTransport(), load_calendar()
    now = datetime.now(UTC)
    report: dict[str, Any] = {"previous_runs": weather_hour(files, n, now, transport, a.p_hours)}
    if now.hour == ERA5_HOUR:
        report["era5"] = era5_day(files, n, now, transport)
    if not a.skip_alphavantage:
        clock = av.Clock(lambda: datetime.now(UTC), time.sleep)
        rep = alpha_vantage_slot(files, n, cal, _secret(a.secret_scope), transport, clock)
        report["alphavantage"] = {
            "ticker": rep.ticker,
            "carried": rep.carried,
            "outcome": rep.outcome,
        }
    code = 0
    if a.catch_up == "true" or now.hour == ERA5_HOUR:
        from weather_signal.ingest import catchup

        cu = catchup.run(files, n, transport, cal, now, lambda: datetime.now(UTC), time.sleep)
        report["catch_up"] = cu.__dict__
        code = 1 if a.catch_up == "true" and cu.failed else 0
    log.info("ingest %s", json.dumps(report))
    if code:
        # A wheel task ignores the return value; only a raise fails the run.
        raise CatchUpFailed(f"catch-up: {report['catch_up']['failed']} failed")
    return code
