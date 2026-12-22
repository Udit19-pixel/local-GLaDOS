"""Pure audio effects that shape the Piper voice into something more GLaDOS-like."""

import numpy as np


def pitch_shift(samples: np.ndarray, factor: float) -> np.ndarray:
    """Changes pitch by resampling. factor < 1 lowers the pitch and slows speech."""
    new_len = int(len(samples) / factor)
    old_x = np.linspace(0.0, 1.0, len(samples))
    new_x = np.linspace(0.0, 1.0, new_len)
    return np.interp(new_x, old_x, samples).astype(np.float32)


def add_echo(samples: np.ndarray, sr: int,
             delay_s: float = 0.06, decay: float = 0.35, taps: int = 3) -> np.ndarray:
    """Adds a few decaying copies of the signal to suggest a large chamber."""
    delay = int(sr * delay_s)
    out = np.zeros(len(samples) + delay * taps, dtype=np.float32)
    out[:len(samples)] = samples
    for i in range(1, taps + 1):
        start = delay * i
        out[start:start + len(samples)] += samples * (decay ** i)
    return np.clip(out, -1.0, 1.0)


def glados_filter(samples: np.ndarray, sr: int, pitch: float, echo: bool) -> np.ndarray:
    shaped = pitch_shift(samples, pitch)
    return add_echo(shaped, sr) if echo else shaped