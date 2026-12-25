"""System tray icon. Menu clicks become commands on a queue for the UI thread."""

import queue

import pystray

from typing import Any
from PIL import Image, ImageDraw

from glados.overlay import (ASSET_PATH, EYE_CX, EYE_CY, PUPIL_OUTER, PUPIL_CORE,
                            PUPIL_HILITE, RING_COLOR, CORE_COLOR, HILITE_COLOR)

CROP_HALF = 45


def make_icon_image(size: int = 64) -> Image.Image:
    """Crops the eye from the real GLaDOS face for the tray icon. glados_face.png
    has the pupil erased (overlay.py's animation base), so it's painted back on,
    static and centered, the same way overlay.py draws it each frame."""
    face = Image.open(ASSET_PATH).convert("RGBA")
    draw = ImageDraw.Draw(face)
    draw.ellipse((EYE_CX - PUPIL_OUTER, EYE_CY - PUPIL_OUTER,
                 EYE_CX + PUPIL_OUTER, EYE_CY + PUPIL_OUTER), fill=RING_COLOR)
    draw.ellipse((EYE_CX - PUPIL_CORE, EYE_CY - PUPIL_CORE,
                 EYE_CX + PUPIL_CORE, EYE_CY + PUPIL_CORE), fill=CORE_COLOR)
    draw.ellipse((EYE_CX - PUPIL_HILITE - 2, EYE_CY - PUPIL_HILITE - 3,
                 EYE_CX + PUPIL_HILITE - 2, EYE_CY + PUPIL_HILITE - 3), fill=HILITE_COLOR)

    box = (EYE_CX - CROP_HALF, EYE_CY - CROP_HALF, EYE_CX + CROP_HALF, EYE_CY + CROP_HALF)
    return face.crop(box).resize((size, size), Image.LANCZOS)


def build_tray(commands: queue.Queue) -> Any:
    menu = pystray.Menu(
        pystray.MenuItem("Show GLaDOS", lambda icon, item: commands.put("show"), default=True),
        pystray.MenuItem("Hide GLaDOS", lambda icon, item: commands.put("hide")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda icon, item: commands.put("quit")),
    )
    return pystray.Icon("glados", make_icon_image(), "GLaDOS", menu)