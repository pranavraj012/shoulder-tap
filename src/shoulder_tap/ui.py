"""How everything looks in the terminal."""
import os, random, time
from datetime import datetime

from rich.box import ROUNDED
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import manners, styles
from .helptext import PAGES
from . import bubble as looks
from . import chimes as sounds
from .store import names_of, voices_of
from .talk import spoken_key
from .voices import VOICES, name_of

ACCENT = "#e07a5f"
console = Console(highlight=False)

COMMANDS = [
    ("Everyday", [
        ("start", "Turn it on"),
        ("stop", "Turn it off"),
        ("", "Show what's set now"),
    ]),
    ("What it tells you", [
        ("needs on", "Claude is stuck waiting for you"),
        ("done on", "Claude finished a task that took a while"),
        ("done 5", "Only tasks of 5 minutes or more"),
        ("recaps off", "The recap when you step away"),
    ]),
    ("Use it with anything", [
        ("run npm test", "Run a command, hear how it ended"),
        ('send "Backup finished"', "Say something from a script"),
        ("start --stay", "Stay on without Claude Code"),
    ]),
    ("Keep it quiet", [
        ("hush", "Stop talking now, or press the hotkey"),
        ("again", "Repeat the last message"),
        ("mute 1h", "Silence for a while"),
        ("mute here", "Only this project. tap unmute here ends it"),
        ("quiet 11pm-8am", "Quiet hours, every day"),
        ("calls quiet", "Wait until your call is over"),
        ("hotkey ctrl+alt+x", "Choose the hotkey"),
        ("hotkey again ctrl+alt+r", "A key that repeats the last message"),
    ]),
    ("Personality", [
        ("style", "See the ready-made styles"),
        ("style butler", "Use one. tap style undo goes back"),
        ("detail short", "One line. Or chime, or full"),
        ("bubble on", "Show the words in a small window"),
        ("bubble large light", "Its place, size and look: tap bubble"),
        ("bubble wave", "What moves with the voice"),
        ("bubble color here teal", "This project's color. They each get one"),
        ("bubble catchup off", "Don't show what I missed in full screen"),
        ("talk on", "Hold a key to reply by voice"),
        ("talk key mouse4", "Choose the key, or press it: tap talk key"),
        ("chime", "The sound before it speaks. See them all"),
        ("chime glow", "Pick one, or your own .wav, or off"),
        ("chime done glow", "A different one for finished tasks"),
    ]),
    ("Voice", [
        ("heart", "Switch voice"),
        ("heart puck", "Take turns"),
        ("here emma", "A different voice in this folder"),
        ("list", "See every voice"),
        ("preview emma george", "Hear voices without switching"),
        ("speed 1.2", "0.5 to 2, or faster, slower, normal"),
    ]),
    ("Make it yours", [
        ("callme boss chief", "What it calls you; several take turns"),
        ("name Siobhan shi-VAWN", "Your name, and how it sounds"),
        ("name only", "Just your name. tap name mix adds titles"),
        ("pronounce nginx engine-x", "Fix how it says a word"),
        ('project "My App"', "What to call the folder you're in"),
        ("greetings", "List them, numbered"),
        ('greetings add "Hi {you}."', "Add your own; {project} works too"),
        ("greetings test 3", "Hear one"),
        ("greetings remove 3", "Remove one"),
    ]),
    ("Setup", [
        ("settings", "Change anything from a menu"),
        ("setup", "The guided setup"),
        ("tour", "Practice the basics, in a minute"),
        ("update", "Get the latest version"),
        ("autostart on", "Start with Claude Code, or off"),
        ("look off", "Speak even if you're watching"),
        ("wait on", "Hold messages until you're back"),
        ('say "Hello"', "Say anything"),
        ("doctor", "Find out why it's silent"),
        ("uninstall", "Remove settings and voices"),
    ]),
]


TIPS = [  # (setting that makes it pointless, tip)
    (None, "New here? tap tour takes a minute"),
    ("quiet", "Want silence at night? tap quiet 11pm-8am"),
    ("calls", "On calls a lot? tap calls quiet"),
    ("style", "Fancy a change? tap style butler"),
    ("voices_here", "Tell projects apart by voice: tap here emma"),
    ("bubble", "Want to see the words too? tap bubble on"),
    (None, "Want a different sound? tap chime"),
    (None, "Need an hour of peace? tap mute 1h"),
    ("muted_here", "One project too chatty? tap mute here"),
    (None, "Missed what it said? tap again"),
    ("again_key", "Missed it mid-game? tap hotkey again ctrl+alt+r"),
    ("projects", 'Folder has an odd name? tap project "My App"'),
    (None, "Waiting on a slow command? Put tap run in front of it"),
]


