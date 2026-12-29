"""The background program that notices new recaps and speaks them.

Claude Code has no hook for recaps, but it writes each one to the session's
transcript, so this follows those files.
"""
import ctypes, json, logging, os, re, subprocess, sys, time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .speech import script_for, speak, synthesize
from .store import CLAUDE, DATA, LOG, UserError, load, voices_of

LOCK, PID = DATA / "watcher.lock", DATA / "watcher.pid"
# Automatic recaps are "away_summary" entries; a typed /recap is a "local_command" entry.
MARKS = (b'"away_summary"', b'"command":"recap"')
POLL_SECONDS = 0.5
AWAY_SECONDS = 120  # no mouse or keyboard for this long means you have left the PC
log = logging.getLogger("voice_recaps")


class Tail:
    """Yields (text, folder, typed) for recaps added to any session transcript after start-up."""

    def __init__(self, root=CLAUDE / "projects"):
        self.root, self.started, self.seen = root, datetime.now(timezone.utc), set()
        self.offsets = dict(self.files())

    def files(self):
        for p in self.root.glob("*/*.jsonl"):
            try:
                yield p, p.stat().st_size
            except OSError:
                pass

    def poll(self):
        for path, size in list(self.files()):
            start = self.offsets.get(path, 0)
            if size < start:  # rewritten; the timestamp check skips old entries
                start = 0
            if size == start:
                continue
            with open(path, "rb") as f:
                f.seek(start)
                data = f.read()
            end = data.rfind(b"\n") + 1  # leave a half-written line for the next poll
            self.offsets[path] = start + end
            for line in data[:end].splitlines():
                if any(m in line for m in MARKS) and (recap := self.parse(line)):
                    yield recap

    def parse(self, line):
        try:
            d = json.loads(line)
            if d.get("type") != "system" or d["uuid"] in self.seen:
                return None
            text, typed = d["content"], False
            if d.get("subtype") == "local_command" and d["commandRun"]["command"] == "recap":
                m = re.fullmatch(r"\s*<local-command-stdout>(.+)</local-command-stdout>\s*", text, re.S)
                if not m:
                    return None
                text, typed = m[1], True
            elif d.get("subtype") != "away_summary":
                return None
            # Resumed or forked sessions copy old entries into new files.
            if datetime.fromisoformat(d["timestamp"]) < self.started:
                return None
            self.seen.add(d["uuid"])
            return text, d.get("cwd", ""), typed
        except (ValueError, KeyError, TypeError, AttributeError):
            return None


class Inbox:
    """Decides when each recap is read: now, or once you are back at the PC."""

    def __init__(self):
        self.held = {}  # folder -> its latest recap

    def due(self, recaps, idle, wait):
        now, away = [], wait and idle >= AWAY_SECONDS
        for text, cwd, typed in recaps:
            self.held.pop(cwd, None)  # a newer recap replaces an unread one
            if away and not typed:  # you asked for a typed one, so it never waits
                self.held[cwd] = text
            else:
                now.append((text, cwd))
        if self.held and not away:
            now = [(text, cwd) for cwd, text in self.held.items()] + now
            self.held.clear()
        return now


def idle_seconds():
    """Seconds since the mouse or keyboard was last touched."""
    from ctypes import wintypes

    class LastInput(ctypes.Structure):
        _fields_ = [("size", wintypes.UINT), ("time", wintypes.DWORD)]

    info = LastInput(ctypes.sizeof(LastInput))
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - info.time) & 0xFFFFFFFF) / 1000


def claude_running():
    import psutil
    for p in psutil.process_iter(["name"]):
        name = (p.info["name"] or "").lower()
        if name == "claude.exe":
            return True
        if name == "node.exe":  # installed through npm
            try:
                if any("claude-code" in a for a in p.cmdline()):
                    return True
            except psutil.Error:
                pass
    return False


def _full_speed():
    """Ask Windows not to slow this process down for being in the background."""
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    state = (wintypes.ULONG * 3)(1, 1, 0)  # version 1, control execution speed, throttling off
    k.SetProcessInformation(k.GetCurrentProcess(), 4, state, ctypes.sizeof(state))


def _lock():
    import msvcrt
    DATA.mkdir(parents=True, exist_ok=True)
    f = open(LOCK, "a+b")
    try:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        return f
    except OSError:
        f.close()
        return None


def running():
    lock = _lock()
    if lock:
        lock.close()
    return not lock


def watch():
    lock = _lock()
    if not lock:
        return
    handler = RotatingFileHandler(LOG, maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    PID.write_text(str(os.getpid()))
    _full_speed()
    tail = Tail()
    log.info("watching %s", tail.root)
    try:
        for v in voices_of(load()):
            synthesize("Ready when you are.", v)  # load the voice now so recaps start quickly
        log.info("voice loaded")
    except Exception:
        log.exception("could not load the voice")
    inbox, turn, misses, check = Inbox(), 0, 0, time.monotonic() + 60
    while True:
        try:
            recaps, settings = list(tail.poll()), load()
            waiting = len(inbox.held)
            due = inbox.due(recaps, idle_seconds(), settings["wait"])
            if len(inbox.held) > waiting:
                log.info("you're away, holding a recap until you're back")
            for recap, cwd in due:
                voices = voices_of(settings)
                voice = voices[turn % len(voices)]
                turn += 1
                text = script_for(recap, cwd)
                log.info("speaking as %s: %s", voice, text)
                speak(text, voice)
        except Exception:
            log.exception("could not speak a recap")
        if time.monotonic() >= check:
            misses = 0 if claude_running() else misses + 1
            if misses >= 2 and not inbox.held:
                log.info("Claude Code is closed, stopping")
                break
            check = time.monotonic() + 60
        time.sleep(POLL_SECONDS)
    PID.unlink(missing_ok=True)


def start():
    """Start the watcher in the background. False if it was already on."""
    if running():
        return False
    args = [str(Path(sys.executable).with_name("pythonw.exe")), "-m", "voice_recaps", "watch"]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=DATA)
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(args, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)
    except OSError:
        subprocess.Popen(args, creationflags=flags, **quiet)
    for _ in range(100):
        if running():
            return True
        time.sleep(0.1)
    raise UserError(f"It didn't start. Details may be in {LOG}")


def stop():
    """Stop the watcher. False if it was already off."""
    import psutil
    if not running():
        return False
    try:
        p = psutil.Process(int(PID.read_text()))
        if "voice_recaps" in p.cmdline():
            p.terminate()
            p.wait(5)
    except (OSError, ValueError, psutil.Error):
        pass
    if running():
        raise UserError("Could not stop it. Closing Claude Code will stop it within a few minutes.")
    PID.unlink(missing_ok=True)
    return True
