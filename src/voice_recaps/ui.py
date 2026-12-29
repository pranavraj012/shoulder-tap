"""How everything looks in the terminal."""
from rich.box import ROUNDED
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .store import voices_of
from .voices import VOICES, name_of

ACCENT = "#e07a5f"
console = Console(highlight=False)

COMMANDS = [
    ("Everyday", [
        ("start", "Read recaps aloud"),
        ("stop", "Stop reading them"),
        ("", "Show what's set now"),
    ]),
    ("Voice", [
        ("heart", "Switch voice"),
        ("heart puck", "Alternate, one recap each"),
        ("list", "See every voice"),
        ("preview emma george", "Hear voices without switching"),
        ("speed 1.2", "0.5 to 2, or faster, slower, normal"),
    ]),
    ("Make it yours", [
        ("callme boss chief", "What it calls you; several take turns"),
        ("pronounce Nguyen Win", "Fix how it says a word"),
        ("greetings", "List them, numbered"),
        ('greetings add "Hi {you}."', "Add your own; {project} works too"),
        ("greetings test 3", "Hear one"),
        ("greetings remove 3", "Remove one"),
    ]),
    ("Setup", [
        ("setup", "The guided setup"),
        ("autostart on", "Start with Claude Code, or off"),
        ("wait on", "If you've left the PC, wait until you're back"),
        ('say "Hello"', "Say anything"),
        ("doctor", "Find out why it's silent"),
        ("uninstall", "Remove settings and voices"),
    ]),
]


def ok(message):
    console.print(f"[green]✓[/] {message}")


def panel(body, title):
    console.print(Panel(body, title=f"[bold {ACCENT}]{title}[/]", title_align="left", border_style="dim", box=ROUNDED, padding=(1, 2), expand=False))


def status(settings, on, auto):
    voices = voices_of(settings)
    t = Table.grid(padding=(0, 3))
    t.add_column(style="dim")
    t.add_column()
    t.add_row("Recaps", "[bold green]● on[/]" if on else "[dim]○ off[/]   turn on with [bold]voice start[/]")
    names = " and ".join(name_of(v) for v in voices) if len(voices) < 3 else ", ".join(map(name_of, voices))
    t.add_row("Voice", f"[bold]{names}[/]" + (", taking turns" if len(voices) > 1 else ""))
    t.add_row("Speed", f"{settings['speed']:g}×")
    t.add_row("Calls you", Text(", ".join(settings["call_me"])))
    t.add_row("Greetings", str(len(settings["greetings"])))
    t.add_row("If you're away", "waits until you're back" if settings["wait"] else "speaks anyway")
    t.add_row("Autostart", "on" if auto else "off")
    panel(t, "voice")
    console.print("  [dim]All commands:[/] voice help")


def commands():
    t = Table.grid(padding=(0, 3))
    t.add_column(no_wrap=True)
    t.add_column(style="dim")
    for i, (section, rows) in enumerate(COMMANDS):
        if i:
            t.add_row("", "")
        t.add_row(f"[bold {ACCENT}]{section}[/]", "")
        for command, about in rows:
            t.add_row(Text(f"voice {command}".strip()), about)
    panel(t, "voice help")
    console.print("  [dim]Inside Claude Code, put ! in front:[/] ! voice start")


def voice_table(current):
    t = Table(box=ROUNDED, border_style="dim", header_style=f"bold {ACCENT}")
    for column in ("Voice", "Accent", "", "Grade"):
        t.add_column(column)
    group = None
    for v, (name, accent, gender, grade) in VOICES.items():
        if group not in (None, (accent, gender)):
            t.add_section()
        group = (accent, gender)
        mark = " ●" if v in current else ""
        t.add_row(f"[bold]{name}[/][green]{mark}[/]", accent, gender, grade or "[dim]optional extra[/]")
    console.print(t)
    console.print("  [dim]Grades are from Kokoro's authors. Hear one:[/] voice preview emma")
