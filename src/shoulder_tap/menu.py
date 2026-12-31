"""`tap settings`: everything in one place."""
from questionary import Choice, Separator

from . import bubble, chimes, cli, hooks, styles, talk, ui
from .store import load, voices_of
from .voices import name_of
from .wizard import Cancelled, ask, choose_voice


def rows(s):
    """(label, current value, what to do)"""
    about = [n for n, on in (("recaps", s["recaps"]), ("needs you", hooks.enabled("needs")), ("finished", hooks.enabled("done"))) if on]
    return [
        ("Style", s["style"] or "your own", style),
        ("Voice", " and ".join(map(name_of, voices_of(s))), voice),
        ("Speed", f"{s['speed']:g}×", speed),
        ("Calls you", ", ".join(s["call_me"]) or "nothing", titles),
        ("Your name", (s["name"] + (", and nothing else" if s["name_only"] else "")) or "not used", name),
        None,
        ("Tells you about", ", ".join(about) or "nothing", taps),
        ("How much it says", s["detail"], detail),
        ("Chime before it speaks", chimes.summary(s), chime),
        ("Bubble with the words", s["bubble_at"].replace("-", " ") if s["bubble"] else "off", popup),
        ("Hold to talk", talk.spoken_key(s["talk_key"]) if s["talk"] else "off", talking),
        ("Finished means", f"{s['done_after']:g} min or more", minutes),
        None,
        ("Quiet hours", " to ".join(s["quiet"]) or "off", quiet),
        ("During calls", "waits" if s["calls"] else "speaks", lambda s: cli.cmd_calls([pick("During calls:", [("Speak", "speak"), ("Wait until it's over", "quiet")])])),
        ("If you've left the PC", "waits" if s["wait"] else "speaks", lambda s: cli.cmd_wait([pick("If you've left the PC:", [("Speak right away", "off"), ("Wait until I'm back", "on")])])),
        ("If you're looking at Claude", "stays quiet" if s["look"] else "speaks", lambda s: cli.cmd_look([pick("If you're already looking at Claude:", [("Stay quiet", "on"), ("Speak anyway", "off")])])),
        ("Key to stop it talking", s["hotkey"] or "none", hotkey),
        ("Key to hear it again", s["again_key"] or "none", again_key),
        ("Starts with Claude Code", "yes" if hooks.enabled("autostart") else "no", lambda s: cli.cmd_autostart([pick("Start with Claude Code?", [("Yes", "on"), ("No", "off")])])),
    ]


def pick(message, options):
    return ask("select", message, choices=[Choice(label, value) for label, value in options])


def typed(message, example):
    return ask("text", message, instruction=f"({example}) ", validate=lambda t: bool(t.strip()) or "Type something, or press Ctrl+C to go back").strip()


def style(s):
    cli.cmd_style([pick("Style:", [(f"{n:<16} {v['about']}", n) for n, v in styles.STYLES.items()] + ([("Undo my last change of style", "undo")] if s["before_style"] else []))])


def voice(s):
    voices = [choose_voice(s, "Voice:")]
    if ask("confirm", "Add a second voice, taking turns?", default=False):
        voices.append(choose_voice(s, "Second voice:", skip=voices))
    cli.cmd_use(voices)


def speed(s):
    cli.cmd_speed([pick("Speed:", [("Relaxed", "0.9"), ("Normal", "1"), ("Brisk", "1.15"), ("Fast", "1.3")])])


def titles(s):
    answer = typed("What should it call you? Separate several with commas:", "boss, chief")
    cli.cmd_callme([t.strip() for t in answer.split(",") if t.strip()])


def name(s):
    if s["name"]:
        answer = pick("Your name:", [(f"Only {s['name']}", "only"), ("Take turns with the titles", "mix"), ("Change it", "change"), ("Don't use it", "off")])
        if answer != "change":
            return cli.cmd_name([answer])
    cli.cmd_name([typed("Your name:", "Siobhan")])


