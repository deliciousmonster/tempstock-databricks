"""`--fresh-ledger`: the owner's rebuild of dev from data/ only, so the bootstrap restores no
archived ledger; run.json records the choice and `finish` keeps it without the flag."""

import json

from tests.unit.deploy.proof_world import _stream
from weather_signal.deploy import proof

ARGS = ["--profile", "p", "--seed-from", "x", "--out"]
RUN = ["run", "--yes", *ARGS]
FINISH = ["finish", *ARGS]
STOPPED = ["preflight: done", "seed: ran", "catchup: stopped: bundle run ingest failed (exit 1):"]


def _load(p, name):
    return json.loads((p.out / name).read_text(encoding="utf-8"))


def _main(p, argv):
    p.fresh_ledger = False  # each command builds its Proof anew, as real_proof does
    return proof.main([*argv, str(p.out)], make=lambda a: p)


def _bootstrap_fails(p, ws):
    def failed(argv, log, fd=None):
        _stream(ws, argv, log, STOPPED)
        return 1

    p.stream = failed


def _bootstrap_passes(p, ws):
    p.stream = lambda argv, log, fd=None: _stream(ws, argv, log)


def test_plan_shows_a_bootstrap_without_the_ledger(p, ws):
    _main(p, ["plan", "--fresh-ledger", *ARGS])
    plan = (p.out / "plan.md").read_text(encoding="utf-8")
    boot = plan.split("## 3. Bootstrap")[1].split("## 4.")[0]
    assert "--ledger-from" not in boot and "--seed-from" in boot
    assert "the ledger starts empty" in boot


def test_plan_without_the_flag_still_restores_the_ledger(p, ws):
    _main(p, ["plan", *ARGS])
    boot = (p.out / "plan.md").read_text(encoding="utf-8").split("## 3. Bootstrap")[1]
    assert f"--ledger-from {p.out / 'archive/ledger'}" in boot
    assert "restored from" in boot


def test_a_fresh_run_bootstraps_without_the_ledger_and_records_it(p, ws):
    assert _main(p, [*RUN[:2], "--fresh-ledger", *RUN[2:]]) == 0
    (argv,) = ws.streamed
    assert "--ledger-from" not in argv and argv[-2:] == ["--seed-from", str(p.seed_from)]
    assert _load(p, "run.json")["fresh_ledger"] is True
    assert _load(p, "bootstrap.json")["fresh_ledger"] is True
    assert any("the ledger starts empty" in x for x in p.ctx.lines)
    # The archive is still taken: it is the record of what the destroy removed.
    assert (p.out / "archive/ledger/alphavantage.jsonl").is_file()


def test_finish_keeps_the_recorded_choice_without_the_flag(p, ws):
    _bootstrap_fails(p, ws)
    assert _main(p, [*RUN[:2], "--fresh-ledger", *RUN[2:]]) == 1
    _bootstrap_passes(p, ws)
    assert _main(p, FINISH) == 0
    assert len(ws.streamed) == 2
    assert all("--ledger-from" not in argv for argv in ws.streamed)


def test_finish_with_the_flag_records_it_for_a_later_finish(p, ws):
    _bootstrap_fails(p, ws)
    assert _main(p, RUN) == 1
    assert "--ledger-from" in ws.streamed[0]
    assert _load(p, "run.json")["fresh_ledger"] is False
    assert _main(p, ["finish", "--fresh-ledger", *ARGS]) == 1
    assert "--ledger-from" not in ws.streamed[1]
    assert _load(p, "run.json")["fresh_ledger"] is True
    _bootstrap_passes(p, ws)
    assert _main(p, FINISH) == 0
    assert "--ledger-from" not in ws.streamed[2]


def test_the_way_back_after_the_archive_omits_the_ledger(p, ws):
    _main(p, [*RUN[:2], "--fresh-ledger", *RUN[2:]])
    p.fresh_ledger, p.destroying, p.bootstrapping = False, False, False
    assert "--ledger-from" not in proof.way_back(p)


def test_the_flag_is_refused_on_verify(p, ws):
    assert proof.main(["verify", "--fresh-ledger", *ARGS, str(p.out)], make=lambda a: p) == 2
    assert ws.streamed == []
