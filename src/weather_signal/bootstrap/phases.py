"""The phases in order, and the driver: done, run, done again; Unknown or a refusal stops the run."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Literal

from weather_signal import config
from weather_signal.bootstrap import loops, plan, preflight, seed
from weather_signal.bootstrap.cli import Stop, Unknown
from weather_signal.bootstrap.context import Ctx

PRINCIPALS = {"runner": "weather-signal-runner", "agent": "weather-signal-agent"}
ENTITLEMENTS = ("workspace-access", "databricks-sql-access")
PIPELINE_SOURCE = "pipelines/weather_signal.py"
FQ = re.compile(r'name=fq\("(\w+)", "(\w+)"\)')
DAILY_LIMIT = "free daily limit"
TRAIN_FIT = "threshold_wf v1"


class State(Enum):
    DONE = "done"
    NOT_DONE = "not done"


@dataclass(frozen=True)
class Phase:
    name: str
    kind: Literal["checked", "reconcile"]
    done: Callable[[Ctx], State]
    run: Callable[[Ctx], None]


def _is(ok: bool) -> State:
    return State.DONE if ok else State.NOT_DONE


def _never(ctx: Ctx) -> None:
    raise Stop(1, "this phase has no run")


def preflight_done(ctx: Ctx) -> State:
    preflight.check(ctx)
    return State.DONE


def _principals(ctx: Ctx) -> dict[str, list[str]]:
    rows = ctx.cli("service-principals", "list") or []
    return {
        role: [str(r["applicationId"]) for r in rows if r.get("displayName") == name]
        for role, name in PRINCIPALS.items()
    }


def principals_done(ctx: Ctx) -> State:
    found = _principals(ctx)
    for role, ids in found.items():
        if len(ids) > 1:
            raise Stop(2, f"{len(ids)} principals named {PRINCIPALS[role]}: {', '.join(ids)}")
    ctx.principals = {role: ids[0] for role, ids in found.items() if ids}
    return _is(len(ctx.principals) == len(PRINCIPALS))


def principals_run(ctx: Ctx) -> None:
    for role, name in PRINCIPALS.items():
        if role in ctx.principals:
            continue
        body = {"displayName": name, "entitlements": [{"value": e} for e in ENTITLEMENTS]}
        ctx.cli("service-principals", "create", "--json", json.dumps(body))
        ctx.say(f"principals: created {name}")


def bundle_done(ctx: Ctx) -> State:
    r = ctx.run([*ctx.bundle("plan"), "-o", "json"])
    if r.rc != 0:
        raise Unknown(f"bundle plan: exit {r.rc}: {r.tail(3)}")
    try:
        doc = json.loads(r.out)
    except json.JSONDecodeError as err:
        raise Unknown("bundle plan output is not JSON") from err
    todo = plan.changes(doc)
    for p in todo:
        ctx.say(f"bundle: {p.action} {p.key}")
    return _is(not todo)


def bundle_run(ctx: Ctx) -> None:
    r = ctx.run(ctx.bundle("deploy"))
    if r.rc != 0:
        raise Stop(1, f"bundle deploy failed (exit {r.rc}):\n{r.tail()}")


def secret_scope(ctx: Ctx) -> str:
    s = ctx.scope
    return "weather-signal-dev" if s.target == "dev" else f"weather-signal-{s.prefix}"


def secret_done(ctx: Ctx) -> State:
    keys = ctx.cli("secrets", "list-secrets", secret_scope(ctx)) or []
    return _is(any(k.get("key") == config.SECRET_KEY for k in keys))


def secret_run(ctx: Ctx) -> None:
    argv = ["databricks", "secrets", "put-secret", secret_scope(ctx), config.SECRET_KEY]
    value = ctx.key_file.read_text(encoding="utf-8").strip()
    r = ctx.run([*argv, "--profile", ctx.scope.profile], stdin=value)
    if r.rc != 0:
        raise Stop(1, f"secrets put-secret failed (exit {r.rc}); the key is not in the message")


def seed_done(ctx: Ctx) -> State:
    if ctx.seed_from is None:
        return State.DONE
    have = ctx.list_volume(ctx.scope.raw_volume)
    return _is(not seed.missing(ctx.seed, have, ctx.scope.raw_volume))


def seed_run(ctx: Ctx) -> None:
    if ctx.seed_from is None:
        return
    todo = seed.missing(ctx.seed, ctx.list_volume(ctx.scope.raw_volume), ctx.scope.raw_volume)
    n = seed.upload(ctx.seed_from, todo, ctx.store, ctx.scope.raw_volume)
    ctx.say(
        f"seed: uploaded {n} of {len(ctx.seed)} archive files; {seed.skipped_line(ctx.seed_skipped)}; "
        "the ledger volume starts empty (the archive holds raw files only)"
    )


def _seeded(ctx: Ctx) -> State:
    # An unseeded load is done by its own exit 0, so its done is asked of the loop.
    return _is(ctx.seed_from is not None)


def backfill_run(ctx: Ctx) -> None:
    loops.backfill(ctx.weather_signal, ctx.sleep)


def history_run(ctx: Ctx) -> None:
    loops.history(ctx.weather_signal, ctx.now, ctx.sleep)


def pipeline_tables(repo: Path) -> set[tuple[str, str]]:
    """The (schema, table) pairs the pipeline publishes, read from its source, never a list here."""
    return set(FQ.findall((repo / PIPELINE_SOURCE).read_text(encoding="utf-8")))


def pipeline_done(ctx: Ctx) -> State:
    want = pipeline_tables(ctx.repo)
    have: set[tuple[str, str]] = set()
    for schema in sorted({s for s, _ in want}):
        rows = ctx.cli("tables", "list", ctx.scope.catalog, f"{ctx.scope.prefix}{schema}") or []
        have |= {(schema, str(t["name"])) for t in rows}
    return _is(want <= have)


def pipeline_run(ctx: Ctx) -> None:
    ctx.bundle_run("weather_signal")


def setup_run(ctx: Ctx) -> None:
    app = ctx.app()
    app_sp = str((app or {}).get("service_principal_client_id") or "")
    ctx.setup(ctx.scope, ctx.principals["runner"], ctx.principals["agent"], app_sp)


def app_done(ctx: Ctx) -> State:
    if ctx.skip_app:
        ctx.say("app: skipped (--skip-app); the project is not complete without it")
        return State.DONE
    app = ctx.app()
    if app is None:
        raise Unknown(f"App {ctx.scope.app_name} is missing after the bundle phase")
    state = ((app.get("active_deployment") or {}).get("status") or {}).get("state")
    return _is(state == "SUCCEEDED")


def app_run(ctx: Ctx) -> None:
    r = ctx.run(ctx.bundle("run", "ui_app"))
    if r.rc != 0 and DAILY_LIMIT in (r.out + r.err).lower():
        raise Stop(75, "Free Edition stopped Apps for today; rerun after 00:30 UTC")
    if r.rc != 0:
        raise Stop(1, f"bundle run ui_app failed (exit {r.rc}):\n{r.tail()}")


def train_done(ctx: Ctx) -> State:
    """A champion of this fit; its split follows the data, so a later fill is retrained by `train`."""
    tags = ctx.champion_tags(ctx.scope) or {}
    return _is(bool(tags.get("train_as_of")) and tags.get("fit") == TRAIN_FIT)


def train_run(ctx: Ctx) -> None:
    ctx.bundle_run("train")


def refresh_done(ctx: Ctx) -> State:
    n = ctx.scope.names
    rows = ctx.sql(f"SELECT count(*) AS n FROM {n.table('signals', 'signal_backtest')}")
    snap = ctx.store.exists(f"{n.volume_path('signals', 'ui')}/snapshot.json")
    if snap == "unknown":
        raise Unknown("snapshot.json presence did not answer")
    return _is(bool(rows) and int(rows[0]["n"]) > 0 and snap == "present")


def refresh_run(ctx: Ctx) -> None:
    ctx.bundle_run("backtest")
    ctx.bundle_run("ui_snapshot")


def catchup_run(ctx: Ctx) -> None:
    """The ingest job once, from each source's newest landed slot to now; idempotent by key."""
    ctx.bundle_run("ingest", "--params", "catch_up=true")


