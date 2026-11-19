"""The dev teardown-and-reprovision proof: archive, destroy dev_ only, bootstrap from empty, verify.

`plan` reads and writes nothing in the workspace; `run --yes` does the four steps; `verify` and
`verify-agent` only read. Each step writes its report under `--out`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from weather_signal.agent import launchd
from weather_signal.bootstrap import destroy, genie, preflight, proof_verify, schedules, scope
from weather_signal.bootstrap import proof_checks as pc
from weather_signal.bootstrap.cli import Stop, Unknown, not_found
from weather_signal.bootstrap.context import Ctx

PROFILE_AGENT = launchd.PROFILES[0]
RESIDUE_WAIT_S, RESIDUE_EVERY_S = 900.0, 15.0  # an App's delete finishes minutes after destroy
SCORE_EVERY_S = 60.0
Stream = Callable[[list[str], Path], int]
Http = Callable[[str], tuple[int, str]]


@dataclass
class Proof:
    ctx: Ctx  # bootstrap's own context on the dev scope
    out: Path
    seed_from: Path
    main: Path  # the checkout the proof runs from
    python: str
    read: Callable[[str], bytes | None]
    stream: Stream
    http: Http

    def write(self, name: str, text: str) -> Path:
        path = self.out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def say(self, line: str) -> None:
        self.ctx.say(f"proof: {line}")


def bootstrap_argv(p: Proof) -> list[str]:
    exe = str(Path(p.python).parent / "weather-signal")
    s = p.ctx.scope
    return [
        exe,
        "bootstrap",
        "--profile",
        s.profile,
        "--target",
        "dev",
        "--seed-from",
        str(p.seed_from),
    ]


def refusals(p: Proof) -> list[str]:
    """What stops the proof before it reads the workspace."""
    pc.refuse_unless_dev(p.ctx.scope)
    out = []
    linked = p.ctx.linked_main(p.main)
    if linked is not None:
        out.append(f"{p.main} is a linked worktree; run the proof from the main checkout {linked}")
    if Path(p.python).parent != p.main / ".venv-connect" / "bin":
        out.append(f"run under {p.main}/.venv-connect (the LaunchAgent keeps bootstrap's Python)")
    if not (p.seed_from / "manifest.json").is_file():
        out.append(f"{p.seed_from} has no manifest.json; pass the data folder as --seed-from")
    return out


def deployed_state(p: Proof) -> dict[str, Any] | None:
    """The dev bundle's deployed state: exactly what `bundle destroy` deletes. None when absent."""
    me = str((p.ctx.cli("current-user", "me") or {}).get("userName") or "")
    if not me:
        raise Unknown("current-user me gave no userName")
    path = f"/Workspace/Users/{me}/.bundle/weather-signal/dev/state/resources.json"
    r = p.ctx.run(["databricks", "workspace", "export", path, "--profile", p.ctx.scope.profile])
    if not_found(r):
        return None
    if r.rc != 0:
        raise Unknown(f"workspace export {path}: exit {r.rc}: {r.tail(3)}")
    try:
        doc: dict[str, Any] = json.loads(r.out)
    except json.JSONDecodeError as err:
        raise Unknown(f"{path} is not JSON") from err
    return doc


def _volumes(p: Proof) -> list[tuple[str, str, list[tuple[str, int]]]]:
    """(name, volume path, files to keep): raw files the data folder lacks, and every ledger file."""
    n = p.ctx.scope.names
    raw, ledger = p.ctx.scope.raw_volume, n.volume_path("raw", "ledger")
    keep_raw = pc.volume_only(p.ctx.list_volume(raw), p.seed_from / "raw")
    return [
        ("raw", raw, keep_raw),
        ("ledger", ledger, sorted(p.ctx.list_volume(ledger).items())),
    ]


