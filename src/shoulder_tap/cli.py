"""The `tap` command."""
import os, random, re, shutil, subprocess, sys, time, uuid

from . import bubble, chimes, events, hooks, manners, speech, store, styles, talk, ui, watcher
from .store import CLAUDE, DATA, DEFAULTS, LOG, UserError, for_folder, load, names_of, save, voices_of
from .voices import VOICES, find, name_of


def interactive():
    return sys.stdin.isatty() and sys.stdout.isatty()


def cmd_status(args):
    if not speech.ready():
        ui.panel("Not set up yet. Open a normal terminal and run:\n\n  [bold]tap setup[/]", "tap")
        return
    ui.status(load(), watcher.running(), {n for n in hooks.HOOKS if hooks.enabled(n)})


def cmd_setup(args):
    if "--defaults" in args:
        speech.download()
        save(hotkey=manners.free_hotkey(load()["hotkey"]))
        ui.ok("Set up with the default settings. Turn it on with: tap start")
    elif not interactive():
        raise UserError("Setup asks questions, so it needs a normal terminal. Open one and run: tap setup\n"
                        "To skip the questions: tap setup --defaults")
    else:
        from . import wizard
        wizard.run()


def cmd_settings(args):
    if not interactive():
        raise UserError("The menu needs a normal terminal, so open one and run: tap settings\nTo see your settings here: tap")
    from . import menu
    menu.run()


def cmd_tour(args):
    if not speech.ready():
        raise UserError("Not set up yet. Open a normal terminal and run: tap setup")
    if not interactive():
        ui.essentials(load())
        ui.console.print("  [dim]To try these one by one, open a normal terminal and run:[/] tap tour")
        return
    from . import tour
    tour.run()


def cmd_update(args):
    from . import update
    now, new = update.current(), update.latest()
    if not update.newer(new, now):
        ui.ok(f"You have the latest version, {now}")
        return
    ui.ok(f"Updating from {now} to {new} in a new window. Your settings are kept")
    update.start()


def cmd_start(args):
    quiet = "--quiet" in args  # used by the Claude Code hook
    if not speech.ready():
        if quiet:
            return
        raise UserError("Not set up yet. Open a normal terminal and run: tap setup")
    stay = "--stay" in args
    if stay:
        watcher.stop()  # it may be running without --stay
    settings = load()
    taken = [] if quiet or watcher.running() else [k for k in (settings["hotkey"], settings["again_key"]) if k and not manners.hotkey_free(k)]
    fresh = watcher.start(stay)
    if not quiet:
        until = "On until you run tap stop, even without Claude Code open" if stay else "On until you run tap stop or close Claude Code"
        ui.ok(until if fresh else "Already on")
        if fresh and settings["hotkey"] in taken:
            ui.console.print(f"  [dim]Another app is using {settings['hotkey']}, so it won't stop the voice. Pick another:[/] tap hotkey {manners.free_hotkey('') or 'pause'}")
        if fresh and settings["again_key"] in taken:
            ui.console.print(f"  [dim]Another app is using {settings['again_key']}, so it won't repeat the last message. Pick another:[/] tap hotkey again ctrl+shift+f10")


def cmd_stop(args):
    ui.ok("Off" if watcher.stop() else "Already off")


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
        raise UserError('Say what it should call you: tap callme boss\nSeveral take turns: tap callme boss chief "big cheese"')
    settings = save(call_me=args, name_only=False)
    ui.ok("It will call you: " + ", ".join(names_of(settings)))
    if not any("{you}" in g for g in settings["greetings"]):
        ui.console.print("  [dim]None of your greetings contain {you}, so you won't hear this yet.[/]")
    for name in args:
        speech.speak(speech.fill("Welcome back, {you}.", settings | {"call_me": [name], "name": ""}), settings=settings)