PHASES = (
    Phase("preflight", "checked", preflight_done, _never),
    Phase("principals", "checked", principals_done, principals_run),
    Phase("bundle", "checked", bundle_done, bundle_run),
    Phase("secret", "checked", secret_done, secret_run),
    Phase("seed", "checked", seed_done, seed_run),
    Phase("backfill", "checked", _seeded, backfill_run),
    Phase("history", "checked", _seeded, history_run),
    Phase("catchup", "reconcile", lambda ctx: State.NOT_DONE, catchup_run),
    Phase("pipeline", "checked", pipeline_done, pipeline_run),
    Phase("setup", "reconcile", lambda ctx: State.NOT_DONE, setup_run),
    Phase("app", "checked", app_done, app_run),
    Phase("train", "checked", train_done, train_run),
    Phase("refresh", "checked", refresh_done, refresh_run),
)
# A loop's exit 0 is its done; asking the volume again would repeat the loop's own check.
SELF_DONE = frozenset({"backfill", "history"})


def drive(ctx: Ctx, phases: tuple[Phase, ...] = PHASES) -> int:
    for p in phases:
        try:
            if p.done(ctx) is State.DONE:
                ctx.say(f"{p.name}: done")
                continue
            p.run(ctx)
            if p.kind == "checked" and p.name not in SELF_DONE and p.done(ctx) is not State.DONE:
                raise Stop(1, f"{p.name}: still not done after its run")
            ctx.say(f"{p.name}: ran")
        except Unknown as err:
            ctx.say(f"{p.name}: stopped, a probe did not answer: {err}")
            return 1
        except Stop as err:
            ctx.say(f"{p.name}: stopped: {err}")
            return err.code
    return 0
