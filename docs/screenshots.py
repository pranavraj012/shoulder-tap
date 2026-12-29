"""Redraw the README pictures:  uv run docs/screenshots.py"""
from pathlib import Path

from rich.console import Console

from voice_recaps import store, ui

HERE = Path(__file__).parent
SHOTS = {
    "status": lambda: ui.status(store.DEFAULTS | {"voice": ["af_heart", "am_puck"]}, True, False),
    "help": ui.commands,
    "voices": lambda: ui.voice_table(["af_heart"]),
}
for name, draw in SHOTS.items():
    ui.console = Console(record=True, width=78, highlight=False, force_terminal=True, legacy_windows=False, quiet=False, file=open("nul", "w", encoding="utf-8"))
    draw()
    ui.console.save_svg(str(HERE / f"{name}.svg"), title="Terminal")
