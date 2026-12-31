"""Where things live, and the user's settings."""
import json, os
from pathlib import Path

DATA = Path(os.environ.get("SHOULDER_TAP_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "shoulder-tap")
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
CONFIG, MODELS, LOG = DATA / "config.json", DATA / "models", DATA / "watcher.log"

DEFAULTS = {
    "voice": "af_heart",
    "speed": 1.0,
    "recaps": True,
    "done_after": 2,  # minutes a task must take before "finished" is worth a tap
    "look": True,  # stay quiet if Claude's window is at the front
    "projects": {},  # folder -> what to call it
    "mute_until": 0,
    "muted_here": {},  # folder -> when its mute ends
    "quiet": [],  # such as ["23:00", "08:00"]
    "calls": False,  # hold messages while the microphone is in use
    "hotkey": "ctrl+alt+x",  # stops it mid-sentence
    "again_key": "",  # repeats the last message; off until you choose one
    "wait": False,  # hold recaps until you are back at the PC
    "call_me": ["boss"],  # several take turns
    "name": "",  # joins the turns when set
    "name_only": False,  # leave the titles out
    "greetings": [
        "Excuse me, {you}. An update on {project}.",
        "Welcome back, {you}. Here's where we are with {project}.",
        "{you}, here's the latest on {project}.",
        "Good to have you back, {you}. Here is your briefing on {project}.",
        "{you}, a brief update on {project}.",
        "Whenever you're ready, {you}. This is the status of {project}.",
        "Got a second, {you}? This is about {project}.",
        "Quick one, {you}. Here's what's happening with {project}.",
        "Hey {you}, good timing. Here's the news on {project}.",
    ],
    "lines": {"needs": "{you}, Claude needs you in {project}.", "done": "{you}, Claude has finished in {project}."},
    "style": "secretary",
    "before_style": {},  # what tap style undo goes back to
    "detail": "full",  # or "short", or "chime"
    "chime_on": True,  # a short sound before it speaks
    "chime": {"needs": "wooden", "done": "wooden", "recap": "wooden", "message": "wooden"},  # or "off"
    "chime_volume": 100,
    "bubble": False,  # show the words in a small window
    "bubble_at": "bottom-right",
    "bubble_size": "normal",
    "bubble_theme": "dark",  # or "light", "auto" to match Windows, or a background like "#14213d"
    "bubble_color": "coral",  # a name from bubble.py, or something like "#3366ff"
    "bubble_by_project": True,  # a color for each project, starting with bubble_color
    "colors_here": {},  # folder -> a color you chose for that project
    "bubble_motion": "bars",  # what moves with the voice: see MOTIONS in bubble.py
    "after_full_screen": False,  # show what was said meanwhile. Was bubble_catch_up, on by default: the new name turns it off for everyone
    "talk": False,  # hold a key to reply, using Claude Code's own dictation
    "talk_key": "rightctrl+rightalt",
    "voices_here": {},  # folder -> voice or voices
    "pronounce": {},
}


class UserError(Exception):
    """Something the user can fix; shown without a traceback."""


def load():
    try:
        return DEFAULTS | json.loads(CONFIG.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return dict(DEFAULTS)
    except ValueError as e:
        raise UserError(f"Your settings file has a typo: {CONFIG}\n{e}")


def save(**changes):
    settings = load() | changes
    DATA.mkdir(parents=True, exist_ok=True)
    part = CONFIG.with_suffix(".part")
    part.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(CONFIG)
    return settings


def for_folder(mapping, folder):
    """The value set for this folder or the nearest one above it, or None."""
    folder = os.path.normcase(folder.rstrip("\\/"))
    while folder and folder != os.path.dirname(folder):
        if folder in mapping:
            return mapping[folder]
        folder = os.path.dirname(folder)


def names_of(settings):
    """Everything it may call you right now."""
    name = [settings["name"]] if settings["name"] else []
    return name if name and settings["name_only"] else list(dict.fromkeys(settings["call_me"] + name)) or ["boss"]


def voices_of(settings, folder=""):
    v = for_folder(settings["voices_here"], folder) or settings["voice"]
    return [v] if isinstance(v, str) else list(v)