def cmd_name(args):
    settings = load()
    if not args:
        if settings["name"]:
            sound = settings["pronounce"].get(settings["name"])
            ui.console.print(f"  {settings['name']}" + (f"  [dim]sounds like[/]  {sound}" if sound else ""))
        raise UserError("Give your name: tap name Siobhan\nAnd how it sounds, if it needs help: tap name Siobhan shi-VAWN\nOnly your name, no titles: tap name only\nBoth, taking turns: tap name mix\nTo stop using it: tap name off")
    if args in (["only"], ["mix"]):
        if not settings["name"]:
            raise UserError("Tell it your name first: tap name Siobhan")
        settings = save(name_only=args == ["only"])
        ui.ok("It will call you: " + ", ".join(names_of(settings)))
        speech.speak(speech.fill("Welcome back, {you}.", settings), settings=settings)
        return
    if args == ["off"]:
        save(name="", name_only=False)
        ui.ok("It won't use your name")
        return
    name, sound = args[0].strip(), "-".join(args[1:]).strip()
    pronounce = settings["pronounce"] | ({name: sound} if sound else {})
    if interactive():
        from . import wizard
        try:
            pronounce = wizard.settle_name(name, pronounce, voices_of(settings)[0], settings)
        except wizard.Cancelled:
            raise UserError("Nothing was changed")
    else:
        speech.speak(f"Welcome back, {name}. This is for {name}.", settings=settings | {"pronounce": pronounce})
    save(name=name, pronounce=pronounce)
    others = [] if settings["name_only"] else settings["call_me"]
    ui.ok(f"It will call you {name}" + (f", taking turns with {', '.join(o for o in others if o != name)}" if set(others) - {name} else ""))
    if not interactive():
        ui.console.print("  [dim]Not quite right? Add how it sounds, with capitals where the stress goes. Siobhan, for example, would be:[/] tap name Siobhan shi-VAWN")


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
        raise UserError("Give the word, then how it sounds: tap pronounce Nguyen Win\nUndo it: tap pronounce remove Nguyen")
    else:
        for word, sound in words.items():
            ui.console.print(f"  {word}  [dim]sounds like[/]  {sound}")
        if not words:
            ui.console.print("  Nothing yet. Example: tap pronounce Nguyen Win")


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
            ui.console.print("[green]✓[/] Removed: ", end="")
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
        raise UserError('Try: tap greetings\n     tap greetings add "Hey {you}, news on {project}."\n'
                        "     tap greetings test 3\n     tap greetings remove 3\n     tap greetings reset")


def cmd_say(args):
    if not args:
        raise UserError('Give it something to say: tap say "Hello"')
    speech.speak(speech.clean(" ".join(args)))


def deliver(message):
    """Pass a message to the watcher. False if it isn't running."""
    if not watcher.running():
        return False
    now = time.time()
    events.leave({"kind": "message", "message": message, "cwd": os.getcwd(), "key": f"message {uuid.uuid4()}", "at": now, "pid": int(os.environ.get("CLAUDE_PID") or 0)})
    return True


def cmd_send(args):
    if not " ".join(args).strip():
        raise UserError('Give it a message: tap send "Backup finished"')
    if deliver(" ".join(args)):
        ui.ok("Sent")
    else:
        ui.console.print("  [dim]Not said, because it isn't on. Turn it on with:[/] tap start --stay")


def cmd_run(args):
    if not args:
        raise UserError('Give it a command: tap run npm test\nWith && or pipes, use quotes: tap run "npm test && npm run build"')
    if len(args) == 1 and " " in args[0]:
        command, shell, label = args[0], True, args[0]
    else:
        program = shutil.which(args[0])
        if not program:
            raise UserError(f"There is no program called {args[0]}")
        command, shell, label = [program, *args[1:]], False, " ".join([os.path.basename(args[0]), *args[1:]])
    if not watcher.running():
        print("tap: it isn't on, so it won't say when this ends. Turn it on with: tap start --stay", file=sys.stderr)
    began = time.monotonic()
    process = subprocess.Popen(command, shell=shell)
    try:
        code = process.wait()
    except KeyboardInterrupt:  # the command got the Ctrl+C too
        process.wait()
        sys.exit(130)
    minutes = round((time.monotonic() - began) / 60)
    words = [w for w in label.split("&&")[0].split("|")[0].split() if not w.startswith("-")][:3]
    said = " ".join(words) + (" and the rest" if "&&" in label else "")
    good = "passed" if any(w in label for w in ("test", "check", "lint")) else "finished"
    after = f" after {minutes} minute{'s' * (minutes > 1)}" if minutes else ""
    deliver(f"{said} {good if code == 0 else 'failed'}{after}, in {{project}}.")
    sys.exit(code)


