"""`python -m weather_signal.agent replay-refused`: rows moved to `runs-refused.jsonl`, tried again.

Run it by hand after a schema deploy that cures the refusal; rows the table still refuses stay.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from weather_signal.agent import runlog
from weather_signal.agent.route import error_text
from weather_signal.agent.store import Store


def replay(cache: Path, store: Store) -> tuple[int, int]:
    """Rows now in the table (inserted or already there) and rows still refused, in that order."""
    path = cache / runlog.REFUSED
    rows = [{k: v for k, v in r.items() if k != "refused"} for r in runlog.read(path)]
    if not rows:
        return 0, 0
    present = store.run_ids_present([r["run_id"] for r in rows])
    left = []
    for r in (r for r in rows if r["run_id"] not in present):
        try:
            store.insert_run(r)
        except Exception as err:  # noqa: BLE001 - kept in the file for the next replay
            left.append({**r, "refused": error_text(err)})
    tmp = path.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    tmp.touch()
    for r in left:
        runlog.append(tmp, r)
    os.replace(tmp, path)
    return len(rows) - len(left), len(left)


def main() -> int:
    from weather_signal.agent.hour import connect_spark, profile
    from weather_signal.agent.options import CACHE
    from weather_signal.agent.store import SparkStore
    from weather_signal.config import Names

    done, left = replay(CACHE, SparkStore(connect_spark(profile()), Names.from_env()))
    sys.stdout.write(f"replayed {done}; still refused {left}\n")
    return 0 if left == 0 else 1
