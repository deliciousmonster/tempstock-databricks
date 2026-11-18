"""The `train` job: the champion fit at one fixed instant, registered in Unity Catalog with `@champion`.

The fit is `backtest_fit.fit` over every session whose label was known at `TRAIN_AS_OF`, so dev and
every copy register the same params. A champion whose compared tags already equal the fit's is left
alone.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from mlflow.pyfunc import PythonModel

from weather_signal import backtest_fit, config, signal_backtest
from weather_signal.calendar import Calendar
from weather_signal.calendar import load as load_calendar
from weather_signal.model import FORECAST_FEATURE, SignalInput, ThresholdModel, from_params

log = logging.getLogger(__name__)
# Provisional until the WMT backtest on the fresh set picks it; outside a leap year's Mar 1 to Dec 31.
TRAIN_AS_OF = datetime(2026, 11, 10, 0, 0, tzinfo=UTC)
LABEL_LAG = timedelta(hours=24)
MODEL = "cdw_signal"
FIT = f"{backtest_fit.NAME} v{backtest_fit.VERSION}"
COMPARED = ("params", "train_as_of", "fit")
PRIMARY = config.TICKERS[0]


class TrainRefused(RuntimeError):
    """The inputs cannot give the fit `TRAIN_AS_OF` names; nothing is registered."""


class Registry(Protocol):
    def champion_tags(self, name: str) -> Mapping[str, str] | None: ...
    def register(self, name: str, model: ThresholdModel, tags: Mapping[str, str]) -> str: ...
    def predict(self, name: str, version: str, values: Sequence[float]) -> list[str]: ...
    def set_alias(self, name: str, version: str) -> None: ...


def as_of_tag(t: datetime = TRAIN_AS_OF) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def tags(m: ThresholdModel, as_of: datetime = TRAIN_AS_OF) -> dict[str, str]:
    params = {"kind": "threshold", "coef": m.coef, "threshold": m.threshold}
    return {
        "params": json.dumps(params, sort_keys=True, separators=(",", ":")),
        "train_as_of": as_of_tag(as_of),
        "fit": FIT,
    }


def require_complete(prices: Any, cal: Calendar, as_of: datetime = TRAIN_AS_OF) -> None:
    """The last session closed a label lag before `as_of` must have its close."""
    want = cal.latest_closed_before(as_of - LABEL_LAG)
    days = prices.loc[prices["ticker"] == PRIMARY, "trade_date"]
    have = max((d.date() if hasattr(d, "date") else d for d in days), default=None)
    if have is None or have < want:
        raise TrainRefused(
            f"{PRIMARY} closes end at {have}; the fit at {as_of_tag(as_of)} needs {want}"
        )


def fit(
    inp: signal_backtest.Inputs, cal: Calendar, as_of: datetime = TRAIN_AS_OF
) -> ThresholdModel:
    require_complete(inp.prices, cal, as_of)
    days = signal_backtest.sessions(inp.prices, as_of)
    return backtest_fit.fit(signal_backtest.examples(days, inp, cal), as_of)


def actions(m: ThresholdModel, values: Sequence[float]) -> list[str]:
    t = TRAIN_AS_OF
    return [m.decide(SignalInput(t, t.date(), 0, {FORECAST_FEATURE: v}, t)).action for v in values]


def train(inp: signal_backtest.Inputs, cal: Calendar, reg: Registry, name: str) -> str:
    """'unchanged' when the champion's compared tags equal the fit's, else the new version."""
    m = fit(inp, cal)
    want = tags(m)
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
    out = train(inp, load_calendar(), reg, n.table("gold", MODEL))
    log.info("train %s at %s: %s", n.table("gold", MODEL), as_of_tag(), out)
    return 0
