import json, sys, time, os
from pathlib import Path
t0 = time.time()
out = Path(sys.argv[1])
ev = json.load(sys.stdin)
info = {"keys": sorted(ev), "stop_hook_active": ev.get("stop_hook_active"), "hook_event_name": ev.get("hook_event_name"),
        "last_msg_len": len(ev.get("last_assistant_message") or ""), "cwd": ev.get("cwd")}
tp = Path(ev.get("transcript_path") or "")
info["transcript_exists"] = tp.is_file()
if tp.is_file():
    raw = tp.read_bytes()
    info["ends_newline"] = raw.endswith(b"\n")
    lines = [json.loads(l) for l in raw.splitlines() if l.strip()]
    info["n_rows"] = len(lines)
    info["row_types_tail"] = [l.get("type") for l in lines[-6:]]
    asst = [l for l in lines if l.get("type") == "assistant"]
    info["n_assistant_rows"] = len(asst)
    if asst:
        m = asst[-1].get("message") or {}
        txt = " ".join(b.get("text","") for b in m.get("content") or [] if isinstance(b, dict) and b.get("type")=="text")
        info["last_asst_has_usage"] = bool(m.get("usage"))
        info["last_asst_text_matches_hook"] = txt.strip() == (ev.get("last_assistant_message") or "").strip()
        info["last_asst_stop_reason"] = m.get("stop_reason")
time.sleep(1.5)  # does a late read see more rows?
if tp.is_file():
    info["n_rows_after_1_5s"] = sum(1 for l in tp.read_bytes().splitlines() if l.strip())
info["elapsed"] = round(time.time() - t0, 3)
with open(out, "a") as f:
    f.write(json.dumps(info) + "\n")
print(json.dumps({"systemMessage": "PROBE-LINE Tokens this cycle: 1.0k · API price: $0.00"}))
