"""The `voice` command."""
import shutil, sys

from . import autostart, speech, ui, watcher
from .store import CLAUDE, CONFIG, DATA, DEFAULTS, LOG, UserError, load, save, voices_of
from .voices import VOICES, find, name_of


def interactive():
    return sys.stdin.isatty() and sys.stdout.isatty()


def cmd_status(args):
    if not CONFIG.exists() or not speech.ready():
        ui.panel("Not set up yet. Open a normal terminal and run:\n\n  [bold]voice setup[/]", "voice")
        return
    ui.status(load(), watcher.running(), autostart.enabled())


def cmd_setup(args):
    if "--defaults" in args:
        speech.download()
        save()
        ui.ok("Set up with the default settings. Turn it on with: voice start")
    elif not interactive():
        raise UserError("Setup asks questions, so it needs a normal terminal. Open one and run: voice setup\n"
                        "To skip the questions: voice setup --defaults")
    else:
        from . import wizard
        wizard.run()


def cmd_start(args):
    quiet = "--quiet" in args  # used by the Claude Code hook
    if not speech.ready():
        if quiet:
            return
        raise UserError("Not set up yet. Open a normal terminal and run: voice setup")
    fresh = watcher.start()
    if not quiet:
        ui.ok("Recaps are on until you run voice stop or close Claude Code" if fresh else "Recaps are already on")


def cmd_stop(args):
    ui.ok("Recaps are off" if watcher.stop() else "Recaps are already off")


def sample(settings):
    for v in voices_of(settings):
        speech.speak(speech.fill(f"{name_of(v)} here, {{you}}. This is how I sound.", settings), v, settings)


def cmd_use(names):
    voices = list(dict.fromkeys(find(n) for n in names))
    settings = load() | {"voice": voices if len(voices) > 1 else voices[0]}
    sample(settings)  # a voice that can't speak is never saved
    save(voice=settings["voice"])
    ui.ok("Taking turns: " + ", ".join(map(name_of, voices)) if len(voices) > 1 else f"Voice: {name_of(voices[0])}")


def cmd_list(args):
    ui.voice_table(voices_of(load()))


def cmd_preview(names):
    settings = load()
    for v in [find(n) for n in names] or [v for v in VOICES if v not in speech.POCKET]:
        ui.console.print(f"  {name_of(v)}")
        speech.speak(speech.fill(f"Hi {{you}}, I'm {name_of(v)}. Your build is finished, and the tests are passing.", settings), v, settings)


def cmd_test(args):
    sample(load())


def cmd_speed(args):
    now = load()["speed"]
    words = {"faster": now + 0.1, "slower": now - 0.1, "normal": 1.0}
    try:
        speed = round(words[args[0]] if args[0] in words else float(args[0]), 2)
        if not 0.5 <= speed <= 2:
            raise ValueError
    except (IndexError, ValueError):
        raise UserError("Give a speed from 0.5 to 2, or: faster, slower, normal")
    settings = save(speed=speed)
    ui.ok(f"Speed: {speed:g}×")
    if set(voices_of(settings)) & speech.POCKET:
        ui.console.print("  [dim]Eponine has one speed, so this only affects the other voices.[/]")
    sample(settings)


def cmd_callme(args):
    if not args:
        raise UserError('Say what it should call you: voice callme boss\nSeveral take turns: voice callme boss chief "big cheese"')
    settings = save(call_me=args)
    ui.ok("It will call you: " + ", ".join(args))
    if not any("{you}" in g for g in settings["greetings"]):
        ui.console.print("  [dim]None of your greetings contain {you}, so you won't hear this yet.[/]")
    for name in args:
        speech.speak(speech.fill("Welcome back, {you}.", settings | {"call_me": [name]}), settings=settings)


def cmd_pronounce(args):
    words = dict(load()["pronounce"])
    if len(args) == 2 and args[0] == "remove" and args[1] in words:
        del words[args[1]]
        save(pronounce=words)
        ui.ok(f"{args[1]} is back to normal")
    elif len(args) == 2 and args[0] != "remove":
        words[args[0]] = args[1]
        settings = save(pronounce=words)
        ui.ok(f"{args[0]} will sound like {args[1]}")
        speech.speak(f"{args[0]}. It's about {args[0]}.", settings=settings)
    elif args:
        raise UserError("Give the word, then how it sounds: voice pronounce Nguyen Win\nUndo it: voice pronounce remove Nguyen")
    else:
        for word, sound in words.items():
            ui.console.print(f"  {word}  [dim]sounds like[/]  {sound}")
        if not words:
            ui.console.print("  Nothing yet. Example: voice pronounce Nguyen Win")


