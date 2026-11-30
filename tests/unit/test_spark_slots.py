from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path

from tests.spark.slots import take_slot

ROOT = Path(__file__).resolve().parents[2]


def _third_taker(lock_dir: Path) -> threading.Event:
    got = threading.Event()

    def third() -> None:
        take_slot(lock_dir, slots=2, poll=0.05).close()
        got.set()

    threading.Thread(target=third, daemon=True).start()
    return got


def test_third_taker_waits_until_a_slot_frees(tmp_path):
    a = take_slot(tmp_path, slots=2)
    b = take_slot(tmp_path, slots=2)
    got = _third_taker(tmp_path)
    assert not got.wait(0.3)
    a.close()
    assert got.wait(2)
    b.close()


def test_a_killed_holder_frees_its_slots(tmp_path):
    holder = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys; from tests.spark.slots import take_slot; "
            f"s = [take_slot(__import__('pathlib').Path({str(tmp_path)!r}), slots=2) for _ in range(2)]; "
            "print('held', flush=True); sys.stdin.read()",
        ],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout is not None
        assert holder.stdout.readline().strip() == "held"
        got = _third_taker(tmp_path)
        assert not got.wait(0.3)
        holder.kill()  # SIGKILL: no finally, no close, only the kernel's cleanup at exit
        holder.wait(5)
        assert got.wait(2)
    finally:
        holder.kill()
        holder.wait(5)
        for stream in (holder.stdin, holder.stdout):
            if stream:
                stream.close()
