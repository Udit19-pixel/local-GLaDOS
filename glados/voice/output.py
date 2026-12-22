"""Text-to-speech with piper-tts and playback with sounddevice (IO)."""

import os
import queue
import tempfile
import threading
import wave
from functools import lru_cache

import sounddevice as sd
import soundfile as sf
from piper_tts import PiperVoice

from glados.config import Config
from glados.runtime import drain


@lru_cache(maxsize=1)
def load_voice(model_path: str) -> PiperVoice:
    """Loads the voice once and reuses it for every reply."""
    return PiperVoice.load(model_path)


def synthesize(cfg: Config, text: str) -> str:
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    voice = load_voice(cfg.voice_model)
    with wave.open(path, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    return path


def play_file(path: str) -> None:
    data, sr = sf.read(path)
    sd.play(data, sr)
    sd.wait()


def speak(cfg: Config, text: str, speaking: threading.Event) -> None:
    speaking.set()
    path = None
    try:
        path = synthesize(cfg, text)
        play_file(path)
    except Exception as e:
        print("Speech error:", e)
    finally:
        if path and os.path.exists(path):
            os.remove(path)
        speaking.clear()


def speaker_loop(cfg: Config, speech_q: queue.Queue,
                 speaking: threading.Event) -> None:
    for text in drain(speech_q):
        speak(cfg, text, speaking)