"""`weather-signal`: the owner's commands on the Mac, over Databricks Connect serverless (never a warehouse)."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime
from pathlib import Path

from weather_signal import config, setup
from weather_signal.guard import repair
from weather_signal.guard.catalog import Catalog
from weather_signal.ingest import backfill, history
from weather_signal.ingest.lock import Busy
from weather_signal.setup_ddl import TableSpec, specs


def say(text: str) -> None:
    sys.stdout.write(text + "\n")


def _names(a: argparse.Namespace) -> config.Names:
    return config.Names(a.catalog, a.schema_prefix)


def _catalog(a: argparse.Namespace) -> Catalog:
    from weather_signal.guard.spark_catalog import SparkCatalog
    from weather_signal.jobs import spark_session

    return SparkCatalog(spark_session(a.profile), _names(a))


def _spec(a: argparse.Namespace) -> TableSpec:
    n = _names(a)
    by_short = {name.rsplit(".", 1)[1]: s for name, s in specs(n).items()}
    if a.table not in by_short:
        raise SystemExit(f"--table must be one of {sorted(by_short)}")
    return by_short[a.table]


@contextmanager
def _refuse_when_busy() -> Iterator[None]:
    """Another sender holds the lock: say so and exit 75 (EX_TEMPFAIL), sending nothing."""
    try:
        yield
    except Busy as err:
        say(f"not sent: {err}")
        raise SystemExit(75) from None


def cmd_backfill(a: argparse.Namespace) -> int:
    today = date.fromisoformat(a.today) if a.today else datetime.now(UTC).date()
    work = backfill.select(backfill.plan(today), a.source)
    if a.plan:
        for c in work:
            say(f"{c.source}\t{c.slot}\t{c.days} d\tcost {c.cost:.1f}")
        say(f"{len(work)} chunks, weighted cost {sum(c.cost for c in work):.1f}; nothing sent")
        return 0
    from weather_signal.http import RequestsTransport
    from weather_signal.ingest.files import Files

    logging.basicConfig(level=logging.INFO)
    with _refuse_when_busy():
        rep = backfill.send(
            Files.from_sdk(a.profile),
            _names(a).raw,
            RequestsTransport(),
            work,
            lambda: datetime.now(UTC),
            time.sleep,
            a.ledger,
            limit=a.limit,
            retry_held=a.retry_held,
        )
    say(json.dumps(rep.__dict__))
    return 0 if rep.failed + rep.invalid + rep.unknown + rep.held == 0 else 1


def cmd_history(a: argparse.Namespace) -> int:
    from weather_signal.calendar import load as load_calendar
    from weather_signal.http import RequestsTransport
    from weather_signal.ingest.files import Files

    logging.basicConfig(level=logging.INFO)
    now = datetime.now(UTC)
    tickers = tuple(a.tickers.split(",")) if a.tickers else config.TICKERS
    with _refuse_when_busy():
        state = history.run_command(
            Files.from_sdk(a.profile),
            _names(a),
            RequestsTransport(),
            load_calendar(),
            a.state,
            now,
            tickers,
        )
    say(json.dumps(history.summary(state, now), indent=1))
    return history.exit_code(state, tickers)


def cmd_setup(a: argparse.Namespace) -> int:
    cat, n = _catalog(a), _names(a)
    ids = setup.run(cat, n)
    for sql in setup.grants(n, a.runner, a.agent):
        cat.execute(sql)
    say(json.dumps(ids, indent=2))
    return 0


def cmd_ui_export(a: argparse.Namespace) -> int:
    from weather_signal.ui import export

    try:
        if a.from_file:
            doc = json.loads(Path(a.from_file).read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise export.ExportError(f"{a.from_file} is not a snapshot object")
        else:
            doc = export.download(f"{_names(a).volume_path('gold', 'ui')}/snapshot.json", a.profile)
        now = datetime.now(UTC)
        say(str(export.write(doc, Path(a.out), force=a.force, now=now, stale_ok=a.stale_ok)))
    except (export.ExportError, OSError, ValueError) as err:
        say(f"not exported: {err}")
        return 1
    return 0


def cmd_guard_status(a: argparse.Namespace) -> int:
    cat = _catalog(a)
    for r in cat.guard_rows():
        pending = [x.act_id for x in cat.acts(r.table_name) if x.status != "complete"]
        say(
            f"{r.table_name}\tid {r.table_id}\tchecked {r.checked_version}\t"
            f"open {r.open_incident}\tpending {pending or '-'}"
        )
    return 0


def cmd_guard_repair(a: argparse.Namespace) -> int:
    say(
        repair.repair(
            _catalog(a), _spec(a), datetime.now(UTC), to_version=a.to_version, rebuild=a.rebuild
        )
    )
    return 0


def cmd_guard_ack(a: argparse.Namespace) -> int:
    say(repair.ack(_catalog(a), _spec(a), a.through))
    return 0


def cmd_guard_adopt_id(a: argparse.Namespace) -> int:
    say(repair.adopt_id(_catalog(a), _spec(a)))
    return 0


def _guard_parser(p: argparse.ArgumentParser) -> None:
    g = p.add_subparsers(dest="guard_cmd", required=True)
    g.add_parser("status").set_defaults(fn=cmd_guard_status)
    r = g.add_parser("repair")
    r.add_argument("--table", required=True)
    r.add_argument("--to-version", type=int)
    r.add_argument("--rebuild", action="store_true")
    r.set_defaults(fn=cmd_guard_repair)
    k = g.add_parser("ack")
    k.add_argument("--table", required=True)
    k.add_argument("--through", type=int, required=True)
    k.set_defaults(fn=cmd_guard_ack)
    d = g.add_parser("adopt-id")
    d.add_argument("--table", required=True)
    d.set_defaults(fn=cmd_guard_adopt_id)


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="weather-signal")
    ap.add_argument("--catalog", default="workspace")
    ap.add_argument("--schema-prefix", default="", help="dev_ for the dev target")
    ap.add_argument("--profile", default="weather-signal")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backfill", help="Open-Meteo backfill on the Mac")
    mode = b.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="print chunks; send nothing")
    mode.add_argument(
        "--send", action="store_true", help="send chunks not landed, under the ledger"
    )
    b.add_argument("--source", choices=backfill.SOURCES)
    b.add_argument("--limit", type=int, help="stop after this many sends")
    b.add_argument(
        "--retry-held", action="store_true", help="send chunks held after repeated invalid bodies"
    )
    b.add_argument("--ledger", type=Path, default=backfill.LEDGER_PATH)
    b.add_argument("--today")
    b.set_defaults(fn=cmd_backfill)
    y = sub.add_parser("history", help="one pass of the Yahoo per-ticker history backfill")
    y.add_argument("--state", type=Path, default=history.STATE_PATH)
    y.add_argument("--tickers", help="comma-separated; default CDW,SPY,XLK")
    y.set_defaults(fn=cmd_history)
    s = sub.add_parser("setup", help="create or reconcile tables, views, functions and grants")
    s.add_argument("--runner", help="the runner principal's application id")
    s.add_argument("--agent", help="the agent principal's application id; omit for the fallback")
    s.set_defaults(fn=cmd_setup)
    _guard_parser(sub.add_parser("guard"))
    e = sub.add_parser("ui-export", help="the pages and the latest snapshot, for file://")
    e.add_argument("--out", required=True, help="folder to write index.html into")
    e.add_argument("--from", dest="from_file", help="a local snapshot.json instead of the volume")
    e.add_argument(
        "--force", action="store_true", help="write into a non-empty folder the export did not make"
    )
    e.add_argument(
        "--stale-ok", action="store_true", help="export a snapshot older than the 75 min bound"
    )
    e.set_defaults(fn=cmd_ui_export)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return int(a.fn(a))