def cmd_autostart(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"Autostart is {'on' if hooks.enabled('autostart') else 'off'}. Change it with: tap autostart on, or off")
    hooks.set_enabled("autostart", args == ["on"])
    ui.ok("It will start whenever you open Claude Code" if args == ["on"] else "It will only start when you run tap start")


def demo(kind):
    """Say an example, and mention it if nothing is listening yet."""
    if not watcher.running():
        ui.console.print("  [dim]It isn't running yet. Turn it on with:[/] tap start")
    settings, folder = load(), os.getcwd()
    said = speech.compose_event({"kind": kind, "cwd": folder, "message": "The tests are passing." if kind == "done" else ""})
    if settings["detail"] == "chime":
        speech.play(chimes.alone(kind, settings))
    else:
        speech.speak(said[0] if settings["detail"] == "short" else " ".join(said).strip(), voices_of(settings, folder)[0], settings, before=chimes.before(kind, settings))


def cmd_needs(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"This is {'on' if hooks.enabled('needs') else 'off'}. Change it with: tap needs on, or off")
    hooks.set_enabled("needs", args == ["on"])
    ui.ok("It will tell you when Claude needs you, unless you're already looking at it" if args == ["on"] else "It won't tell you when Claude needs you")
    if args == ["on"]:
        demo("needs")


def cmd_done(args):
    if args == ["off"]:
        hooks.set_enabled("done", False)
        ui.ok("It won't tell you when Claude finishes")
        return
    try:
        minutes = load()["done_after"] if args == ["on"] else float(args[0])
        if len(args) != 1 or not 0 <= minutes <= 600:
            raise ValueError
    except (IndexError, ValueError):
        now = f"on, for tasks of {load()['done_after']:g} min or more" if hooks.enabled("done") else "off"
        raise UserError(f"This is {now}. Change it with: tap done on, tap done off, or a number of minutes, like tap done 5")
    save(done_after=minutes)
    hooks.set_enabled("done", True)
    ui.ok(f"It will tell you when Claude finishes something that took {minutes:g} minute{'s' * (minutes != 1)} or more, unless you're already looking at it")
    demo("done")


def cmd_recaps(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"Recaps are {'on' if load()['recaps'] else 'off'}. Change it with: tap recaps on, or off")
    save(recaps=args == ["on"])
    ui.ok("It will read recaps" if args == ["on"] else "It will only read a recap when you type /recap")


def cmd_hush(args):
    if watcher.running():
        manners.HUSH.touch()
    ui.ok("Stopped")


def cmd_again(args):
    if not watcher.running():
        raise UserError("It isn't on, so there's nothing to repeat. Turn it on with: tap start")
    events.leave({"kind": "again", "at": time.time()})
    ui.ok("Saying it again")


def cmd_mute(args):
    if args == ["off"]:
        return cmd_unmute([])
    if args[:1] == ["here"]:
        if args[1:] == ["off"]:
            return cmd_unmute(["here"])
        until = time.time() + manners.parse_duration(" ".join(args[1:])) if args[1:] else manners.FOREVER
        settings = save(muted_here=manners.mutes(load()) | {os.path.normcase(os.getcwd()): until})
        ui.ok(f"{ui.folder_name(os.getcwd(), settings)} is muted until {ui.clock(until) if args[1:] else 'you run tap unmute here'}. Other projects carry on as usual")
        return
    until = time.time() + manners.parse_duration(" ".join(args)) if args else manners.FOREVER
    save(mute_until=until)
    if watcher.running():
        manners.HUSH.touch()
    ui.ok(f"Muted until {ui.clock(until)}. To end it sooner: tap unmute" if args else "Muted until you run tap unmute")


