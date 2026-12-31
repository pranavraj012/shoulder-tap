"""When to keep quiet, and how to be interrupted."""
import ctypes, logging, os, re, threading, time
from ctypes import wintypes
from datetime import datetime

from .store import DATA, UserError

HUSH = DATA / "hush"  # `tap hush` creates this; whoever is speaking stops
FOREVER = 10**11
_MODIFIERS = {"alt": 1, "ctrl": 2, "shift": 4, "win": 8}
_KEYS = {"space": 0x20, "esc": 0x1B, "end": 0x23, "home": 0x24, "pause": 0x13, "insert": 0x2D, "delete": 0x2E}
_KEYS |= {f"f{n}": 0x6F + n for n in range(1, 25)} | {c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}


# --- mute and quiet hours ------------------------------------------------------

def parse_duration(text):
    """Seconds in "1h", "30m", "1h30m" or "45" (minutes)."""
    m = re.fullmatch(r"(?:(\d+)\s*h(?:ours?|rs?)?)?\s*(?:(\d+)\s*(?:m(?:in(?:ute)?s?)?)?)?", text.strip().lower())
    seconds = (int(m[1] or 0) * 60 + int(m[2] or 0)) * 60 if m else 0
    if not 0 < seconds <= 7 * 86400:
        raise UserError("Give a time like 30m, 1h or 1h30m, up to a week")
    return seconds


def _clock(text):
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?", text.strip().lower())
    hour, minute = (int(m[1]), int(m[2] or 0)) if m else (99, 0)
    if m and m[3]:
        hour = hour % 12 + 12 * (m[3] == "pm") if 1 <= hour <= 12 else 99
    if hour > 23 or minute > 59:
        raise ValueError(text)
    return f"{hour:02}:{minute:02}"


def parse_hours(text):
    """["23:00", "08:00"] from "11pm-8am", "23-8" or "23:00 to 8:00"."""
    try:
        start, end = re.split(r"\s*(?:-|–|\bto\b)\s*", text.strip().lower())
        start, end = _clock(start), _clock(end)
        if start == end:
            raise ValueError(text)
        return [start, end]
    except ValueError:
        raise UserError("Give the hours like 11pm-8am or 23:00-8:00")


def quiet_reason(settings, now=None):
    """Why it shouldn't speak right now, or None."""
    now = now or datetime.now()
    if settings["mute_until"] > now.timestamp():
        return "muted"
    if settings["quiet"]:
        (start, end), clock = settings["quiet"], now.strftime("%H:%M")
        if (start <= clock < end) if start < end else (clock >= start or clock < end):
            return "quiet hours"
    return None


def mutes(settings, folder=None, now=None):
    """{folder: when it ends} for the folders muted right now. Given a folder, only the ones it's in."""
    active = {f: until for f, until in settings["muted_here"].items() if until > (now or time.time())}
    if folder is None:
        return active
    inside = lambda path: os.path.normcase(path).rstrip("\\/") + "\\"
    return {f: until for f, until in active.items() if folder and inside(folder).startswith(inside(f))}


