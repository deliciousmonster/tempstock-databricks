"""The `databricks` CLI as bootstrap calls it: argv as data, stdin closed unless given, JSON parsed."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class Unknown(Exception):
    """A probe that did not answer; the run stops with nothing written."""


class Stop(Exception):
    """A refusal with its exit code and the line the operator reads."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Result:
    rc: int
    out: str
    err: str

    def tail(self, lines: int = 8) -> str:
        return "\n".join((self.err or self.out).strip().splitlines()[-lines:])


class Runner(Protocol):
    def __call__(self, argv: Sequence[str], stdin: str | None = None) -> Result: ...


def subprocess_runner(timeout: float = 3600.0) -> Runner:
    def run(argv: Sequence[str], stdin: str | None = None) -> Result:
        p = subprocess.run(
            list(argv),
            input=stdin if stdin is not None else "",
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return Result(p.returncode, p.stdout, p.stderr)

    return run


def call_json(run: Runner, argv: Sequence[str]) -> Any:
    """`-o json` output; a non-zero exit or unparsable output is Unknown."""
    r = run([*argv, "-o", "json"])
    if r.rc != 0:
        raise Unknown(f"{' '.join(argv[:3])}: exit {r.rc}: {r.tail(3)}")
    try:
        return json.loads(r.out or "null")
    except json.JSONDecodeError as err:
        raise Unknown(f"{' '.join(argv[:3])}: output is not JSON") from err


NOT_FOUND = ("does not exist", "doesn't exist", "not found", "404")


def not_found(r: Result) -> bool:
    """A failed call whose text says the thing is absent; the CLI words it more than one way."""
    text = (r.err + r.out).lower()
    return r.rc != 0 and any(t in text for t in NOT_FOUND)
