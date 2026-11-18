"""The train job: one fit at TRAIN_AS_OF, an equal champion left alone, the alias set last."""

import json
from datetime import UTC, date, datetime, timedelta

import pandas as pd
import pytest

from weather_signal import signal_backtest, train
from weather_signal.calendar import Calendar, Session
from weather_signal.model import ThresholdModel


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
    monkeypatch.setattr(train, "fit", lambda inp, c, as_of=train.TRAIN_AS_OF: m)
    inp = signal_backtest.Inputs(None, None, pd.DataFrame({"anomaly_c": [-2.0, 0.0, 3.0]}))
    return inp, m


def test_tags_are_canonical_json_at_the_fixed_instant():
    t = train.tags(ThresholdModel(0.5, 0.1))
    assert t == {
        "params": '{"coef":0.5,"kind":"threshold","threshold":0.1}',
        "train_as_of": "2026-11-10T00:00:00Z",
        "fit": "threshold_wf v1",
    }


def test_a_fresh_registry_registers_checks_and_sets_the_alias(fitted):
    inp, m = fitted
    reg = Reg()
    assert train.train(inp, cal([date(2026, 11, 9)]), reg, "workspace.t1_gold.cdw_signal") == "1"
    assert reg.registered == [train.tags(m)] and reg.aliased == ["1"]


def test_an_equal_champion_is_left_alone(fitted):
    inp, m = fitted
    reg = Reg(champion={**train.tags(m), "mlflow_run_id": "x"})
    assert train.train(inp, cal([date(2026, 11, 9)]), reg, "n") == "unchanged"
    assert reg.registered == [] and reg.aliased == []


def test_a_pyfunc_that_disagrees_with_its_tags_gets_no_alias(fitted):
    inp, _ = fitted
    reg = Reg(disagree=True)
    with pytest.raises(train.TrainRefused):
        train.train(inp, cal([date(2026, 11, 9)]), reg, "n")
    assert reg.aliased == []


def test_closes_short_of_the_instant_refuse_the_fit():
    days = [date(2026, 11, 5), date(2026, 11, 6), date(2026, 11, 9)]
    prices = pd.DataFrame({"ticker": ["CDW"], "trade_date": [pd.Timestamp("2026-11-05")]})
    with pytest.raises(train.TrainRefused, match="needs 2026-11-06"):
        train.require_complete(prices, cal(days))


def test_the_label_lag_sets_the_last_session_needed():
    days = [date(2026, 11, 5), date(2026, 11, 6), date(2026, 11, 9)]
    prices = pd.DataFrame({"ticker": ["CDW"], "trade_date": [pd.Timestamp("2026-11-06")]})
    train.require_complete(prices, cal(days), train.TRAIN_AS_OF)
    with pytest.raises(train.TrainRefused):
        train.require_complete(prices, cal(days), train.TRAIN_AS_OF + timedelta(days=2))


def test_the_pyfunc_applies_the_same_rule():
    py = train.Pyfunc(0.5, 0.1)
    x = pd.DataFrame({"forecast_anomaly_c": [-3.0, 0.0, 3.0]})
    assert py.predict(None, x) == train.actions(ThresholdModel(0.5, 0.1), [-3.0, 0.0, 3.0])
