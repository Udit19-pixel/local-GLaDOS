"""Pure audio effects layered on top of the GLaDOS voice model's output."""

import numpy as np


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


def glados_filter(samples: np.ndarray, sr: int, echo: bool) -> np.ndarray:
    return add_echo(samples, sr) if echo else samples