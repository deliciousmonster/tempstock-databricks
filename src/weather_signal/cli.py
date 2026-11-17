"""`weather-signal`: the owner's commands on the Mac, over Databricks Connect serverless (never a warehouse)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, date, datetime

from weather_signal import config, setup
from weather_signal.guard import repair
from weather_signal.guard.catalog import Catalog
from weather_signal.ingest import backfill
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


def cmd_backfill_plan(a: argparse.Namespace) -> int:
    work = backfill.plan(date.fromisoformat(a.today) if a.today else datetime.now(UTC).date())
    for c in work:
        say(f"{c.source}\t{c.slot}\t{c.days} d\tcost {c.cost:.1f}")
    say(f"{len(work)} chunks, weighted cost {sum(c.cost for c in work):.1f}; nothing sent")
    return 0


def cmd_setup(a: argparse.Namespace) -> int:
    cat, n = _catalog(a), _names(a)
    ids = setup.run(cat, n)
    for sql in setup.grants(n, a.runner, a.agent):
        cat.execute(sql)
    say(json.dumps(ids, indent=2))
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


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="weather-signal")
    ap.add_argument("--catalog", default="workspace")
    ap.add_argument("--schema-prefix", default="", help="dev_ for the dev target")
    ap.add_argument("--profile", default="weather-signal")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backfill", help="Open-Meteo backfill on the Mac")
    b.add_argument("--plan", action="store_true", required=True, help="print chunks; send nothing")
    b.add_argument("--today")
    b.set_defaults(fn=cmd_backfill_plan)
    s = sub.add_parser("setup", help="create or reconcile tables, views, functions and grants")
    s.add_argument("--runner", help="the runner principal's application id")
    s.add_argument("--agent", help="the agent principal's application id; omit for the fallback")
    s.set_defaults(fn=cmd_setup)
    g = sub.add_parser("guard").add_subparsers(dest="guard_cmd", required=True)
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
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return int(a.fn(a))
