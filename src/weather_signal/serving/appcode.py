"""The App's own modules (`app/ws_ui`), imported from the checkout so each rule has one copy."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

APP = Path(__file__).resolve().parents[3] / "app"


def module(name: str) -> ModuleType:
    if not (APP / "ws_ui" / f"{name}.py").is_file():
        raise ModuleNotFoundError(f"{APP}/ws_ui/{name}.py: run from the repository checkout")
    if str(APP) not in sys.path:
        sys.path.insert(0, str(APP))
    return importlib.import_module(f"ws_ui.{name}")
