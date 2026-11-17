"""Apply each mutation to the installed crewkit (or the copied tests), run the named test file, record the red tests, revert."""
import difflib, json, re, subprocess, sys
from pathlib import Path

S = Path(__file__).parent
SITE = next((S / "ctl/lib").glob("python3.*/site-packages")) / "crewkit"
RUN = S / "ctlrun"
PY = str(S / "ctl/bin/python")
A, D, L = SITE / "agent_sdk.py", SITE / "databricks_gateway.py", SITE / "llm.py"
FAKE = RUN / "tests/fakeclaude.py"
U, P, DU, DP = "tests/test_agent_sdk_unit.py", "tests/test_agent_sdk_process.py", "tests/test_databricks_gateway_unit.py", "tests/test_databricks_gateway_process.py"

M = [
    ("resolve-ignore-pin", A, '    if picked == "plan" and asked != "plan":\n        raise Refused("plan_not_pinned")\n', "", U, "test_resolve"),
    ("resolve-systemexit", A, '        raise Refused("backend_invalid")', '        raise SystemExit("CREW_LLM_BACKEND must be auto, api or plan")', U, "test_resolve_error"),
    ("pick-unshared", L, '    return _pick(asked, key_present(key_file))', '    return asked if asked != "auto" else ("api" if os.environ.get("ANTHROPIC_API_KEY") is not None else "plan")', U, "test_pick_is_shared"),
    ("check-provider-alone", A, '    reason = _plan_reason(account) if backend == "plan" else _api_reason(account)', '    reason = "ok" if backend == "plan" else _api_reason(account)', U, "test_check_plan"),
    ("check-subset", A, '    if set(account) != PLAN_KEYS:', '    if not PLAN_KEYS <= set(account):', U, "test_check_plan"),
    ("check-values-in-keys", A, '        account_keys=tuple(sorted(str(k) for k in fields)),', '        account_keys=tuple(sorted(f"{k}={v}" for k, v in fields.items())),', U, "test_check_plan"),
    ("api-claude-ai-only", A, 'API_TOKEN_SOURCES = ("claude.ai", "none")', 'API_TOKEN_SOURCES = ("claude.ai",)', U, "test_check_api"),
    ("api-accepts-subscription", A, '        return "subscription_in_api_mode" if "subscriptionType" in account else "account_shape"', '        return "ok" if "subscriptionType" in account else "account_shape"', U, "test_check_api"),
    ("api-any-token", A, '    if "tokenSource" in account and account["tokenSource"] not in API_TOKEN_SOURCES:\n        return "token_present"\n', "", U, "test_check_api"),
    ("version-default", A, '    if reason == "ok" and not (isinstance(cli_version, str) and cli_version):\n        return "cli_version_unknown"\n', "", U, "test_check_version"),
    ("env-allow-config-dir", A, 'ALLOWED_ENV = ("HOME",', 'ALLOWED_ENV = ("CLAUDE_CONFIG_DIR", "HOME",', U, "test_child_env"),
    ("env-blocklist", A, '        os.environ.update({k: v for k, v in self.saved.items() if k in self.keep})', '        os.environ.update({k: v for k, v in self.saved.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")})', U, "test_child_env"),
    ("env-no-restore", A, '        os.environ.clear()\n        os.environ.update(self.saved)\n', "        pass\n", U, "test_child_env"),
    ("env-restore-key", A, '        self.saved.pop("ANTHROPIC_API_KEY", None)\n', "", U, "test_child_env"),
    ("keep-env-unchecked", A, '        if forbidden(name):\n            raise Refused(f"keep_env_forbidden:{name}")', '        pass', U, "test_keep_env_forbidden"),
    ("key-into-environ", A, '        passed = True\n        yield client, verdict', '        passed = True\n        if key is not None:\n            os.environ["ANTHROPIC_API_KEY"] = key\n        yield client, verdict', P, "test_key_handoff"),
    ("key-empty-allowed", A, '    if not key:\n        raise Refused("empty_key")\n', "", P, "test_key_handoff"),
    ("opt-setting-sources", A, '        "setting_sources": options.setting_sources != [],', '        "setting_sources": False,', P, "test_options_refused"),
    ("opt-max-budget", A, '        "max_budget_usd": backend == "api" and options.max_budget_usd is None,', '        "max_budget_usd": False,', P, "test_options_refused"),
    ("opt-settings", A, '        "settings": options.settings is not None,', '        "settings": False,', P, "test_options_refused"),
    ("opt-extra-args", A, '        "extra_args": bool(options.extra_args),', '        "extra_args": False,', P, "test_options_refused"),
    ("error-carries-account", A, '            raise Refused(verdict.reason, verdict)', '            raise Refused(f"{verdict.reason} {info.get(\'account\')}", verdict)', P, "test_gate_before_prompt"),
    ("verdict-carries-values", A, '        subscription=sub if isinstance(sub, str) and sub else None,', '        subscription=repr(fields) if fields else None,', U, "test_errors_redacted"),
    ("yield-before-check", A, '        if not verdict.allowed:\n            raise Refused(verdict.reason, verdict)\n        passed = True\n        yield client, verdict', '        passed = True\n        yield client, verdict\n        if not verdict.allowed:\n            raise Refused(verdict.reason, verdict)', P, "test_gate_before_prompt"),
    ("api-direction-dropped", A, '    reason = _plan_reason(account) if backend == "plan" else _api_reason(account)', '    reason = _plan_reason(account) if backend == "plan" else "ok"', P, "test_gate_reverse"),
    ("missing-account-is-subscription", A, '    if account is None:\n        return "account_missing"', '    if account is None:\n        account = {"apiProvider": "firstParty", "email": "", "organization": "", "subscriptionType": "x"}', P, "test_gate_none"),
    ("skip-reduction", A, '        with _ReducedEnv(keep_env), anyio.fail_after(timeout_s):', '        with anyio.fail_after(timeout_s):', P, "test_child_sees_allowlist"),
    ("restore-early", A, '        with _ReducedEnv(keep_env), anyio.fail_after(timeout_s):\n            await client.connect()', '        with _ReducedEnv(keep_env):\n            pass\n        with anyio.fail_after(timeout_s):\n            await client.connect()', P, "test_child_sees_allowlist"),
    ("omit-skip-history", A, '    env = {**options.env, SKIP_HISTORY: "1", **gateway}', '    env = {**options.env, **gateway}', P, "test_child_sees_allowlist"),
    ("no-fail-after", A, '        with _ReducedEnv(keep_env), anyio.fail_after(timeout_s):', '        with _ReducedEnv(keep_env), anyio.fail_after(None):', P, "test_connect_timeout"),
    ("processerror-escapes", A, '    except (CLIConnectionError, ProcessError) as err:', '    except CLIConnectionError as err:', P, "test_cli_exits"),
    ("route-auto-takes-gateway", A, '    if not asked_backend:\n        raise Refused("route_needs_backend")\n', "", U, "test_resolve_route"),
    ("route-api-accepted", A, '    if backend == "api":\n        raise Refused("route_not_built:api")\n', "", U, "test_resolve_route"),
    ("backends-fourth-value", L, 'BACKENDS = ("auto", "api", "plan")', 'BACKENDS = ("auto", "api", "plan", "gateway")', U, "test_resolve_route"),
    ("token-no-ttl", D, '    if exp - time.time() < gw.min_token_ttl_s:', '    if False:', DU, "test_databricks_token"),
    ("token-chained", D, '    except Exception:  # noqa: BLE001 - any auth failure or timeout is one code, raised without context\n        got = None', '    except Exception as err:\n        raise DatabricksGatewayUnavailable("databricks_gateway_token") from err', DU, "test_databricks_token"),
    ("relayed-direct-untested", D, '"relayed" not in anthropic or "direct" in anthropic', '"relayed" not in anthropic', DU, "test_databricks_preflight"),
    ("models-data-unread", D, '    if not (isinstance(data, list) and data):', '    if False:', DU, "test_databricks_preflight"),
    ("get-logs-headers", D, '    try:\n        with urllib.request.urlopen(', '    import logging\n    logging.getLogger("databricks.sdk").debug("> GET %s %s", url, headers)\n    try:\n        with urllib.request.urlopen(', DU, "test_databricks_redaction"),
    ("gateway-env-in-parent", A, '        settings = databricks_gateway.from_env()\n        gateway, service = await databricks_gateway.preflight(settings), settings.service', '        settings = databricks_gateway.from_env()\n        gateway, service = await databricks_gateway.preflight(settings), settings.service\n        os.environ.update(gateway)', DP, "test_databricks_child_env"),
    ("caller-base-url-accepted", A, '        "env": any(forbidden(name) for name in options.env),', '        "env": False,', DP, "test_databricks_child_env"),
    ("preflight-after-spawn", A, '        gateway, service = await databricks_gateway.preflight(settings), settings.service\n\n    from claude_agent_sdk import ClaudeSDKClient\n\n    client = ClaudeSDKClient(dataclasses.replace(options, env=_child_env(options, key, gateway)))\n    passed = False\n    try:\n        await _start(client, keep_env, timeout_s)\n', '        service = settings.service\n\n    from claude_agent_sdk import ClaudeSDKClient\n\n    client = ClaudeSDKClient(dataclasses.replace(options, env=_child_env(options, key, gateway)))\n    passed = False\n    try:\n        await _start(client, keep_env, timeout_s)\n        if taken == "databricks-gateway":\n            await databricks_gateway.preflight(settings)\n', DP, "test_databricks_before_spawn"),
    ("refusal-as-gateway-failure", A, '        if not verdict.allowed:\n            raise Refused(verdict.reason, verdict)', '        if not verdict.allowed:\n            if taken == "databricks-gateway":\n                from crewkit.databricks_gateway import DatabricksGatewayUnavailable\n                raise DatabricksGatewayUnavailable(verdict.reason, verdict)\n            raise Refused(verdict.reason, verdict)', DP, "test_databricks_before_spawn"),
    ("gateway-admits-key", A, '    if "apiKeySource" in account:\n        return "api_key_present"\n', '    if "apiKeySource" in account and not os.environ.get("CREW_LLM_ROUTE"):\n        return "api_key_present"\n', DP, "test_databricks_key_shape"),
    ("fake-drops-hook-field", FAKE, '"hook_on_failure_supported": True, ', "", P, "test_fake_contract"),
]


