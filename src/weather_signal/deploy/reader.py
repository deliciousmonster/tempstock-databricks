"""Phase reader: on dev, `weather-signal-reader` may SELECT the `v_ui_*` views and nothing else.

Its grants are USE CATALOG, USE SCHEMA on the app schema, SELECT on each `v_ui_*` view and CAN_USE
on the warehouse; any other privilege it holds directly on those securables is removed. Its OAuth
secret goes from the create's captured stdout to the login keychain over `security -i`'s stdin,
never argv, a line said or an error; `reader.json` in the state folder keeps the host and client id.
`python -m weather_signal.deploy.reader headers` is the managed MCP server's headersHelper, and
`... reader sql --warehouse-id <id> '<statement>'` runs one statement as the reader.

The app schema's grants are bundle-managed, so dev's `app_grants` lists the reader's USE_SCHEMA;
`kept`, run after live's deploy, stops bootstrap when they are gone or the reader could write there.
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from weather_signal.deploy.agent import _host, create_secret, orphan, sp_id
from weather_signal.deploy.cli import Runner, Stop, Unknown, subprocess_runner
from weather_signal.deploy.context import Ctx
from weather_signal.deploy.scope import FIXED_PREFIX

NAME = "weather-signal-reader"
SERVICE = NAME  # the keychain item's service; its account is the reader's application id
STATE = Path.home() / ".local/state/weather-signal"
RECORD = "reader.json"
WAREHOUSE_USE = frozenset({"CAN_USE", "CAN_MONITOR", "CAN_MANAGE", "IS_OWNER"})
WRITE = frozenset({"MODIFY", "MANAGE", "ALL_PRIVILEGES", "APPLY_TAG", "WRITE_VOLUME"})
NOT_IN_KEYCHAIN = 44  # `security find-generic-password` when no item matches (measured)
# What `security -i` can read as one token: an unquoted word with no shell or quote character.
TOKEN = re.compile(r"[A-Za-z0-9._~+/=-]+")


def applies(ctx: Ctx) -> bool:
    return ctx.scope.target == "dev" and ctx.scope.prefix == FIXED_PREFIX["dev"]


def securables(ctx: Ctx) -> list[tuple[str, str, frozenset[str]]]:
    """(type, full name, the exact privileges the reader holds there), catalog first."""
    from weather_signal.catalog.ddl import BACKTEST_VIEW
    from weather_signal.serving.views import INTRADAY_VIEW, VIEWS

    n = ctx.scope.names
    views = [("TABLE", n.table("app", v), frozenset({"SELECT"}))
             for v in (*VIEWS, BACKTEST_VIEW, INTRADAY_VIEW)]  # fmt: skip
    return [
        ("CATALOG", n.catalog, frozenset({"USE_CATALOG"})),
        ("SCHEMA", n.schema("app"), frozenset({"USE_SCHEMA"})),
        *views,
    ]


def _reader(ctx: Ctx) -> str:
    rid = ctx.principals.get("reader", "")
    if not rid or not TOKEN.fullmatch(rid):
        raise Unknown("the reader principal's application id is not known")
    return rid


def _held(ctx: Ctx, kind: str, name: str, rid: str) -> set[str]:
    doc = ctx.cli("grants", "get", kind, name, "--principal", rid) or {}
    rows = doc.get("privilege_assignments") if isinstance(doc, dict) else None
    return {
        str(p)
        for r in rows or []
        if isinstance(r, dict) and r.get("principal") == rid
        for p in r.get("privileges") or []
    }


def _warehouse_acl(ctx: Ctx) -> Any:
    if not ctx.warehouse_id:
        raise Unknown("the warehouse id is not known")
    return ctx.cli("permissions", "get", "warehouses", ctx.warehouse_id)


def _can_use(acl: Any, rid: str) -> bool:
    rows = acl.get("access_control_list") if isinstance(acl, dict) else None
    return any(
        r.get("service_principal_name") == rid
        and any(p.get("permission_level") in WAREHOUSE_USE for p in r.get("all_permissions") or [])
        for r in rows or []
        if isinstance(r, dict)
    )


def _record(ctx: Ctx) -> Path:
    return ctx.state_dir / RECORD


def _recorded(ctx: Ctx, rid: str) -> bool:
    try:
        doc = json.loads(_record(ctx).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and doc == {"host": _host(ctx), "client_id": rid}


def _in_keychain(run: Runner, rid: str) -> bool:
    """Without `-w` the lookup prints the item's attributes only, never its secret."""
    r = run(["security", "find-generic-password", "-s", SERVICE, "-a", rid])
    if r.rc == NOT_IN_KEYCHAIN:
        return False
    if r.rc != 0:
        raise Unknown(f"the keychain lookup of {SERVICE} answered exit {r.rc}")
    return True


def _grants_done(ctx: Ctx, rid: str) -> bool:
    return all(_held(ctx, k, n, rid) == want for k, n, want in securables(ctx))


