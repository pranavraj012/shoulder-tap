"""Redraw the README pictures:  uv run docs/screenshots.py"""
from pathlib import Path

from rich.console import Console

from shoulder_tap import store, ui

HERE = Path(__file__).parent
SHOTS = {
    "styles": lambda: ui.style_list("secretary"),
    "status": lambda: ui.status(store.DEFAULTS | {"voice": ["af_heart", "am_puck"]}, True, {"needs", "done"}),
    "help": ui.commands,
    "voices": lambda: ui.voice_table(["af_heart"]),
}
for name, draw in SHOTS.items():
    ui.console = Console(record=True, width=78, highlight=False, force_terminal=True, legacy_windows=False, quiet=False, file=open("nul", "w", encoding="utf-8"))
    draw()
    ui.console.save_svg(str(HERE / f"{name}.svg"), title="Terminal")
