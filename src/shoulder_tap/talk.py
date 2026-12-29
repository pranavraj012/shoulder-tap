"""Reply by voice: hold a key, talk, let go.

The recording and the transcribing are Claude Code's own (/voice). This holds Space down in the
session that just spoke, reads the words back from its screen, and presses Enter. If this program
stops for any reason, Space stops too, and so does the recording.

It looks at the session's screen before every key it sends. It won't touch text you were typing,
or answer a question Claude is asking.
"""
import ctypes, json, re, time
from ctypes import wintypes as w

from .store import CLAUDE, DATA, UserError

TALKING = DATA / "talking"  # exists while you're replying, so nothing speaks over you
OFFER_SECONDS, HOLD_SECONDS, LONGEST = 15, 0.3, 120
KEYS = {"rightctrl": 0xA3, "rightalt": 0xA5, "rightshift": 0xA1, "rightwin": 0x5C, "menu": 0x5D,
        "leftctrl": 0xA2, "leftalt": 0xA4, "leftshift": 0xA0, "leftwin": 0x5B,
        "mouse4": 0x05, "mouse5": 0x06, "pause": 0x13, "insert": 0x2D} | {f"f{n}": 0x6F + n for n in range(1, 25)}
METER = "▁▂▃▄▅▆▇█"


def parse_key(text):
    """A tidy name such as "rightctrl+rightalt"."""
    names = [re.sub(r"[\s_-]", "", p) for p in text.lower().split("+")]
    if any(n not in KEYS for n in names):
        raise UserError("That key would get in the way while you type. Use one or more of: rightctrl, rightalt, rightshift, rightwin, menu, mouse4, mouse5, pause, insert, f1 to f24")
    if all(n.startswith("left") for n in names):
        raise UserError("The left-hand keys are used in too many shortcuts. Add a right-hand one, such as leftctrl+rightctrl")
    return "+".join(dict.fromkeys(names))


def spoken_key(key):
    return " + ".join(re.sub(r"^(right|left|mouse)", r"\1 ", k).title() for k in key.split("+"))


def is_down(vk):
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def holder(key):
    """A function that says whether the talk key is held. It asks Windows about that key only."""
    codes = [KEYS[k] for k in key.split("+")]
    return lambda: all(map(is_down, codes))


def pressed_key(seconds=10):
    """The usable key or combination somebody holds for half a second, or None."""
    end, held, since = time.monotonic() + seconds, [], 0
    while time.monotonic() < end:
        now = [n for n, vk in KEYS.items() if is_down(vk)]
        if now != held:
            held, since = now, time.monotonic()
        elif held and time.monotonic() - since > 0.5:
            return "+".join(held)
        time.sleep(0.02)