def cmd_unmute(args):
    settings, folder = load(), os.getcwd()
    muted = manners.mutes(settings)
    if args == ["here"]:
        ended = manners.mutes(settings, folder)  # run in a subfolder, it still ends the project's mute
        save(muted_here={f: until for f, until in muted.items() if f not in ended})
        names = " and ".join(ui.folder_name(f, settings) for f in ended)
        ui.ok(f"{names} can speak again" if ended else f"{ui.folder_name(folder, settings)} wasn't muted")
        if settings["mute_until"] > time.time():
            ui.console.print("  [dim]Everything is still muted, though. To end that:[/] tap unmute")
        return
    if args:
        raise UserError("To end a mute: tap unmute\nOnly for the folder you're in: tap unmute here")
    save(mute_until=0)
    ui.ok("Not muted. To hear the last thing you missed: tap again")
    if muted:
        ui.console.print(f"  [dim]Still muted by itself: {', '.join(ui.folder_name(f, settings) for f in muted)}. In that folder, run:[/] tap unmute here")


def cmd_quiet(args):
    now = load()["quiet"]
    if not args:
        raise UserError((f"Quiet hours are {now[0]} to {now[1]}" if now else "Quiet hours are off") + ". Set them with: tap quiet 11pm-8am\nTurn them off with: tap quiet off")
    hours = [] if args == ["off"] else manners.parse_hours(" ".join(args))
    save(quiet=hours)
    ui.ok(f"It won't speak from {hours[0]} to {hours[1]}" if hours else "No quiet hours")


def cmd_calls(args):
    if args not in (["quiet"], ["speak"]):
        raise UserError(f"Right now it {'stays quiet' if load()['calls'] else 'speaks'} during calls. Change it with: tap calls quiet, or tap calls speak")
    save(calls=args == ["quiet"])
    ui.ok("It will hold messages while any app is using your microphone, then tell you" if args == ["quiet"] else "It will speak during calls")


def cmd_hotkey(args):
    settings = load()
    if not args:
        raise UserError(f"The key that stops it mid-sentence: {settings['hotkey'] or 'none'}. Change it with: tap hotkey ctrl+alt+x\n"
                        f"The key that repeats the last message: {settings['again_key'] or 'none'}. Change it with: tap hotkey again ctrl+alt+r\n"
                        "Use none with: tap hotkey off, or tap hotkey again off")
    again = args[0] == "again"
    args = args[again:]
    if not args:
        raise UserError(f"The key that repeats the last message: {settings['again_key'] or 'none'}. Change it with: tap hotkey again ctrl+alt+r")
    key = "" if args == ["off"] else re.sub(r"\++", "+", "+".join(args).lower())
    if key:
        same = lambda other: other and manners.parse_hotkey(other) == manners.parse_hotkey(key)
        if same(settings["hotkey" if again else "again_key"]):
            raise UserError(f"{key} already {'stops it talking' if again else 'repeats the last message'}. Pick a different one")
        ours = same(settings["again_key"]) and watcher.running()  # it's taken, but by us
        if not ours and not manners.hotkey_free(key):
            raise UserError(f"Another app is already using {key}. Pick a different one")
    if again:
        save(again_key=key)
        ui.ok(f"Press {key} to hear the last message again, from any app" if key else "No key for that. You can still use: tap again")
        if key:
            ui.console.print("  [dim]While tap is on, no other app can use that combination. To undo it:[/] tap hotkey again off")
        return
    save(hotkey=key)
    ui.ok(f"Press {key} while it's talking to stop it" if key else "No hotkey. You can still use: tap hush")


