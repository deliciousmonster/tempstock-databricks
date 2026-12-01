"""Every table, view, column and job the project makes carries a comment, a tier and a description."""

import ast
import re
from datetime import UTC, datetime
from pathlib import Path

import yaml

from weather_signal.catalog import ddl, docs, setup
from weather_signal.config import Names
from weather_signal.serving import views

ROOT = Path(__file__).resolve().parents[2]
PIPELINE = ROOT / "src/weather_signal_etl/transformations/pipeline.py"
N = Names("workspace", "dev_")


def _calls(tree: ast.AST) -> list[ast.Call]:
    return [c for c in ast.walk(tree) if isinstance(c, ast.Call)]


def _attr(call: ast.Call) -> str:
    f = call.func
    return (
        f"{f.value.id}.{f.attr}"
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
        else ""
    )


def _args(v: ast.expr) -> tuple[str, ...]:
    return tuple(a.value for a in getattr(v, "args", []) if isinstance(a, ast.Constant))


def _doc_key(call: ast.Call) -> tuple[str, str] | None:
    """The (schema, table) of `name=fq(...)` when `comment=docs.comment(...)` names the same."""
    kws = {kw.arg: kw.value for kw in call.keywords}
    name, about = kws.get("name"), kws.get("comment")
    if not (isinstance(about, ast.Call) and ast.unparse(about.func) == "docs.comment"):
        return None
    key = _args(name) if name is not None else ()
    return (key[0], key[1]) if len(key) == 2 and key == _args(about) else None


def _pipeline() -> tuple[set[tuple[str, str]], list[ast.Call], list[ast.Call]]:
    calls = _calls(ast.parse(PIPELINE.read_text(encoding="utf-8")))
    tables = [c for c in calls if _attr(c) in ("dlt.table", "dlt.create_streaming_table")]
    temps = [c for c in calls if _attr(c) == "dlt.view"]
    keys = {k for c in tables if (k := _doc_key(c))}
    return keys, tables, temps


def _setup_objects() -> set[tuple[str, str]]:
    made = {("ops", t) for t in setup.OPS_TABLES} | {("ops", setup.EVENT_LOG)}
    made |= {ddl.doc_key(s.name) for s in ddl.specs(N).values()}
    made |= {ddl.doc_key(ddl.agent_runs(N).name), ddl.doc_key(ddl.recommendations_eval(N).name)}
    made |= {("signals", "signal_backtest"), ("signals", "v_guard_hold")}
    made |= {("signals", "v_recommendation_audit"), ("app", ddl.BACKTEST_VIEW)}
    made |= {("app", v) for v in (*views.VIEWS, views.INTRADAY_VIEW)}
    return made


def test_every_pipeline_table_takes_its_comment_from_docs():
    keys, tables, _ = _pipeline()
    assert all(_doc_key(c) for c in tables), (
        "a pipeline table without comment=docs.comment(schema, name)"
    )
    assert len(keys) == len(tables) == 17
    for k in keys:
        assert docs.comment(*k), k


def test_every_pipeline_view_declares_a_comment():
    _, _, temps = _pipeline()
    assert temps
    for c in temps:
        about = [kw.value for kw in c.keywords if kw.arg == "comment"]
        assert about and isinstance(about[0], ast.Constant) and about[0].value, ast.dump(c)


def test_docs_names_what_the_pipeline_publishes():
    keys, _, _ = _pipeline()
    assert docs.PIPELINE == keys


def test_setup_comments_a_pipeline_table_s_columns_once():
    """dev's pipeline tables took no column metadata from their datasets (2026-12-01)."""
    from tests.unit.fake_catalog import FakeCatalog

    cat = FakeCatalog()
    metros = N.table("daily", "metros")
    cat.create(metros)
    cat.tables[metros].columns = ["rank", "cbsa_code", "lat_ok"]
    cat.tables[metros].column_comments = {"cbsa_code": docs.COLUMNS["cbsa_code"]}
    setup.tag(cat, N)
    said = [q for q in cat.log if q.startswith(f"COMMENT ON COLUMN {metros}.")]
    assert [q.split("`")[1] for q in said] == ["rank", "lat_ok"]
    assert cat.latest_version(metros) == 0
    setup.tag(cat, N)
    assert [q for q in cat.log if q.startswith("COMMENT ON COLUMN " + metros)] == said


def test_docs_covers_exactly_what_the_pipeline_and_setup_make():
    keys, _, _ = _pipeline()
    made = keys | _setup_objects()
    assert set(docs.TABLES) == made
    assert len(made) == 37


def test_every_table_and_view_has_a_tier_project_and_owner_tag():
    for schema, name in docs.TABLES:
        t = docs.tags(schema, name)
        assert t[docs.TIER_TAG] == docs.TIERS[schema], (schema, name)
        assert t[docs.PROJECT_TAG] == "weather-signal"
        assert t[docs.OWNER_TAG].endswith(("-engineer", "-analyst"))
    for schema in docs.SCHEMAS:
        assert docs.schema_tags_sql(N, schema).startswith(f"ALTER SCHEMA workspace.dev_{schema} ")


