"""Everything that talks to the local LLM through Ollama."""

from typing import Optional, Tuple

import ollama

from glados.config import Config
from glados.policy import parse_reaction


def build_react_messages(cfg: Config, event_text: str) -> list:
    return [
        {"role": "system", "content": cfg.react_prompt},
        {"role": "user", "content": event_text},
    ]


def react(cfg: Config, event_text: str) -> Optional[str]:
    """Asks the model for a one-line remark, or None to stay silent."""
    try:
        response = ollama.chat(model=cfg.llm_model,
                               messages=build_react_messages(cfg, event_text))
    except Exception as e:
        print("LLM error:", e)
        return None
    return parse_reaction(response["message"]["content"])


def chat_turn(cfg: Config, history: tuple, user_text: str) -> Tuple[str, tuple]:
    """Returns (reply, new_history). The history is never mutated."""
    new_history = history + ({"role": "user", "content": user_text},)
    response = ollama.chat(
        model=cfg.llm_model,
        messages=[{"role": "system", "content": cfg.system_prompt}, *new_history],
    )
    reply = response["message"]["content"]
    return reply, new_history + ({"role": "assistant", "content": reply},)