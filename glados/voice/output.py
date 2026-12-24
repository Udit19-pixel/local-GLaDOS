"""Text-to-speech with piper-tts, shaped by effects, played with sounddevice (IO)."""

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
from glados.voice.effects import glados_filter

try:
    from piper_tts import SynthesisConfig
except ImportError:
    SynthesisConfig = None


@lru_cache(maxsize=1)
def load_voice(model_path: str) -> PiperVoice:
    return PiperVoice.load(model_path)


def synthesize(cfg: Config, text: str) -> str:
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    voice = load_voice(cfg.voice_model)
    with wave.open(path, "wb") as wav_file:
        if SynthesisConfig is not None:
            syn = SynthesisConfig(length_scale=cfg.voice_length_scale)
            voice.synthesize_wav(text, wav_file, syn_config=syn)
        else:
            voice.synthesize_wav(text, wav_file)
    return path


def play_file(cfg: Config, path: str) -> None:
    data, sr = sf.read(path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    shaped = glados_filter(data, sr, cfg.voice_pitch, cfg.voice_echo)
    sd.play(shaped, sr)
    sd.wait()


def speak(cfg: Config, text: str, speaking: threading.Event,
         subtitles_q: queue.Queue = None) -> None:
    if subtitles_q is not None:
        subtitles_q.put(text)
    speaking.set()
    path = None
    try:
        path = synthesize(cfg, text)
        play_file(cfg, path)
    except Exception as e:
        print("Speech error:", e)
    finally:
        if path and os.path.exists(path):
            os.remove(path)
        speaking.clear()


def speaker_loop(cfg: Config, speech_q: queue.Queue,
                 speaking: threading.Event, subtitles_q: queue.Queue = None) -> None:
    for text in drain(speech_q):
        speak(cfg, text, speaking, subtitles_q)