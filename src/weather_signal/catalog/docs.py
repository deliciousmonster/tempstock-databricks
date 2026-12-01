"""Comments and Unity Catalog tags for every table, view, function and column the project writes.

The pipeline takes its table and column comments from here; `setup` applies the rest and the tags.
Tiers follow the schemas (docs/design.md): raw is bronze, daily silver, signals and app gold, and
ops is platform, outside the medallion.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from weather_signal.catalog.glossary import COLUMNS
from weather_signal.config import Names

# The `project` tag, as databricks.yml's presets put it on every job and the pipeline.
PROJECT = "TempStock"
TIERS = {"raw": "bronze", "daily": "silver", "signals": "gold", "app": "gold", "ops": "platform"}
# The crew role that owns each schema's code (crew/roles/); a table may name another.
SCHEMA_OWNERS = {
    "raw": "data-engineer",
    "daily": "data-engineer",
    "signals": "quant-analyst",
    "app": "app-engineer",
    "ops": "agent-engineer",
}
TIER_TAG, PROJECT_TAG, OWNER_TAG = "medallion_tier", "project", "owner_role"


@dataclass(frozen=True)
class Doc:
    comment: str
    owner: str | None = None  # the schema's owner role when None
    columns: Mapping[str, str] = field(default_factory=dict)


_INTRADAY = "Display only: no model input reads it."
_BT_RET = "WMT return from close t+1 to close t+2 after target_date."

_CALLS = {
    "signal_confidence": "The signal's confidence.",
    "forecast_anomaly_c": "Forecast anomaly the signal used, degrees C.",
    "forecast_known_at": "known_at of that forecast (UTC).",
    "last_close": "Latest WMT close known at as_of, USD.",
    "ret_5d": "WMT five-session return known at as_of.",
    "agent_action": "The agent's action; null when no agent call.",
    "shown_action": "What the UI shows: the agent's action, never the signal's.",
    "audit_problem": "Audit problems for the key, comma-separated.",
    "run_outcome": "Outcome of the agent run for the as_of.",
    "source": "agent, or signal_only when no agent call exists.",
}

TABLES: dict[tuple[str, str], Doc] = {
    # raw, written by the pipeline from the raw volume
    ("raw", "raw_envelopes"): Doc(
        "One row per landed API response: request, status and body, hash-checked; streamed "
        "from the raw volume, appended by each pipeline update.",
        columns={
            "request": "Endpoint and parameters, credentials stripped.",
            "host": "Host that answered.",
            "http_status": "HTTP status; rows other than 200 are dropped.",
            "ratelimit_cost": "Rate-limit cost the source reported, when it did.",
            "body_sha256": "sha256 of body_text recorded at landing.",
            "body_text": "Response body as fetched.",
            "sha_ok": "body_text still hashes to body_sha256.",
            "body": "body_text parsed as VARIANT.",
            "source": "Data source: open-meteo-era5, open-meteo-previous-runs, alphavantage, yahoo.",
        },
    ),
    # daily, written by the pipeline
    ("daily", "metros"): Doc(
        "The 50 most populous US metros and their index weights, from the seed in the wheel; "
        "checked on each update (50 rows, weights sum to 1, continental).",
        columns={
            "cbsa_name": "Metro name (Census).",
            "pop_2025": "2025 population estimate.",
            "weight": "Share of the 50 metros' population; the index weight.",
            "point_place": "Place whose coordinates stand for the metro.",
            "state": "State of point_place.",
            "latitude": "Latitude of point_place, degrees.",
            "longitude": "Longitude of point_place, degrees.",
            "n": "Metros in the seed (check).",
            "w": "Sum of weights (check).",
            "lat_ok": "Latitude in 24 to 50 (check).",
            "lon_ok": "Longitude in -125 to -66 (check).",
        },
    ),
    ("daily", "sessions"): Doc(
        "XNYS trading sessions from 1990, with open and close in UTC; from the seed in the wheel.",
        columns={
            "session_date": "Trading session.",
            "open_utc": "Session open (UTC).",
            "end_date": "Last date the seed calendar covers.",
        },
    ),
    ("daily", "forecast_hourly"): Doc(
        "One row per metro, valid hour and lead: the first sighting of each Open-Meteo Previous "
        "Runs value, landed once known_at (valid time - lead + P hours) has passed. Hourly.",
        columns={
            "lead0_c": "Same hour's lead-0 temperature in the same response, degrees C.",
            "seq": "Negated fetch time: AUTO CDC keeps the first sighting.",
        },
    ),
    ("daily", "forecast_fill_check"): Doc(
        "Per landed file, metro and lead, the longest run of hours equal to lead 0; the "
        "lead_not_filled expectation counts runs of 6 or more.",
        columns={"max_run": "Longest run of consecutive hours equal to lead 0."},
    ),
    ("daily", "forecast_fill_quarantine"): Doc(
        "Forecast hours in a run of 6 or more equal to lead 0, quarantined for that metro alone.",
        columns={
            "run": "Length of the run the hour sits in.",
            "reason": "Quarantine reason code.",
        },
    ),
    ("daily", "forecast_fill_summary"): Doc(
        "Quarantined hours per landed file and lead, with the metros they touch; "
        "fill_one_metro counts files touching more than one.",
        columns={
            "n_metros": "Metros quarantined in the file at this lead.",
            "hours": "Hours quarantined.",
        },
    ),
    ("daily", "forecast_quarantined_days"): Doc(
        "Metro, day and lead cells that lost an hour to the fill quarantine."
    ),
    ("daily", "forecast_daily"): Doc(
        "Daily mean forecast per metro, UTC day and lead, quarantined hours dropped.",
        columns={"temp_c": "Mean of the day's hourly forecasts, degrees C."},
    ),
    ("daily", "era5_first_seen"): Doc(
        "Per day, when ERA5 first held every metro's mean, max and min: the fetch, or date + "
        "8 days for a backfill chunk.",
    ),
    ("daily", "weather_observed_daily"): Doc(
        "Observed daily temperatures per metro from ERA5 (Open-Meteo archive), 1961 on; "
        "the latest fetch of each day wins.",
    ),
    ("daily", "prices_raw"): Doc(
        "Every daily bar parsed from Alpha Vantage and Yahoo responses, as fetched.",
        columns={"source": "alphavantage or yahoo."},
    ),
    ("daily", "prices_daily"): Doc(
        "One close per ticker and session: the first seen, known_at bounded by the session "
        "close; split, calendar and known_at guards fail the update.",
        columns={
            "revisions": "Extra distinct closes the primary source reported for the bar.",
            "disagreements": "Sources whose first close differs from the primary's.",
        },
    ),
    ("daily", "prices_intraday"): Doc(
        f"WMT 60-minute bars from Yahoo for the last 5 sessions. {_INTRADAY}",
        columns={
            "bar_start": "Bar start (UTC).",
            "final": "The bar had closed when fetched.",
            "source": "yahoo.",
        },
    ),
    # signals: pipeline
    ("signals", "temp_index_daily"): Doc(
        "Observed index per day: population-weighted mean of the metros' ERA5 t_mean."
    ),
    ("signals", "normals"): Doc(
        "Index normal per calendar day (month, day): the 1961-1990 mean, null unless all 30 "
        "years contribute; Feb 29 is the mean of Feb 28 and Mar 1.",
        columns={
            "month": "Calendar month.",
            "day": "Day of month.",
            "n_years": "Distinct years averaged.",
            "period": "Years the normal covers.",
        },
    ),
    ("signals", "forecast_index"): Doc(
        "Forecast index per target date and lead, against its normal; kept when present metros "
        "carry at least 0.97 of the weight.",
        columns={
            "w_share": "Population weight of the metros present.",
            "n_quarantined": "Metros dropped by the fill quarantine.",
            "quarantined": "The quarantine alone put the cell under the weight floor; no value.",
        },
    ),
    # signals: job-owned (setup creates them)
    ("signals", "signal"): Doc(
        "The model's call per as_of and target date, written hourly by the score job; "
        "append-only and guarded.",
        owner="agent-engineer",
    ),
    ("signals", "signal_backtest"): Doc(
        "Walk-forward backtest rows per run id, written by the backtest job; a rerun replaces "
        "its own run id. Never read live.",
        columns={"ret": _BT_RET},
    ),
    ("signals", "recommendations"): Doc(
        "The agent's call per as_of and target date: the signal's action or hold, with a "
        "rationale; written hourly at :40, append-only and guarded.",
        owner="agent-engineer",
        columns={"action": "The agent's action: signal_action or hold."},
    ),
    ("signals", "recommendations_eval"): Doc(
        "Recommendations written by an eval run (--eval-run), keyed by eval_run_id; never shown.",
        owner="agent-engineer",
        columns={"eval_run_id": "Eval run that wrote the row."},
    ),
    ("signals", "agent_runs"): Doc(
        "One row per hourly agent run: outcome, route, cost and timing.",
        owner="agent-engineer",
        columns={
            "fallback_reason": "Why the route fell back to direct.",
            "databricks_service": "Gateway relay the run called.",
            "api_error_status": "HTTP status of an API error.",
            "refusal": "Refusal text, when the model refused.",
            "error": "Error text, when the run failed.",
            "writer": "Principal the rows were written as.",
            "rows_written": "Recommendations rows merged.",
            "downgrades": "Calls the agent turned to hold.",
            "hook_denials": "Tool calls the hook refused.",
            "backend": "LLM backend (plan or api).",
            "cli_version": "Claude CLI version.",
            "api_provider": "API provider.",
            "subscription": "Subscription the plan backend used.",
            "sdk_version": "Claude Agent SDK version.",
            "duration_ms": "Run duration, ms.",
            "duration_api_ms": "Time in API calls, ms.",
            "num_turns": "Agent turns.",
            "cost_usd_equiv": "API-equivalent cost, USD.",
            "prompt_sha": "sha256 of the system prompt.",
        },
    ),
    ("signals", "v_guard_hold"): Doc(
        "One row: whether the guard holds the hour, and the as_of every guarded table verified.",
        owner="agent-engineer",
        columns={"tables": "Guarded tables with a state row."},
    ),
    ("signals", "v_recommendation_audit"): Doc(
        "Recommendations that disagree with their signal or repeat; empty when all is well.",
        owner="agent-engineer",
        columns={
            "scored_action": "The signal table's action for the same key.",
            "copies": "Rows with the same as_of and target_date.",
            "problem": "no_signal, signal_mismatch or flip.",
        },
    ),
    # app: the v_ui_* views
    ("app", "v_ui_calls"): Doc(
        "Every call: the signal joined to the agent's recommendation, audit problem and run outcome.",
        columns=_CALLS,
    ),
    ("app", "v_ui_outlook"): Doc(
        "v_ui_calls for the newest as_of: one row per target date.", columns=_CALLS
    ),
    ("app", "v_ui_status"): Doc(
        "One row: newest signal and agent as_of, guard inputs, last run, and the newest "
        "backtest's champion gate.",
        columns={
            "latest_signal_as_of": "Newest as_of in signals.signal.",
            "latest_agent_as_of": "Newest as_of in signals.recommendations.",
            "guarded_tables": "Guarded tables with a state row.",
            "audit_problems": "Rows in v_recommendation_audit.",
            "last_run_outcome": "Newest agent run's outcome.",
            "last_run_route": "Newest agent run's route.",
            "last_run_finished_at": "Newest agent run's end (UTC).",
            "read_at": "When the view was read (UTC).",
            "gate_run_id": "Backtest run the gate figures come from.",
        },
    ),
    ("app", "v_ui_index"): Doc(
        "Per day, the observed index, its normal and anomaly beside the WMT close and return.",
    ),
    ("app", "v_ui_agent_runs"): Doc(
        "Agent runs with their duration.", columns={"duration_s": "Run duration, seconds."}
    ),
    ("app", "v_ui_sources"): Doc(
        "Source health: last fetch per source, freshness per dataset, the last pipeline update "
        "and its expectations, and the fill shape.",
        columns={
            "kind": "source, fresh, update, expectations or fill_shape.",
            "layer": "Schema layer the row describes.",
            "name": "Source, dataset or update name.",
            "at": "Last fetch, newest known_at or update time (UTC).",
            "n": "Count: envelopes in 24 h, rows checked, or quarantined cells.",
            "n_bad": "Count: bad envelopes kept, violations, or metros quarantined.",
            "state": "Pipeline update state.",
        },
    ),
    ("app", "v_ui_backtest"): Doc(
        "The newest backtest run's rows with each session's close and that year's fit; the App's "
        "backtest page alone reads it.",
        columns={
            "anomaly_c": "Forecast anomaly the row used, degrees C.",
            "observed_date": "Day of the observed anomaly used.",
            "model_coef": "The year's refit sign, +1 or -1.",
            "model_threshold_c": "The year's refit threshold, degrees C.",
            "ret": _BT_RET,
        },
    ),
    ("app", "v_ui_intraday"): Doc(
        f"WMT hourly bars of the last 5 sessions with the session close. {_INTRADAY}",
        columns={
            "bar_start": "Bar start (UTC).",
            "session_date": "Session of the bar.",
            "session_close": "That session's close (UTC).",
            "final": "The bar had closed when fetched.",
        },
    ),
    # ops
    ("ops", "pipeline_events"): Doc(
        "The pipeline's event log: updates, flow progress and expectation results.",
        owner="data-engineer",
        columns={
            "id": "Event id.",
            "sequence": "Event ordering.",
            "origin": "Pipeline, update and flow the event came from.",
            "timestamp": "Event time (UTC).",
            "message": "Event message.",
            "level": "INFO, WARN, ERROR or METRICS.",
            "maturity_level": "STABLE, EVOLVING or DEPRECATED.",
            "error": "Error, when the event records one.",
            "details": "Event details, JSON.",
            "event_type": "Event type.",
        },
    ),
    ("ops", "guard_state"): Doc(
        "One row per guarded table: the version checked last, incident and verification state.",
        columns={
            "checked_version": "Last Delta version the guard judged.",
            "pre_verified_as_of": "Latest as_of verified before a score.",
            "last_notified_at": "When the owner was last notified (UTC).",
            "updated_by": "Principal that wrote the row.",
        },
    ),
    ("ops", "guard_acts"): Doc(
        "Guard acts: planned schema commits written before they run, then matched to history.",
        columns={
            "act_id": "Act id.",
            "read_version": "Table version read before the act; -1 for a create.",
            "user_name": "Principal that ran the act.",
            "planned": "Planned commits, JSON.",
            "status": "pending, complete or unmatched.",
            "observed": "Versions the act's commits landed as, JSON.",
        },
    ),
    ("ops", "guard_incidents"): Doc(
        "Incidents the guard opened: the bad commits and the row diff since the last good version.",
        columns={
            "kind": "Incident kind.",
            "commits": "The bad commits, JSON.",
            "removed_since_good": "Rows removed since the good version, JSON.",
            "added_since_good": "Rows added since the good version, JSON.",
            "table_changes": "Change data feed rows, JSON.",
            "dropped": "Rows of a dropped table, JSON.",
            "recorded_at": "When the incident was recorded (UTC).",
        },
    ),
    ("ops", "fill_alerts"): Doc(
        "Landed files the check task already reported as filled, so each mails once.",
        owner="quant-analyst",
        columns={
            "path": "Landed raw file reported.",
            "alerted_at": "When it was reported (UTC).",
        },
    ),
}

SCHEMAS = tuple(TIERS)
VIEW_KINDS = {k for k in TABLES if k[1].startswith("v_")}
# What the pipeline publishes; tests tie it to pipeline.py.
PIPELINE = frozenset(
    {("raw", "raw_envelopes"), ("signals", "temp_index_daily"), ("signals", "normals")}
    | {("signals", "forecast_index")}
    | {
        ("daily", t)
        for t in (
            "metros",
            "sessions",
            "forecast_hourly",
            "forecast_fill_check",
            "forecast_fill_quarantine",
            "forecast_fill_summary",
            "forecast_quarantined_days",
            "forecast_daily",
            "era5_first_seen",
            "weather_observed_daily",
            "prices_raw",
            "prices_daily",
            "prices_intraday",
        )  # fmt: skip
    }
)


def comment(schema: str, table: str) -> str:
    return TABLES[(schema, table)].comment


def column_comment(schema: str, table: str, column: str) -> str | None:
    own = TABLES[(schema, table)].columns
    return own.get(column, COLUMNS.get(column))


def column_comments(schema: str, table: str, columns: list[str]) -> dict[str, str]:
    out = {c: column_comment(schema, table, c) for c in columns}
    return {c: v for c, v in out.items() if v}


def tags(schema: str, table: str | None = None) -> dict[str, str]:
    owner = SCHEMA_OWNERS[schema]
    if table is not None:
        owner = TABLES[(schema, table)].owner or owner
    return {TIER_TAG: TIERS[schema], PROJECT_TAG: PROJECT, OWNER_TAG: owner}


def lit(text: str) -> str:
    """A SQL string literal."""
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _tag_list(t: dict[str, str]) -> str:
    return ", ".join(f"{lit(k)} = {lit(v)}" for k, v in t.items())


def schema_tags_sql(n: Names, schema: str) -> str:
    return f"ALTER SCHEMA {n.schema(schema)} SET TAGS ({_tag_list(tags(schema))})"


def table_tags_sql(n: Names, schema: str, table: str) -> str:
    kind = "VIEW" if (schema, table) in VIEW_KINDS else "TABLE"
    return f"ALTER {kind} {n.table(schema, table)} SET TAGS ({_tag_list(tags(schema, table))})"


def column_comment_sql(
    n: Names, schema: str, table: str, have: Mapping[str, str | None]
) -> list[str]:
    """COMMENT ON COLUMN where `have` differs from `docs`, for a view or a pipeline table.

    Neither is guarded. A pipeline table drops the column metadata a dataset carries (dev, 12-01).
    """
    name = n.table(schema, table)
    want = column_comments(schema, table, list(have))
    return [f"COMMENT ON COLUMN {name}.`{c}` IS {lit(v)}" for c, v in want.items() if have[c] != v]


def tables_in(schema: str) -> list[str]:
    return [t for s, t in TABLES if s == schema]
