"""System tray icon. Menu clicks become commands on a queue for the UI thread."""

import queue

import pystray

from typing import Any
from PIL import Image, ImageDraw

ORANGE = (255, 122, 26, 255)
DARK = (7, 9, 12, 255)


def make_icon_image(size: int = 64) -> Image.Image:
    """Draws a simple eye icon so no image file is needed."""
    img = Image.new("RGBA", (size, size), DARK)
    draw = ImageDraw.Draw(img)
    pad = size // 8
    draw.ellipse((pad, pad + size // 6, size - pad, size - pad - size // 6), fill=ORANGE)
    c = size // 2
    r = size // 8
    draw.ellipse((c - r, c - r, c + r, c + r), fill=(255, 243, 224, 255))
    return img


def build_tray(commands: queue.Queue) -> Any:
    menu = pystray.Menu(
        pystray.MenuItem("Show GLaDOS", lambda icon, item: commands.put("show"), default=True),
        pystray.MenuItem("Hide GLaDOS", lambda icon, item: commands.put("hide")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda icon, item: commands.put("quit")),
    )
    return pystray.Icon("glados", make_icon_image(), "GLaDOS", menu)