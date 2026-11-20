"""The train job: a fit on the data's first half, an equal champion left alone, the alias set last."""

import json
from datetime import UTC, date, datetime, timedelta

import pandas as pd
import pytest

from weather_signal import config
from weather_signal.sessions import Calendar, Session
from weather_signal.signal import backtest, train
from weather_signal.signal.model import ThresholdModel


class Reg:
    def __init__(self, champion=None, disagree=False):
        self.champion, self.disagree = champion, disagree
        self.registered, self.aliased = [], []

    def champion_tags(self, name):
        return self.champion

    def register(self, name, model, tags):
        self.registered.append(dict(tags))
        return str(len(self.registered))

    def predict(self, name, version, values):
        out = train.actions(ThresholdModel(0.0, 0.0), values)
        return ["hold" for _ in out] if self.disagree else self._tagged(values)

    def _tagged(self, values):
        p = json.loads(self.registered[-1]["params"])
        return train.actions(ThresholdModel(p["coef"], p["threshold"]), values)

    def set_alias(self, name, version):
        self.aliased.append(version)


def cal(days):
    return Calendar(
        [
            Session(
                d,
                datetime(d.year, d.month, d.day, 14, 30, tzinfo=UTC),
                datetime(d.year, d.month, d.day, 21, tzinfo=UTC),
            )
            for d in days
        ],
        days[-1],
    )


@pytest.fixture
def fitted(monkeypatch):
    m = ThresholdModel(0.5, 0.1, "threshold_wf", "1")
    monkeypatch.setattr(train, "fit", lambda inp, c, as_of: m)
    return history(SPLIT_DAYS, SPLIT_DAYS), m


SPLIT_DAYS = [date(2008, 1, d) for d in (2, 3, 4, 7)]
SPLIT_AT = datetime(2008, 1, 4, tzinfo=UTC)


def history(closes, observed, anomaly=0.0):
    prices = pd.DataFrame(
        {"ticker": [config.PRIMARY] * len(closes), "trade_date": [pd.Timestamp(d) for d in closes]}
    )
    vals = [anomaly + (-2.0, 0.0, 3.0)[i % 3] for i in range(len(observed))]
    obs = pd.DataFrame({"date": list(observed), "anomaly_c": vals})
    return backtest.Inputs(None, prices, obs)


def test_the_split_is_the_middle_session_with_both_a_close_and_an_index():
    assert train.split_as_of(history(SPLIT_DAYS, SPLIT_DAYS)) == SPLIT_AT
    # A close with no index that day, or an index with no close, does not count.
    extra = [date(2008, 1, 8), date(2008, 1, 9)]
    assert train.split_as_of(history(SPLIT_DAYS + extra, SPLIT_DAYS)) == SPLIT_AT
    assert train.split_as_of(history(SPLIT_DAYS, SPLIT_DAYS + extra)) == SPLIT_AT
    assert train.split_as_of(history(SPLIT_DAYS + extra, SPLIT_DAYS + extra)) == datetime(
        2008, 1, 7, tzinfo=UTC
    )


def test_tags_are_canonical_json_at_the_split():
    t = train.tags(ThresholdModel(0.5, 0.1), SPLIT_AT)
    assert t == {
        "params": '{"coef":0.5,"kind":"threshold","threshold":0.1}',
        "train_as_of": "2008-01-04T00:00:00Z",
        "fit": "threshold_wf v1",
    }


def test_a_fresh_registry_registers_checks_and_sets_the_alias(fitted):
    inp, m = fitted
    reg = Reg()
    assert (
        train.train(inp, cal([date(2026, 11, 9)]), reg, f"workspace.t1_signals.{train.MODEL}")
        == "1"
    )
    assert reg.registered == [train.tags(m, SPLIT_AT)] and reg.aliased == ["1"]


def test_an_equal_champion_is_left_alone(fitted):
    inp, m = fitted
    reg = Reg(champion={**train.tags(m, SPLIT_AT), "mlflow_run_id": "x"})
    assert train.train(inp, cal([date(2026, 11, 9)]), reg, "n") == "unchanged"
    assert reg.registered == [] and reg.aliased == []


def test_a_pyfunc_that_disagrees_with_its_tags_gets_no_alias(fitted):
    inp, _ = fitted
    reg = Reg(disagree=True)
    with pytest.raises(train.TrainRefused):
        train.train(inp, cal([date(2026, 11, 9)]), reg, "n")
    assert reg.aliased == []


DAYS = [date(2026, 11, 5), date(2026, 11, 6), date(2026, 11, 9)]
AS_OF = datetime(2026, 11, 10, tzinfo=UTC)


def closes_to(day):
    return pd.DataFrame({"ticker": [config.PRIMARY], "trade_date": [pd.Timestamp(day)]})


def test_closes_short_of_the_instant_refuse_the_fit():
    with pytest.raises(train.TrainRefused, match="needs 2026-11-06"):
        train.require_complete(closes_to("2026-11-05"), cal(DAYS), AS_OF)


def test_the_label_lag_sets_the_last_session_needed():
    train.require_complete(closes_to("2026-11-06"), cal(DAYS), AS_OF)
    with pytest.raises(train.TrainRefused):
        train.require_complete(closes_to("2026-11-06"), cal(DAYS), AS_OF + timedelta(days=2))


def test_the_pyfunc_applies_the_same_rule():
    py = train.Pyfunc(0.5, 0.1)
    x = pd.DataFrame({"forecast_anomaly_c": [-3.0, 0.0, 3.0]})
    assert py.predict(None, x) == train.actions(ThresholdModel(0.5, 0.1), [-3.0, 0.0, 3.0])
