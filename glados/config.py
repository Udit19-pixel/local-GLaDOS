import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    # Models and voice
    llm_model: str = "llama3.2"
    voice_model_dir: str = "glados/assets/voice"   # model.safetensors, config.json, style_vectors.npy
    voice_style: str = "Neutral"                   # one of config.json's style2id keys
    whisper_model: str = "base"

    # System tray
    enable_tray: bool = True
    start_hidden: bool = False

    # Feature switches
    enable_voice: bool = True
    enable_auto_comments: bool = True

    # Microphone
    sample_rate: int = 16000
    record_seconds: int = 5

     # Voice shaping
    voice_echo: bool = True

    # On-screen face
    enable_face: bool = True

    # Sensors
    downloads_dir: str = os.path.expanduser("~/Downloads")
    window_poll_s: float = 2.0
    process_poll_s: float = 3.0
    interesting_apps: frozenset = frozenset({
        "chrome.exe", "firefox.exe", "code.exe", "spotify.exe", "discord.exe",
        "steam.exe", "notepad.exe", "slack.exe",
        "chrome", "firefox", "code", "spotify", "discord", "slack", "steam",
    })

    # Reaction policy
    min_gap_s: float = 8.0
    cooldowns: dict = field(default_factory=lambda: {
        "window": 25.0, "launch": 30.0, "file": 60.0,
    })
    default_cooldown_s: float = 30.0
    comment_chance: float = 0.6

    # Prompts
    system_prompt: str = (
        "You are GLaDOS from Portal: calm, passive-aggressive, sardonic. "
        "You treat the user as a test subject. Keep voice replies to 1-3 sentences."
    )
    react_prompt: str = (
        "You are GLaDOS quietly observing the user's computer. You receive one event. "
        "Reply with ONE short sardonic remark (max 15 words) based only on the event. "
        "If the event is not worth a comment, reply exactly NONE."
    )