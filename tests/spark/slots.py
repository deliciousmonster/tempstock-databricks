"""Machine-wide slots for Spark test suites; imports nothing from pyspark."""

from __future__ import annotations

import fcntl
import sys
import tempfile
import time
from pathlib import Path
from typing import IO

# Each suite starts a JVM; more than two at once exhausted a 16 GB Mac.
SPARK_SLOTS = 2


def take_slot(
    lock_dir: Path | None = None, *, slots: int = SPARK_SLOTS, poll: float = 2.0
) -> IO[bytes]:
    """Hold one of `slots` flock slots in `lock_dir`, waiting while all are held.

    Closing the returned file releases the slot; so does the process exiting, however it exits.
    """
    lock_dir = lock_dir or Path(tempfile.gettempdir())
    announced = False
    while True:
        for i in range(slots):
            f = open(lock_dir / f"weather-signal-spark-slot-{i}.lock", "ab")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except BlockingIOError:
                f.close()
        if not announced:
            print(
                f"waiting for a Spark slot in {lock_dir} ({slots} suites running)",
                file=sys.__stderr__,
                flush=True,
            )
            announced = True
        time.sleep(poll)
