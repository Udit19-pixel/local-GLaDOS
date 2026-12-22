from typing import FrozenSet, Tuple

import psutil

from glados.config import Config
from glados.models import Event, launch_event


def snapshot_processes() -> FrozenSet[Tuple[int, str]]:
    """IO: a frozen snapshot of (pid, name) pairs."""
    return frozenset(
        (p.info["pid"], p.info["name"] or "")
        for p in psutil.process_iter(["pid", "name"])
    )


def is_interesting(name: str, cfg: Config) -> bool:
    return name.lower() in cfg.interesting_apps


def diff_launches(cfg: Config, prev: FrozenSet, cur: FrozenSet) -> list[Event]:
    """Pure: launch events for newly started, watched programs."""
    return [launch_event(name) for _, name in cur - prev
            if is_interesting(name, cfg)]