def taps(s):
    chosen = ask("checkbox", "Tell me about:", instruction="(Space to choose, Enter when done)", choices=[
        Choice("Claude needs me", "needs", checked=hooks.enabled("needs")), Choice("Claude finished", "done", checked=hooks.enabled("done")),
        Choice("Recaps when I step away", "recaps", checked=s["recaps"])])
    for kind in ("needs", "done"):
        if (kind in chosen) != hooks.enabled(kind):
            hooks.set_enabled(kind, kind in chosen)
    cli.save(recaps="recaps" in chosen)
    ui.ok("Saved")


def detail(s):
    cli.cmd_detail([pick("How much should it say?", [("Everything", "full"), ("One line", "short"), ("Just a chime", "chime")])])


def chime(s):
    kinds = pick("Chime:", [("Change it for everything", "all"), *((f"Only for: {label}", kind) for kind, label in chimes.KINDS.items()),
                            ("Volume", "volume"), ("Turn it off", "off") if s["chime_on"] else ("Turn it on", "on")])
    if kinds in ("on", "off"):
        return cli.cmd_chime([kinds])
    if kinds == "volume":
        return cli.cmd_chime(["volume", pick("Volume:", [("Quieter", "50"), ("Normal", "100"), ("Louder", "200")])])
    sound = pick("Sound:", [(f"{n:<10}{v[0]}", n) for n, v in chimes.SOUNDS.items()] + [("My own .wav file", "own")] + [("No sound", "off")] * (kinds != "all"))
    if sound == "own":
        sound = typed("Where is the file?", r"C:\Sounds\ding.wav").strip('"')
    cli.cmd_chime([sound] if kinds == "all" else [kinds, sound])


def talking(s):
    cli.cmd_talk([pick("Hold to talk:", [("Turn it off", "off") if s["talk"] else ("Turn it on", "on"), ("Change the key", "key")])])


def popup(s):
    what = pick("Bubble:", [("Place", "place"), ("Size", "size"), ("Light or dark", "look"), ("Color", "color"), ("A color for each project", "projects"), ("Background", "background"), ("Animation", "animation"), ("Turn it off", "off") if s["bubble"] else ("Turn it on", "on")])
    if what in ("on", "off"):
        return cli.cmd_bubble([what])
    if what == "projects":
        return cli.cmd_bubble(["color", pick("Colors:", [("A different one for each project", "each"), ("The same for all of them", "same")])])
    if what == "background":
        return cli.cmd_bubble(["background", typed("Background color, or dark, light or auto:", "#14213d").lower()])
    options = {"place": bubble.PLACES, "size": bubble.SIZES, "look": (*bubble.THEMES, "auto"), "color": bubble.COLORS, "animation": bubble.MOTIONS}[what]
    choice = pick(f"{what.capitalize()}:", [(n.replace("-", " ").capitalize() if n != "auto" else "Match Windows", n) for n in options])
    cli.cmd_bubble(["color", choice] if what == "color" else [choice])


def minutes(s):
    answer = pick("Tell me when a task took at least:", [(f"{n} minute{'s' * (n != 1)}", n) for n in (1, 2, 5, 10, 20)])
    cli.save(done_after=answer)
    ui.ok("Saved")


def quiet(s):
    cli.cmd_quiet([typed("Quiet hours, or off:", "11pm-8am")])


def hotkey(s):
    cli.cmd_hotkey([typed("Key to stop it talking, or off:", "ctrl+alt+x")])


def again_key(s):
    cli.cmd_hotkey(["again", typed("Key to hear the last message again, or off:", "ctrl+alt+r")])


def run():
    at = None
    while True:
        s = load()
        options, choices = rows(s), []
        for i, row in enumerate(options):
            choices.append(Separator(" ") if row is None else Choice(f"{row[0]:<29}{row[1]}", i))
        try:
            at = ask("select", "Settings", instruction="(Enter to change, Ctrl+C to leave)", default=next((c for c in choices if at is not None and c.value == at), None),
                     choices=[*choices, Separator(" "), Choice("Done", "leave")])
        except Cancelled:
            return
        if at == "leave":
            return
        try:
            options[at][2](s)
        except Cancelled:
            pass
        except cli.UserError as e:
            ui.console.print(f"[{ui.ACCENT}]●[/] ", end="")
            ui.console.print(str(e), markup=False)
