from typing import Optional

from glados.config import Config
from glados.models import GateState


def cooldown_for(cfg: Config, kind: str) -> float:
    return cfg.cooldowns.get(kind, cfg.default_cooldown_s)


def gate_allows(cfg: Config, state: GateState, kind: str,
                now: float, roll: float) -> bool:
    """Pure decision: may this event produce a comment right now?"""
    return (
        now - state.last_any >= cfg.min_gap_s
        and now - state.last_by_kind.get(kind, 0.0) >= cooldown_for(cfg, kind)
        and roll <= cfg.comment_chance
    )


def mark_spoken(state: GateState, kind: str, now: float) -> GateState:
    """Returns a new state. The old one is never mutated."""
    return GateState(last_any=now, last_by_kind={**state.last_by_kind, kind: now})


def parse_reaction(raw: str) -> Optional[str]:
    out = raw.strip()
    if not out or out.upper().startswith("NONE"):
        return None
    return out