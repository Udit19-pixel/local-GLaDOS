"""Floating monitor overlay for the top-left of the screen.
Styled as a dark test-chamber monitor. Must run on the main thread (tkinter requirement)."""

import math
import queue
import random
import threading
import time
import tkinter as tk
from typing import Tuple

WIDTH, HEIGHT = 320, 280
KEY = "#000001"              # made fully transparent on Windows
PANEL = "#07080a"            # fallback background on other platforms

# Lens palette
LENS_OUTER = "#5a2300"
LENS_MID = "#c24a0a"
LENS_CORE = "#ff8a2a"
SLIT = "#140a04"
HIGHLIGHT = "#ffe2b8"
GLOW_1 = "#1a0a02"
GLOW_2 = "#3a1604"
GLOW_3 = "#6a2a08"

# Mechanical ring and ticks
RING = "#4a3a2e"
TICK = "#8a6a4a"
LABEL = "#c9793a"

# Subtitle bar (terminal readout)
BAR_BG = "#0d0f0c"
BAR_EDGE = "#5a3a1e"
BAR_TEXT = "#ffb35c"
BAR_DIM = "#6b4a26"

FRAME_MS = 33
COMMAND_MS = 100
MIN_SUBTITLE_S = 3.0
TYPE_CPS = 38                # characters revealed per second

CX, CY = 160, 108            # lens center
BAR_TOP, BAR_BOTTOM = 200, 262


def subtitle_seconds(text: str) -> float:
    """Longer lines stay on screen longer."""
    return max(MIN_SUBTITLE_S, len(text) / TYPE_CPS + 2.0)


def run_overlay(speaking: threading.Event, commands: queue.Queue,
                subtitles: queue.Queue, pos: Tuple[int, int] = (20, 20),
                start_hidden: bool = False) -> None:
    root = tk.Tk()
    root.overrideredirect(True)              # no title bar, no taskbar entry
    root.attributes("-topmost", True)

    try:
        root.attributes("-transparentcolor", KEY)
        bg = KEY
    except tk.TclError:
        bg = PANEL

    root.configure(bg=bg)
    root.geometry(f"{WIDTH}x{HEIGHT}+{pos[0]}+{pos[1]}")

    canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=bg, highlightthickness=0)
    canvas.pack()

    st = {
        "t": 0, "blink": 0, "hidden": False,
        "subtitle": "", "sub_start": 0.0, "sub_until": 0.0,
        "dx": 0, "dy": 0,
    }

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

    def draw_lens(t: int, talking: bool) -> None:
        # Base radius breathes while idle and swells while talking.
        if talking:
            r = 60 + 7 * abs(math.sin(t * 0.9))
        else:
            r = 60 + 2.5 * math.sin(t * 0.08)

        # Idle blink: a thin horizontal line replaces the lens for a few frames.
        if not talking and st["blink"] == 0 and random.random() < 0.01:
            st["blink"] = 5
        blinking = st["blink"] > 0
        if blinking:
            st["blink"] -= 1

        # Layered glow behind the lens.
        for extra, color in ((26, GLOW_1), (17, GLOW_2), (9, GLOW_3)):
            canvas.create_oval(CX - r - extra, CY - r - extra,
                               CX + r + extra, CY + r + extra,
                               fill=color, outline="")

        if blinking:
            canvas.create_line(CX - r, CY, CX + r, CY, fill=LENS_CORE, width=3)
            return

        # Outer tick ring: 60 marks, every fifth one longer.
        tick_r = r + 34
        for k in range(60):
            a = math.radians(k * 6 + (t * (1.5 if talking else 0.3)))
            length = 9 if k % 5 == 0 else 4
            x1, y1 = CX + math.cos(a) * tick_r, CY + math.sin(a) * tick_r
            x2, y2 = CX + math.cos(a) * (tick_r + length), CY + math.sin(a) * (tick_r + length)
            canvas.create_line(x1, y1, x2, y2, fill=TICK, width=1)

        # Mechanical ring: twelve segments with gaps, rotating.
        seg_r = r + 20
        rot = (t * (10 if talking else 2)) % 360
        for k in range(12):
            canvas.create_arc(CX - seg_r, CY - seg_r, CX + seg_r, CY + seg_r,
                              start=rot + k * 30, extent=20, style="arc",
                              outline=RING, width=4)

        # Lens body: outer rim, bright core, dark slit at the center.
        canvas.create_oval(CX - r, CY - r, CX + r, CY + r, fill=LENS_OUTER, outline="")
        canvas.create_oval(CX - r * 0.9, CY - r * 0.9, CX + r * 0.9, CY + r * 0.9,
                           fill=LENS_MID, outline="")
        canvas.create_oval(CX - r * 0.72, CY - r * 0.72, CX + r * 0.72, CY + r * 0.72,
                           fill=LENS_CORE, outline="")

        drift = 0 if talking else 5 * math.sin(t * 0.03)
        slit_w = r * 0.16
        slit_h = r * 0.5
        canvas.create_oval(CX + drift - slit_w, CY - slit_h,
                           CX + drift + slit_w, CY + slit_h,
                           fill=SLIT, outline="")
        canvas.create_oval(CX - r * 0.42 + drift * 0.5, CY - r * 0.52,
                           CX - r * 0.2 + drift * 0.5, CY - r * 0.34,
                           fill=HIGHLIGHT, outline="")

    def draw_header(talking: bool) -> None:
        canvas.create_text(16, 16, anchor="nw", fill=LABEL,
                           font=("Consolas", 9, "bold"),
                           text="ENRICHMENT CENTER // MONITOR")
        status = "ACTIVE SPEECH" if talking else "OBSERVING"
        canvas.create_text(16, 32, anchor="nw", fill=BAR_DIM,
                           font=("Consolas", 8), text=f"STATUS: {status}")

    def draw_subtitle_bar(talking: bool, now: float) -> None:
        canvas.create_rectangle(14, BAR_TOP, WIDTH - 14, BAR_BOTTOM,
                                fill=BAR_BG, outline=BAR_EDGE, width=1)

        if st["subtitle"] and now < st["sub_until"]:
            elapsed = now - st["sub_start"]
            shown_chars = min(len(st["subtitle"]), int(elapsed * TYPE_CPS))
            text = "> " + st["subtitle"][:shown_chars]
            if shown_chars < len(st["subtitle"]) and int(now * 4) % 2 == 0:
                text += "_"
            # Occasional flicker, like a failing CRT.
            color = BAR_DIM if random.random() < 0.02 else BAR_TEXT
        else:
            text = "> " + ("TRANSMITTING..." if talking else "AWAITING INPUT_")
            color = BAR_DIM

        canvas.create_text(24, BAR_TOP + 12, anchor="nw", width=WIDTH - 48,
                           fill=color, font=("Consolas", 10), text=text)

    def draw() -> None:
        canvas.delete("all")
        t = st["t"]
        st["t"] += 1
        talking = speaking.is_set()
        now = time.time()

        draw_lens(t, talking)
        draw_header(talking)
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