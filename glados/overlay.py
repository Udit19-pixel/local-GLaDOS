"""Floating desktop overlay: the real GLaDOS head (glados/assets/glados_face.png),
borderless and pinned to the top-left corner, with an animated pupil and a
test-chamber subtitle bar. Must run on the main thread (tkinter requirement)."""

import math
import os
import queue
import random
import threading
import time
import tkinter as tk
from typing import Tuple

from PIL import Image, ImageDraw, ImageTk

ASSET_PATH = os.path.join(os.path.dirname(__file__), "assets", "glados_face.png")
KEY = "#000001"              # made fully transparent on Windows

# Pupil anchor and animation radii, tuned to glados_face.png's cropped/scaled pixels.
EYE_CX, EYE_CY = 258, 157
PUPIL_OUTER, PUPIL_CORE, PUPIL_HILITE = 11, 6, 3
TALK_SWELL = 4
DRIFT = 5
RING_COLOR = (214, 132, 36)
CORE_COLOR = (255, 210, 80)
HILITE_COLOR = (255, 245, 212)

BAR_H = 72   # minimum height; grows to fit longer lines
BAR_BG = "#0d0f0c"
BAR_EDGE = "#5a3a1e"
BAR_TEXT = "#ffb35c"
BAR_DIM = "#6b4a26"
LABEL = "#c9793a"

FRAME_MS = 33
COMMAND_MS = 100
MIN_SUBTITLE_S = 3.0
TYPE_CPS = 38                # characters revealed per second


def subtitle_seconds(text: str) -> float:
    """Longer lines stay on screen longer."""
    return max(MIN_SUBTITLE_S, len(text) / TYPE_CPS + 2.0)


def _load_base() -> Image.Image:
    """Composite the cutout PNG onto the transparency key color once, so later
    frames only need to stamp the pupil on top (no per-frame alpha blending)."""
    face = Image.open(ASSET_PATH).convert("RGBA")
    key_rgb = tuple(int(KEY[i:i + 2], 16) for i in (1, 3, 5))
    bg = Image.new("RGBA", face.size, key_rgb + (255,))
    return Image.alpha_composite(bg, face).convert("RGB")