def cmd_here(args):
    folder, here = os.path.normcase(os.getcwd()), dict(load()["voices_here"])
    if not args:
        names = " and ".join(name_of(v) for v in voices_of(load(), folder))
        own = " only" if for_folder(here, folder) else ", the same as everywhere"
        raise UserError(f"The voice in this folder is {names}{own}. Change it with: tap here emma\nBack to your usual voice: tap here off")
    if args == ["off"]:
        here.pop(folder, None)
        save(voices_here=here)
        ui.ok("This folder uses your usual voice")
        return
    voices = list(dict.fromkeys(find(n) for n in args))
    settings = load() | {"voices_here": {}, "voice": voices}
    sample(settings)
    save(voices_here=here | {folder: voices})
    ui.ok(f"{' and '.join(map(name_of, voices))} in {speech.project_name(os.getcwd())}, your usual voice elsewhere")


def cmd_detail(args):
    if args not in (["full"], ["short"], ["chime"]):
        raise UserError(f"Right now: {load()['detail']}. Choose with: tap detail full, tap detail short, or tap detail chime")
    save(detail=args[0])
    ui.ok({"full": "You'll hear the whole message", "short": "You'll hear one line. For the rest: tap again",
           "chime": "You'll only hear a sound. To hear what it was about: tap again"}[args[0]])
    if args == ["chime"]:
        for kind, label in (("needs", "Claude needs you"), ("done", "Claude finished"), ("recap", "Anything else")):
            ui.console.print(f"  [dim]{label}[/]")
            speech.play(chimes.alone(kind, load()))
    else:
        demo("done")


def cmd_bubble(args):
    settings, change = load(), {}
    if not args:
        ui.bubble(settings)
        return
    if args == ["off"]:
        save(bubble=False, talk=False)
        ui.ok("No bubble. You'll only hear it" + (", and hold to talk is off too, because it needs the bubble" if settings["talk"] else ""))
        return
    words = [a.lower() for a in args]
    if words[0] in ("catchup", "catch-up"):
        if words[1:] not in (["on"], ["off"]):
            raise UserError(f"Catching up after full screen is {'on' if settings['after_full_screen'] else 'off'}. Change it with: tap bubble catchup on, or off")
        save(after_full_screen=words[1] == "on")
        ui.ok("After full screen, the bubble will show what you missed" if words[1] == "on" else "Nothing will pop up after full screen")
        if words[1] == "on" and not settings["bubble"]:
            ui.console.print("  [dim]The bubble itself is off. Turn it on with:[/] tap bubble on")
        return
    own, here = re.fullmatch(r"#[0-9a-f]{6}", words[-1]), os.getcwd()
    project = speech.project_name(here)
    if words[0] in ("color", "colour") and words[1:] in (["same"], ["each"]):
        change["bubble_by_project"] = words[1] == "each"
        if words[1] == "same":
            change["colors_here"] = {}
    elif words[0] in ("color", "colour") and words[1:2] == ["here"]:
        mine, folder = dict(settings["colors_here"]), speech.project_folder(here, settings)
        if len(words) != 3 or not (own or words[2] in bubble.COLORS or words[2] == "off"):
            raise UserError(f"Choose a color for {project} with: tap bubble color here teal\nThe colors: {', '.join(bubble.COLORS)}, or your own like \"#3366ff\"\nBack to an automatic one: tap bubble color here off")
        mine.pop(folder, None)
        change["colors_here"] = mine | ({} if words[2] == "off" else {folder: words[2]})
    elif words[0] == "background" and len(words) == 2:
        if not own and words[1] not in (*bubble.THEMES, "auto"):
            raise UserError('Give a color like: tap bubble background "#14213d", or choose dark, light or auto')
        change["bubble_theme"] = words[1]
    elif words[0] in ("color", "colour") and len(words) == 2:
        if words[1] not in bubble.COLORS and not own:
            raise UserError(f"Choose from {', '.join(bubble.COLORS)}, or give your own like: tap bubble color \"#3366ff\"")
        change["bubble_color"] = words[1]
    else:
        for word in words:  # several at once is fine: tap bubble top-right large light
            setting = next((k for k, options in (("bubble_at", bubble.PLACES), ("bubble_size", bubble.SIZES), ("bubble_theme", (*bubble.THEMES, "auto")), ("bubble_motion", bubble.MOTIONS)) if word in options), None)
            if not setting and word != "on":
                raise UserError(f'The bubble doesn\'t know "{word}". Run tap bubble to see the choices')
            if setting:
                change[setting] = word
    settings = save(bubble=True, **change)
    ui.ok("The bubble is on: " + ", ".join(settings[k].replace("-", " ") for k in ("bubble_at", "bubble_size", "bubble_theme", "bubble_color")) + ("" if settings["bubble_motion"] == "none" else f", {settings['bubble_motion']}"))
    color = bubble.color_for(settings, here)
    if "colors_here" in change or "bubble_by_project" in change:
        ui.ok(f"{project} is {color}" if settings["bubble_by_project"] or settings["colors_here"] else f"Every project is {color}")
    elif "bubble_color" in change and color != settings["bubble_color"]:
        ui.console.print(f"  [dim]{project} has its own color, {color}. To change that one:[/] tap bubble color here {settings['bubble_color'] if settings['bubble_color'] in bubble.COLORS else 'teal'}")
        color = settings["bubble_color"]  # show the one you asked for
    if bubble.full_screen():
        ui.console.print("  [dim]Something is full screen, so the bubble is staying away for now[/]")
    voice = voices_of(settings, here)[0]
    with bubble.Bubble(settings | {"bubble_color": color}, project, name_of(voice)) as b:
        speech.speak(speech.fill("{you}, this is where you'll see what I'm saying.", settings), voice, settings, caption=b.say)


