"""The control: each mutation from plan.md applied to the installed wheel, its tests run, then reverted."""

import json
import re
import subprocess
import sys
from pathlib import Path

SP = Path(__file__).parent
PY = SP / "cv/bin/python"
PKG = SP / "cv/lib/python3.12/site-packages/weather_signal/agent"
REPO = Path.home() / "Developer/databricks/weather-signal-agent"
U, P = "tests/unit/agent/", "tests/process/agent/"

BARE = '''    from claude_agent_sdk import ClaudeSDKClient

    client = ClaudeSDKClient(options)
    await client.connect()
    verdict = type("V", (), {"route": "databricks-gateway", "backend": "plan"})()
    t = await run_turn(client, prompt, turn_s, backend=verdict.backend)
'''
CONNECT_BLOCK = re.compile(r"    async with connect\(options.*?backend=verdict.backend\)\n", re.S)
GW_CALL = "        return await _session(options, prompt, turn_s, key_file=key_file, route=None)\n"


def gw_retry(cond):
    return (
        "        out0 = await _session(options, prompt, turn_s, key_file=key_file, route=None)\n"
        f"        if not ({cond}):\n            return out0\n        reason = 'mutated'\n"
    )


M = [
    ("proposal: None binds downgrade=False", "proposal.py",
     "MergeParams(downgrade=True, downgrade_reason=missing", "MergeParams(downgrade=False, downgrade_reason=missing",
     [U + "test_proposal.py", U + "test_fill.py"]),
    ("proposal: action field from the proposal", "proposal.py",
     "    rationale: str\n\n\ndef template", "    rationale: str\n    action: str = 'buy'\n\n\ndef template",
     [U + "test_proposal.py"]),
    ("submit: drop the duplicate check", "tools.py", "lambda: d in s.proposals", "lambda: False",
     [U + "test_submit_tool.py"]),
    ("submit: accept llm_unavailable from the model", "tools.py",
     "reason not in MODEL_REASONS", "reason not in (*MODEL_REASONS, 'llm_unavailable')",
     [U + "test_submit_tool.py"]),
    ("merge: bind :signal_action", "merge.py",
     '        "confidence": CONFIDENCE,\n', '        "confidence": CONFIDENCE,\n        "signal_action": "buy",\n',
     [U + "test_merge_params.py"]),
    ("merge: llm_route from CREW_LLM_ROUTE", "hour.py",
     "_write(h, store, binds, out.route)", "_write(h, store, binds, __import__('os').environ['CREW_LLM_ROUTE'])",
     [U + "test_merge_params.py", P + "test_fallback.py"]),
    ("options: cwd is the repo", "options.py", "cwd=str(cwd),", "cwd=__import__('os').getcwd(),",
     [U + "test_options.py"]),
    ("options: drop the hook", "options.py", 'hooks={"PreToolUse"', 'hooks={} if True else {"PreToolUse"',
     [U + "test_options.py"]),
    ("hook: allow by prefix mcp__", "tools.py", "    if name in ALLOWED:", '    if str(name).startswith("mcp__"):',
     [U + "test_hook.py"]),
    ("runlog: keep the last line per run_id", "runlog.py", "full.setdefault(rid, line)", "full[rid] = line",
     [U + "test_run_log.py"]),
    ("runlog: outermost frame, not innermost", "runlog.py",
     '            return f"{Path(f.group(1)).name}:{f.group(2)} in {f.group(3)}"\n    return None',
     '            last = f"{Path(f.group(1)).name}:{f.group(2)} in {f.group(3)}"\n    return locals().get("last")',
     [U + "test_run_log.py"]),
    ("tracing: join the upload with no timeout", "tracing.py", "t.join(seconds)", "t.join()",
     [U + "test_tracing_optional.py"]),
    ("tracing: span id in place of the trace id (UI M4)", "tracing.py", "str(self.span.trace_id)",
     "str(self.span.span_id)", [U + "test_tracing_optional.py", P + "test_trace_id.py"]),
    ("tracing: bare `databricks` URI", "tracing.py", 'return f"databricks://{profile}"', 'return "databricks"',
     [U + "test_tracing_optional.py"]),
    ("plist: AbandonProcessGroup true", "launchd.py", '"ExitTimeOut": 15,', '"ExitTimeOut": 15, "AbandonProcessGroup": True,',
     [U + "test_launchd_plist.py"]),
    ("plist: service claude_subscription", "launchd.py", '"workspace.default.weather_signal_agent"',
     '"workspace.default.claude_subscription"', [U + "test_launchd_plist.py"]),
    ("plist: DATABRICKS_CONFIG_PROFILE set", "launchd.py", '        "WEATHER_SIGNAL_PROFILE": profile,\n',
     '        "WEATHER_SIGNAL_PROFILE": profile,\n        "DATABRICKS_CONFIG_PROFILE": profile,\n',
     [U + "test_launchd_plist.py"]),
    ("scorers: no_contradiction first sentence only", "scorers.py",
     "_ACTION_WORD.finditer(rationale)", "_ACTION_WORD.finditer(rationale.split('.')[0])", [U + "test_scorers.py"]),
    ("scorers: <= at the 6 h boundary", "scorers.py", "if fk < as_of - STALE:", "if fk <= as_of - STALE:",
     [U + "test_scorers.py"]),
    ("bar: round 4 rule (rerun passes on its own fixtures)", "bar.py",
     'Verdict("fail" if previous else "rerun_whole"', 'Verdict("pass" if previous else "rerun_whole"',
     [U + "test_bar.py"]),
    ("bar: rerun_whole for X = 2", "bar.py", "if rates or x >= 2:", "if rates or x >= 3:", [U + "test_bar.py"]),
    ("budget: gateway turn fixed at the cap", "budget.py", "else min(cap, left)", "else cap", [U + "test_budget.py"]),
    ("budget: omit pre", "budget.py", "self.elapsed() - pre - RESERVE_S", "self.elapsed() - RESERVE_S",
     [U + "test_budget.py"]),
    ("budget: drop the 30 s floor", "budget.py", "left < FLOOR_S", "left <= 0", [U + "test_budget.py"]),
    ("route: fall back on plain Unavailable", "route.py",
     "return isinstance(err, DatabricksGatewayUnavailable)", "return True",
     [U + "test_route.py", P + "test_fallback.py"]),
    ("route: fall back on a turn-bound expiry", "route.py", GW_CALL,
     gw_retry("out0.turn and out0.turn.status == 'bound'"), [U + "test_route.py", P + "test_fallback.py"]),
    ("route: round 5 status list (503, nothing submitted, goes direct)", "route.py", GW_CALL,
     gw_retry("out0.turn and out0.turn.api_error_status == 503"), [P + "test_fallback.py"]),
    ("route: go direct on Refused", "route.py",
     '        return Outcome("refused", "none", verdict=err.verdict, refusal=err.reason)\n    except Unavailable as err:\n        if',
     '        reason = err.reason\n    except Unavailable as err:\n        if', [P + "test_refusal_writes_run.py"]),
    ("route: bare ClaudeSDKClient, no crewkit connect", "route.py", None, None,
     [P + "test_refusal_writes_run.py", P + "test_turn_bound.py"]),
    ("route: catch only ProcessError", "route.py", "except (ProcessError, CLIConnectionError) as err:",
     "except ProcessError as err:", [P + "test_child_killed.py"]),
    ("route: catch only CLIConnectionError", "route.py", "except (ProcessError, CLIConnectionError) as err:",
     "except CLIConnectionError as err:", [P + "test_child_killed.py"]),
    ("deadline: exit=False", "deadline.py", "exit=True", "exit=False", [P + "test_deadline.py"]),
    ("deadline: end with sys.exit and the timer armed", "deadline.py", "    os._exit(rc)", "    sys.exit(rc)",
     [P + "test_deadline.py"]),
    ("deadline: cancel and return", "deadline.py", "    os._exit(rc)",
     "    faulthandler.cancel_dump_traceback_later()\n    sys.exit(rc)", [P + "test_deadline.py"]),
    ("worker: started line after arming", "worker.py", None, None, [P + "test_deadline.py"]),
    ("launch gate: dropped", "worker.py", 'if hourly and os.environ.get("XPC_SERVICE_NAME") != LABEL:', "if False:",
     [P + "test_launch_gate.py"]),
    ("launch gate: --as-of writes runs.jsonl", "worker.py", "runlog.HOURLY if hourly else runlog.EVAL",
     "runlog.HOURLY", [P + "test_launch_gate.py"]),
    ("launch gate: late start under --as-of", "worker.py", "if hourly and (started - as_of)", "if (started - as_of)",
     [P + "test_launch_gate.py"]),
    ("env window: drop the thread-name log line", "route.py",
     '    log.info("env window opens; threads=%s"', '    0 and log.info("env window opens; threads=%s"',
     [P + "test_env_window_thread.py"]),
    ("env window: Connect without .profile(p)", "hour.py", "DatabricksSession.builder.profile(p)",
     "DatabricksSession.builder", [P + "test_env_window_thread.py"]),
    ("token: repr(err) into error", "route.py",
     '    return f"{type(err).__name__}: {first}" if first else type(err).__name__', "    return repr(err) + repr(err.__cause__)",
     [P + "test_token_scan.py"]),
    ("token: log the child env at DEBUG", "route.py", '        log.info("connected route=%s", verdict.route)',
     '        log.debug("child env %s", getattr(getattr(client, "options", None), "env", None))\n'
     '        log.info("connected route=%s", verdict.route)', [P + "test_token_scan.py"]),
]


