# GLaDOS Local

A local, voice-enabled desktop companion inspired by GLaDOS from *Portal*. It watches for basic activity on your computer (window switches, newly launched programs, new downloads), comments on it in her voice, and can hold a spoken conversation. Everything runs on your machine: the language model, speech recognition, and text-to-speech.

## Features

- **Automatic commentary:** Reacts to window changes, launched apps, and finished downloads, with rate limiting so she doesn't narrate every click.
- **Voice conversation:** Speak into your microphone and she replies aloud (Whisper for speech-to-text, with voice-activity detection so silence and background noise aren't mistaken for speech).
- **Local LLM:** Uses [Ollama](https://ollama.com) with `llama3.2`, so no cloud API is needed.
- **Voice:** The actual GLaDOS voice model ([Style-Bert-VITS2](https://github.com/litagin02/Style-Bert-VITS2), trained on her lines), with a light echo for a test-chamber feel.
- **On-screen face:** A borderless overlay of GLaDOS's real head, pinned to a screen corner, with an animated eye that blinks and drifts.
- **System tray:** Show, hide, or quit from the notification area, with an icon cropped from her own eye.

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
    │   ├── glados_face.png        # cutout used by overlay.py
    │   └── voice/                 # GLaDOS voice model (downloaded, not committed)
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

### 4. Install torch and download the GLaDOS voice model

`style-bert-vits2` needs PyTorch; install the CUDA build if you have an NVIDIA GPU (much faster), otherwise the CPU build:

```powershell
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121   # NVIDIA GPU
# or: pip install torch torchaudio                                               # CPU only
```

Then fetch the voice model with the `hf` CLI (from `huggingface_hub`):

```powershell
hf download WarriorMama777/GLaDOS_TTS `
  "Models/Style-Bert_VITS2/Portal_GLaDOS_v1/Portal_GLaDOS_v1_e782_s50000.safetensors" `
  "Models/Style-Bert_VITS2/Portal_GLaDOS_v1/config.json" `
  "Models/Style-Bert_VITS2/Portal_GLaDOS_v1/style_vectors.npy" `
  --local-dir glados\assets\voice
Move-Item "glados\assets\voice\Models\Style-Bert_VITS2\Portal_GLaDOS_v1\Portal_GLaDOS_v1_e782_s50000.safetensors" "glados\assets\voice\model.safetensors"
Move-Item "glados\assets\voice\Models\Style-Bert_VITS2\Portal_GLaDOS_v1\config.json" "glados\assets\voice\config.json"
Move-Item "glados\assets\voice\Models\Style-Bert_VITS2\Portal_GLaDOS_v1\style_vectors.npy" "glados\assets\voice\style_vectors.npy"
Remove-Item -Recurse "glados\assets\voice\Models"
```

The safetensors file is about 190 MB. First run also downloads an English BERT model (`microsoft/deberta-v3-large`, ~1.7 GB) that the voice model needs for text understanding.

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
| `voice_model_dir` | `glados/assets/voice` | Folder with model.safetensors/config.json/style_vectors.npy |
| `voice_style` | `Neutral` | One of config.json's styles: Neutral, Standard, Deep, Light, Standard_02 |
| `enable_voice` | `True` | Microphone conversation on/off |
| `enable_auto_comments` | `True` | Automatic remarks on/off |
| `enable_face` | `True` | Show the face window |
| `enable_tray` | `True` | Show the tray icon |
| `start_hidden` | `False` | Start minimized to the tray |
| `voice_echo` | `True` | Light echo effect |
| `downloads_dir` | `~/Downloads` | Folder to watch for new files |
| `interesting_apps` | (set) | Process names that trigger launch comments |
| `min_gap_s`, `cooldowns`, `comment_chance` | see file | Controls how often she speaks |

To change her personality, edit `system_prompt` (for conversation) and `react_prompt` (for automatic comments).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `LLM error:` | Ollama isn't running. Start the app or run `ollama serve`. |
| `Speech error:` with a missing file | `model.safetensors`/`config.json`/`style_vectors.npy` aren't in `glados/assets/voice`. |
| Voice is very slow (tens of seconds per line) | Running on CPU. Install the CUDA build of torch if you have an NVIDIA GPU. |
| Pylance "Variable not allowed in type expression" | Known Pylance warning for runtime-selected classes (watchdog, pystray). The code runs fine. |
| Recording picks up GLaDOS | Use headphones. |
| No window comments on Linux | Use an X11 session and install `xdotool`. |
| Tray icon missing | Check the taskbar overflow (`^`) and drag the icon out. |

## Credits

GLaDOS and her voice are the property of Valve Corporation (*Portal*), performed by Ellen McLain. Nothing here is affiliated with or endorsed by Valve; this is a fan project for personal, non-commercial use.

- [Ollama](https://ollama.com) / [`llama3.2`](https://ollama.com/library/llama3.2) — the local language model.
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — speech-to-text.
- [`WarriorMama777/GLaDOS_TTS`](https://huggingface.co/WarriorMama777/GLaDOS_TTS) — the GLaDOS voice checkpoint used here (`Portal_GLaDOS_v1`), trained on her [Portal voice lines](https://theportalwiki.com/wiki/GLaDOS_voice_lines_(Portal)); distributed under CreativeML Open RAIL-M.
- [Style-Bert-VITS2](https://github.com/litagin02/Style-Bert-VITS2) — the TTS architecture/library that runs the voice checkpoint above.
- [`microsoft/deberta-v3-large`](https://huggingface.co/microsoft/deberta-v3-large) — the BERT model Style-Bert-VITS2 uses for English text understanding.
- The on-screen face in `glados/assets/` is cropped from a screenshot of GLaDOS in *Portal*, background-removed for the overlay. It's included for personal use only and isn't meant for redistribution.