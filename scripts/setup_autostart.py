"""Run once: makes GLaDOS launch (hidden, no console window) at Windows logon.
Undo by deleting the printed .vbs file from the Startup folder."""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STARTUP_DIR = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup"
VBS_PATH = STARTUP_DIR / "GLaDOS.vbs"


def find_pythonw() -> Path:
    venv_pythonw = PROJECT_ROOT / ".venv/Scripts/pythonw.exe"
    if venv_pythonw.exists():
        return venv_pythonw
    return Path(sys.executable).with_name("pythonw.exe")


def main() -> None:
    pythonw = find_pythonw()
    main_py = PROJECT_ROOT / "main.py"
    # WScript.Shell.Run with window style 0 and waitOnReturn 0 = fire-and-forget, no window.
    vbs = (
        'Set shell = CreateObject("WScript.Shell")\r\n'
        f'shell.Run """{pythonw}"" ""{main_py}""", 0, False\r\n'
    )
    VBS_PATH.write_text(vbs)
    print(f"Installed: {VBS_PATH}")
    print("GLaDOS will now start automatically at your next Windows logon.")
    print(f"To undo: delete {VBS_PATH}")


if __name__ == "__main__":
    main()
