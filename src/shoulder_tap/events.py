"""What Claude Code's hooks run when it needs you or finishes a task.

It leaves a note for the watcher, which does the talking. It loads very little,
so it's quick, and it never gets in Claude Code's way if something goes wrong.
"""
import itertools, json, os, sys, time, uuid
from datetime import datetime, timezone

from .store import DATA, load

NOTES, PID = DATA / "events", DATA / "watcher.pid"
STALE_SECONDS = 120
_order = itertools.count()


def started(transcript, prompt_id):
    """When you sent the prompt Claude just finished, or None."""
    mark = json.dumps(prompt_id).encode()
    with open(transcript, "rb") as f:
        for line in f:
            if mark in line:
                d = json.loads(line)
                if d.get("promptId") == prompt_id and "timestamp" in d:
                    return datetime.fromisoformat(d["timestamp"])


def note_for(event, settings):
    """The note to leave, or None if this isn't worth a tap."""
    note = {"cwd": event.get("cwd", ""), "at": time.time(), "pid": int(os.environ.get("CLAUDE_PID") or 0)}
    if event.get("hook_event_name") == "Notification":
        return note | {"kind": "needs"}
    if event.get("hook_event_name") == "Stop":
        if any(t.get("type") in ("subagent", "workflow") for t in event.get("background_tasks") or []):
            return None  # paused, not finished
        began = started(event["transcript_path"], event["prompt_id"])
        if began and (datetime.now(timezone.utc) - began).total_seconds() >= settings["done_after"] * 60:
            return note | {"kind": "done", "message": event.get("last_assistant_message") or ""}
    return None


def looking():
    """Is the window Claude Code runs in at the front? (Its other tabs count too.)

    This compares two window handles, once per event, and gives a yes or no. It never
    reads which app or title is at the front, and nothing about it is saved.
    """
    import ctypes
    from ctypes import wintypes as w
    pid = int(os.environ.get("CLAUDE_PID") or 0)
    if not pid:
        import psutil
        pid = next((p.pid for p in psutil.Process().parents() if p.name().lower() in ("claude.exe", "node.exe")), 0)
    kernel, user = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
    kernel.GetConsoleWindow.restype = user.GetAncestor.restype = user.GetForegroundWindow.restype = w.HWND
    user.GetAncestor.argtypes = [w.HWND, w.UINT]
    kernel.FreeConsole()
    if not pid or not kernel.AttachConsole(pid):
        return False
    window = kernel.GetConsoleWindow()
    kernel.FreeConsole()
    # Windows Terminal owns a hidden console window; GA_ROOTOWNER (3) finds the visible one.
    return bool(window) and user.GetAncestor(window, 3) == user.GetForegroundWindow()


def leave(note):
    NOTES.mkdir(parents=True, exist_ok=True)
    part = NOTES / f"{time.time_ns()}-{next(_order):04}-{uuid.uuid4().hex}.part"  # the clock alone can repeat
    part.write_text(json.dumps(note), encoding="utf-8")
    part.replace(part.with_suffix(".json"))


def collect(now=None):
    """Take the notes left since last time, oldest first."""
    notes = []
    for path in sorted(NOTES.glob("*.json")):
        try:
            note = {"cwd": ""} | json.loads(path.read_text(encoding="utf-8"))
            if (now or time.time()) - note["at"] < STALE_SECONDS:
                notes.append(note)
        except (OSError, ValueError, KeyError, TypeError):
            pass
        path.unlink(missing_ok=True)
    return notes


def main():
    try:
        event = json.loads(sys.stdin.buffer.read())
        scripted = os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk")  # claude -p and the like
        if PID.exists() and not scripted and (note := note_for(event, settings := load())) and not (settings["look"] and looking()):
            leave(note)
    except Exception:
        pass
