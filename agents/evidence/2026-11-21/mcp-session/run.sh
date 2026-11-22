#!/bin/sh
# Renders the configs, runs one non-interactive Sonnet session, scrubs and saves the transcript.
set -eu
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../../../.." && pwd)
work=${TMPDIR:-/tmp}/ws-mcp-session; mkdir -p "$work"
export WS_PROFILE=${WS_PROFILE:-weather-signal} WS_UI_CATALOG=workspace WS_UI_SCHEMA=dev_app
host=$(databricks auth describe -p "$WS_PROFILE" -o json | python3 -c 'import json,sys; print(json.load(sys.stdin)["details"]["host"].split("//")[1].rstrip("/"))')
sed -e "s#<host>#$host#" -e "s#<repo>#$repo#g" "$here/mcp.json" > "$work/mcp.json"
py=${WS_PYTHON:-$repo/.venv/bin/python}; test -x "$py" || { echo "no python with sqlglot at $py" >&2; exit 1; }
sed -e "s#<repo>#$repo#g" -e "s#<python>#$py#" "$here/settings.json" > "$work/settings.json"
# A cwd outside the repo, so no project CLAUDE.md or memory reaches the session.
mkdir -p "$work/cwd"; cd "$work/cwd"
claude -p --model sonnet --output-format stream-json --verbose \
  --mcp-config "$work/mcp.json" --strict-mcp-config --settings "$work/settings.json" \
  --tools "" --allowedTools mcp__databricks-sql__execute_sql mcp__databricks-sql__poll_sql_result \
  --no-session-persistence < "$here/prompt.txt" > "$work/raw.jsonl"
python3 "$here/scrub.py" "$work/raw.jsonl" "$here/${WS_OUT:-transcript.jsonl}" "$host"
