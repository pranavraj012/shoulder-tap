"""The guided setup."""
import questionary
from questionary import Choice, Style
from rich.progress import BarColumn, DownloadColumn, Progress, TextColumn, TimeRemainingColumn

from . import hooks, manners, speech, styles, ui, watcher
from .store import CONFIG, DEFAULTS, UserError, load, save, voices_of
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


def settle_name(name, pronounce, voice, settings):
    """Say the name, and take phonetic spellings until it sounds right."""
    pronounce = dict(pronounce)
    while True:
        hear(f"Welcome back, {name}. This is for {name}.", voice, settings | {"pronounce": pronounce})
        if ask("confirm", "Did your name sound right?", default=True):
            return pronounce
        ui.console.print("  [dim]Spell it out in syllables, with capitals where the stress goes:[/]\n"
                         "  [dim]Siobhan is[/] shi-VAWN[dim], Nguyen is[/] WIN[dim]. IPA works too:[/] /ʃɪˈvɔːn/")
        pronounce[name] = ask("text", f"How does {name} sound?", validate=lambda s: bool(s.strip()) or "Type something").strip()


def choose_name(settings, voice):
    """Titles, your name, or both. They take turns."""
    picked = ask("checkbox", "What should it call you?", instruction="(Space to choose, several take turns, Enter when done)",
                 validate=lambda a: bool(a) or "Choose at least one",
                 choices=[Choice("boss", checked=True), "chief", "sir", "ma'am", Choice("my name", "name"), Choice("something else", "other")])
    titles = [p for p in picked if p not in ("name", "other")]
    if "other" in picked:
        titles.append(ask("text", "Something else:", validate=lambda s: bool(s.strip()) or "Type something").strip())
    if "name" not in picked:
        return {"call_me": titles, "name": ""}
    name = ask("text", "Your name:", validate=lambda s: bool(s.strip()) or "Type something").strip()
    return {"call_me": titles, "name": name, "pronounce": settle_name(name, settings["pronounce"], voice, settings)}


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
        hear(speech.fill(DEFAULTS["greetings"][1], settings, "my project") + " The tests are passing.", voice, settings)
        if ask("confirm", f"Keep {name_of(voice)}?", default=True):
            return voice


def choose_style(settings):
    while True:
        name = ask("select", "Pick a personality:", instruction="(Enter to hear one)",
                   choices=[Choice(f"{n:<16} {s['about']}", n) for n, s in styles.STYLES.items()]
                   + ([Choice("Keep what I have now", "")] if CONFIG.exists() else []))
        if not name:
            return {}
        style = styles.find(name)[1]
        trial = settings | style
        hear(speech.fill(trial["greetings"][0], trial, "my project") + " The tests are passing.", voices_of(trial)[0], trial)
        if ask("confirm", f"Go with {name}?", default=True):
            before = settings["before_style"] or {k: settings[k] for k in (*styles.PARTS, "style")}
            return style | {"style": name} | ({"before_style": before} if CONFIG.exists() else {})


def run():
    settings = load()
    ui.panel("This tells you, out loud, what Claude Code is up to\nwhile you're in another window.\n\n"
             "[dim]About two minutes. Press Ctrl+C to leave at any time.[/]", "tap setup")
    try:
        download()
        settings |= choose_name(settings, voices_of(settings)[0])
        settings |= choose_style(settings)
        if ask("confirm", "Pick a different voice or speed?", default=False):
            voices = [choose_voice(settings, "Pick a voice:")]
            if ask("confirm", "Add a second voice, taking turns?", default=False):
                voices.append(choose_voice(settings, "Pick the second voice:", skip=voices))
            settings["voice"] = voices if len(voices) > 1 else voices[0]
            settings["speed"] = ask("select", "How fast should it talk?", choices=[
                Choice("Normal", 1.0), Choice("Relaxed", 0.9), Choice("Brisk", 1.15), Choice("Fast", 1.3)])
        voices = voices_of(settings)
        about = ask("checkbox", "What should it tell you?", instruction="(Space to choose, Enter when done)", choices=[
            Choice("Claude needs your permission or an answer", "needs", checked=True),
            Choice("Claude finished a task that took a while", "done", checked=True),
            Choice("A short recap when you step away", "recaps", checked=True)])
        settings["recaps"] = "recaps" in about
        settings["wait"] = ask("select", "If you've left the PC when something happens:", choices=[
            Choice("Tell me right away", False), Choice("Wait until I'm back", True)])
        auto = ask("confirm", "Start automatically whenever you open Claude Code?", default=False)
        now = ask("confirm", "Turn it on now?", default=True)
    except Cancelled:
        raise UserError("Setup stopped. Your settings are unchanged. Continue any time with: tap setup")
    settings["hotkey"] = manners.free_hotkey(settings["hotkey"])
    save(**settings)
    for name, wanted in (("autostart", auto), ("needs", "needs" in about), ("done", "done" in about)):
        if wanted != hooks.enabled(name):
            hooks.set_enabled(name, wanted)
    if now:
        watcher.start()
    ui.console.print()
    ui.ok("All set. Your settings are saved.")
    ui.panel(
        ("It's on." if now else "Turn it on in Claude Code with:  [bold]! tap start[/]") + "\n\n"
        "[bold]Try it now:[/] in Claude Code, type [bold]/recap[/]\n"
        "[bold]After that:[/] work in another window and it speaks up by itself.\n\n"
        "Inside Claude Code, put [bold]![/] in front of any command:\n"
        "  [bold]! tap puck[/]        [dim]switch voice[/]\n"
        "  [bold]! tap speed 1.2[/]   [dim]talk faster[/]\n"
        "  [bold]! tap stop[/]        [dim]turn it off[/]\n"
        "  [bold]! tap help[/]        [dim]everything else[/]\n\n"
        f"[bold]To stop it mid-sentence:[/] {settings['hotkey'] or 'tap hush'}\n"
        "[bold]No talking at night:[/] ! tap quiet 11pm-8am", "How to use it")
    speech.speak(speech.fill("All set, {you}. I'll keep you posted.", settings), voices[0], settings)
