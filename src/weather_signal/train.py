"""The `train` job: the champion fit on the first half of the history, registered with `@champion`.

The split comes from the data: `split_as_of` is the midpoint of the primary's sessions that have both
a close and an observed index, so the second half stays for evaluation. Copies over the same inputs
register the same params; a champion whose compared tags already equal the fit's is left alone.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Protocol

from mlflow.pyfunc import PythonModel

from weather_signal import backtest_fit, config, signal_backtest
from weather_signal.calendar import Calendar
from weather_signal.calendar import load as load_calendar
from weather_signal.model import FORECAST_FEATURE, SignalInput, ThresholdModel, from_params

log = logging.getLogger(__name__)
# Any instant: the threshold rule's action does not depend on when it is asked.
PROBE_AT = datetime(2026, 1, 1, tzinfo=UTC)
LABEL_LAG = timedelta(hours=24)
MODEL = config.MODEL_NAME
FIT = f"{backtest_fit.NAME} v{backtest_fit.VERSION}"
COMPARED = ("params", "train_as_of", "fit")


class TrainRefused(RuntimeError):
    """The inputs cannot give the fit its training half; nothing is registered."""


class Registry(Protocol):
    def champion_tags(self, name: str) -> Mapping[str, str] | None: ...
    def register(self, name: str, model: ThresholdModel, tags: Mapping[str, str]) -> str: ...
    def predict(self, name: str, version: str, values: Sequence[float]) -> list[str]: ...
    def set_alias(self, name: str, version: str) -> None: ...


def as_of_tag(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def tags(m: ThresholdModel, as_of: datetime) -> dict[str, str]:
    params = {"kind": "threshold", "coef": m.coef, "threshold": m.threshold}
    return {
        "params": json.dumps(params, sort_keys=True, separators=(",", ":")),
        "train_as_of": as_of_tag(as_of),
        "fit": FIT,
    }


def require_complete(prices: Any, cal: Calendar, as_of: datetime) -> None:
    """The last session closed a label lag before `as_of` must have its close."""
    want = cal.latest_closed_before(as_of - LABEL_LAG)
    days = prices.loc[prices["ticker"] == config.PRIMARY, "trade_date"]
    have = max((d.date() if hasattr(d, "date") else d for d in days), default=None)
    if have is None or have < want:
        raise TrainRefused(
            f"{config.PRIMARY} closes end at {have}; the fit at {as_of_tag(as_of)} needs {want}"
        )


def both(inp: signal_backtest.Inputs) -> list[date]:
    """The primary's sessions with a close and an observed index that day."""
    px = inp.prices.loc[inp.prices["ticker"] == config.PRIMARY, "trade_date"]
    wx = inp.observed["date"]  # an index row, normal or not: the split `index.normals` uses
    return sorted({_day(d) for d in px} & {_day(d) for d in wx})


def _day(d: Any) -> date:
    return d.date() if isinstance(d, datetime) or hasattr(d, "to_pydatetime") else d


