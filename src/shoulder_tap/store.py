"""Where things live, and the user's settings."""
import json, os
from pathlib import Path

DATA = Path(os.environ.get("SHOULDER_TAP_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "shoulder-tap")
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
CONFIG, MODELS, LOG = DATA / "config.json", DATA / "models", DATA / "watcher.log"

DEFAULTS = {
    "voice": "af_heart",
    "speed": 1.0,
    "wait": False,  # hold recaps until you are back at the PC
    "call_me": ["boss"],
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


def voices_of(settings):
    v = settings["voice"]
    return [v] if isinstance(v, str) else list(v)