def tip(settings):
    return random.choice([t for unless, t in TIPS if not (unless and settings[unless])])


def clock(at):
    then = datetime.fromtimestamp(at)
    return then.strftime("%H:%M" if then.date() == datetime.now().date() else "%a %H:%M")


def folder_name(folder, settings):
    """This exact folder, by the name you gave it or its own. Never the project around it."""
    return settings["projects"].get(os.path.normcase(folder)) or os.path.basename(os.path.realpath(folder)) or folder  # realpath: saved in lower case


def ok(message):
    console.print(f"[green]✓[/] {message}")


def panel(body, title):
    console.print(Panel(body, title=f"[bold {ACCENT}]{title}[/]", title_align="left", border_style="dim", box=ROUNDED, padding=(1, 2), expand=False))


def chimes(settings):
    t = Table.grid(padding=(0, 3))
    t.add_column(style="bold")
    t.add_column(style="dim")
    for name, sound in sounds.SOUNDS.items():
        t.add_row(name, sound[0])
    t.add_row("", "")
    if settings["chime_on"]:
        for kind, label in sounds.KINDS.items():
            t.add_row(Text(sounds.chosen(settings, kind), style=ACCENT), label)
        t.add_row(Text(str(settings["chime_volume"]), style=ACCENT), "Volume")
    else:
        t.add_row("Off", "turn on with tap chime on")
    t.add_row("", "")
    t.add_row("Hear one", "tap chime test glow")
    t.add_row("Use it", "tap chime glow, or tap chime done glow")
    panel(t, "chime")


def bubble(settings):
    t = Table.grid(padding=(0, 3))
    t.add_column(style="bold")
    t.add_column()
    for label, key, options in (("Place", "bubble_at", looks.PLACES), ("Size", "bubble_size", looks.SIZES), ("Look", "bubble_theme", (*looks.THEMES, "auto")), ("Color", "bubble_color", looks.COLORS), ("Animation", "bubble_motion", looks.MOTIONS)):
        names = [*options] + ([settings[key]] if settings[key] not in options else [])
        t.add_row(label, Text("  ").join(Text(n, style=f"bold {ACCENT}" if n == settings[key] else "dim") for n in names))
    t.add_row("", "")
    t.add_row("Now", "on" if settings["bubble"] else "off   turn on with tap bubble on")
    if settings["bubble_by_project"]:
        t.add_row("Projects", Text(f"a color each. This one: {looks.color_for(settings, os.getcwd())}"))
    else:
        t.add_row("Projects", Text(f"the same color, except the ones you chose. This one: {looks.color_for(settings, os.getcwd())}" if settings["colors_here"] else "all the same color"))
    t.add_row("After full screen", "shows what you missed" if settings["bubble_catch_up"] else "shows nothing")
    t.add_row("Change it", "tap bubble top-right large light")
    t.add_row("", 'tap bubble color teal, or your own: "#3366ff"')
    t.add_row("", "tap bubble color here teal, for this project")
    t.add_row("", 'tap bubble wave')
    t.add_row("", 'tap bubble background "#14213d"')
    panel(t, "bubble")


