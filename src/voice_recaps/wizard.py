"""The guided setup."""
import questionary
from questionary import Choice, Style
from rich.progress import BarColumn, DownloadColumn, Progress, TextColumn, TimeRemainingColumn

from . import autostart, speech, ui, watcher
from .store import DEFAULTS, UserError, load, save, voices_of
from .voices import SUGGESTED, VOICES, name_of

STYLE = Style([("qmark", f"fg:{ui.ACCENT} bold"), ("question", "bold"), ("answer", f"fg:{ui.ACCENT} bold"),
               ("pointer", f"fg:{ui.ACCENT} bold"), ("highlighted", f"fg:{ui.ACCENT} bold"), ("instruction", "fg:#888888")])


class Cancelled(Exception):
    pass


def ask(kind, message, **options):
    answer = getattr(questionary, kind)(message, style=STYLE, qmark="›", **options).ask(kbi_msg="")
    if answer is None:
        raise Cancelled
    return answer


def download():
    if speech.ready():
        return
    total = sum(size for size, _ in speech.FILES.values())
    with Progress(TextColumn("  Downloading voices"), BarColumn(complete_style=ui.ACCENT), DownloadColumn(),
                  TimeRemainingColumn(), console=ui.console) as bar:
        task = bar.add_task("", total=total)
        speech.download(lambda n: bar.advance(task, n))
    ui.ok("Voices downloaded")


def hear(text, voice, settings):
    with ui.console.status("[dim]Speaking...[/]"):
        speech.speak(text, voice, settings)


def choose_name(settings, voice):
    choice = ask("select", "What should it call you?", choices=["boss", "chief", "sir", "ma'am", "my name", "something else"])
    if choice not in ("my name", "something else"):
        return [choice], settings["pronounce"]
    name = ask("text", "Your name:" if choice == "my name" else "Type it:", validate=lambda s: bool(s.strip()) or "Type something").strip()
    pronounce = dict(settings["pronounce"])
    while True:
        hear(f"Welcome back, {name}.", voice, settings | {"pronounce": pronounce})
        if ask("confirm", "Did that sound right?", default=True):
            return [name], pronounce
        pronounce[name] = ask("text", "Spell it the way it sounds (Nguyen would be Win):",
                              validate=lambda s: bool(s.strip()) or "Type something").strip()


def choose_voice(settings, message, skip=()):
    options = [v for v in SUGGESTED if v not in skip]

    def label(v):
        name, accent, gender, grade = VOICES[v]
        return f"{name:<9} {accent} {gender}" + (f", grade {grade}" if grade else "")

    while True:
        voice = ask("select", message, instruction="(Enter to hear one)",
                    choices=[Choice(label(v), v) for v in options] + [Choice("Show all voices", "all")])
        if voice == "all":
            options = [v for v in VOICES if v not in skip and (v not in speech.POCKET or speech.has_pocket())]
            continue
        hear(speech.fill(DEFAULTS["greetings"][1], settings) + " The tests are passing.", voice, settings)
        if ask("confirm", f"Keep {name_of(voice)}?", default=True):
            return voice


def run():
    settings = load()
    ui.panel("Claude Code writes a short recap when you step away.\nThis reads it to you, so you don't have to go back and look.\n\n"
             "[dim]About two minutes. Press Ctrl+C to leave at any time.[/]", "voice setup")
    try:
        download()
        settings["call_me"], settings["pronounce"] = choose_name(settings, voices_of(settings)[0])
        voices = [choose_voice(settings, "Pick a voice:")]
        if ask("confirm", "Add a second voice, taking turns?", default=False):
            voices.append(choose_voice(settings, "Pick the second voice:", skip=voices))
        settings["voice"] = voices if len(voices) > 1 else voices[0]
        settings["speed"] = ask("select", "How fast should it talk?", choices=[
            Choice("Normal", 1.0), Choice("Relaxed", 0.9), Choice("Brisk", 1.15), Choice("Fast", 1.3)])
        settings["wait"] = ask("select", "If you've left the PC when a recap arrives:", choices=[
            Choice("Read it right away", False), Choice("Wait until I'm back", True)])
        auto = ask("confirm", "Start automatically whenever you open Claude Code?", default=False)
        now = ask("confirm", "Turn it on now?", default=True)
    except Cancelled:
        raise UserError("Setup stopped. Your settings are unchanged. Continue any time with: voice setup")
    save(**settings)
    if auto != autostart.enabled():
        autostart.set_enabled(auto)
    if now:
        watcher.start()
    ui.console.print()
    ui.ok("All set. Your settings are saved.")
    ui.panel(
        ("It's on." if now else "Turn it on in Claude Code with:  [bold]! voice start[/]") + "\n\n"
        "[bold]Try it now:[/] in Claude Code, type [bold]/recap[/]\n"
        "[bold]After that:[/] leave Claude Code for 3 minutes and it speaks up by itself.\n\n"
        "Inside Claude Code, put [bold]![/] in front of any command:\n"
        "  [bold]! voice puck[/]        [dim]switch voice[/]\n"
        "  [bold]! voice speed 1.2[/]   [dim]talk faster[/]\n"
        "  [bold]! voice stop[/]        [dim]be quiet[/]\n"
        "  [bold]! voice help[/]        [dim]everything else[/]", "How to use it")
    speech.speak(speech.fill("All set, {you}. I'll keep you posted.", settings), voices[0], settings)