def _effective(ctx: Ctx, kind: str, name: str, rid: str) -> set[str]:
    """Privileges the reader has on `name`, inherited from the catalog or a group included."""
    doc = ctx.cli("grants", "get-effective", kind, name, "--principal", rid) or {}
    rows = doc.get("privilege_assignments") if isinstance(doc, dict) else None
    return {
        str(p.get("privilege"))
        for r in rows or []
        if isinstance(r, dict) and r.get("principal") == rid
        for p in r.get("privileges") or []
        if isinstance(p, dict)
    }


def _writes(privileges: set[str]) -> set[str]:
    return {p for p in privileges if p.startswith("CREATE") or p in WRITE}


def kept(ctx: Ctx) -> bool:
    """After live: the reader still reads every view and can create or modify nothing in the schema."""
    if not applies(ctx):
        return True
    rid = _reader(ctx)
    lost = [n for k, n, want in securables(ctx) if not want <= _held(ctx, k, n, rid)]
    can = _writes(_effective(ctx, "SCHEMA", ctx.scope.names.schema("app"), rid))
    for name in lost:
        ctx.say(f"readercheck: {NAME} lost its grant on {name}")
    if can:
        ctx.say(f"readercheck: {NAME} holds {', '.join(sorted(can))} on the app schema")
    return not lost and not can


def kept_run(ctx: Ctx) -> None:
    raise Stop(
        1,
        f"{NAME} can't read the v_ui_* views or can write to {ctx.scope.names.schema('app')} "
        "after the live deploy; dev's app_grants must list the reader with USE_SCHEMA alone",
    )


def done(ctx: Ctx) -> bool:
    if not applies(ctx):
        ctx.say(f"reader: skipped on {ctx.scope.target}; only dev's views are read over MCP")
        return True
    rid = _reader(ctx)
    if not _grants_done(ctx, rid) or not _can_use(_warehouse_acl(ctx), rid):
        return False
    if ctx.platform != "darwin":
        return False
    return _recorded(ctx, rid) and _in_keychain(ctx.run, rid)


def _grant(ctx: Ctx, rid: str) -> None:
    """Adds what is missing and removes anything else the reader holds on each securable."""
    for kind, name, want in securables(ctx):
        held = _held(ctx, kind, name, rid)
        if held == want:
            continue
        change: dict[str, Any] = {"principal": rid}
        if want - held:
            change["add"] = sorted(want - held)
        if held - want:
            change["remove"] = sorted(held - want)
        body = json.dumps({"changes": [change]})
        r = ctx.run(["databricks", "grants", "update", kind, name, "--json", body,
                     "--profile", ctx.scope.profile, "-o", "json"])  # fmt: skip
        if r.rc != 0:
            raise Stop(1, f"grants update {kind} {name} failed (exit {r.rc}):\n{r.tail()}")
        ctx.say(f"reader: {name}: {change}")
    if not _can_use(_warehouse_acl(ctx), rid):
        acl = {
            "access_control_list": [{"service_principal_name": rid, "permission_level": "CAN_USE"}]
        }
        r = ctx.run(["databricks", "permissions", "update", "warehouses", ctx.warehouse_id,
                     "--json", json.dumps(acl), "--profile", ctx.scope.profile, "-o", "json"])  # fmt: skip
        if r.rc != 0:
            raise Stop(1, f"permissions update warehouses failed (exit {r.rc}):\n{r.tail()}")


def _refused(rc: int) -> str:
    return (
        f"the workspace would not create a secret for {NAME} (exit {rc}); in Settings > "
        f"Identity and access > Service principals > {NAME} > Secrets, generate one, store it "
        f"with `security add-generic-password -s {SERVICE} -a <client id> -w` (it prompts), "
        "then rerun"
    )


def _orphan(ctx: Ctx, sp: str, sid: str, why: str) -> str:
    return orphan(ctx, sp, sid, why, NAME)


def _stored(run: Runner, rid: str) -> str:
    """The keychain's secret for `rid`, from captured stdout; empty when there is none."""
    r = run(["security", "find-generic-password", "-s", SERVICE, "-a", rid, "-w"])
    return r.out.strip() if r.rc == 0 else ""


def _store(ctx: Ctx, rid: str, secret: str) -> bool:
    """`security -i` reads the command from stdin, so the secret is in no process's argv."""
    if not TOKEN.fullmatch(secret):
        return False
    line = f"add-generic-password -U -a {rid} -s {SERVICE} -l {SERVICE} -w {secret}\n"
    ctx.run(["security", "-i"], stdin=line)
    return _stored(ctx.run, rid) == secret  # `security -i` can exit 0 on a failed command