def cmd_greetings(args):
    settings = load()
    items, action, rest = list(settings["greetings"]), args[0] if args else "list", args[1:]
    text = " ".join(rest).strip()
    if action == "add" and text:
        settings = save(greetings=items + [text])
        ui.ok(f"Added number {len(items) + 1}")
        speech.speak(speech.clean(speech.fill(text, settings)), settings=settings)
    elif action in ("remove", "test") and text.isdigit() and 1 <= int(text) <= len(items):
        chosen = items.pop(int(text) - 1)
        if action == "test":
            speech.speak(speech.clean(speech.fill(chosen, settings)), settings=settings)
        else:
            save(greetings=items)
            ui.console.print(f"[green]✓[/] Removed: ", end="")
            ui.console.print(chosen, markup=False)
            if not items:
                ui.console.print("  [dim]No greetings left, so it goes straight to the recap.[/]")
    elif action == "reset":
        save(greetings=DEFAULTS["greetings"])
        ui.ok("Back to the original greetings")
    elif action == "list":
        for n, g in enumerate(items, 1):
            ui.console.print(f"[dim]{n:>3}[/]  ", end="")
            ui.console.print(g, markup=False)
    else:
        raise UserError('Try: voice greetings\n     voice greetings add "Hey {you}, news on {project}."\n'
                        "     voice greetings test 3\n     voice greetings remove 3\n     voice greetings reset")


def cmd_say(args):
    if not args:
        raise UserError('Give it something to say: voice say "Hello"')
    speech.speak(speech.clean(" ".join(args)))


def cmd_autostart(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"Autostart is {'on' if autostart.enabled() else 'off'}. Change it with: voice autostart on, or off")
    autostart.set_enabled(args == ["on"])
    ui.ok("It will start whenever you open Claude Code" if args == ["on"] else "It will only start when you run voice start")


def cmd_wait(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"Waiting is {'on' if load()['wait'] else 'off'}. Change it with: voice wait on, or off")
    save(wait=args == ["on"])
    ui.ok("If you've left the PC, recaps wait until you touch the mouse or keyboard" if args == ["on"] else "Recaps are read right away, even if you've left the PC")


def cmd_doctor(args):
    def check(good, label, fix=""):
        ui.console.print(f"  [green]✓[/] {label}" if good else f"  [red]✗[/] {label}\n    [dim]{fix}[/]")

    check(speech.ready(), "Voices downloaded", "Run: voice setup")
    check((CLAUDE / "projects").is_dir(), "Claude Code sessions found", f"Nothing in {CLAUDE / 'projects'} yet. Use Claude Code once.")
    check(watcher.running(), "Recaps are on", "Run: voice start")
    log = LOG.read_text(encoding="utf-8", errors="replace").splitlines() if LOG.exists() else []
    spoken = [l for l in log if " speaking as " in l]
    errors = [l for l in log if " ERROR " in l]
    check(bool(spoken), f"Last recap spoken: {spoken[-1][:16]}" if spoken else "No recap spoken yet", "In Claude Code, type: /recap")
    if errors:
        check(False, "Last problem: " + errors[-1][:16], f"Details: {LOG}")
    if speech.ready():
        speech.speak("If you can hear this, your sound works.")
        ui.console.print("\n  Did you hear a voice just now? If not, check the output device and volume in Windows.")
    ui.console.print("  [dim]Automatic recaps need three turns in a session and 3 minutes away. Check Session recap is on in /config.[/]")


def cmd_uninstall(args):
    if "--yes" not in args:
        if not interactive():
            raise UserError("This deletes your settings and the downloaded voices. To confirm: voice uninstall --yes")
        if input("Delete your settings and the downloaded voices? [y/N] ").strip().lower() not in ("y", "yes"):
            return
    watcher.stop()
    if autostart.enabled():
        autostart.set_enabled(False)
    shutil.rmtree(DATA, ignore_errors=True)
    ui.ok("Removed. To remove the command itself: uv tool uninstall voice-recaps")


def cmd_help(args):
    ui.commands()


COMMANDS = {n[4:]: f for n, f in globals().items() if n.startswith("cmd_") and n != "cmd_use"}


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream:  # None under pythonw
            stream.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    try:
        if sys.platform != "win32":
            raise UserError("Sorry, this only works on Windows for now.")
        if args == ["watch"]:
            watcher.watch()
        elif not args:
            cmd_status(args)
        elif args[0] in ("-h", "--help"):
            cmd_help(args)
        elif args[0] in COMMANDS:
            COMMANDS[args[0]](args[1:])
        else:
            cmd_use(args[1:] if args[0] == "use" and args[1:] else args)
    except UserError as e:
        ui.console.print(f"[{ui.ACCENT}]●[/] ", end="")
        ui.console.print(str(e), markup=False, soft_wrap=True)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
