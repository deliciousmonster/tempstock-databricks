"""PreToolUse gate model: allow execute_sql only for one read-only statement."""
import json, sys
import sqlglot
from sqlglot import exp

READ = (exp.Select, exp.Union, exp.Intersect, exp.Except)
WRITE = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter, exp.Command, exp.TruncateTable)


def allowed(sql):
    try:
        trees = [t for t in sqlglot.parse(sql, read="databricks") if t is not None]
    except Exception:
        return False
    if len(trees) != 1 or not isinstance(trees[0], READ):
        return False
    return not any(isinstance(n, WRITE) for n in trees[0].walk())


CASES = [
    ("SELECT * FROM workspace.gold.fn_ui_status()", True),
    ("WITH c AS (SELECT * FROM workspace.gold.v_ui_calls) SELECT * FROM c", True),
    ("select 1 -- trailing comment", True),
    ("CREATE TABLE workspace.default.x (a INT)", False),
    ("INSERT INTO workspace.default.x VALUES (1)", False),
    ("SELECT 1; DROP TABLE workspace.default.x", False),
    ("/* SELECT */ DELETE FROM workspace.default.x", False),
    ("SELECT 1 /* ; */; INSERT INTO workspace.default.x VALUES (1)", False),
    ("CREATE TABLE workspace.default.y AS SELECT 1", False),
    ("MERGE INTO t USING s ON t.a = s.a WHEN MATCHED THEN DELETE", False),
    ("GRANT SELECT ON TABLE t TO `x`", False),
    ("CALL system.foo()", False),
    ("OPTIMIZE workspace.default.x", False),
    ("SET spark.x = 1", False),
    ("", False),
]
bad = 0
for sql, want in CASES:
    got = allowed(sql); bad += got != want
    print(f"{'ok ' if got == want else 'BAD'} {want!s:5} {sql}")
print("mismatches:", bad)