def _write_record(ctx: Ctx, rid: str) -> None:
    path = _record(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"host": _host(ctx), "client_id": rid}) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _mint(ctx: Ctx, rid: str) -> None:
    sp, sid, secret = sp_id(ctx, "reader"), None, ""
    try:
        sid, secret = create_secret(ctx, sp, _refused)
        if not _store(ctx, rid, secret):
            raise Stop(
                1, _orphan(ctx, sp, sid, f"the secret did not land in the keychain as {SERVICE}")
            )
    except KeyboardInterrupt:
        if sid is not None and _stored(ctx.run, rid) != secret:
            ctx.say(f"reader: {_orphan(ctx, sp, sid, 'interrupted before the keychain held it')}")
        raise
    ctx.say(f"reader: created a secret for {NAME} into the login keychain as {SERVICE}")


def run(ctx: Ctx) -> None:
    rid = _reader(ctx)
    _grant(ctx, rid)
    if ctx.platform != "darwin":
        raise Stop(
            2,
            f"the reader's secret goes to the macOS keychain (this is {ctx.platform}); its grants "
            "are in place and no secret was made: rerun on the Mac",
        )
    host = _host(ctx)
    if not _in_keychain(ctx.run, rid):
        _mint(ctx, rid)
    _write_record(ctx, rid)
    ctx.say(f"reader: {NAME} reads the v_ui_* views of {ctx.scope.names.schema('app')} at {host}")


Post = Callable[[str, bytes, dict[str, str]], dict[str, Any]]


def _post(url: str, data: bytes, headers: dict[str, str]) -> dict[str, Any]:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            doc: dict[str, Any] = json.loads(resp.read())
            return doc
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"{url} answered HTTP {err.code} {_code(err)}".rstrip()) from None
    except (urllib.error.URLError, TimeoutError, ValueError) as err:
        raise RuntimeError(f"{url} did not answer: {type(err).__name__}") from None


def _code(err: urllib.error.HTTPError) -> str:
    """The error's code field alone; its body is never echoed whole."""
    try:
        doc = json.loads(err.read())
    except (OSError, ValueError):
        return ""
    return str(doc.get("error_code") or doc.get("error") or "") if isinstance(doc, dict) else ""


def token(host: str, client_id: str, secret: str, post: Post = _post) -> str:
    """An M2M access token for the reader: client credentials, scope all-apis."""
    basic = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
    data = urllib.parse.urlencode({"grant_type": "client_credentials", "scope": "all-apis"})
    doc = post(
        f"{host.rstrip('/')}/oidc/v1/token",
        data.encode(),
        {"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"},
    )
    value = doc.get("access_token") if isinstance(doc, dict) else None
    if not value:
        raise RuntimeError("the token endpoint answered with no access_token")
    return str(value)


def _signed_in(state: Path, run: Runner | None, post: Post) -> tuple[str, dict[str, str]]:
    doc = json.loads((state / RECORD).read_text(encoding="utf-8"))
    host, rid = str(doc["host"]).rstrip("/"), str(doc["client_id"])
    secret = _stored(run or subprocess_runner(30.0), rid)
    if not secret:
        raise RuntimeError(f"no {SERVICE} item for {rid} in the keychain; rerun bootstrap on dev")
    return host, {"Authorization": f"Bearer {token(host, rid, secret, post)}"}


def headers(state: Path = STATE, run: Runner | None = None, post: Post = _post) -> dict[str, str]:
    return _signed_in(state, run, post)[1]


def statement(
    sql: str, warehouse_id: str, state: Path = STATE, run: Runner | None = None, post: Post = _post
) -> dict[str, Any]:
    """One statement as the reader through the Statement Execution API: its state and error."""
    host, auth = _signed_in(state, run, post)
    body = {"warehouse_id": warehouse_id, "statement": sql, "wait_timeout": "50s",
            "on_wait_timeout": "CANCEL"}  # fmt: skip
    doc = post(f"{host}/api/2.0/sql/statements", json.dumps(body).encode(),
               {**auth, "Content-Type": "application/json"})  # fmt: skip
    status = (doc.get("status") or {}) if isinstance(doc, dict) else {}
    error = status.get("error") or {}
    return {"statement": sql, "state": status.get("state"),
            "error_code": error.get("error_code"), "message": error.get("message")}  # fmt: skip


USAGE = (
    "usage: python -m weather_signal.deploy.reader headers\n"
    "       python -m weather_signal.deploy.reader sql --warehouse-id <id> '<statement>'\n"
)


def main(argv: Sequence[str] | None = None) -> int:
    """`headers`: the reader's Authorization header on stdout, for Claude Code alone.

    `sql`: one statement as the reader; prints its state and error, exit 0 only when it succeeded.
    """
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if args == ["headers"]:
            sys.stdout.write(json.dumps(headers()) + "\n")
            return 0
        if len(args) == 4 and args[:2] == ["sql", "--warehouse-id"]:
            out = statement(args[3], args[2])
            sys.stdout.write(json.dumps(out) + "\n")
            return 0 if out["state"] == "SUCCEEDED" else 1
    except (OSError, ValueError, KeyError, RuntimeError) as err:
        sys.stderr.write(f"reader: {type(err).__name__}: {err}\n")
        return 1
    sys.stderr.write(USAGE)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
