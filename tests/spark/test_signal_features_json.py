"""A live signal row with a NaN price keeps its forecast anomaly readable by the views (2026-11-19
dev: the Outlook read "no normal" on every stale_prices hold)."""

from __future__ import annotations

import json
import math
from datetime import date

from tests.conftest import utc
from tests.spark.test_ui_views import _base, _rows, world  # noqa: F401
from weather_signal import score, setup
from weather_signal.config import Names
from weather_signal.features import Features
from weather_signal.model import AlwaysHold, Signal

AS_OF = utc(2026, 11, 19, 6, 30)
N = Names("workspace", "dev_")


def _features() -> str:
    f = Features({"forecast_anomaly_c": 2.97, "stock_ret_1d": math.nan, "xlp_ret_5d": math.inf}, 2)
    sig = Signal("hold", 0.0, 0.0, ("stale_prices",))
    return score.row(AS_OF, date(2026, 11, 19), 0, sig, AlwaysHold(), f, AS_OF)["features"]


def test_the_scorer_writes_no_bare_nan():
    f = json.loads(_features(), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    assert f["stock_ret_1d"] is None and f["xlp_ret_5d"] is None


def test_the_calls_view_reads_the_anomaly_of_a_stale_prices_hold(world):  # noqa: F811
    feats = _features().replace("'", "\\'")
    _base(
        world,
        "signals__signal",
        "SELECT TIMESTAMP'2026-11-19 06:30:00' as_of, DATE'2026-11-19' target_date, 0 horizon_days, "
        "'hold' action, 0D score, 0D confidence, array('stale_prices') reasons, 'm' model_name, "
        f"'1' model_version, '{feats}' features, CAST(NULL AS TIMESTAMP) inputs_max_known_at, "
        "'WMT' ticker",
    )
    [row] = _rows(world, "v_ui_calls")
    assert row["forecast_anomaly_c"] == 2.97


def test_agent_inputs_of_a_stale_prices_hold_carry_what_was_known_and_null_what_was_not(spark):
    """Break r1 S5, decided: the agent sees the visible forecast and last close, and a null return,
    beside the model's hold; before the strict JSON it saw nulls for all of them."""
    f = Features(
        {"forecast_anomaly_c": 2.97, "stock_ret_1d": math.nan, "stock_ret_5d": math.nan}, 2
    )
    f.extra |= {"last_close": 127.36, "last_close_date": "2026-11-17"}
    sig = Signal("hold", 0.0, 0.0, ("stale_prices",))
    row = score.row(AS_OF, date(2026, 11, 19), 0, sig, AlwaysHold(), f, AS_OF)
    spark.createDataFrame(
        [
            (
                AS_OF,
                date(2026, 11, 19),
                0,
                "hold",
                0.0,
                0.0,
                ["stale_prices"],
                "m",
                "1",
                row["features"],
                None,
            )
        ],
        "as_of TIMESTAMP, target_date DATE, horizon_days INT, action STRING, score DOUBLE, "
        "confidence DOUBLE, reasons ARRAY<STRING>, model_name STRING, model_version STRING, "
        "features STRING, inputs_max_known_at TIMESTAMP",
    ).createOrReplaceTempView("signal_rows")
    [fn] = [s for s in setup.views_and_functions(N) if ".fn_agent_inputs(" in s]
    body = fn.split(" RETURN ", 1)[1].replace(f"{N.schema('signals')}.signal s", "signal_rows s")
    got = spark.sql(body.replace("fn_agent_inputs.as_of", "s.as_of")).first().asDict()
    assert got["action"] == "hold" and got["reasons"] == ["stale_prices"]
    assert list(got.values())[8:13] == [2.97, None, 127.36, date(2026, 11, 17), None]
