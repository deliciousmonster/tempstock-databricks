"""A live signal row with a NaN price keeps its forecast anomaly readable by the views (2026-11-19
dev: the Outlook read "no normal" on every stale_prices hold)."""

from __future__ import annotations

import json
import math
from datetime import date

from tests.conftest import utc
from tests.spark.test_ui_views import _base, _rows, world  # noqa: F401
from weather_signal import score
from weather_signal.features import Features
from weather_signal.model import AlwaysHold, Signal

AS_OF = utc(2026, 11, 19, 6, 30)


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
