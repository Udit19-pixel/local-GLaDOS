"""Composition root: builds the pieces and wires them together."""

import queue
import threading
import time

from glados.brain import react
from glados.config import Config
from glados.models import GREETING
from glados.pipeline import comment_loop
from glados.runtime import make_watcher, start_daemon
from glados.sensors.downloads import start_downloads_observer
from glados.sensors.processes import diff_launches, snapshot_processes
from glados.sensors.window import active_window_title, diff_window
from glados.voice.input import load_stt, voice_loop
from glados.voice.output import speaker_loop
from functools import partial


def start_auto_comments(cfg: Config, events_q: queue.Queue,
                        speech_q: queue.Queue) -> None:
    emit = events_q.put
    start_daemon(comment_loop, cfg, events_q, speech_q, react)
    start_downloads_observer(cfg, emit)
    start_daemon(make_watcher(active_window_title, diff_window,
                              emit, cfg.window_poll_s))
    start_daemon(make_watcher(snapshot_processes,
                              partial(diff_launches, cfg),
                              emit, cfg.process_poll_s))


def run(cfg: Config = Config()) -> None:
    events_q: queue.Queue = queue.Queue()
    speech_q: queue.Queue = queue.Queue()
    speaking = threading.Event()

    start_daemon(speaker_loop, cfg, speech_q, speaking)

    if cfg.enable_auto_comments:
        start_auto_comments(cfg, events_q, speech_q)

    speech_q.put(GREETING)

    if cfg.enable_voice:
        voice_loop(cfg, load_stt(cfg), speech_q, speaking)
    else:
        while True:                 # comment-only mode
            time.sleep(1)