"""The Mac's Databricks Connect session, in a process whose local zone is UTC."""

from __future__ import annotations

import os
import time
from typing import Any


def pin_utc() -> None:
    """Connect collects and binds naive TIMESTAMPs in the process zone, which no session conf reaches."""
    os.environ["TZ"] = "UTC"
    time.tzset()


def session(profile: str | None) -> Any:
    """A serverless session on `profile`, or on the default Connect config when it is `None`."""
    from databricks.connect import DatabricksSession

    pin_utc()
    b = DatabricksSession.builder
    return (b.profile(profile) if profile else b).serverless().getOrCreate()
