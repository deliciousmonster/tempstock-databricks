"""Phase reader: SELECT on dev's v_ui_* views and nothing to write; its secret only in the keychain."""

import base64
import json

import pytest

from tests.unit.deploy.conftest import FAKE_SECRET, HOST, KEYCHAIN_SECRET
from weather_signal.deploy import command, phases, reader, scope
from weather_signal.deploy.cli import Result

VIEWS = {
    f"workspace.dev_app.{v}"
    for v in ("v_ui_calls", "v_ui_outlook", "v_ui_status", "v_ui_index", "v_ui_agent_runs",
              "v_ui_sources", "v_ui_backtest", "v_ui_intraday")
}  # fmt: skip


def only(*names):
    return tuple(p for p in phases.PHASES if p.name in names)


@pytest.fixture
def known(ctx):
    ctx.principals = {"runner": "r-1", "agent": "a-1", "reader": "rd-1"}
    ctx.warehouse_id = "wh-1"
    return ctx


@pytest.fixture
def fresh(known, ws):
    """A reader just created: no grant, no warehouse use, nothing in the keychain or the record."""
    for held in ws.uc_grants.values():
        held.pop("rd-1", None)
    ws.warehouse_acl = []
    ws.keychain = {}
    (known.state_dir / reader.RECORD).unlink()
    return known


def _held(ws, who="rd-1"):
    return {k: v[who] for k, v in ws.uc_grants.items() if v.get(who)}


def _argv_text(ws):
    return "\n".join(" ".join(c) for c in ws.calls)


def test_a_fresh_reader_gets_select_on_the_views_and_use_on_their_parents_only(fresh, ws):
    assert phases.drive(fresh, only("reader")) == 0
    assert "reader: ran" in fresh.lines
    assert _held(ws) == {
        ("CATALOG", "workspace"): {"USE_CATALOG"},
        ("SCHEMA", "workspace.dev_app"): {"USE_SCHEMA"},
        **{("TABLE", v): {"SELECT"} for v in VIEWS},
    }
    assert ws.warehouse_acl == [{"service_principal_name": "rd-1",
                                 "all_permissions": [{"permission_level": "CAN_USE",
                                                      "inherited": False}]}]  # fmt: skip


def test_the_secret_reaches_the_keychain_over_stdin_and_nowhere_else(fresh, ws):
    assert phases.drive(fresh, only("reader")) == 0
    assert ws.keychain == {"rd-1": FAKE_SECRET}
    (i,) = [n for n, c in enumerate(ws.calls) if c[:2] == ["security", "-i"]]
    assert FAKE_SECRET in (ws.stdin[i] or "") and "-s weather-signal-reader" in ws.stdin[i]
    assert FAKE_SECRET not in _argv_text(ws)
    assert not any(FAKE_SECRET in line for line in fresh.lines)
    record = (fresh.state_dir / reader.RECORD).read_text(encoding="utf-8")
    assert json.loads(record) == {"host": HOST, "client_id": "rd-1"}
    assert FAKE_SECRET not in record and FAKE_SECRET not in fresh.cfg_file.read_text()


def test_a_privilege_beyond_select_is_removed_and_other_principals_are_left(known, ws):
    view = ("TABLE", "workspace.dev_app.v_ui_calls")
    ws.uc_grants[view]["rd-1"] = {"SELECT", "MODIFY"}
    ws.uc_grants[("SCHEMA", "workspace.dev_app")]["rd-1"] = {"USE_SCHEMA", "CREATE_TABLE"}
    assert phases.drive(known, only("reader")) == 0
    assert ws.uc_grants[view] == {"rd-1": {"SELECT"}, "app-1": {"SELECT"}}
    assert ws.uc_grants[("SCHEMA", "workspace.dev_app")]["rd-1"] == {"USE_SCHEMA"}
    updates = [c for c in ws.calls if c[1:3] == ["grants", "update"]]
    assert len(updates) == 2
    assert ws.keychain == {"rd-1": KEYCHAIN_SECRET}  # no second secret for a grant repair


def test_a_done_reader_writes_nothing(known, ws):
    assert phases.drive(known, only("reader")) == 0
    assert "reader: done" in known.lines and ws.writes() == []
    assert not any("-w" in c for c in ws.calls)  # done never reads the secret itself


def test_a_keychain_that_does_not_take_the_secret_deletes_it(fresh, ws):
    ws.keychain_refuses = True
    assert phases.drive(fresh, only("reader")) == 1
    deletes = [c for c in ws.calls if c[1:3] == ["service-principal-secrets-proxy", "delete"]]
    assert deletes and deletes[0][3:5] == ["13", "s-1"]
    assert "was deleted" in fresh.lines[-1] and FAKE_SECRET not in fresh.lines[-1]
    assert not (fresh.state_dir / reader.RECORD).exists()


