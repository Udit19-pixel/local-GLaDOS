"""Generic concurrency helpers. No knowledge of GLaDOS-specific behavior."""

import queue
import threading
import time
from typing import Callable, Iterator


def drain(q: queue.Queue) -> Iterator:
    """Turns a blocking queue into an infinite iterator."""
    while True:
        yield q.get()


def start_daemon(target: Callable, *args) -> threading.Thread:
    thread = threading.Thread(target=target, args=args, daemon=True)
    thread.start()
    return thread


def make_watcher(sample: Callable, diff: Callable,
                 emit: Callable, interval: float) -> Callable[[], None]:
    """
    Builds a thread target that polls `sample`, computes changes with the
    pure `diff(prev, cur)`, and publishes each change through `emit`.
    """
    def run():
        prev = sample()
        while True:
            time.sleep(interval)
            cur = sample()
            for event in diff(prev, cur):
                emit(event)
            prev = cur
    return run