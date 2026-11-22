#!/bin/sh
# Claude Code's headersHelper: prints the profile's short-lived OAuth header on stdout only.
databricks auth token -p "${WS_PROFILE:?set WS_PROFILE}" -o json \
  | python3 -c 'import json,sys; print(json.dumps({"Authorization": "Bearer " + json.load(sys.stdin)["access_token"]}))'
