"""On-screen GLaDOS face. Must run on the main thread (tkinter requirement)."""

import math
import queue
import random
import threading
import tkinter as tk

WIDTH, HEIGHT = 520, 440
BG = "#07090c"
GLOW = "#2a1404"
EYE = "#ff7a1a"
PUPIL = "#fff3e0"
TEXT = "#7d9aa6"
FRAME_MS = 33
COMMAND_MS = 100
BARS = 15


def run_face(speaking: threading.Event, commands: queue.Queue,
             start_hidden: bool = False) -> None:
    root = tk.Tk()
    root.title("GLaDOS")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
    canvas.pack()

    # Closing the window hides it to the tray instead of quitting.
    root.protocol("WM_DELETE_WINDOW", root.withdraw)
    if start_hidden:
        root.withdraw()

    frame = {"t": 0, "blink": 0}
    cx, cy = WIDTH // 2, 170

    def draw() -> None:
        canvas.delete("all")
        t = frame["t"]
        frame["t"] += 1
        talking = speaking.is_set()

        if talking:
            r = 80 + 22 * abs(math.sin(t * 0.9))
        else:
            r = 80 + 4 * math.sin(t * 0.08)

        if not talking and frame["blink"] == 0 and random.random() < 0.012:
            frame["blink"] = 6
        blinking = frame["blink"] > 0
        if blinking:
            frame["blink"] -= 1
        ry = 6 if blinking else r

        drift = 0 if talking else 14 * math.sin(t * 0.03)
        pupil_x = cx + drift

        canvas.create_oval(cx - r - 28, cy - ry - 28, cx + r + 28, cy + ry + 28,
                           fill=GLOW, outline="")
        canvas.create_oval(cx - r, cy - ry, cx + r, cy + ry, fill=EYE, outline="")
        if not blinking:
            canvas.create_oval(pupil_x - 18, cy - 18, pupil_x + 18, cy + 18,
                               fill=PUPIL, outline="")

        bar_w, gap = 16, 9
        total = BARS * (bar_w + gap) - gap
        x0 = cx - total // 2
        for i in range(BARS):
            if talking:
                h = 18 + 110 * abs(math.sin(t * 0.55 + i * 0.7)) * random.uniform(0.45, 1.0)
            else:
                h = 8 + 4 * math.sin(t * 0.1 + i * 0.4)
            x = x0 + i * (bar_w + gap)
            canvas.create_rectangle(x, 330 - h / 2, x + bar_w, 330 + h / 2,
                                    fill=EYE, outline="")

        status = "SPEAKING" if talking else "LISTENING"
        canvas.create_text(cx, HEIGHT - 32, fill=TEXT,
                           font=("Consolas", 12), text=status)

    def handle_commands() -> None:
        while True:
            try:
                cmd = commands.get_nowait()
            except queue.Empty:
                break
            if cmd == "show":
                root.deiconify()
                root.lift()
                root.focus_force()
            elif cmd == "hide":
                root.withdraw()
            elif cmd == "quit":
                root.destroy()
                return
        root.after(COMMAND_MS, handle_commands)

    def tick() -> None:
        if root.state() != "withdrawn":
            draw()
        root.after(FRAME_MS, tick)

    tick()
    handle_commands()
    root.mainloop()