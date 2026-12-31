"""The little window that shows what it's saying.

It runs as its own program, only while something is being said, so a problem here can't silence the
voice. It never takes the focus, and stays away while something is full screen. The × closes it, and
a click anywhere else goes to Claude's window.
"""
import ctypes, io, json, logging, math, re, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path

from . import store

PLACES = ("bottom-right", "bottom-left", "top-right", "top-left", "bottom", "top")
SIZES = {"small": 0.85, "normal": 1, "large": 1.3}
THEMES = {"dark": ("#1f2226", "#f1efe9", "#8d949c"), "light": ("#fbfaf7", "#1f2226", "#666d75")}  # background, words, title
COLORS = {"coral": ("#e07a5f", "#b8492c"), "teal": ("#4fb3a5", "#1f7a6d"), "blue": ("#6ea8fe", "#2563c9"),  # for dark, for light
          "green": ("#98a84b", "#5f6e1c"), "gold": ("#e0b04f", "#8a6410"), "pink": ("#f08fb0", "#b83a68"), "gray": ("#a9b0b8", "#5b636b")}
MOTIONS = ("bars", "wave", "dots", "ring", "none")  # what moves with the voice
STEP = 0.05  # seconds between levels
SOUND_STARTS = 0.25  # Windows takes about this long to begin playing


def full_screen():
    """A game, film or presentation has the screen. Windows answers this without saying which app it is."""
    state = ctypes.c_int()
    ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    return state.value in (2, 3, 4)


def contrast(a, b):
    """How well one colour stands out from another, from 1 to 21. Small text needs 4.5."""
    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), parts))
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def words_on(panel):
    """(background, words, title) for a background of your own, always readable."""
    ink = max("#ffffff", "#111111", key=lambda c: contrast(panel, c))
    mix = lambda share: "#" + "".join(f"{round(int(ink[i:i + 2], 16) * (1 - share) + int(panel[i:i + 2], 16) * share):02x}" for i in (1, 3, 5))
    return panel, ink, next((c for share in (0.35, 0.2, 0.1) if contrast(panel, c := mix(share)) >= 4.5), ink)


def appearance(settings):
    """(scale, background, words, title, accent) from the settings."""
    theme = settings["bubble_theme"]
    if theme == "auto":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                theme = "light" if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] else "dark"
        except OSError:
            theme = "dark"
    own, color = theme.startswith("#"), settings["bubble_color"]
    looks = words_on(theme) if own else THEMES[theme]
    if color in COLORS:
        color = COLORS[color][contrast(looks[0], "#111111") > contrast(looks[0], "#ffffff")]
    if own and contrast(looks[0], color) < 3:
        color = looks[1]  # it would disappear into the background
    return (SIZES[settings["bubble_size"]], *looks, color)


