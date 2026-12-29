"""`tap update`. It only ever looks for a new version when you run it."""
import importlib.metadata, re, shutil, subprocess, urllib.request

from . import speech, watcher
from .store import UserError

REPO = "pranavraj012/shoulder-tap"
ZIP = f"https://github.com/{REPO}/archive/refs/heads/main.zip"


def current():
    return importlib.metadata.version("shoulder-tap")


def latest():
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/main/pyproject.toml", timeout=15) as r:
            return re.search(r'^version = "([\d.]+)"', r.read().decode(), re.M)[1]
    except (OSError, TypeError):
        raise UserError("Couldn't check for a new version. Are you online?")


def newer(a, b):
    return [int(n) for n in a.split(".")] > [int(n) for n in b.split(".")]


def script(uv, source, was_on, wait_for):
    """Windows can't replace a program while it's running, so this runs in its own window once tap has closed."""
    spec = f"shoulder-tap{'[pocket]' * speech.has_pocket()} @ {source}"
    q = lambda text: "'" + str(text).replace("'", "''") + "'"
    lines = ["$Host.UI.RawUI.WindowTitle = 'Updating shoulder-tap'", "Write-Host 'Updating shoulder-tap...'",
             f"Wait-Process -Id {wait_for} -Timeout 30 -ErrorAction SilentlyContinue", "Start-Sleep 1",
             f"& {q(uv)} tool install --reinstall-package shoulder-tap --refresh-package shoulder-tap {q(spec)}",
             "if ($LASTEXITCODE) { Write-Host 'The update failed. Your settings are safe. Details are above.'; Read-Host 'Press Enter to close'; exit 1 }"]
    lines += [f"& (Join-Path (& {q(uv)} tool dir --bin) 'tap.exe') start"] if was_on else []
    return "; ".join([*lines, "Write-Host 'Done.'", "Start-Sleep 3"])


def start(source=ZIP):
    import os
    uv = shutil.which("uv")
    if not uv:
        raise UserError("Updating needs uv, which isn't on your PATH")
    was_on = watcher.stop()
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script(uv, source, was_on, os.getpid())],
                     creationflags=subprocess.CREATE_NEW_CONSOLE)