TALK = """Hold to talk uses Claude Code's own dictation.

While you hold the key, your microphone is on and your voice is sent to Anthropic to be turned into text, the same as /voice. The microphone is off the rest of the time. Everything else in shoulder-tap still runs on your PC.

You need to be signed in to Claude Code with a claude.ai account."""


def cmd_talk(args):
    settings = load()
    if args[:1] == ["key"]:
        if args[1:]:
            key = talk.parse_key("+".join(args[1:]))
        else:
            ui.console.print("Hold the key, keys or side mouse button you'd like, for a moment...")
            key = talk.pressed_key()
            if not key:
                raise UserError("I didn't see a key I can use. You can also name it: tap talk key rightctrl")
            key = talk.parse_key(key)
        save(talk_key=key)
        ui.ok(f"Hold {talk.spoken_key(key)} to talk")
        if "mouse" in key:
            ui.console.print("  [dim]Other apps still see that button, so a browser may go back or forward too[/]")
    elif args == ["off"]:
        save(talk=False)
        ui.ok("Hold to talk is off")
    elif args in (["on"], ["on", "--yes"]):
        if reason := talk.problem():
            raise UserError(reason)
        ui.panel(TALK, "talk")
        if "--yes" not in args:
            if not interactive():
                raise UserError("If that's all right, run: tap talk on --yes")
            if input("Turn it on? [y/N] ").strip().lower() not in ("y", "yes"):
                return
        save(talk=True, bubble=True)
        ui.ok(f"After it speaks, hold {talk.spoken_key(settings['talk_key'])}, talk, and let go to send")
    else:
        raise UserError(f"Hold to talk is {'on' if settings['talk'] else 'off'}, with {talk.spoken_key(settings['talk_key'])}. Change it with: tap talk on, tap talk off, or tap talk key")


def hear_chime(settings, kinds=("needs", "done")):
    for kind in kinds:
        ui.console.print(f"  [dim]{chimes.KINDS[kind]}[/]")
        if sound := chimes.before(kind, settings):
            speech.play(sound)