def test_a_secret_security_cannot_read_as_one_word_never_reaches_it(fresh, ws):
    ws.rc["service-principal-secrets-proxy create"] = Result(
        0, json.dumps({"id": "s-9", "secret": "has space'quote"}), ""
    )
    assert phases.drive(fresh, only("reader")) == 1
    assert not any(c[:2] == ["security", "-i"] for c in ws.calls)
    assert any(c[1:3] == ["service-principal-secrets-proxy", "delete"] for c in ws.calls)


def test_scratch_has_no_reader_grant_or_secret(known, ws):
    known.scope = scope.build("p", "scratch", "t1_", "workspace")
    assert phases.drive(known, only("reader")) == 0
    assert ws.calls == [] and any("reader: skipped" in x for x in known.lines)


def test_off_the_mac_the_grants_land_and_no_secret_is_made(fresh, ws):
    fresh.platform = "linux"
    assert phases.drive(fresh, only("reader")) == 2
    assert _held(ws)[("CATALOG", "workspace")] == {"USE_CATALOG"}
    assert not any(c[1:3] == ["service-principal-secrets-proxy", "create"] for c in ws.calls)


def test_the_reader_is_created_with_sql_access_alone(ctx, ws):
    ws.principals = ws.principals[:2]
    created = []
    real = ws._answer

    def answer(verb, a):
        if verb == "service-principals create":
            created.append(json.loads(a[4]))
            ws.principals.append({"displayName": created[-1]["displayName"], "applicationId": "x"})
        return real(verb, a)

    ws._answer = answer
    assert phases.drive(ctx, only("principals")) == 0
    assert created == [{"displayName": "weather-signal-reader",
                        "entitlements": [{"value": "databricks-sql-access"}]}]  # fmt: skip


def test_the_headers_helper_signs_in_as_the_reader_from_the_keychain(tmp_path, ws):
    (tmp_path / reader.RECORD).write_text(json.dumps({"host": HOST + "/", "client_id": "rd-1"}))
    posted = []

    def post(url, data, headers):
        posted.append((url, data, headers))
        return {"access_token": "tok-1", "token_type": "Bearer"}

    assert reader.headers(tmp_path, ws, post) == {"Authorization": "Bearer tok-1"}
    ((url, data, headers),) = posted
    assert url == f"{HOST}/oidc/v1/token"
    assert data == b"grant_type=client_credentials&scope=all-apis"
    assert base64.b64decode(headers["Authorization"].split()[1]).decode() == (
        f"rd-1:{KEYCHAIN_SECRET}"
    )
    assert KEYCHAIN_SECRET not in url and KEYCHAIN_SECRET not in _argv_text(ws)


def test_the_headers_helper_without_a_keychain_item_names_it_and_prints_no_header(
    tmp_path, ws, monkeypatch, capsys
):
    (tmp_path / reader.RECORD).write_text(json.dumps({"host": HOST, "client_id": "rd-1"}))
    ws.keychain = {}
    monkeypatch.setattr(reader, "STATE", tmp_path)
    monkeypatch.setattr(reader, "subprocess_runner", lambda timeout: ws)
    monkeypatch.setattr(reader.headers, "__defaults__", (tmp_path, None, reader._post))
    assert reader.main(["headers"]) == 1
    out = capsys.readouterr()
    assert out.out == "" and "no weather-signal-reader item for rd-1" in out.err


def test_the_helper_reads_the_record_bootstrap_writes():
    assert reader.STATE == command.STATE


def test_a_write_as_the_reader_reports_its_refusal_and_exits_1(tmp_path, ws, monkeypatch, capsys):
    (tmp_path / reader.RECORD).write_text(json.dumps({"host": HOST, "client_id": "rd-1"}))
    sent = []

    def post(url, data, headers):
        sent.append((url, data, headers))
        if url.endswith("/oidc/v1/token"):
            return {"access_token": "tok-2"}
        error = {"error_code": "PERMISSION_DENIED", "message": "User does not have CREATE TABLE"}
        return {"statement_id": "st-1", "status": {"state": "FAILED", "error": error}}

    monkeypatch.setattr(reader, "subprocess_runner", lambda timeout: ws)
    monkeypatch.setattr(reader.headers, "__defaults__", (tmp_path, None, post))
    monkeypatch.setattr(reader.statement, "__defaults__", (tmp_path, None, post))
    sql = "CREATE TABLE workspace.dev_app.reader_write_probe AS SELECT 1 AS x"
    assert reader.main(["sql", "--warehouse-id", "wh-1", sql]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "FAILED" and out["error_code"] == "PERMISSION_DENIED"
    url, data, headers = sent[-1]
    assert url == f"{HOST}/api/2.0/sql/statements" and headers["Authorization"] == "Bearer tok-2"
    assert json.loads(data)["statement"] == sql and json.loads(data)["warehouse_id"] == "wh-1"
    assert "tok-2" not in json.dumps(out) and KEYCHAIN_SECRET not in json.dumps(out)


def test_the_reader_cli_refuses_anything_else_with_exit_2(capsys):
    assert reader.main(["sql", "SELECT 1"]) == 2 and "usage" in capsys.readouterr().err
