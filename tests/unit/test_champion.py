"""Review M3: a missing `@champion` scores AlwaysHold; any other registry answer fails the run."""

import pytest

from weather_signal import config
from weather_signal.jobs import score as score_job
from weather_signal.signal.model import AlwaysHold

N = config.Names("workspace", "dev_")


class RegistryError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.error_code = code


class Client:
    def __init__(self, err: Exception) -> None:
        self.err = err

    def get_model_version_by_alias(self, name, alias):
        raise self.err


def test_missing_alias_scores_always_hold():
    # Measured on dev: both a missing alias and a missing model answer RESOURCE_DOES_NOT_EXIST.
    m = score_job.champion(N, Client(RegistryError("RESOURCE_DOES_NOT_EXIST")))
    assert isinstance(m, AlwaysHold) and m.model_name == "always_hold"


@pytest.mark.parametrize(
    "err", [ConnectionError("reset"), RegistryError("TEMPORARILY_UNAVAILABLE")]
)
def test_an_unreadable_registry_fails_the_run(err):
    with pytest.raises(score_job.TaskFailed, match="no_champion"):
        score_job.champion(N, Client(err))


def test_score_task_writes_nothing_when_the_registry_is_unreadable(monkeypatch):
    wrote = []
    monkeypatch.setattr(score_job.check, "may_write", lambda *a: True)
    monkeypatch.setattr(score_job, "load_tables", lambda *a: None)
    monkeypatch.setattr(score_job, "load_calendar", lambda: None)
    monkeypatch.setattr(score_job, "write_signal", lambda *a: wrote.append(a))

    real = score_job.champion

    def unreadable(n):
        return real(n, Client(ConnectionError("reset")))

    monkeypatch.setattr(score_job, "champion", unreadable)

    class Cat:
        def guard_rows(self):
            return []

    with pytest.raises(score_job.TaskFailed):
        score_job.score_task(None, Cat(), N, None, 30, None)
    assert wrote == []


def test_champion_reads_the_neutral_model_name():
    asked = []

    class Recording:
        def get_model_version_by_alias(self, name, alias):
            asked.append((name, alias))
            raise RegistryError("RESOURCE_DOES_NOT_EXIST")

    score_job.champion(N, Recording())
    assert asked == [("workspace.dev_signals.stock_signal", "champion")]