def split_as_of(inp: signal_backtest.Inputs) -> datetime:
    """Midnight UTC of the middle session: training sees labels known before it, evaluation after."""
    days = both(inp)
    if len(days) < 2:
        raise TrainRefused(f"{len(days)} sessions have both a close and an index; a split needs 2")
    return datetime.combine(days[len(days) // 2], time(0), UTC)


def fit(inp: signal_backtest.Inputs, cal: Calendar, as_of: datetime) -> ThresholdModel:
    require_complete(inp.prices, cal, as_of)
    days = signal_backtest.sessions(inp.prices, as_of)
    return backtest_fit.fit(signal_backtest.examples(days, inp, cal), as_of)


def actions(m: ThresholdModel, values: Sequence[float]) -> list[str]:
    t = PROBE_AT
    return [m.decide(SignalInput(t, t.date(), 0, {FORECAST_FEATURE: v}, t)).action for v in values]


def train(inp: signal_backtest.Inputs, cal: Calendar, reg: Registry, name: str) -> str:
    """'unchanged' when the champion's compared tags equal the fit's, else the new version."""
    as_of = split_as_of(inp)
    days = both(inp)
    log.info(
        "split: %d sessions %s to %s; training before %s, evaluation from it",
        len(days), days[0], days[-1], as_of_tag(as_of),
    )  # fmt: skip
    m = fit(inp, cal, as_of)
    want = tags(m, as_of)
    have = reg.champion_tags(name) or {}
    if all(have.get(k) == want[k] for k in COMPARED):
        return "unchanged"
    version = reg.register(name, m, want)
    built = from_params(json.loads(want["params"]), name, version)
    if not isinstance(built, ThresholdModel):
        raise TrainRefused(f"version {version}'s params build no threshold model; no alias set")
    values = [float(v) for v in inp.observed["anomaly_c"].dropna()] or [-3.0, 0.0, 3.0]
    if reg.predict(name, version, values) != actions(built, values):
        raise TrainRefused(
            f"version {version}: the logged model and its tags disagree; no alias set"
        )
    reg.set_alias(name, version)
    return version


class MlflowRegistry:
    """Unity Catalog through MLflow, from the job's own workspace identity."""

    def __init__(self, experiment: str) -> None:
        import mlflow

        mlflow.set_tracking_uri("databricks")
        mlflow.set_registry_uri("databricks-uc")
        self.mlflow, self.client, self.experiment = mlflow, mlflow.MlflowClient(), experiment

    def champion_tags(self, name: str) -> Mapping[str, str] | None:
        try:
            return dict(self.client.get_model_version_by_alias(name, "champion").tags)
        except Exception as err:
            if getattr(err, "error_code", None) == "RESOURCE_DOES_NOT_EXIST":
                return None
            raise

    def register(self, name: str, model: ThresholdModel, tags: Mapping[str, str]) -> str:
        import pandas as pd
        from mlflow.models import infer_signature

        x = pd.DataFrame({FORECAST_FEATURE: [-3.0, 0.0, 3.0]})
        py = Pyfunc(model.coef, model.threshold)
        self.mlflow.set_experiment(self.experiment)
        with self.mlflow.start_run() as run:
            self.mlflow.log_params({"coef": model.coef, "threshold": model.threshold, "fit": FIT})
            info = self.mlflow.pyfunc.log_model(
                artifact_path="model",
                python_model=py,
                signature=infer_signature(x, pd.DataFrame({"action": py.predict(None, x)})),
            )
        noted = {"mlflow_run_id": run.info.run_id, "trained_at": as_of_tag(datetime.now(UTC))}
        mv = self.mlflow.register_model(info.model_uri, name, tags={**tags, **noted})
        return str(mv.version)

    def predict(self, name: str, version: str, values: Sequence[float]) -> list[str]:
        import pandas as pd

        m = self.mlflow.pyfunc.load_model(f"models:/{name}/{version}")
        return [str(a) for a in m.predict(pd.DataFrame({FORECAST_FEATURE: list(values)}))]

    def set_alias(self, name: str, version: str) -> None:
        self.client.set_registered_model_alias(name, "champion", version)


class Pyfunc(PythonModel):
    """The registered artifact: the same threshold rule over the forecast anomaly column."""

    def __init__(self, coef: float, threshold: float) -> None:
        self.coef, self.threshold = coef, threshold

    def predict(self, context: Any, model_input: Any, params: Any = None) -> list[str]:
        m = ThresholdModel(self.coef, self.threshold)
        return actions(m, [float(v) for v in model_input[FORECAST_FEATURE]])


def main(argv: Sequence[str] | None = None) -> int:
    from weather_signal.jobs import backtest_inputs, spark_session

    ap = argparse.ArgumentParser(prog="weather-signal-train")
    ap.add_argument("--catalog", default="workspace")
    ap.add_argument("--schema-prefix", default="")
    ap.add_argument("--profile", help="Databricks Connect profile, from the Mac")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    n = config.Names(a.catalog, a.schema_prefix)
    reg = MlflowRegistry(f"/Shared/weather-signal-{a.schema_prefix}train")
    inp = backtest_inputs(spark_session(a.profile), n)
    out = train(inp, load_calendar(), reg, n.table("signals", MODEL))
    log.info("train %s: %s", n.table("signals", MODEL), out)
    return 0