def cmd_chime(args):
    settings = load()
    if not args:
        ui.chimes(settings)
    elif args in (["on"], ["off"]):
        settings = save(chime_on=args == ["on"])
        ui.ok("You'll hear a short sound before it speaks" if args == ["on"] else "No sound before it speaks. Your choices are kept for tap chime on")
        if args == ["on"]:
            hear_chime(settings)
    elif args[0] == "volume":
        try:
            volume = int(args[1].rstrip("%"))
            if len(args) != 2 or not 10 <= volume <= 300:
                raise ValueError
        except (IndexError, ValueError):
            raise UserError(f"The volume is {settings['chime_volume']}. Choose from 10 to 300, such as: tap chime volume 60")
        settings = save(chime_volume=volume)
        ui.ok(f"Chime volume {volume}")
        hear_chime(settings | {"chime_on": True}, ("needs",))
    elif args[0] == "test":
        name = chimes.find(args[1]) if len(args) == 2 else ""
        hear_chime(settings | {"chime_on": True} | ({"chime": dict.fromkeys(chimes.KINDS, name)} if name else {}))
    else:
        kind = chimes.ALIASES.get(args[0].lower(), args[0].lower())
        only = kind in chimes.KINDS
        if len(args) != 1 + only:
            raise UserError("Choose one sound for everything: tap chime glow\nOr for one kind of message: tap chime done glow\nKinds: needs, done, recaps, messages")
        name = chimes.find(args[-1])
        kinds = [kind] if only else list(chimes.KINDS)
        settings = save(chime=store.DEFAULTS["chime"] | settings["chime"] | dict.fromkeys(kinds, name), chime_on=True)
        ui.ok(("No sound" if name == "off" else name) + (f" for: {chimes.KINDS[kind]}" if only else " for everything"))
        hear_chime(settings, kinds if only else ("needs", "done"))


def hear_style(settings):
    speech.speak(speech.fill(random.choice(settings["greetings"] or [""]), settings) + " The tests are passing. "
                 + speech.fill(settings["lines"]["needs"], settings), voices_of(settings)[0], settings)


def cmd_style(args):
    settings, action = load(), args[0] if args else ""
    if not args:
        ui.style_list(settings["style"])
    elif action == "undo":
        if not settings["before_style"]:
            raise UserError("There's nothing to undo")
        save(**settings["before_style"], before_style={})
        ui.ok("Back to how it was before")
    elif action == "save" and len(args) > 1:
        path = styles.export(settings, " ".join(args[1:]))
        ui.ok(f"Saved {path.name}, without your name. Anyone can use it with: tap style {path.name}")
    elif action == "test" and len(args) > 1:
        hear_style(settings | styles.find(" ".join(args[1:]))[1])
    else:
        name, style = styles.find(" ".join(args))
        hear_style(settings | style)  # a style that can't speak is never saved
        before = settings["before_style"] or {k: settings[k] for k in (*styles.PARTS, "style")}
        save(**style, style=name, before_style=before)
        ui.ok(f"Style: {name}. To go back: tap style undo")


def cmd_look(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"This is {'on' if load()['look'] else 'off'}. When it's on, it stays quiet if Claude's window is at the front. Change it with: tap look on, or off")
    save(look=args == ["on"])
    ui.ok("It will stay quiet while Claude's window is at the front" if args == ["on"] else "It won't check which window is at the front, so it speaks even if you're looking at Claude")


def cmd_project(args):
    folder = os.path.normcase(os.getcwd())
    projects = dict(load()["projects"])
    if not args:
        raise UserError(f'This folder is called "{speech.project_name(folder)}". Change it with: tap project "My App"\nSay how it sounds too: tap project Drowsea DROW-zee\nBack to the folder name: tap project off')
    if args == ["off"]:
        projects.pop(folder, None)
        save(projects=projects)
        ui.ok(f"Back to the folder name: {speech.project_name(os.getcwd())}")
        return
    sound = args[1] if len(args) == 2 and speech.is_phonetic(args[1]) and re.search("[-/]", args[1]) else ""  # otherwise it's a name typed without quotes
    projects[folder] = (args[0] if sound else " ".join(args)).strip()
    if not projects[folder]:
        raise UserError('Give it a name: tap project "My App"')
    settings = save(projects=projects, **({"pronounce": load()["pronounce"] | {projects[folder]: sound}} if sound else {}))
    ui.ok(f"It will call this folder {projects[folder]}" + (f", said {sound}" if sound else ""))
    speech.speak(speech.fill("{you}, this is {project}.", settings), settings=settings)


