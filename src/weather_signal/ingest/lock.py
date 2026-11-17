"""One sender at a time: an exclusive, non-blocking flock beside the file the sender owns."""

from __future__ import annotations

import fcntl
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class Busy(Exception):
    """Another process holds the lock; this one sends nothing."""


@contextmanager
def sender_lock(path: Path) -> Iterator[None]:
    """Held for the whole pass; the kernel drops it when the process dies, so no stale lock."""
    lock = path.with_name(path.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as err:
            raise Busy(f"another sender holds {lock}") from err
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
