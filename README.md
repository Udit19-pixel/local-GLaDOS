# GLaDOS Local

A local, voice-enabled desktop companion inspired by GLaDOS from *Portal*. It watches for basic activity on your computer (window switches, newly launched programs, new downloads), comments on it in her voice, and can hold a spoken conversation. Everything runs on your machine: the language model, speech recognition, and text-to-speech.

## Features

- **Automatic commentary:** Reacts to window changes, launched apps, and finished downloads, with rate limiting so she doesn't narrate every click.
- **Voice conversation:** Speak into your microphone and she replies aloud (Whisper for speech-to-text).
- **Local LLM:** Uses [Ollama](https://ollama.com) with `llama3.2`, so no cloud API is needed.
- **Voice shaping:** Piper TTS with pitch lowering and a light echo for a more GLaDOS-like sound.
- **On-screen face:** A small animated window with an eye and an equalizer that moves while she talks.
- **System tray:** Show, hide, or quit from the notification area without closing the app.

## Requirements

- Windows 10/11 (Linux with X11 also works for window detection; see [Linux notes](#linux-notes))
- Python 3.12 (Python 3.13 and newer may lack prebuilt wheels for some dependencies)
- [Ollama](https://ollama.com) installed and running
- A microphone and speakers (or set `enable_voice = False`)

## Project structure

```
glados-local/
├── main.py                        # entry point
├── requirements.txt
├── en_US-lessac-medium.onnx       # Piper voice model (downloaded, not committed)
├── en_US-lessac-medium.onnx.json  # Piper voice config (downloaded, not committed)
└── glados/
    ├── app.py                     # composition root: wires everything together
    ├── config.py                  # all settings in one frozen dataclass
    ├── models.py                  # event types and pure event builders
    ├── policy.py                  # pure rate limiting and reply parsing
    ├── pipeline.py                # events -> comments
    ├── brain.py                   # Ollama calls
    ├── runtime.py                 # thread helpers and generic poller
    ├── overlay.py                 # borderless desktop overlay with the real GLaDOS face (main thread)
    ├── tray.py                    # system tray icon
    ├── assets/
    │   └── glados_face.png        # cutout used by overlay.py
    ├── sensors/
    │   ├── window.py              # active window detection
    │   ├── processes.py           # process launch detection
    │   └── downloads.py           # Downloads folder watcher
    └── voice/
        ├── input.py               # microphone and speech-to-text
        ├── output.py              # text-to-speech and playback
        └── effects.py             # pure audio effects
```

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/Udit19-pixel/local-GLaDOS.git
cd local-GLaDOS
git checkout release/dev
```

### 2. Create a virtual environment

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 3. Install Ollama and the model

```powershell
ollama pull llama3.2
```

Ollama runs in the background after installation. If you get `connection refused`, start it with `ollama serve`.

### 4. Download the Piper voice model

Run these from the project root:

```powershell
$BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium"
Invoke-WebRequest "$BASE/en_US-lessac-medium.onnx" -OutFile en_US-lessac-medium.onnx
Invoke-WebRequest "$BASE/en_US-lessac-medium.onnx.json" -OutFile en_US-lessac-medium.onnx.json
```

The `.onnx` file is about 60 MB. Both files must be in the project root.

### 5. Run

```powershell
python main.py
```

On first run, Whisper downloads its `base` speech model.

### 6. (Optional) Start automatically at Windows logon

```powershell
python scripts\setup_autostart.py
```

Drops a hidden launcher in your Startup folder. To undo, delete the `.vbs` file the script prints the path to.

## Configuration

All settings live in `glados/config.py`:

| Setting | Default | Purpose |
|---|---|---|
| `llm_model` | `llama3.2` | Ollama model name |
| `voice_model` | `en_US-lessac-medium.onnx` | Piper voice file |
| `enable_voice` | `True` | Microphone conversation on/off |
| `enable_auto_comments` | `True` | Automatic remarks on/off |
| `enable_face` | `True` | Show the face window |
| `enable_tray` | `True` | Show the tray icon |
| `start_hidden` | `False` | Start minimized to the tray |
| `voice_pitch` | `0.88` | Below 1 lowers the pitch |
| `voice_length_scale` | `1.15` | Above 1 slows speech |
| `voice_echo` | `True` | Light echo effect |
| `downloads_dir` | `~/Downloads` | Folder to watch for new files |
| `interesting_apps` | (set) | Process names that trigger launch comments |
| `min_gap_s`, `cooldowns`, `comment_chance` | see file | Controls how often she speaks |

To change her personality, edit `system_prompt` (for conversation) and `react_prompt` (for automatic comments).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `LLM error:` | Ollama isn't running. Start the app or run `ollama serve`. |
| `Speech error:` with a missing file | The `.onnx` or `.onnx.json` file isn't in the project root. |
| `Speech error:` with a `synthesize_wav` error | Run `pip install -U piper-tts`. |
| Pylance "Variable not allowed in type expression" | Known Pylance warning for runtime-selected classes (watchdog, pystray). The code runs fine. |
| Recording picks up GLaDOS | Use headphones. |
| No window comments on Linux | Use an X11 session and install `xdotool`. |
| Tray icon missing | Check the taskbar overflow (`^`) and drag the icon out. |