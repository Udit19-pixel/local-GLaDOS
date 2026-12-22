from dataclasses import dataclass, field
from typing import NamedTuple


class Event(NamedTuple):
    kind: str
    text: str


@dataclass(frozen=True)
class GateState:
    last_any: float = 0.0
    last_by_kind: dict = field(default_factory=dict)


GREETING = "Oh. It's you. Try not to break anything. I'm watching."
GOODBYE = "Goodbye. The Enrichment Center thanks you for your participation."


# Pure event builders. Only the first 40 characters of a window title are kept,
# since titles can contain private information.

def window_event(title: str) -> Event:
    return Event("window", f"User switched to a window titled '{title[:40]}'")


def launch_event(name: str) -> Event:
    return Event("launch", f"User launched the program {name}")


def file_event(name: str) -> Event:
    return Event("file", f"A new file appeared in Downloads: {name}")