def on_a_call():
    """Is any app recording from a microphone? This asks Windows' sound system. It never listens.

    Windows also keeps a list of apps that used the microphone, but not every app shows up there.
    """
    class Guid(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

    ole, things = ctypes.OleDLL("ole32"), []

    def guid(text):
        g = Guid()
        ole.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(g))
        return g

    def call(thing, number, types, *args):
        table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[number])(thing, *args)

    def get(thing, number, types=(), *args):
        out = ctypes.c_void_p()
        call(thing, number, (*types, ctypes.c_void_p), *args, ctypes.byref(out))
        things.append(out)
        return out

    def count(thing):
        n = ctypes.c_uint()
        call(thing, 3, (ctypes.c_void_p,), ctypes.byref(n))
        return n.value

    try:
        ole.CoInitializeEx(None, 0)
    except OSError:
        pass  # this thread already has it, in another mode
    try:
        devices = ctypes.c_void_p()
        ole.CoCreateInstance(ctypes.byref(guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")), None, 1,
                             ctypes.byref(guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")), ctypes.byref(devices))
        things.append(devices)
        microphones = get(devices, 3, (ctypes.c_int, wintypes.DWORD), 1, 1)  # recording devices that are plugged in
        for i in range(count(microphones)):
            device = get(microphones, 4, (ctypes.c_uint,), i)
            manager = get(device, 3, (ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p), ctypes.byref(guid("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")), 1, None)
            sessions = get(manager, 5)
            for j in range(count(sessions)):
                state = ctypes.c_int()
                call(get(sessions, 4, (ctypes.c_int,), j), 3, (ctypes.c_void_p,), ctypes.byref(state))
                if state.value == 1:  # recording now
                    return True
        return False
    except OSError:
        logging.getLogger("shoulder_tap").exception("could not check the microphone")
        return False
    finally:
        for thing in reversed(things):
            if thing:
                table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(thing)


# --- the hotkeys -----------------------------------------------------------------

def parse_hotkey(text):
    """(modifiers, key code) for something like "ctrl+alt+x"."""
    *modifiers, key = [p.strip() for p in text.lower().split("+")]
    alone = key in ("pause", "insert") or re.fullmatch(r"f\d+", key)
    if key not in _KEYS or any(m not in _MODIFIERS for m in modifiers) or not (modifiers or alone) or modifiers == ["shift"] and not alone:
        raise UserError("Give a combination like ctrl+alt+x, ctrl+shift+f9 or pause")
    return sum(_MODIFIERS[m] for m in set(modifiers)), _KEYS[key]


def _user32():
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
    return user


def hotkey_free(text):
    user, (modifiers, key) = _user32(), parse_hotkey(text)
    if not user.RegisterHotKey(None, 1, modifiers, key):
        return False
    user.UnregisterHotKey(None, 1)
    return True


def free_hotkey(wanted):
    """The wanted one if no other app has it, or else the first that's free."""
    return next((k for k in (wanted, "ctrl+alt+x", "ctrl+alt+h", "ctrl+alt+end", "ctrl+shift+f9") if k and hotkey_free(k)), "")


class Interruptible:
    """While this is open, the hotkey or `tap hush` sets .stop.

    The hotkey belongs to us only while something is being said, so it works as normal in
    other apps the rest of the time. Windows reports that one combination and no other keys.
    """

    def __init__(self, hotkey):
        self.hotkey, self.stop, self.done = hotkey, threading.Event(), threading.Event()
        self.thread = threading.Thread(target=self._listen, daemon=True)

    def __enter__(self):
        HUSH.unlink(missing_ok=True)
        self.thread.start()
        return self.stop

    def __exit__(self, *error):
        self.done.set()
        self.thread.join(1)

    def _listen(self):
        user, message, registered = _user32(), wintypes.MSG(), False
        if self.hotkey:
            registered = user.RegisterHotKey(None, 1, 0x4000 | (h := parse_hotkey(self.hotkey))[0], h[1])  # 0x4000: ignore repeats
            if not registered:
                logging.getLogger("shoulder_tap").warning("another app is using %s", self.hotkey)
        while not self.done.wait(0.03):
            if user.PeekMessageW(ctypes.byref(message), None, 0x312, 0x312, 1) or HUSH.exists():
                HUSH.unlink(missing_ok=True)
                self.stop.set()
                break
        if registered:
            user.UnregisterHotKey(None, 1)


class AgainKey:
    """The key that repeats the last message. Sets .pressed, however often you press it.

    You may want it at any moment, so it's ours for as long as tap is on. That's why it's
    off until you choose one. Windows reports that one combination and no other keys.
    """
    RETRY = 5  # seconds before asking again for a key another app has

    def __init__(self):
        self.key, self.pressed, self.done = "", threading.Event(), threading.Event()

    def use(self, key):
        """Switch to this key, or to none with "". Does nothing if it's already in use."""
        if key == self.key:
            return
        self.key = key
        self.done.set()  # lets go of the one before
        if not key:
            return
        try:
            combination = parse_hotkey(key)
        except UserError:
            logging.getLogger("shoulder_tap").warning("again_key isn't a key it knows: %s", key)
            return
        self.done = threading.Event()
        threading.Thread(target=self._listen, args=(key, combination, self.done), daemon=True).start()

    def _listen(self, key, combination, done):
        user, message, warned = _user32(), wintypes.MSG(), False
        while not user.RegisterHotKey(None, 1, 0x4000 | combination[0], combination[1]):  # 0x4000: ignore repeats
            if not warned:
                logging.getLogger("shoulder_tap").warning("another app is using %s", key)
            warned = True
            if done.wait(self.RETRY):
                return
        while not done.wait(0.05):
            if user.PeekMessageW(ctypes.byref(message), None, 0x312, 0x312, 1):
                self.pressed.set()
        user.UnregisterHotKey(None, 1)
