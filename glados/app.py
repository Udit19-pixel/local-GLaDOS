"""Composition root: builds the pieces and wires them together."""

import queue
import threading
import time
from functools import partial

from glados.brain import react
from glados.config import Config
from glados.models import GREETING
from glados.pipeline import comment_loop
from glados.runtime import make_watcher, start_daemon
from glados.sensors.downloads import start_downloads_observer
from glados.sensors.processes import diff_launches, snapshot_processes
from glados.sensors.window import active_window_title, diff_window
from glados.overlay import run_overlay
from glados.tray import build_tray
from glados.voice.input import load_stt, voice_loop
from glados.voice.output import speaker_loop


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
    tray_q: queue.Queue = queue.Queue()
    subtitles_q: queue.Queue = queue.Queue()
    speaking = threading.Event()

    start_daemon(speaker_loop, cfg, speech_q, speaking, subtitles_q)

    if cfg.enable_auto_comments:
        start_auto_comments(cfg, events_q, speech_q)

    speech_q.put(GREETING)

    if cfg.enable_voice:
        stt = load_stt(cfg)
        start_daemon(voice_loop, cfg, stt, speech_q, speaking)

    if not cfg.enable_face:
        while True:
            time.sleep(1)

    icon = None
    if cfg.enable_tray:
        icon = build_tray(tray_q)
        icon.run_detached()          # tray runs in its own thread

    # Blocks on the main thread until the Quit menu item is chosen.
    run_overlay(speaking, tray_q, subtitles_q,
               start_hidden=cfg.start_hidden and cfg.enable_tray)

    if icon is not None:
        icon.stop()

    # A plain return isn't enough: torch's CUDA context leaves native threads
    # that can hang interpreter shutdown on Windows (same reason voice_loop's
    # "goodbye" path uses this instead of just returning).
    import os
    os._exit(0)