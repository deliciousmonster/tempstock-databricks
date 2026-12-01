"""The run's own MLflow span, whose id every row carries; any MLflow failure costs the trace, never the rows.

Start and end each run in a thread joined with a bound, so a slow tracking server can't hold the hour.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

# The bundle's agent experiment carries this tag with `<schema prefix>agent` (resources/experiments.yml).
EXPERIMENT_TAG = "weather_signal_experiment"
JOIN_S = 20.0


def experiment_tag(prefix: str) -> str:
    return f"{prefix}agent"


def find_experiment(mlflow: Any, value: str) -> str:
    """The id of the one experiment tagged `value`; never makes one, so a miss costs the trace."""
    found = mlflow.search_experiments(filter_string=f"tags.{EXPERIMENT_TAG} = '{value}'")
    if len(found) != 1:
        raise LookupError(f"{len(found)} experiments tagged {EXPERIMENT_TAG}={value}")
    return str(found[0].experiment_id)


def tracking_uri(profile: str) -> str:
    if not profile:
        raise ValueError(
            "a profile is required; bare `databricks` would sign as the default profile"
        )
    return f"databricks://{profile}"


def bounded(fn: Callable[[], Any], seconds: float, name: str) -> Any:
    """`fn()` in a daemon thread; its result, or `TimeoutError` once `seconds` pass."""
    box: dict[str, Any] = {}

    def run() -> None:
        try:
            box["ok"] = fn()
        except Exception as err:  # noqa: BLE001 - handed to the caller, never raised in the thread
            box["err"] = err

    t = threading.Thread(target=run, name=name, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        raise TimeoutError(f"{name} still running after {seconds:.0f} s")
    if "err" in box:
        raise box["err"]
    return box.get("ok")


class Tracer:
    def __init__(
        self,
        uri: str,
        *,
        prefix: str = "",
        experiment: str | None = None,
        join_s: float = JOIN_S,
    ):
        """`experiment` names one directly, as a local store's seam does; else the tag finds it."""
        self.uri = uri
        self.tag = experiment_tag(prefix)
        self.experiment = experiment
        self.join_s = join_s
        self.span: Any = None

    def start(self, run_id: str, attributes: dict[str, str]) -> str:
        """The span's trace id, or `untraced:<run_id>` when MLflow fails or overruns."""
        try:
            self.span = bounded(lambda: self._start(attributes), self.join_s, "mlflow-start")
            return str(self.span.trace_id)
        except Exception as err:  # noqa: BLE001 - tracing is optional by design
            log.warning("tracing off for this run: %s", type(err).__name__)
            return f"untraced:{run_id}"

    def _start(self, attributes: dict[str, str]) -> Any:
        import mlflow

        mlflow.set_tracking_uri(self.uri)
        if self.experiment is not None:
            mlflow.set_experiment(self.experiment)
        else:
            mlflow.set_experiment(experiment_id=find_experiment(mlflow, self.tag))
        try:
            mlflow.anthropic.autolog(silent=True)
        except Exception as err:  # noqa: BLE001 - autolog is a bonus; the span is the record
            log.info("autolog unavailable: %s", type(err).__name__)
        return mlflow.start_span_no_context("hourly_run", attributes=attributes)

    def finish(self, attributes: dict[str, str], outputs: dict[str, Any]) -> None:
        if self.span is None:
            return
        span = self.span

        def end() -> None:
            import mlflow

            span.set_attributes(attributes)
            span.set_outputs(outputs)
            span.end()
            mlflow.flush_trace_async_logging()  # os._exit would drop the queue

        try:
            bounded(end, self.join_s, "mlflow-upload")
        except Exception as err:  # noqa: BLE001 - the rows already carry the span's id
            log.warning("trace upload failed: %s", type(err).__name__)
