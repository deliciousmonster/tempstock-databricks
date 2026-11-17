"""`bundle validate` passes for both targets; every `dev` schedule is PAUSED."""

import json

import pytest

from tests.integration.conftest import cli


@pytest.mark.parametrize("target", ["dev", "prod"])
def test_validate(target):
    r = cli("bundle", "validate", "-t", target)
    assert r.returncode == 0, r.stderr[-800:]
    assert "Validation OK" in r.stdout + r.stderr


def test_dev_schedules_paused():
    r = cli("bundle", "validate", "-t", "dev", "-o", "json")
    assert r.returncode == 0, r.stderr[-800:]
    jobs = json.loads(r.stdout)["resources"]["jobs"]
    assert jobs and all(j["schedule"]["pause_status"] == "PAUSED" for j in jobs.values())
    assert all(j["name"].startswith("dev_") for j in jobs.values())
