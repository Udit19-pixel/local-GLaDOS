"""Microphone capture and speech-to-text with faster-whisper (IO)."""

import queue
import threading
import time

import sounddevice as sd
from faster_whisper import WhisperModel

from glados.brain import chat_turn
from glados.config import Config
from glados.models import GOODBYE


def load_stt(cfg: Config) -> WhisperModel:
    return WhisperModel(cfg.whisper_model, device="cpu", compute_type="int8")


def record(cfg: Config):
    audio = sd.rec(int(cfg.record_seconds * cfg.sample_rate),
                   samplerate=cfg.sample_rate, channels=1, dtype="float32")
    sd.wait()
    return audio.flatten()


def transcribe(stt: WhisperModel, audio) -> str:
    # vad_filter skips segments with no detected speech, so silence/background
    # noise doesn't get hallucinated into text like ". . . ." or "Thank you."
    segments, _ = stt.transcribe(audio, language="en", vad_filter=True)
    return " ".join(s.text for s in segments).strip()


def wait_until_quiet(speaking: threading.Event, speech_q: queue.Queue) -> None:
    """Don't record while GLaDOS is talking or has replies queued."""
    while speaking.is_set() or not speech_q.empty():
        time.sleep(0.2)


def voice_loop(cfg: Config, stt: WhisperModel, speech_q: queue.Queue,
               speaking: threading.Event) -> None:
    history: tuple = ()
    while True:
        wait_until_quiet(speaking, speech_q)
        text = transcribe(stt, record(cfg))
        if not text or not any(c.isalpha() for c in text):
            continue
        if len(text.split()) < 2:
            continue
        print("You:", text)
        if "goodbye" in text.lower():
            speech_q.put(GOODBYE)
            time.sleep(4)
            import os
            os._exit(0)
        reply, history = chat_turn(cfg, history, text)
        print("GLaDOS:", reply)
        speech_q.put(reply)