def problem():
    """Why Claude Code's dictation can't be used, or None."""
    def read(name):
        try:
            return json.loads((CLAUDE / name).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return {}
    settings = read("settings.json")
    voice = settings.get("voice") if isinstance(settings.get("voice"), dict) else {}
    if not voice.get("enabled", settings.get("voiceEnabled")) or voice.get("mode", "hold") != "hold":
        return "Claude Code's dictation needs to be on first. In Claude Code, type: /voice hold"
    if "voice:pushToTalk" in json.dumps(read("keybindings.json")):
        return "You've changed the key for Claude Code's dictation. This only works while that's Space"
    return None


def session_pid(session):
    """The running Claude Code behind a session id, or 0."""
    for path in (CLAUDE / "sessions").glob("*.json"):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            if d["sessionId"] == session:
                return int(d["pid"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return 0


# --- the session's screen and keyboard -------------------------------------------

def understand(rows, cursor):
    """("box", text, cursor at the start) or ("question", ...) or ("unknown", ...)."""
    x, y = cursor  # the marker is ❯ in some terminals and > in others
    if any(re.match(r"\s*[❯>]\s*\d+\.\s", r) for r in rows):
        return "question", "", False
    starts = [i for i, r in enumerate(rows) if r.startswith(("❯", ">")) and i and rows[i - 1].startswith("─")]
    if not starts:
        return "unknown", "", False
    at = starts[-1]
    end = next((i for i in range(at + 1, len(rows)) if rows[i].startswith("─")), 0)
    if not at <= y < end:
        return "unknown", "", False
    lines = [re.sub(r"(^|\s{2,})\s.*$", "", r[2:]) if i else re.sub(r"\s{3,}.*$", "", r[2:]) for i, r in enumerate(rows[at:end])]
    return "box", " ".join(l.strip() for l in lines if l.strip()), (x, y) == (2, at)


class _Key(ctypes.Structure):
    _fields_ = [("down", w.BOOL), ("repeat", w.WORD), ("vk", w.WORD), ("scan", w.WORD), ("char", w.WCHAR), ("state", w.DWORD)]


class _Record(ctypes.Structure):
    _fields_ = [("type", w.WORD), ("key", _Key)]


class _Screen(ctypes.Structure):
    _fields_ = [("size", w._COORD), ("cursor", w._COORD), ("attr", w.WORD), ("window", w.SMALL_RECT), ("max", w._COORD)]


class Session:
    """The terminal a Claude Code session runs in, whether or not you can see it."""

    def __init__(self, pid):
        import psutil
        if psutil.Process(pid).name().lower() not in ("claude.exe", "node.exe"):
            raise OSError("not Claude Code")
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = w.HANDLE
        k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        k.WriteConsoleInputW.argtypes = [w.HANDLE, ctypes.POINTER(_Record), w.DWORD, ctypes.POINTER(w.DWORD)]
        k.ReadConsoleOutputCharacterW.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w._COORD, ctypes.POINTER(w.DWORD)]
        k.GetConsoleScreenBufferInfo.argtypes = [w.HANDLE, ctypes.POINTER(_Screen)]
        k.FreeConsole()
        if not k.AttachConsole(pid):
            raise ctypes.WinError(ctypes.get_last_error())
        k.SetConsoleCtrlHandler(None, True)  # Ctrl+C there is meant for Claude Code, not for us
        user = self.user = ctypes.WinDLL("user32")
        k.GetConsoleWindow.restype = user.GetAncestor.restype = user.GetForegroundWindow.restype = w.HWND
        user.GetAncestor.argtypes = [w.HWND, w.UINT]
        for name in ("SetForegroundWindow", "IsIconic"):
            getattr(user, name).argtypes = [w.HWND]
        user.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
        self.window = user.GetAncestor(k.GetConsoleWindow(), 3)  # the visible window that owns the terminal
        self.keys = k.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)

    def in_front(self):
        return bool(self.window) and self.user.GetForegroundWindow() == self.window

    def show(self):
        """Bring its window to the front."""
        if self.window:
            if self.user.IsIconic(self.window):
                self.user.ShowWindow(self.window, 9)
            self.user.SetForegroundWindow(self.window)

    def look(self):
        screen = self.k.CreateFileW("CONOUT$", 0xC0000000, 3, None, 3, 0, None)
        try:
            i, n, rows = _Screen(), w.DWORD(), []
            if not self.k.GetConsoleScreenBufferInfo(screen, i):
                return "unknown", "", False
            for y in range(i.window.Top, i.window.Bottom + 1):
                b = ctypes.create_unicode_buffer(i.size.X + 1)
                self.k.ReadConsoleOutputCharacterW(screen, b, i.size.X, w._COORD(0, y), n)
                rows.append(b.value.rstrip())
            return understand(rows, (i.cursor.X, i.cursor.Y - i.window.Top))
        finally:
            self.k.CloseHandle(w.HANDLE(screen))

    def key(self, vk, char, down=True):
        self.k.WriteConsoleInputW(self.keys, ctypes.byref(_Record(1, _Key(down, 1, vk, 0, char, 0))), 1, w.DWORD())

    def press(self, vk, char, times=1):
        for _ in range(times):
            self.key(vk, char)
            self.key(vk, char, False)

    def space(self, down):
        self.key(0x20, " ", down)


# --- one reply -----------------------------------------------------------------

class Reply:
    """Call step() often. It returns {"text", "hint", "level"} to show, or None when it's over."""

    def __init__(self, session, held, key, clock=time.monotonic, wait=time.sleep):
        self.session, self.held, self.key, self.clock, self.wait = session, held, key, clock, wait
        self.state, self.since, self.pressed, self.words, self.level = "offer", clock(), None, "", 0
        self.changed = self.released = 0

    @property
    def busy(self):
        return self.state in ("recording", "settling", "sending")

    def _finish(self, text, seconds=3.5):
        TALKING.unlink(missing_ok=True)
        self.state, self.until, self.words = "over", self.clock() + seconds, text

    def _until(self, test, seconds):
        end = self.clock() + seconds
        while not test(seen := self.session.look()) and self.clock() < end:
            self.wait(0.03)
        return seen

    def _erase(self):
        """Take our words out again. True if the box is empty."""
        self.session.press(8, "\b", len(self.words) + 8)
        return self._until(lambda s: s[0] == "box" and s[2], 1)[2]

    def _begin(self):
        kind, text, at_start = self.session.look()
        if kind == "question":
            return self._finish("Claude is asking you a question. Please answer it in its window.")
        if kind == "unknown":
            return self._finish("I can't see Claude's message box, so I left it alone.")
        # A suggestion in an empty box looks just like your own text with the cursor at the start.
        # Typing one letter tells them apart: a suggestion disappears.
        if at_start:
            self.session.press(0x58, "x")
            now = self._until(lambda s: s[1] != text, 0.7)[1]
            self.session.press(8, "\b")
            if now == "x" and self._until(lambda s: s[2], 0.7)[2]:
                DATA.mkdir(parents=True, exist_ok=True)
                TALKING.touch()
                self.state, self.since, self.changed = "recording", self.clock(), self.clock()
                return
        self._finish("There's already something in Claude's message box, so I left it alone.")

    def _listen(self):
        """Read the words so far. False if it's no longer safe to go on."""
        kind, text, at_start = self.session.look()
        if kind != "box":
            return False
        meter = re.search(rf"[{METER}]", text)
        self.level = METER.index(meter[0]) / 7 if meter else 0
        text = " ".join(re.sub(rf"[{METER}]", " ", text).split())
        if at_start and not meter and self.state == "recording" and not self.words:
            text = ""  # the suggestion is still there while it warms up
        if at_start and self.state == "settling":
            text = ""
        if text != self.words:
            self.words, self.changed = text, self.clock()
        self.typed_spaces = not text and not meter and not at_start
        return True

    def step(self):
        now = self.clock()
        if self.state == "offer":
            if not self.held():
                self.pressed = None
                if now - self.since > OFFER_SECONDS:
                    return None
            else:
                self.pressed = self.pressed or now
                if now - self.pressed >= HOLD_SECONDS:
                    self._begin()
            return {"hint": f"Hold {spoken_key(self.key)} to reply"} if self.state == "offer" else self._view()
        if self.state == "recording":
            if not self._listen():
                self.session.space(False)
                self._finish("Claude's screen changed, so I stopped. Nothing was sent.")
            elif self.typed_spaces and now - self.since > 1.5:  # Space is only typing spaces
                self.session.space(False)
                self.session.press(8, "\b", int((now - self.since) * 70) + 8)
                self._finish("Dictation isn't on in that session. In Claude Code, type: /voice hold", 6)
            elif not self.held() or now - self.since > LONGEST:
                self.session.space(False)
                self.state, self.released, self.changed = "settling", now, now
            else:
                self.session.space(True)
        elif self.state == "settling":
            had = self.words
            if not self._listen():
                self._finish("Claude's screen changed, so your words weren't sent. They may still be in its message box.", 6)
            elif had and not self.words:
                self._finish("Sent")  # Claude Code is set to send by itself
            elif self.held() and now - self.released > 0.2:
                gone = self._erase()
                self._finish("Cancelled. Nothing was sent." if gone else "Not sent, but the words are still in Claude's message box.")
            elif now - self.released > 2 and now - self.changed > 1.2:
                if not self.words:
                    self._finish("I didn't catch that. Nothing was sent.")
                else:
                    self.session.press(13, "\r")
                    words = self.words
                    kind, left, at_start = self._until(lambda s: s[0] != "box" or s[2] or s[1] != words, 3)
                    self._finish("Sent" if kind != "box" or at_start or left != words else "It's in Claude's message box, but not sent. Press Enter there.")
        elif self.state == "over" and now > self.until:
            return None
        return self._view()

    def _view(self):
        if self.state == "recording":
            return {"text": self.words or "Listening…", "hint": "Let go to send", "level": self.level}
        if self.state == "settling":
            return {"text": self.words or "…", "hint": f"Sending. Press {spoken_key(self.key)} again to cancel", "level": 0}
        return {"text": self.words, "hint": "", "level": 0}

    def abandon(self):
        """Something full screen opened: stop recording and leave nothing behind."""
        if self.busy:
            self.session.space(False)
            self._erase()
        TALKING.unlink(missing_ok=True)


def talking():
    """Somebody is replying right now."""
    try:
        return time.time() - TALKING.stat().st_mtime < LONGEST + 30
    except OSError:
        return False
