import subprocess
import sys

from glados.models import Event, window_event


def active_window_title() -> str:
    """IO: reads the currently focused window title on this OS."""
    try:
        if sys.platform == "win32":
            import pygetwindow as gw
            w = gw.getActiveWindow()
            return w.title if w else ""
        if sys.platform == "darwin":
            script = ('tell application "System Events" to get name of '
                      'first process whose frontmost is true')
            out = subprocess.run(["osascript", "-e", script],
                                 capture_output=True, text=True, timeout=3)
            return out.stdout.strip()
        out = subprocess.run(["xdotool", "getactivewindow", "getwindowname"],
                             capture_output=True, text=True, timeout=3)
        return out.stdout.strip()
    except Exception:
        return ""


def diff_window(prev: str, cur: str) -> list[Event]:
    """Pure: emits an event only when the focused window changes."""
    return [window_event(cur)] if cur and cur != prev else []