def red(test_file: str) -> list[str]:
    out = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", test_file],
                         cwd=RUN, capture_output=True, text=True, timeout=600, check=False)
    return sorted(set(re.findall(r"^(?:FAILED|ERROR) \S+::\S+::(\w+)", out.stdout, re.M)))


rows, misses = [], 0
patches = S / "mutations"
patches.mkdir(exist_ok=True)
ONLY = set(sys.argv[1:])
for name, path, old, new, test_file, expect in [m for m in M if not ONLY or m[0] in ONLY]:
    text = path.read_text()
    assert text.count(old) == 1, (name, text.count(old))
    path.write_text(text.replace(old, new))
    rel = path.name
    (patches / f"{name}.patch").write_text("".join(difflib.unified_diff(text.splitlines(True), path.read_text().splitlines(True), f"a/{rel}", f"b/{rel}")))
    try:
        got = red(test_file)
    finally:
        path.write_text(text)
    ok = expect in got
    misses += not ok
    rows.append({"mutation": name, "file": rel, "tests": test_file, "expected_red": expect, "red": got, "ok": ok})
    print(("RED " if ok else "MISS"), name, "->", ", ".join(got) or "(none)", flush=True)
(S / "mutations.json").write_text(json.dumps(rows, indent=1))
print(f"{len(rows) - misses} of {len(rows)} mutations turned their named test red")
sys.exit(1 if misses else 0)