def cmd_wait(args):
    if args not in (["on"], ["off"]):
        raise UserError(f"Waiting is {'on' if load()['wait'] else 'off'}. Change it with: tap wait on, or off")
    save(wait=args == ["on"])
    ui.ok("If you've left the PC, messages wait until you touch the mouse or keyboard" if args == ["on"] else "Messages are read right away, even if you've left the PC")


def cmd_doctor(args):
    def check(good, label, fix=""):
        ui.console.print(f"  [green]✓[/] {label}" if good else f"  [red]✗[/] {label}\n    [dim]{fix}[/]")

    check(speech.ready(), "Voices downloaded", "Run: tap setup")
    check((CLAUDE / "projects").is_dir(), "Claude Code sessions found", f"Nothing in {CLAUDE / 'projects'} yet. Use Claude Code once.")
    check(watcher.running(), "Turned on", "Run: tap start")
    hotkey = load()["hotkey"]
    if hotkey:
        check(manners.hotkey_free(hotkey), f"{hotkey} is free to stop it talking", "Another app is using it. Pick another with: tap hotkey " + (manners.free_hotkey("") or "pause"))
    again = load()["again_key"]
    if again and not watcher.running():  # while it's on, the key is taken by us
        check(manners.hotkey_free(again), f"{again} is free to repeat the last message", "Another app is using it. Pick another with: tap hotkey again ctrl+shift+f10")
    reason = manners.quiet_reason(load())
    check(not reason, f"Not speaking right now: {reason}" if reason else "Not muted, and not in quiet hours", "Run: tap unmute, or tap quiet off")
    if manners.mutes(load(), os.getcwd()):
        check(False, "The folder you're in is muted", "Run: tap unmute here")
    log = LOG.read_text(encoding="utf-8", errors="replace").splitlines() if LOG.exists() else []
    spoken = [l for l in log if " speaking as " in l]
    errors = [l for l in log if " ERROR " in l]
    check(bool(spoken), f"Last spoke: {spoken[-1][:16]}" if spoken else "Hasn't spoken yet", "In Claude Code, type: /recap")
    if errors:
        check(False, "Last problem: " + errors[-1][:16], f"Details: {LOG}")
    if speech.ready():
        speech.speak("If you can hear this, your sound works.")
        ui.console.print("\n  Did you hear a voice just now? If not, check the output device and volume in Windows.")
    ui.console.print("  [dim]Automatic recaps need three turns in a session and 3 minutes away. Check Session recap is on in /config.[/]")


def cmd_uninstall(args):
    if "--yes" not in args:
        if not interactive():
            raise UserError("This deletes your settings and the downloaded voices. To confirm: tap uninstall --yes")
        if input("Delete your settings and the downloaded voices? [y/N] ").strip().lower() not in ("y", "yes"):
            return
    watcher.stop()
    for name in hooks.HOOKS:
        if hooks.enabled(name):
            hooks.set_enabled(name, False)
    shutil.rmtree(DATA, ignore_errors=True)
    ui.ok("Removed. To remove the command itself: uv tool uninstall shoulder-tap")


def cmd_help(args):
    if not args:
        ui.commands()
    elif args[0] in COMMANDS or args[0] == "use":
        ui.page(args[0])
    else:
        find(args[0])  # a voice name; anything else is an error
        ui.page("use")


COMMANDS = {n[4:]: f for n, f in globals().items() if n.startswith("cmd_") and n != "cmd_use"}


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream:  # None under pythonw
            stream.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    try:
        if sys.platform != "win32":
            raise UserError("Sorry, this only works on Windows for now.")
        if args[:1] == ["watch"]:
            watcher.watch("--stay" in args)
        elif not args:
            cmd_status(args)
        elif args[0] in ("-h", "--help"):
            cmd_help([])
        elif args[1:2] in (["--help"], ["-h"]):  # only right after the command, so tap run npm --help still reaches npm
            cmd_help(args[:1])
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