def status(settings, on, hooks):
    voices = voices_of(settings)
    t = Table.grid(padding=(0, 3))
    t.add_column(style="dim")
    t.add_column()
    muted = settings["mute_until"] > time.time()
    until = f"until {clock(settings['mute_until'])}" if settings["mute_until"] < manners.FOREVER else "until you run [bold]tap unmute[/]"
    t.add_row("Status", f"[bold yellow]● muted[/] {until}" if on and muted else "[bold green]● on[/]" if on else "[dim]○ off[/]   turn on with [bold]tap start[/]")
    if quiet := manners.mutes(settings):
        t.add_row("Muted projects", Text(", ".join(folder_name(f, settings) + (f" (until {clock(end)})" if end < manners.FOREVER else "") for f, end in quiet.items())))
    minutes = settings["done_after"]
    about = [name for name, wanted in (("recaps", settings["recaps"]), ("needs you", "needs" in hooks),
                                       (f"finished (after {minutes:g} min)", "done" in hooks)) if wanted]
    t.add_row("Tells you", ", ".join(about) or "nothing yet   see [bold]tap help[/]")
    names = " and ".join(name_of(v) for v in voices) if len(voices) < 3 else ", ".join(map(name_of, voices))
    t.add_row("Voice", f"[bold]{names}[/]" + (", taking turns" if len(voices) > 1 else ""))
    if settings["voices_here"] and voices_of(settings, os.getcwd()) != voices:
        t.add_row("In this folder", f"[bold]{' and '.join(name_of(v) for v in voices_of(settings, os.getcwd()))}[/]")
    if settings["style"]:
        t.add_row("Style", Text(settings["style"]))
    if settings["detail"] != "full":
        t.add_row("Detail", {"short": "one line", "chime": "just a chime"}[settings["detail"]])
    t.add_row("Chime", Text(sounds.summary(settings)))
    if settings["bubble"]:
        t.add_row("Bubble", settings["bubble_at"].replace("-", " "))
    if settings["talk"]:
        t.add_row("Reply", f"hold {spoken_key(settings['talk_key'])}")
    t.add_row("Speed", f"{settings['speed']:g}×")
    t.add_row("Calls you", Text(", ".join(names_of(settings))))
    t.add_row("Greetings", str(len(settings["greetings"])))
    if settings["hotkey"]:
        t.add_row("Stop it talking", settings["hotkey"])
    if settings["again_key"]:
        t.add_row("Hear it again", settings["again_key"])
    if settings["quiet"]:
        t.add_row("Quiet hours", " to ".join(settings["quiet"]))
    if settings["calls"]:
        t.add_row("On a call", "waits until it's over")
    t.add_row("If you're away", "waits until you're back" if settings["wait"] else "speaks anyway")
    t.add_row("Autostart", "on" if "autostart" in hooks else "off")
    panel(t, "tap")
    console.print("  [dim]All commands:[/] tap help")
    console.print(f"  [dim]Tip: {tip(settings)}[/]")


def essentials(settings):
    """The few things worth remembering."""
    t = Table.grid(padding=(0, 3))
    t.add_column(style=f"bold {ACCENT}", no_wrap=True)
    t.add_column()
    for command, what in [
        ("! tap start", "Turn it on. ! tap stop turns it off"),
        ("/recap", "Hear where things stand, any time"),
        (settings["hotkey"] or "! tap hush", "Stop it mid-sentence" + (", from any app" if settings["hotkey"] else "")),
        (settings["again_key"] or "! tap again", "Repeat the last message" + (", from any app" if settings["again_key"] else "")),
        ("! tap mute 1h", "An hour of silence"),
        ("! tap puck", "Change voice. ! tap list shows them all"),
        ("! tap help", "Everything else"),
    ]:
        t.add_row(Text(command), what)
    panel(Group(Text("Type these in Claude Code. In a normal terminal, leave out the !", style="dim"), Text(""), t), "the basics")


def commands():
    t = Table.grid(padding=(0, 3))
    t.add_column(no_wrap=True)
    t.add_column(style="dim")
    for i, (section, rows) in enumerate(COMMANDS):
        if i:
            t.add_row("", "")
        t.add_row(f"[bold {ACCENT}]{section}[/]", "")
        for command, about in rows:
            t.add_row(Text(f"tap {command}".strip()), about)
    panel(t, "tap help")
    console.print("  [dim]More about one command:[/] tap speed --help")
    console.print("  [dim]Inside Claude Code, put ! in front:[/] ! tap start")


def page(name):
    about, examples, more = PAGES[name]
    t = Table.grid(padding=(0, 3))
    t.add_column(no_wrap=True)
    t.add_column(style="dim")
    for command, what in examples:
        t.add_row(Text(f"tap {command}".strip(), style=f"bold {ACCENT}"), Text(what))
    parts = [Text(about), Text(""), t] + ([Text(""), Text(more, style="dim")] if more else [])
    panel(Group(*parts), "choosing a voice" if name == "use" else f"tap {name}")


def style_list(current):
    t = Table.grid(padding=(0, 3))
    t.add_column(style=f"bold {ACCENT}")
    t.add_column()
    for name, style in styles.STYLES.items():
        t.add_row(name + (" ●" if name == current else ""), style["about"])
    panel(t, "tap style")
    console.print("  [dim]Hear one:[/] tap style test butler   [dim]Use it:[/] tap style butler")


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
    console.print("  [dim]Grades are from Kokoro's authors. Hear one:[/] tap preview emma")