def test_every_column_setup_creates_has_a_comment():
    tables = [*ddl.specs(N).values(), ddl.agent_runs(N), ddl.recommendations_eval(N)]
    cols = {s.name: s.columns for s in tables}
    cols[N.table("signals", "signal_backtest")] = ddl.BACKTEST_COLUMNS
    cols |= {N.table("ops", t): c for t, c in setup.OPS_TABLES.items()}
    for name, columns in cols.items():
        key = ddl.doc_key(name)
        assert key, name
        missing = [c.split()[0] for c in columns.split(", ")]
        missing = [c for c in missing if not docs.column_comment(*key, c)]
        assert missing == [], name


def test_create_statements_carry_the_comments():
    sql = ddl.specs(N)[N.table("signals", "signal")].create_sql()
    assert " COMMENT 'The model\\'s call per as_of" in sql
    assert "action STRING NOT NULL COMMENT 'buy, sell or hold.'" in sql
    for q in views.statements(N) + setup.views_and_functions(N):
        if " VIEW " in q or " FUNCTION " in q:
            assert re.search(r" COMMENT '", q.split(" AS ", 1)[0] + q.split(" RETURN ", 1)[0]), q


def test_the_docs_plan_comments_an_older_table_once():
    name = N.table("signals", "signal")
    plan = ddl.docs_plan(name, None, {"as_of": None, "nope": None})
    assert [p.operation for p in plan] == ["SET TBLPROPERTIES", "CHANGE COLUMN"]
    assert plan[0].sql.startswith(f"COMMENT ON TABLE {name} IS '")
    have = {"as_of": docs.column_comment("signals", "signal", "as_of")}
    assert ddl.docs_plan(name, docs.comment("signals", "signal"), have) == []


def test_an_uncommented_guarded_table_is_commented_inside_an_act_the_guard_accepts():
    from tests.unit.fake_catalog import FakeCatalog
    from tests.unit.guard_world import SIG, SPECS
    from weather_signal.guard import check

    cat = FakeCatalog()
    setup.run(cat, N)
    for spec in SPECS.values():  # as on dev before this change: no comment on table or column
        cat.tables[spec.name].comment, cat.tables[spec.name].column_comments = None, {}
    before = cat.latest_version(SIG)
    setup.run(cat, N)
    ops = [c.operation for c in cat.history(SIG, after=before)]
    assert ops[0] == "SET TBLPROPERTIES" and set(ops[1:]) == {"CHANGE COLUMN"}
    assert cat.acts(SIG)[-1].status == "complete"
    now = cat.latest_version(SIG)
    setup.run(cat, N)
    assert cat.latest_version(SIG) == now
    t = datetime(2026, 12, 2, 12, 30, tzinfo=UTC)
    out = {o.table: o for o in check.run(cat, SPECS.values(), t, "pre", t, lambda _: None)}
    assert out[SIG].kind == "pass", out[SIG].detail


def _resource_kinds() -> list[tuple[str, dict]]:
    """(kind, items) from each resources/*.yml, unmerged."""
    out = []
    for p in sorted((ROOT / "resources").glob("*.yml")):
        res = yaml.safe_load(p.read_text(encoding="utf-8")).get("resources") or {}
        out += list(res.items())
    return out


def _resources() -> dict:
    out: dict = {}
    for kind, items in _resource_kinds():
        out.setdefault(kind, {}).update(items)
    return out


def test_no_two_resources_share_a_key():
    """The bundle refuses a key used by two resource kinds (validate, 2026-12-01)."""
    keys: dict[str, set[str]] = {}
    for kind, items in _resource_kinds():
        for k in items:
            keys.setdefault(k, set()).add(kind)
    assert {k: v for k, v in keys.items() if len(v) > 1} == {}


def test_every_job_has_a_description_and_an_owner_role():
    jobs = _resources()["jobs"]
    assert len(jobs) == 5
    for key, job in jobs.items():
        assert len(job.get("description", "")) > 20, key
        assert job["tags"]["owner_role"].endswith(("-engineer", "-analyst")), key


def test_the_pipeline_carries_an_owner_role():
    (pipe,) = _resources()["pipelines"].values()
    assert pipe["tags"]["owner_role"] == "data-engineer"


def test_every_volume_and_the_model_have_a_comment():
    res = _resources()
    for key, vol in res["volumes"].items():
        assert vol.get("comment"), key
    model = res["registered_models"]["stock_signal"]["comment"]
    assert "only when the champion gate passes" in model and "no_champion" in model


def test_the_experiments_are_bundle_resources_and_no_code_names_shared():
    res = _resources()
    exps = res["experiments"]
    assert set(exps) == {"agent_experiment", "train_experiment"}
    for key, e in exps.items():
        use = key.removesuffix("_experiment")
        # At the root itself: create fails on a missing parent folder (dev, 2026-12-01).
        assert e["name"] == f"${{workspace.root_path}}/{use}-experiment"
        tags = {t["key"]: t["value"] for t in e["tags"]}
        assert tags["weather_signal_experiment"] == f"${{var.schema_prefix}}{use}"
        assert tags["mlflow.note.content"]
    params = res["jobs"]["train"]["tasks"][0]["python_wheel_task"]["parameters"]
    want = "${resources.experiments.train_experiment.id}"
    assert params[params.index("--experiment-id") + 1] == want
    for p in (ROOT / "src").rglob("*.py"):
        assert "/Shared/" not in p.read_text(encoding="utf-8"), p
