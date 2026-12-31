"""The background program that does the talking.

Claude Code has no hook for recaps, but it writes each one to the session's
transcript, so this follows those files. Everything else arrives as notes from
events.py.
"""
import collections, ctypes, json, logging, os, re, subprocess, sys, time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import chimes, events, hooks, manners
from .bubble import Bubble, Missed, color_for, full_screen
from .manners import Interruptible, on_a_call, quiet_reason
from .speech import common_lines, compose_event, compose_recap, play, prepare_one, project_name, shorten, speak, synthesize
from .store import CLAUDE, DATA, LOG, UserError, load, voices_of
from .talk import session_pid, talking
from .voices import name_of

LOCK, PID = DATA / "watcher.lock", events.PID
# Automatic recaps are "away_summary" entries; a typed /recap is a "local_command" entry.
MARKS = (b'"away_summary"', b'"command":"recap"')
POLL_SECONDS = 0.5
AWAY_SECONDS = 120  # no mouse or keyboard for this long means you have left the PC
HERE_SECONDS = 10  # touched this recently means you'd see something appear
log = logging.getLogger("shoulder_tap")


Say = collections.namedtuple("Say", "kind opening rest folder asked pid", defaults=("", "", False, 0))


class Tail:
    """Yields (text, folder, typed, session) for recaps added to any session transcript after start-up."""

    def __init__(self, root=CLAUDE / "projects"):
        self.root, self.started, self.seen = root, datetime.now(timezone.utc), set()
        self.offsets = dict(self.files())
        self.folders = []  # where Claude Code is working, latest first
        for path in sorted(self.offsets, key=lambda p: p.stat().st_mtime if p.exists() else 0)[-3:]:
            with open(path, "rb") as f:
                f.seek(max(0, self.offsets[path] - 200_000))
                self.note_folder(f.read())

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
            self.note_folder(data[:end])
            for line in data[:end].splitlines():
                if any(m in line for m in MARKS) and (recap := self.parse(line)):
                    yield *recap, path.stem

    def note_folder(self, data):
        if folders := re.findall(rb'"cwd":("(?:[^"\\]|\\.)*")', data):
            folder = json.loads(folders[-1])
            self.folders = [folder, *(f for f in self.folders if f != folder)][:3]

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
    """Decides when each message is read: now, or when the moment is right."""

    def __init__(self):
        self.held = {}  # folder -> its latest message

    def due(self, messages, hold):
        now = []
        for text, cwd, typed in messages:
            self.held.pop(cwd, None)  # a newer message replaces an unread one
            if hold and not typed:  # you asked for a typed one, so it never waits
                self.held[cwd] = text
            else:
                now.append((text, cwd))
        if self.held and not hold:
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


def should_hold(settings):
    """You're talking to Claude, or you've left the PC or are on a call and asked it to wait."""
    return talking() or bool(settings["wait"] and idle_seconds() >= AWAY_SECONDS or settings["calls"] and on_a_call())


def watch(stay=False):
    lock = _lock()
    if not lock:
        return
    handler = RotatingFileHandler(LOG, maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    events.collect()  # drop notes from before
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
    missed = Missed()
    again = manners.AgainKey()
    inbox, turn, misses, check = Inbox(), 0, 0, time.monotonic() + 60
    last = Say("message", "Nothing to repeat yet.")  # for tap again; kept in memory only
    while True:
        repeat = again.pressed.is_set()
        again.pressed.clear()
        try:
            settings = load()
            again.use(settings["again_key"])
            messages = [(Say("recap", *compose_recap(text, cwd), cwd, typed, session_pid(session) if settings["bubble"] else 0), cwd, typed) for text, cwd, typed, session in tail.poll() if typed or settings["recaps"]]
            for note in events.collect():
                if note["kind"] == "again":
                    messages.append((last._replace(asked=True), "again", True))
                else:
                    messages.append((Say(note["kind"], *compose_event(note), note["cwd"], pid=note.get("pid", 0)), note.get("key", note["cwd"]), False))
            if repeat:
                messages.append((last._replace(asked=True), "again", True))
            waiting = len(inbox.held)
            due = inbox.due(messages, should_hold(settings)) if messages or inbox.held else []
            if len(inbox.held) > waiting:
                log.info("holding a message for later")
            for say, key in due:
                if not say.asked and manners.mutes(settings, say.folder):
                    log.info("kept quiet: project muted")
                    continue  # and tap again keeps to the projects you do want to hear
                last = say
                if key != "again" and (reason := quiet_reason(settings)):
                    log.info("kept quiet: %s", reason)
                    continue
                voices = voices_of(settings, say.folder)
                voice = voices[turn % len(voices)]
                turn += 1
                detail = "full" if say.asked else settings["detail"]
                text = shorten(say.kind, say.opening, say.rest) if detail == "short" else f"{say.opening} {say.rest}".strip()
                hidden = settings["bubble"] and settings["after_full_screen"] and not say.asked and full_screen()
                log.info("chime" if detail == "chime" else f"speaking as {voice}")  # never what it says
                look = settings
                if settings["bubble"]:  # a script's message can come from any folder, so it doesn't use up a color
                    look = settings | {"bubble_color": color_for(settings, say.folder, remember=say.kind != "message")}
                with Interruptible(settings["hotkey"]) as stop, Bubble(look, project_name(say.folder) if say.folder else "", name_of(voice), say.pid) as bubble:
                    if detail == "chime":
                        bubble.linger = 5  # there's no voice, so leave time to read it
                        bubble.say(shorten(say.kind, say.opening, say.rest))
                        play(chimes.alone(say.kind, settings), stop)
                    else:
                        speak(text, voice, settings, stop, None if say.asked else chimes.before(say.kind, settings), bubble.say)
                if key == "again":
                    again.pressed.clear()  # pressed twice while waiting for the voice; once is enough
                if stop.is_set():
                    log.info("told to stop")
                elif hidden:  # stopping it means you heard it
                    missed.add(key, shorten(say.kind, say.opening, say.rest), say.pid)
            if not settings["after_full_screen"]:
                missed.lines.clear()  # turned off since
            if missed.lines and missed.due(full_screen() or idle_seconds() > HERE_SECONDS or talking(), time.monotonic()):
                log.info("showing what was said during full screen")
                missed.show(settings)
            if not due and tail.folders:
                kinds = settings["detail"] != "chime" and [k for k in ("needs", "done") if hooks.enabled(k)] or []
                prepare_one(common_lines(kinds, tail.folders, settings), settings)
        except Exception:
            log.exception("could not speak")
        if not stay and time.monotonic() >= check:
            misses = 0 if claude_running() else misses + 1
            if misses >= 2 and not inbox.held:
                log.info("Claude Code is closed, stopping")
                break
            check = time.monotonic() + 60
        again.pressed.wait(POLL_SECONDS)
    PID.unlink(missing_ok=True)


def start(stay=False):
    """Start the watcher in the background. False if it was already on."""
    if running():
        return False
    args = [str(Path(sys.executable).with_name("pythonw.exe")), "-m", "shoulder_tap", "watch", *["--stay"] * stay]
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
        if "shoulder_tap" in p.cmdline():
            p.terminate()
            p.wait(5)
    except (OSError, ValueError, psutil.Error):
        pass
    if running():
        raise UserError("Could not stop it. Closing Claude Code will stop it within a few minutes.")
    PID.unlink(missing_ok=True)
    return True