def special(name, text):
    if name.startswith("route: bare"):
        return CONNECT_BLOCK.sub(lambda _: BARE, text, count=1)
    line = '    runlog.append(h.log_path, {"line": "started", **h.base_row()})\n'
    text = text.replace(line, "")
    return text.replace("    if hourly and (started - as_of)", line + "    if hourly and (started - as_of)")


def run(tests):
    cmd = [str(PY), "-m", "pytest", "-q", "-p", "no:randomly", *tests]
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin:" + str(SP / "cv/bin"), "HOME": str(Path.home()),
           "PYTHONPATH": str(REPO)}
    try:
        p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return ["(hung past 900 s)"], "timeout"
    red = sorted(set(re.findall(r"^(?:FAILED|ERROR) (.+?)(?: - .*)?$", p.stdout, re.M)))
    if not red and re.search(r"\d+ (failed|error)", p.stdout):
        red = ["(see summary)"]
    return red, p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:]


def main():
    only = sys.argv[1:]
    out = []
    for name, f, old, new, tests in M:
        if only and not any(o in name for o in only):
            continue
        path = PKG / f
        orig = path.read_text()
        mutated = special(name, orig) if old is None else orig.replace(old, new, 1)
        if mutated == orig or (old is not None and old not in orig):
            out.append({"mutation": name, "applied": False})
            print(f"NOT APPLIED  {name}", flush=True)
            continue
        path.write_text(mutated)
        try:
            red, tail = run(tests)
        finally:
            path.write_text(orig)
        out.append({"mutation": name, "applied": True, "tests": tests, "red": red, "summary": tail})
        print(f"{'RED ' if red else 'GREEN'} {name}: {red or tail}", flush=True)
    (SP / "control.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
