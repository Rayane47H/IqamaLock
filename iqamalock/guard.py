"""Strict mode's helper.

While strict mode is on, a second small copy of the app runs and starts the
main one again if it gets closed. Outside strict mode it is not running.
"""

from __future__ import annotations

import os
import time

from . import system
from .config import Config, data_dir


def _read_pid(name: str) -> int:
    try:
        return int((data_dir() / name).read_text())
    except (OSError, ValueError):
        return 0


def _write_pid(name: str) -> None:
    (data_dir() / name).write_text(str(os.getpid()))


def register_main() -> None:
    _write_pid("main.pid")


def ensure(config: Config) -> None:
    """Called by the main app from time to time."""
    if config.strict_active() and not system.process_alive(_read_pid("guard.pid")):
        system.launch("--guard")


def run() -> None:
    if system.process_alive(_read_pid("guard.pid")):
        return
    _write_pid("guard.pid")
    starts: list[float] = []
    while Config().strict_active():
        if not system.process_alive(_read_pid("main.pid")):
            now = time.monotonic()
            starts = [t for t in starts if now - t < 60]
            if len(starts) < 3:         # do not loop if the app cannot start
                starts.append(now)
                system.launch("--hidden")
                time.sleep(8)
        time.sleep(2)