def archive(p: Proof) -> list[str]:
    """Download each volume-only file into `out/archive/<volume>/`, its size checked; else Stop."""
    lines = []
    for name, volume, files in _volumes(p):
        for path, size in files:
            try:
                data = p.read(f"{volume}/{path}")
            except Exception as err:
                raise Stop(
                    1, f"archive: {volume}/{path} unreadable ({type(err).__name__})"
                ) from err
            if data is None or len(data) != size:
                got = "absent" if data is None else f"{len(data)} bytes"
                raise Stop(
                    1, f"archive: {volume}/{path} is {got}, listed {size}; nothing destroyed"
                )
            dest = p.out / "archive" / name / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        lines.append(f"{name}: {len(files)} files archived from {volume}, sizes checked")
    return lines


def _guard_state(p: Proof) -> dict[str, Any] | None:
    state = deployed_state(p)
    bad = pc.destroy_refusals(state, p.ctx.scope) if state is not None else []
    if bad:
        raise Stop(
            2, "the dev state holds non-dev_ resources; nothing destroyed:\n  " + "\n  ".join(bad)
        )
    return state


def teardown(p: Proof) -> list[str]:
    """`bundle destroy` of the dev state the guard passed, its Genie space, then no dev_ residue."""
    ctx, lines = p.ctx, []
    if _guard_state(p) is not None:
        ctx.warehouse_id = preflight._warehouse(ctx)
        r = ctx.run([*ctx.bundle("destroy"), "--auto-approve"])
        p.write("destroy-bundle.log", r.err + r.out)
        if r.rc != 0:
            raise Stop(1, f"bundle destroy failed (exit {r.rc}):\n{r.tail()}")
        lines.append("bundle destroy: exit 0")
    for space in genie.found(ctx):
        t = ctx.run(["databricks", "genie", "trash-space", space, "--profile", ctx.scope.profile])
        if t.rc != 0:
            raise Stop(1, f"genie trash-space {space} failed (exit {t.rc}):\n{t.tail()}")
        lines.append(f"genie: trashed {space}")
    genie.forget(ctx)
    schedules.release(ctx)
    waited = 0.0
    while left := destroy.residue(ctx):
        if waited >= RESIDUE_WAIT_S:
            raise Stop(1, f"dev residue after {RESIDUE_WAIT_S:.0f} s: {', '.join(left)}")
        ctx.sleep(RESIDUE_EVERY_S)
        waited += RESIDUE_EVERY_S
    return [*lines, "residue: none"]


def bootstrap(p: Proof) -> int:
    argv = bootstrap_argv(p)
    began = p.ctx.now()
    rc = p.stream(argv, p.out / "bootstrap.log")
    doc = {"argv": argv, "rc": rc, "began": began.isoformat(), "ended": p.ctx.now().isoformat()}
    p.write("bootstrap.json", json.dumps(doc, indent=1) + "\n")
    return rc


def plan(p: Proof) -> int:
    """Everything `run` would do, from read-only probes; writes `plan.md` and nothing else."""
    bad = refusals(p)
    state = deployed_state(p)
    bad += pc.destroy_refusals(state, p.ctx.scope) if state is not None else []
    keys = sorted(k for k in (state or {}).get("state", {}) if k.count(".") == 2)
    vols = [f"{name}: {len(files)} files to archive from {v}" for name, v, files in _volumes(p)]
    spaces = genie.found(p.ctx)
    lines = [
        f"# dev proof plan, {p.ctx.now().isoformat()}", "",
        "## Refusals", *([f"- {b}" for b in bad] or ["- none"]), "",
        "## Present now (dev_ / dev-)", *[f"- {x}" for x in destroy.residue(p.ctx)], "",
        "## 1. Archive", *[f"- {v}" for v in vols], "",
        f"## 2. Destroy: {len(keys)} deployed resources", *[f"- {k}" for k in keys],
        *[f"- genie space {s}" for s in spaces], "",
        "## 3. Bootstrap", f"    {' '.join(bootstrap_argv(p))}", "",
        "## 4. Verify, then verify-agent after the next :40", "",
    ]  # fmt: skip
    p.write("plan.md", "\n".join(lines))
    p.say(f"plan written to {p.out / 'plan.md'}; {len(bad)} refusals")
    return 2 if bad else 0


