"""Rebuild the demo video:  uv run --with pillow docs/demo.py   (needs ffmpeg and the voices)"""
import io, subprocess, tempfile, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_tap import speech, store, styles

HERE, W, H, FPS, RATE = Path(__file__).parent, 1920, 1080, 30, 24000
BG, PANEL, BAR, INK, DIM, ACCENT, GREEN = "#16181b", "#1f2226", "#2a2e33", "#f1efe9", "#8d949c", "#e07a5f", "#98a84b"
font = lambda name, size: ImageFont.truetype(f"C:/Windows/Fonts/{name}.ttf", size)
MONO, TEXT, BOLD = (lambda s: font("CascadiaMono", s)), (lambda s: font("segoeui", s)), (lambda s: font("segoeuib", s))


def say(text, voice, speed=1.0):
    settings = store.DEFAULTS | {"voice": voice, "speed": speed}
    with wave.open(io.BytesIO(speech.synthesize(text, voice, settings))) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32767


def canvas(caption):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 92), caption, font=BOLD(58), fill=INK, anchor="mm")
    return im, d


def window(d, title, box, front=True):
    x, y, x2, y2 = box
    d.rounded_rectangle(box, 18, fill=PANEL, outline=BAR, width=2)
    d.rounded_rectangle((x, y, x2, y + 54), 18, fill=BAR)
    d.rectangle((x, y + 30, x2, y + 54), fill=BAR)
    for i, colour in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        d.ellipse((x + 24 + i * 30, y + 19, x + 40 + i * 30, y + 35), fill=colour if front else "#4a4f55")
    d.text(((x + x2) / 2, y + 27), title, font=TEXT(24), fill=DIM, anchor="mm")


def claude(caption, lines):
    im, d = canvas(caption)
    window(d, "Claude Code   pizza-tracker", (260, 190, 1660, 800))
    for i, (text, colour) in enumerate(lines):
        d.text((320, 290 + i * 62), text, font=MONO(34), fill=colour)
    return im


def elsewhere(caption):
    im, d = canvas(caption)
    window(d, "Claude Code   pizza-tracker", (180, 180, 1100, 620), front=False)
    d.text((230, 270), "> Add dark mode to the settings page", font=MONO(26), fill="#565c63")
    window(d, "Holiday plans", (520, 260, 1740, 800))
    d.text((590, 360), "Things to pack", font=BOLD(48), fill=INK)
    for i, item in enumerate(("Passport", "Walking boots", "Something to read", "Rain jacket, just in case")):
        y = 455 + i * 74
        d.rounded_rectangle((592, y, 624, y + 32), 6, outline=ACCENT if i < 2 else DIM, width=3, fill=ACCENT if i < 2 else None)
        d.text((650, y - 6), item, font=TEXT(34), fill=DIM if i < 2 else INK)
    return im


def ending():
    im, d = canvas("")
    d.text((W / 2, 400), "shoulder-tap", font=BOLD(130), fill=ACCENT, anchor="mm")
    d.text((W / 2, 530), "Free, private, and the voice runs on your PC.", font=TEXT(44), fill=INK, anchor="mm")
    d.text((W / 2, 650), "github.com/pranavraj012/shoulder-tap", font=MONO(38), fill=DIM, anchor="mm")
    return im


job = [("> Add dark mode to the settings page", INK), ("", INK), ("● I'll start with the theme colours.", DIM), ("● Editing settings.css", DIM)]
butler = styles.STYLES["butler"]
SCENES = [  # picture, what is said, who says it, seconds before and after
    (claude("Give Claude Code a job", job), None, None, 3.2, 0),
    (elsewhere("Go and do something else"), None, None, 2.4, 0),
    (elsewhere("It tells you when Claude needs you"), "Boss, Claude needs you in pizza tracker.", ("af_heart", 1.0), 0.7, 1.3),
    (claude("So you're back right when it matters", [*job, ("", INK), ("  Run the tests?   ❯ Yes    No", ACCENT)]), None, None, 2.8, 0),
    (elsewhere("And when it's finished"), "Boss, Claude has finished in pizza tracker. Dark mode is ready, and the tests are passing.", ("am_puck", 1.0), 0.7, 1.2),
    (elsewhere("Pick a personality. Try the butler"), "The work on pizza tracker is complete, sir.", (butler["voice"], butler["speed"]), 0.7, 1.4),
    (ending(), None, None, 4.0, 0),
]

sound, frames = [], []
for picture, words, who, before, after in SCENES:
    voice = say(words, *who) if words else np.zeros(0)
    clip = np.concatenate([np.zeros(int(before * RATE)), voice, np.zeros(int(after * RATE))])
    clip = np.pad(clip, (0, -len(clip) % (RATE // FPS)))
    sound.append(clip)
    frames.append((picture, words, clip))

with tempfile.TemporaryDirectory() as tmp:
    track = Path(tmp) / "sound.wav"
    track.write_bytes(speech.to_wav(np.concatenate(sound) * 1.6, RATE))
    out = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(track),
                            "-c:v", "libx264", "-preset", "veryfast", "-threads", "4", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                            "-movflags", "+faststart", str(HERE / "demo.mp4")], stdin=subprocess.PIPE)
    previous, step = None, RATE // FPS
    for picture, words, clip in frames:
        base = picture.copy()
        if words:
            d = ImageDraw.Draw(base)
            d.rounded_rectangle((210, 850, 1710, 1020), 26, fill=PANEL, outline=ACCENT, width=3)
            size = 40 if len(words) < 60 else 31
            d.text((460, 935), f"“{words}”", font=TEXT(size), fill=INK, anchor="lm")
        for n in range(len(clip) // step):
            frame = base
            if words:
                frame = base.copy()
                d = ImageDraw.Draw(frame)
                for bar in range(9):
                    at = n * step + (bar - 4) * 400
                    level = np.abs(clip[max(0, at):max(0, at) + 600]).max(initial=0)
                    height = 7 + min(level * 130, 55)
                    d.rounded_rectangle((258 + bar * 19, 935 - height, 268 + bar * 19, 935 + height), 5, fill=ACCENT)
            if previous and n < 8:
                frame = Image.blend(previous, frame, (n + 1) / 9)
            out.stdin.write(frame.tobytes())
        previous = frame
        if words and words.startswith("Boss, Claude needs") :
            still = base
    out.stdin.close()
    assert out.wait() == 0
d = ImageDraw.Draw(still)
d.ellipse((W / 2 - 90, 440, W / 2 + 90, 620), fill=ACCENT)
d.polygon([(W / 2 - 28, 482), (W / 2 - 28, 578), (W / 2 + 52, 530)], fill=INK)
still.resize((1280, 720)).save(HERE / "demo.png", optimize=True)