def color_for(settings, folder, remember=False):
    """The color for this project's bubble. The first project gets your usual one, and each new one a color no other has.

    They're kept in a small file, so a project looks the same tomorrow. With more projects than colors,
    a new one shares with the project that has been quiet the longest.
    """
    from .speech import project_folder
    usual, chosen = settings["bubble_color"], settings["colors_here"]
    if not folder:
        return usual
    project = project_folder(folder, settings)
    if project in chosen:
        return chosen[project]
    if not settings["bubble_by_project"]:
        return usual
    path, given = store.DATA / "colors.json", {}
    try:
        given = {f: (str(color), float(at)) for f, (color, at) in json.loads(path.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError, TypeError, AttributeError):
        pass  # none yet, or damaged: start over
    seen = lambda color: appearance(settings | {"bubble_color": color})
    colors = [c for c in ("", *COLORS) if c != usual and (c or usual) not in chosen.values()]  # "" is your usual one, even if you change it
    colors = [c for c in colors if not c or seen(c)[4] != seen(c)[2]] or [""]  # not one that would vanish into your own background
    color = given.get(project, ("?", 0))[0]
    if color not in colors:
        if not remember:
            return usual
        last = {c: max((at for f, (g, at) in given.items() if g == c and f != project), default=0) for c in colors}
        color = min(colors, key=last.get)
    if remember:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_suffix(".part")
            part.write_text(json.dumps(given | {project: (color, time.time())}, ensure_ascii=False), encoding="utf-8")
            part.replace(path)
        except OSError:
            logging.getLogger("shoulder_tap").exception("could not remember the project's color")
    return color or usual


def levels(clip):
    """How loud each moment of a clip is, from 0 to 1, for the moving bars."""
    import numpy as np
    from .speech import read_wav
    audio, rate = read_wav(io.BytesIO(clip))
    step = int(rate * STEP)
    peaks = [float(np.abs(audio[i:i + step]).max()) for i in range(0, len(audio), step)]
    top = max(peaks, default=0) or 1
    return [round(p / top, 2) for p in peaks]


def written(text, limit=220):
    """Back to how it's written: "main dot py" is only for the ear."""
    text = re.sub(r"(?<=\w) dot (?=\w)", ".", text)
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def place(where, size, area, margin):
    """Top left corner for a window of this size inside area (left, top, right, bottom)."""
    (w, h), (left, top, right, bottom) = size, area
    x = left + margin if "left" in where else right - margin - w if "right" in where else (left + right - w) // 2
    return x, top + margin if where.startswith("top") else bottom - margin - h


class Missed:
    """What was said while something was full screen, to show once you're back. Kept in memory only."""
    SETTLE = 2  # seconds out of full screen, so a loading screen doesn't count

    def __init__(self):
        self.lines, self.pid, self.out_since = {}, 0, None

    def add(self, key, line, pid):
        self.lines.pop(key, None)  # only the latest for each project
        self.lines[key], self.pid, self.out_since = line, pid, None

    def due(self, busy, now):
        """busy: still full screen, or nobody is at the PC to see it."""
        if not self.lines or busy:
            self.out_since = None
            return False
        self.out_since = self.out_since or now
        return now - self.out_since >= self.SETTLE

    def take(self):
        lines, self.lines = list(self.lines.values()), {}
        if len(lines) == 1:
            return written(lines[0])
        more = [f"And {len(lines) - 3} more"] if len(lines) > 3 else []
        return "\n".join([written(line, 64) for line in lines[-3:]] + more)

    def show(self, settings):
        window = Bubble(settings, "", "While you were full screen", self.pid)
        window.reply, window.linger = None, 15
        with window:
            window.say(self.take())


class Bubble:
    """Used by whatever is speaking:  with Bubble(settings, "blog", "Puck") as b: b.say(text, clip)"""
    last = None

    def __init__(self, settings, project, voice, pid=0):
        self.wanted, self.where, self.look = settings["bubble"], settings["bubble_at"], settings
        self.pid = pid
        self.reply = {"pid": pid, "key": settings["talk_key"], "to": project, "look": settings["look"]} if pid and settings["talk"] else None
        self.title, self.process, self.linger = f"{voice}  ·  {project}" if project else voice, None, 0.7

    def __enter__(self):
        try:
            if self.wanted and not full_screen():
                if Bubble.last and Bubble.last.poll() is None:
                    Bubble.last.kill()  # still fading from the message before
                self.process = Bubble.last = subprocess.Popen(
                    [str(Path(sys.executable).with_name("pythonw.exe")), "-m", "shoulder_tap", "_bubble", self.where, *map(str, appearance(self.look)), self.look["bubble_motion"]],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            logging.getLogger("shoulder_tap").exception("could not show the bubble")
        return self

    def _send(self, **note):
        try:
            if self.process:
                self.process.stdin.write(json.dumps(note).encode() + b"\n")
                self.process.stdin.flush()
        except OSError:
            self.process = None  # it has gone; carry on talking

    def say(self, text, clip=None):
        if self.process:
            self._send(title=self.title, text=written(text), levels=levels(clip) if clip else [], pid=self.pid)

    def __exit__(self, *_):
        self._send(end=self.linger, reply=self.reply)
        try:
            if self.process:
                self.process.stdin.close()
        except OSError:
            pass


def main(where, scale, PANEL, INK, DIM, ACCENT, motion="bars"):
    """The window itself. Reads what to show from stdin."""
    import queue, threading
    import tkinter as tk
    from tkinter import font as fonts
    user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    notes = queue.Queue()

    def listen():
        for line in sys.stdin.buffer:
            notes.put(json.loads(line))
        notes.put({"end": 0.7})

    threading.Thread(target=listen, daemon=True).start()
    root = tk.Tk()
    root.withdraw()
    root.overrideredirect(True)
    root.attributes("-topmost", True, "-alpha", 0.0)
    px = lambda n: round(n * float(scale) * root.winfo_fpixels("1i") / 96)
    canvas = tk.Canvas(root, bg=PANEL, highlightthickness=0, width=px(430), height=px(90))
    canvas.pack()
    small, normal = fonts.Font(family="Segoe UI", size=-px(12)), fonts.Font(family="Segoe UI", size=-px(16))
    root.update_idletasks()
    window = int(root.frame(), 16)
    get, put = user32.GetWindowLongPtrW, user32.SetWindowLongPtrW
    get.restype, get.argtypes = ctypes.c_ssize_t, [wintypes.HWND, ctypes.c_int]
    put.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    # never active, not in the taskbar or Alt+Tab
    put(window, -20, get(window, -20) | 0x08000000 | 0x80000 | 0x80)
    dwm.DwmSetWindowAttribute(wintypes.HWND(window), 33, ctypes.byref(ctypes.c_int(2)), 4)  # round corners on Windows 11
    dwm.DwmSetWindowAttribute(wintypes.HWND(window), 34, ctypes.byref(ctypes.c_int(int(ACCENT[5:7] + ACCENT[3:5] + ACCENT[1:3], 16))), 4)  # the accent colour as a thin outline
    moves = ctypes.c_int(1)
    user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(moves), 0)  # off if animations are turned off in Windows
    area = wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)  # the main screen without the taskbar
    area = (area.left, area.top, area.right, area.bottom)
    left = px(22 if motion == "none" else 82)  # where the words start
    moving, now = [], {"levels": [], "since": 0.0, "from": None, "ends": None, "spot": (0, 0), "shown": {}, "live": None, "pid": 0, "away": False, "check": 0.0}
    reply = [None]
    began = time.monotonic()

    def show(note):
        now["live"], now["pid"] = note.get("live"), note.get("pid", now["pid"])
        if {k: note.get(k) for k in ("title", "text", "hint")} == {k: now["shown"].get(k) for k in ("title", "text", "hint")} and not note.get("levels"):
            return
        now["shown"] = note
        canvas.delete("all")
        if motion == "bars":
            moving[:] = [canvas.create_line(0, 0, 0, 0, fill=ACCENT, width=px(4), capstyle="round") for _ in range(7)]
        elif motion == "wave":
            moving[:] = [canvas.create_line(0, 0, 0, 0, fill=ACCENT, width=px(3), capstyle="round", smooth=True)]
        elif motion == "dots":
            moving[:] = [canvas.create_oval(0, 0, 0, 0, fill=ACCENT, width=0) for _ in range(3)]
        elif motion == "ring":
            moving[:] = [canvas.create_oval(0, 0, 0, 0, outline=ACCENT, width=px(2)), canvas.create_oval(0, 0, 0, 0, fill=ACCENT, width=0)]
        canvas.create_text(left, px(15), text=note["title"], font=small, fill=DIM, anchor="nw")
        words = canvas.create_text(left, px(35), text=note["text"], font=normal, fill=INK, anchor="nw", width=px(410) - left)
        if note.get("hint"):
            words = canvas.create_text(left, canvas.bbox(words)[3] + px(6), text=note["hint"], font=small, fill=ACCENT, anchor="nw", width=px(410) - left)
        for a, b in ((-1, 1), (1, -1)):  # the ×
            canvas.create_line(px(412) - px(4), px(18) + a * px(4), px(412) + px(4), px(18) + b * px(4), fill=DIM, width=max(1, px(1.5)), capstyle="round")
        height = max(px(76), canvas.bbox(words)[3] + px(16))
        canvas.config(height=height)
        now.update(levels=note.get("levels", []), since=time.monotonic() + SOUND_STARTS, height=height,
                   spot=place(where, (px(430), height), area, px(20)))
        if now["from"] is None:
            now["from"] = time.monotonic()
            draw()
            root.deiconify()

    def draw():
        """Move everything to where it should be at this moment. False when it's time to go."""
        at = time.monotonic()
        arriving = min((at - now["from"]) / 0.18, 1) if moves.value else 1
        leaving = max(0, min((at - now["ends"]) / 0.2, 1)) if now["ends"] else 0
        eased = 1 - (1 - arriving) ** 3
        x, y = now["spot"]
        root.geometry(f"+{x}+{y + round((1 - eased) * px(14)) * (-1 if where.startswith('top') else 1)}")
        root.attributes("-alpha", 0.97 * eased * (1 - leaving))
        move(at)
        return leaving < 1

    def loud(at, late=0):
        """How loud the voice was this many steps ago, from 0 to 1, gliding between levels."""
        if now["live"] is not None:
            return now["live"] * (1 - late * 0.15)
        frame = max((at - now["since"]) / STEP - late, -1)
        k, part = math.floor(frame), frame % 1
        near = [now["levels"][n] if 0 <= n < len(now["levels"]) else 0 for n in (k, k + 1)]
        return near[0] * (1 - part) + near[1] * part

    def move(at):
        """The part that moves with the voice. It lies still in silence."""
        middle = now["height"] / 2
        if motion == "bars":
            for i, bar in enumerate(moving):  # spreads out from the middle
                half = px(2) + loud(at, abs(i - 3)) * px(17) * (1 - abs(i - 3) * 0.13)
                canvas.coords(bar, px(22 + i * 7), middle - half, px(22 + i * 7), middle + half)
        elif motion == "wave":
            high = (loud(at) + loud(at, 1) + loud(at, 2)) / 3 * px(17)
            canvas.coords(moving[0], *[n for i in range(15) for n in (
                px(20 + i * 3.3), middle + math.sin(i * 0.9 - at * 11) * high * math.sin(math.pi * i / 14))])
        elif motion == "dots":
            for i, dot in enumerate(moving):  # one after another
                x, r = px(27 + i * 16), px(3.5) + loud(at, i * 2) * px(4)
                canvas.coords(dot, x - r, middle - r, x + r, middle + r)
        elif motion == "ring":
            for item, r in zip(moving, (px(9) + loud(at, 3) * px(11), px(5) + loud(at) * px(5))):
                canvas.coords(item, px(43) - r, middle - r, px(43) + r, middle + r)

    def close():
        """Put it away, and stop whatever it was doing."""
        if reply[0]:
            reply[0].abandon()
        elif not now["ends"]:  # still talking
            from .manners import HUSH
            HUSH.touch()
        root.destroy()

    def click(event):
        if not (event.x > px(394) and event.y < px(36)) and now["pid"]:
            from .talk import Session
            try:
                (reply[0].session if reply[0] else Session(now["pid"])).show()
            except Exception:  # the session has closed, say
                pass
            if not reply[0] and not now["ends"]:
                return  # let it finish the sentence
        close()

    canvas.bind("<Button-1>", click)
    canvas.config(cursor="hand2")

    def back_at_claude():
        """You came back to Claude's window by yourself, so there's nothing left to offer."""
        if time.monotonic() < now["check"]:
            return False
        now["check"] = time.monotonic() + 0.25
        front = reply[0].session.in_front()
        now["away"] = now["away"] or not front
        return front and now["away"]

    def offer(wanted):
        """Start waiting for the talk key, unless this isn't a moment you could reply."""
        from .talk import Reply, Session, holder
        try:
            session = Session(wanted["pid"])
            if session.look()[0] != "box":
                return False
            now["look"] = wanted["look"]
            reply[0], now["title"] = Reply(session, holder(wanted["key"]), wanted["key"]), f"You  ·  {wanted['to']}"
            return True
        except Exception:  # the session has closed, say
            return False

    def tick():
        while not notes.empty():
            note = notes.get()
            if note.get("reply") and not now["ends"] and now["shown"] and offer(note["reply"]):
                continue
            if "end" in note:
                if reply[0]:
                    continue  # it closes when the reply is over
                now["ends"] = now["ends"] or time.monotonic() + note["end"]
            else:
                show(note)
        if reply[0]:
            view = reply[0].step()
            if view is None:
                reply[0], now["ends"] = None, time.monotonic()
            else:
                show({"title": now["title"] if "text" in view else now["shown"]["title"], "text": view.get("text", now["shown"]["text"]),
                      "hint": view["hint"], "live": view.get("level")})
        if reply[0] and reply[0].state == "offer" and now["look"] and back_at_claude():
            reply[0], now["ends"] = None, time.monotonic()
        waiting = now["from"] is None
        if reply[0] and full_screen():
            reply[0].abandon()
        if (now["ends"] if waiting else not draw()) or full_screen() or time.monotonic() - began > 900:
            root.destroy()
        else:
            root.after(16, tick)

    tick()
    root.mainloop()