def run_overlay(speaking: threading.Event, commands: queue.Queue,
                subtitles: queue.Queue = None, pos: Tuple[int, int] = (20, 20),
                start_hidden: bool = False) -> None:
    base = _load_base()
    width, height = base.size
    init_total_h = height + BAR_H

    root = tk.Tk()
    root.overrideredirect(True)              # no title bar, no taskbar entry
    root.attributes("-topmost", True)
    root.configure(bg=KEY)
    root.geometry(f"{width}x{init_total_h}+{pos[0]}+{pos[1]}")
    try:
        root.attributes("-transparentcolor", KEY)
    except tk.TclError:
        pass

    canvas = tk.Canvas(root, width=width, height=init_total_h, bg=KEY, highlightthickness=0)
    canvas.pack()
    image_item = canvas.create_image(0, 0, anchor="nw")

    st = {"t": 0, "blink": 0, "hidden": False,
          "subtitle": "", "sub_start": 0.0, "sub_until": 0.0,
          "dx": 0, "dy": 0, "photo": None, "total_h": init_total_h}

    if start_hidden:
        root.withdraw()
        st["hidden"] = True

    def on_press(event):
        st["dx"], st["dy"] = event.x, event.y

    def on_drag(event):
        x = root.winfo_x() + event.x - st["dx"]
        y = root.winfo_y() + event.y - st["dy"]
        root.geometry(f"+{x}+{y}")

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)

    def draw_frame(t: int, talking: bool) -> Image.Image:
        frame = base.copy()
        if not talking and st["blink"] == 0 and random.random() < 0.012:
            st["blink"] = 6
        blinking = st["blink"] > 0
        if blinking:
            st["blink"] -= 1
            return frame   # base already shows the eye "closed" (housing, no pupil)

        drift_x = EYE_CX + DRIFT * math.sin(t * 0.03)
        drift_y = EYE_CY + DRIFT * 0.5 * math.sin(t * 0.021 + 1.0)
        outer = PUPIL_OUTER + (TALK_SWELL * abs(math.sin(t * 0.9)) if talking else 0)

        draw = ImageDraw.Draw(frame)
        draw.ellipse((drift_x - outer, drift_y - outer, drift_x + outer, drift_y + outer),
                     fill=RING_COLOR)
        draw.ellipse((drift_x - PUPIL_CORE, drift_y - PUPIL_CORE,
                     drift_x + PUPIL_CORE, drift_y + PUPIL_CORE), fill=CORE_COLOR)
        draw.ellipse((drift_x - PUPIL_HILITE - 2, drift_y - PUPIL_HILITE - 3,
                     drift_x + PUPIL_HILITE - 2, drift_y + PUPIL_HILITE - 3), fill=HILITE_COLOR)
        return frame

    def draw_subtitle_bar(talking: bool, now: float) -> None:
        box_top = height + 6
        canvas.create_text(18, box_top + 6, anchor="nw", fill=LABEL,
                           font=("Consolas", 9, "bold"),
                           text="ENRICHMENT CENTER // MONITOR", tag="ui")

        if st["subtitle"] and now < st["sub_until"]:
            elapsed = now - st["sub_start"]
            shown_chars = min(len(st["subtitle"]), int(elapsed * TYPE_CPS))
            text = "> " + st["subtitle"][:shown_chars]
            if shown_chars < len(st["subtitle"]) and int(now * 4) % 2 == 0:
                text += "_"
            color = BAR_DIM if random.random() < 0.02 else BAR_TEXT
        else:
            text = "> " + ("TRANSMITTING..." if talking else "AWAITING INPUT_")
            color = BAR_DIM

        text_id = canvas.create_text(18, box_top + 24, anchor="nw", width=width - 36,
                                     fill=color, font=("Consolas", 10), text=text, tag="ui")

        bbox = canvas.bbox(text_id)
        text_bottom = bbox[3] if bbox else box_top + 24
        box_bottom = max(box_top + BAR_H - 12, text_bottom + 10)

        rect_id = canvas.create_rectangle(10, box_top, width - 10, box_bottom,
                                          fill=BAR_BG, outline=BAR_EDGE, width=1, tag="ui")
        canvas.tag_lower(rect_id)   # behind the label/text, still above the face image

        new_total_h = box_bottom + 6
        if new_total_h != st["total_h"]:
            st["total_h"] = new_total_h
            root.geometry(f"{width}x{new_total_h}")
            canvas.config(height=new_total_h)

    def draw() -> None:
        canvas.delete("ui")
        t = st["t"]
        st["t"] += 1
        talking = speaking.is_set()
        now = time.time()

        frame = draw_frame(t, talking)
        st["photo"] = ImageTk.PhotoImage(frame)   # keep a reference or Tk drops it
        canvas.itemconfig(image_item, image=st["photo"])
        draw_subtitle_bar(talking, now)

    def handle_commands() -> None:
        while True:
            try:
                cmd = commands.get_nowait()
            except queue.Empty:
                break
            if cmd == "show":
                root.deiconify()
                root.lift()
                st["hidden"] = False
            elif cmd == "hide":
                root.withdraw()
                st["hidden"] = True
            elif cmd == "quit":
                root.destroy()
                return
        root.after(COMMAND_MS, handle_commands)

    def pump_subtitles() -> None:
        if subtitles is None:
            return
        while True:
            try:
                text = subtitles.get_nowait()
            except queue.Empty:
                break
            now = time.time()
            st["subtitle"] = text
            st["sub_start"] = now
            st["sub_until"] = now + subtitle_seconds(text)

    def tick() -> None:
        pump_subtitles()
        if not st["hidden"]:
            draw()
        root.after(FRAME_MS, tick)

    tick()
    handle_commands()
    root.mainloop()
