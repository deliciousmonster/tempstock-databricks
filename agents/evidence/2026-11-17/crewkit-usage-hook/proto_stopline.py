# Scratch prototype of the incremental cycle total, to measure cost and check it against crewkit.usage.report.
import json
import os
import sys
import time
from pathlib import Path

from crewkit import usage


def fresh():
    return {"offset": 0, "seen": [], "tokens": 0, "usd": 0.0, "unpriced": 0}


def feed(path: Path, st: dict, on_prompt=None, on_row=None) -> dict:
    """Walk the complete lines past st['offset'], adding each call once (by message id) to st."""
    seen = set(st["seen"])
    with open(path, "rb") as f:
        f.seek(st["offset"])
        data = f.read()
    end = data.rfind(b"\n") + 1  # a half-written last line waits for the next run
    pos = 0
    for raw in data[:end].split(b"\n"):
        pos += len(raw) + 1
        if not raw.strip():
            continue
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        if on_prompt and usage.prompt(r) is not None and on_prompt(r):
            seen = set()
        if on_row:
            on_row(r)
        m = r.get("message") or {}
        if r.get("type") == "assistant" and m.get("usage"):
            key = m.get("id") or r.get("requestId") or r.get("uuid")
            if key is None:
                key = f"@{st['offset'] + pos}"
            if key in seen:
                continue
            seen.add(key)
            u = m["usage"]
            st["tokens"] += usage._context(u) + int(u.get("output_tokens") or 0)
            p = usage.price(m.get("model", ""), u)
            if p is None:
                st["unpriced"] += m.get("model") != "<synthetic>"
            else:
                st["usd"] += p
    st["offset"] += end
    st["seen"] = sorted(seen)
    return st


def run(session: Path, command: str, cache: dict) -> dict | None:
    cmd = command.lstrip("/")
    lead = cache.setdefault("lead", fresh())
    cache.setdefault("tools", [])
    cache.setdefault("aids", [])
    cache.setdefault("started", False)
    tools, aids = set(cache["tools"]), set(cache["aids"])

    def starts(r):
        p = usage.prompt(r) or ""
        if f"<command-name>/{cmd}" in p or p.startswith(f"/{cmd}"):
            lead.update(fresh() | {"offset": lead["offset"]})
            tools.clear(); aids.clear(); cache["started"] = True
            return True
        return False

    def row(r):
        if not cache["started"]:
            return
        if isinstance(r.get("toolUseResult"), dict) and r["toolUseResult"].get("agentId"):
            aids.add(str(r["toolUseResult"]["agentId"]))
        if r.get("type") == "assistant":
            for b in (r.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("name") == "Agent":
                    tools.add(b.get("id"))

    # the Lead's sums reset at each start of the cycle; nothing prints before the first
    feed(session, lead, starts, row)
    if not cache["started"]:
        return None
    cache["tools"], cache["aids"] = sorted(tools), sorted(aids)
    total = {"tokens": lead["tokens"], "usd": lead["usd"], "unpriced": lead["unpriced"]}
    return add_subagents(session, cache, tools | aids, total)


def add_subagents(session: Path, cache: dict, ids: set, total: dict) -> dict:
    subs = cache.setdefault("subs", {})
    subdir = session.with_suffix("") / "subagents"
    for meta in sorted(subdir.glob("agent-*.meta.json")) if subdir.exists() else []:
        aid = meta.name[len("agent-"):-len(".meta.json")]
        s = subs.get(aid)
        if s is None:
            s = subs[aid] = fresh() | {"tool": json.loads(meta.read_text()).get("toolUseId")}
        if s["tool"] not in ids and aid not in ids:
            continue
        f = meta.with_name(f"agent-{aid}.jsonl")
        if f.exists() and f.stat().st_size > s["offset"]:
            feed(f, s)
        for k in total:
            total[k] += s[k]
    return total


if __name__ == "__main__":
    session, command = Path(sys.argv[1]), sys.argv[2]
    cache = {}
    for label in ("cold", "warm"):
        a = time.perf_counter(); t = run(session, command, cache); b = time.perf_counter()
        print(label, round((b - a) * 1e3, 1), "ms", t and f"{t['tokens']} {round(t['usd'], 4)}")
    a = time.perf_counter(); rep = usage.report(session, "cycle", top=0, command=command); b = time.perf_counter()
    print("report", round((b - a) * 1e3, 1), "ms", rep["total"]["tokens"], rep["total"]["usd"])
    print("cache bytes", len(json.dumps(cache)))
