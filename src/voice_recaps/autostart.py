"""Optionally start with Claude Code, through a SessionStart hook."""
import json, shutil, sys
from pathlib import Path

from .store import CLAUDE, DATA, UserError

SETTINGS = CLAUDE / "settings.json"


def _read():
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8-sig"))
        if not isinstance(settings, dict):
            raise ValueError("expected an object")
        return settings
    except FileNotFoundError:
        return {}
    except ValueError as e:
        raise UserError(f"Claude Code's settings file can't be read, so it was left alone: {SETTINGS}\n{e}")


def _ours(hook):
    return "voice_recaps" in hook.get("args", [])


def enabled():
    groups = _read().get("hooks", {}).get("SessionStart", [])
    return any(_ours(h) for g in groups for h in g.get("hooks", []))


def set_enabled(on):
    settings = _read()
    hooks = settings.setdefault("hooks", {})
    groups = []
    for g in hooks.get("SessionStart", []):  # drop our own entry, keep everyone else's
        rest = [h for h in g.get("hooks", []) if not _ours(h)]
        if rest or not g.get("hooks"):
            groups.append(g | {"hooks": rest})
    if on:
        python = Path(sys.executable).with_name("python.exe").as_posix()
        groups.append({"hooks": [{"type": "command", "command": python,
                                  "args": ["-m", "voice_recaps", "start", "--quiet"], "timeout": 15}]})
    hooks["SessionStart"] = groups
    if not groups:
        del hooks["SessionStart"]
    if not hooks:
        del settings["hooks"]
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS.exists():
        shutil.copy(SETTINGS, DATA / "claude-settings.backup.json")
    part = SETTINGS.with_name("settings.json.voice-part")
    part.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(SETTINGS)
