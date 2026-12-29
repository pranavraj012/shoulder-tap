"""Redraw docs/bubbles.png with the real bubble. Five appear on screen for a few seconds, silently:  uv run --with pillow docs/bubbles.py"""
import json, math, subprocess, sys, time
from pathlib import Path

from shoulder_tap import bubble, store

LOOKS = [
    ("bars", "dark", "coral", "Boss, Claude needs you in pizza tracker."),
    ("wave", "#14213d", "teal", "Boss, Claude has finished in pizza tracker."),
    ("dots", "dark", "gold", "The map is done, and the tests are passing."),
    ("ring", "light", "pink", "Next, try it on your phone."),
    ("none", "#1c4a43", "green", "Your build is ready, chief."),
]


def show(motion, *look):
    """One bubble, solid so nothing behind it shows through, saved as a picture of itself."""
    import tkinter as tk
    from PIL import ImageGrab
    plain, init = tk.Wm.wm_attributes, tk.Canvas.__init__
    tk.Wm.attributes = tk.Wm.wm_attributes = lambda self, *a: plain(self, *[1.0 if n and a[n - 1] == "-alpha" else v for n, v in enumerate(a)])

    def grab(self):
        x, y = self.winfo_rootx(), self.winfo_rooty()
        ImageGrab.grab((x, y, x + self.winfo_width(), y + self.winfo_height())).save(f"{out}/{motion}.png")

    def canvas(self, *a, **k):
        init(self, *a, **k)
        self.after(1900, grab, self)
    tk.Canvas.__init__ = canvas
    text, out = look[-2:]
    levels = [round(0.55 + 0.45 * math.sin(i * 0.9), 2) for i in range(60)]
    note = {"title": "Puck  ·  pizza tracker", "text": text, "levels": levels}

    def lines():
        yield json.dumps(note).encode()
        time.sleep(2.6)
    sys.stdin = type("Notes", (), {"buffer": lines()})
    bubble.main(*look[:-2], motion)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        show(*sys.argv[1:])
        sys.exit()
    import tempfile
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory() as out:
        running = []
        for (motion, theme, color, text), where in zip(LOOKS, bubble.PLACES):
            settings = store.DEFAULTS | {"bubble_theme": theme, "bubble_color": color}
            running.append(subprocess.Popen([sys.executable, __file__, motion, where, *map(str, bubble.appearance(settings)), text, out]))
        assert not any(p.wait(30) for p in running)
        shots = [Image.open(f"{out}/{motion}.png").convert("RGB") for motion, *_ in LOOKS]
        gap, wide = 24, max(s.width for s in shots)
        sheet = Image.new("RGB", (wide + 2 * gap, sum(s.height + gap for s in shots) + gap), "#d9d4ca")
        y = gap
        for shot in shots:
            mask = Image.new("L", (shot.width * 4, shot.height * 4))
            ImageDraw.Draw(mask).rounded_rectangle((8, 8, mask.width - 9, mask.height - 9), 40, fill=255)  # hides the corners
            sheet.paste(shot, (gap, y), mask.resize(shot.size, Image.LANCZOS))
            y += shot.height + gap
        sheet.save(Path(__file__).parent / "bubbles.png", optimize=True)
