"""The entries this adds to Claude Code's settings, each only if you ask for it."""
import json, shutil, sys
from pathlib import Path

from .store import CLAUDE, DATA, UserError

SETTINGS = CLAUDE / "settings.json"
# name: (Claude Code event, which kinds, what to run, options)
HOOKS = {
    "autostart": ("SessionStart", None, ["start", "--quiet"], {"timeout": 15}),
    "needs": ("Notification", "permission_prompt|elicitation_dialog|elicitation_url_dialog|agent_needs_input", ["event"], {"async": True}),
    "done": ("Stop", None, ["event"], {"async": True}),
}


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
    return "shoulder_tap" in hook.get("args", [])


def enabled(name):
    groups = _read().get("hooks", {}).get(HOOKS[name][0], [])
    return any(_ours(h) for g in groups for h in g.get("hooks", []))


def set_enabled(name, on):
    event, matcher, run, options = HOOKS[name]
    settings = _read()
    hooks = settings.setdefault("hooks", {})
    groups = []
    for g in hooks.get(event, []):  # drop our own entry, keep everyone else's
        rest = [h for h in g.get("hooks", []) if not _ours(h)]
        if rest or not g.get("hooks"):
            groups.append(g | {"hooks": rest})
    if on:
        python = Path(sys.executable).with_name("python.exe").as_posix()
        hook = {"type": "command", "command": python, "args": ["-m", "shoulder_tap", *run]} | options
        groups.append(({"matcher": matcher} if matcher else {}) | {"hooks": [hook]})
    hooks[event] = groups
    if not groups:
        del hooks[event]
    if not hooks:
        del settings["hooks"]
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS.exists():
        shutil.copy(SETTINGS, DATA / "claude-settings.backup.json")
    part = SETTINGS.with_name("settings.json.tap-part")
    part.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(SETTINGS)