def run(p: Proof) -> int:
    bad = refusals(p)
    if bad:
        raise Stop(2, "; ".join(bad))
    _guard_state(p)
    p.write("before.txt", "\n".join(destroy.residue(p.ctx)) + "\n")
    for step, fn in (("archive", archive), ("destroy", teardown)):
        lines = fn(p)
        p.write(f"{step}.txt", "\n".join(lines) + "\n")
        for x in lines:
            p.say(f"{step}: {x}")
    p.say(f"bootstrap: exit {bootstrap(p)}")
    return proof_verify.verify(p)


def _stream(argv: list[str], log: Path) -> int:
    """Run bootstrap, its lines to the terminal and to `log` as they come."""
    log.parent.mkdir(parents=True, exist_ok=True)
    with (
        log.open("w", encoding="utf-8") as f,
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ) as proc,
    ):
        for line in proc.stdout or ():
            f.write(line)
            f.flush()
            sys.stdout.write(line)
            sys.stdout.flush()
        return proc.wait()


def _http(profile: str) -> Http:
    """GET with the profile's OAuth token, held in memory only; (status, first bytes of body)."""

    def get(url: str) -> tuple[int, str]:
        import requests

        r = subprocess.run(
            ["databricks", "auth", "token", "--profile", profile, "-o", "json"],
            capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
        )  # fmt: skip
        token = json.loads(r.stdout or "{}").get("access_token") if r.returncode == 0 else None
        if not token:
            return 0, "databricks auth token gave no token"
        try:
            resp = requests.get(url, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        except requests.RequestException as err:
            return 0, type(err).__name__
        return resp.status_code, resp.text[:200]

    return get


def real_proof(a: argparse.Namespace) -> Proof:
    from weather_signal.bootstrap import command
    from weather_signal.ingest.files import Files

    s = scope.build(a.profile, "dev", None, "workspace")
    ns = argparse.Namespace(
        seed_from=a.seed_from,
        skip_app=False,
        warehouse_name=None,
        live=False,
        b_catalog="workspace",
    )
    return Proof(
        ctx=command.real_ctx(s, ns),
        out=a.out,
        seed_from=a.seed_from.expanduser(),
        main=Path.cwd(),
        python=sys.executable,
        read=Files.from_sdk(a.profile).read,
        stream=_stream,
        http=_http(a.profile),
    )


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m weather_signal.bootstrap.proof")
    p.add_argument("step", choices=["plan", "run", "verify", "verify-agent"])
    p.add_argument("--profile", required=True)
    p.add_argument("--seed-from", type=Path, required=True, help="the data folder")
    p.add_argument("--out", type=Path, required=True, help="the evidence folder for this proof")
    p.add_argument("--yes", action="store_true", help="run: confirm the dev destroy")
    p.add_argument("--wait-min", type=float, default=75.0, help="verify: wait for the score run")
    p.add_argument("--since", type=datetime.fromisoformat, help="verify-agent: runs from (UTC)")
    return p


def main(
    argv: list[str] | None = None, make: Callable[[argparse.Namespace], Proof] = real_proof
) -> int:
    a = parser().parse_args(argv)
    if a.step == "run" and not a.yes:
        sys.stdout.write("proof: run destroys dev; pass --yes (plan shows what it removes)\n")
        return 2
    p = make(a)
    steps: dict[str, Callable[[Proof], int]] = {
        "plan": plan,
        "run": run,
        "verify": lambda q: proof_verify.verify(q, wait_s=a.wait_min * 60),
        "verify-agent": lambda q: proof_verify.verify_agent(q, a.since),
    }
    try:
        return steps[a.step](p)
    except (Stop, Unknown) as err:
        p.say(f"stopped: {err}")
        return err.code if isinstance(err, Stop) else 1


if __name__ == "__main__":
    raise SystemExit(main())
