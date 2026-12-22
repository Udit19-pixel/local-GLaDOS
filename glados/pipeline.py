"""Turns a stream of events into a stream of spoken comments."""

import queue
import random
import time
from typing import Callable, Iterable, Iterator, Optional

from glados.config import Config
from glados.models import Event, GateState
from glados.policy import gate_allows, mark_spoken
from glados.runtime import drain


def comment_stream(cfg: Config, events: Iterable[Event],
                   react: Callable[[Config, str], Optional[str]]) -> Iterator[str]:
    state = GateState()
    for event in events:
        now, roll = time.time(), random.random()
        if not gate_allows(cfg, state, event.kind, now, roll):
            continue
        comment = react(cfg, event.text)
        if comment is None:
            continue
        state = mark_spoken(state, event.kind, time.time())
        yield comment


def comment_loop(cfg: Config, events_q: queue.Queue, speech_q: queue.Queue,
                 react: Callable[[Config, str], Optional[str]]) -> None:
    for comment in comment_stream(cfg, drain(events_q), react):
        print("GLaDOS (auto):", comment)
        speech_q.put(comment)