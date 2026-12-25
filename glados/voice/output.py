"""Text-to-speech with the real GLaDOS voice model (Style-Bert-VITS2), shaped by
effects and played with sounddevice (IO)."""

import queue
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
import sounddevice as sd
import torch
from style_bert_vits2.constants import Languages
from style_bert_vits2.nlp import bert_models
from style_bert_vits2.tts_model import TTSModel

from glados.config import Config
from glados.runtime import drain
from glados.voice.effects import glados_filter

_BERT_MODEL = "microsoft/deberta-v3-large"
_bert_loaded = False


def _ensure_bert_loaded() -> None:
    global _bert_loaded
    if not _bert_loaded:
        bert_models.load_model(Languages.EN, _BERT_MODEL)
        bert_models.load_tokenizer(Languages.EN, _BERT_MODEL)
        _bert_loaded = True


@lru_cache(maxsize=1)
def load_voice(model_dir: str) -> TTSModel:
    _ensure_bert_loaded()
    d = Path(model_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return TTSModel(model_path=d / "model.safetensors", config_path=d / "config.json",
                    style_vec_path=d / "style_vectors.npy", device=device)


def synthesize(cfg: Config, text: str) -> tuple:
    model = load_voice(cfg.voice_model_dir)
    sr, audio = model.infer(text, language=Languages.EN, style=cfg.voice_style)
    return sr, audio.astype(np.float32) / 32768.0   # model returns int16 PCM


def play_file(cfg: Config, sr: int, audio) -> None:
    shaped = glados_filter(audio, sr, cfg.voice_echo)
    sd.play(shaped, sr)
    sd.wait()


def speak(cfg: Config, text: str, speaking: threading.Event,
         subtitles_q: queue.Queue = None) -> None:
    if subtitles_q is not None:
        subtitles_q.put(text)
    speaking.set()
    try:
        sr, audio = synthesize(cfg, text)
        play_file(cfg, sr, audio)
    except Exception as e:
        print("Speech error:", e)
    finally:
        speaking.clear()


def _warm_output_device() -> None:
    """The output device can take a moment to wake up on its first use, clipping
    the start of whatever plays first. Priming it with silence avoids that."""
    try:
        sd.play(np.zeros(100, dtype=np.float32), 44100)
        sd.wait()
    except Exception:
        pass


def speaker_loop(cfg: Config, speech_q: queue.Queue,
                 speaking: threading.Event, subtitles_q: queue.Queue = None) -> None:
    _warm_output_device()
    for text in drain(speech_q):
        speak(cfg, text, speaking, subtitles_q)
