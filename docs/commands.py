"""Rewrite docs/commands.md from the help pages:  uv run docs/commands.py"""
from pathlib import Path

from shoulder_tap import ui
from shoulder_tap.helptext import PAGES


def build():
    seen, out = set(), ["# Every command", "", "The same text as `tap <command> --help`. In Claude Code, put `!` in front: `! tap start`.", ""]

    def add(name):
        if name in seen:
            return
        seen.add(name)
        about, examples, more = PAGES[name]
        out.extend([f"### {'Choosing a voice' if name == 'use' else 'tap ' + name}", "", about, "", "| Type | |", "|---|---|"])
        out.extend(f"| `{f'tap {command}'.strip()}` | {what} |" for command, what in examples)
        out.extend(["", *([more, ""] if more else [])])

    for section, rows in ui.COMMANDS:
        names = [command.split()[0] if command else "status" for command, _ in rows]
        names = [n if n in PAGES else "use" for n in names]
        if set(names) - seen:
            out.extend([f"## {section}", ""])
        for name in names:
            add(name)
    out.extend(["## The rest", ""])
    for name in PAGES:
        add(name)
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    (Path(__file__).parent / "commands.md").write_text(build(), encoding="utf-8", newline="\n")
