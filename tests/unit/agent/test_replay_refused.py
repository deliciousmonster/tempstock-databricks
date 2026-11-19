"""agent-hardening break r2 S4: rows moved to runs-refused.jsonl can be replayed after a schema fix."""

from __future__ import annotations

from weather_signal.agent import refused, runlog


class Table:
    def __init__(self, *still_bad: str):
        self.still_bad, self.inserted = set(still_bad), []

    def run_ids_present(self, ids):
        return {"there"} & set(ids)

    def insert_run(self, row):
        if row["run_id"] in self.still_bad:
            raise RuntimeError("[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES] outcome_valid")
        assert "refused" not in row
        self.inserted.append(row["run_id"])


def test_replay_inserts_what_the_table_now_takes_and_keeps_the_rest(tmp_path):
    path = tmp_path / runlog.REFUSED
    for rid in ("fixed", "still", "there"):
        runlog.append(path, {"run_id": rid, "outcome": "new_kind", "refused": "x"})
    table = Table("still")
    assert refused.replay(tmp_path, table) == (2, 1)
    assert table.inserted == ["fixed"]
    assert [r["run_id"] for r in runlog.read(path)] == ["still"]


def test_replay_with_no_file_does_nothing(tmp_path):
    assert refused.replay(tmp_path, Table()) == (0, 0)
    assert not (tmp_path / runlog.REFUSED).exists()


def test_the_cli_names_the_command(monkeypatch, capsys):
    from weather_signal.agent import __main__ as cli

    seen = []
    monkeypatch.setattr(refused, "main", lambda: seen.append("replay") or 0)
    try:
        cli.main(["replay-refused"])
    except SystemExit as stop:
        assert stop.code == 0
    assert seen == ["replay"]
