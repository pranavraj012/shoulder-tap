"""`tap tour`: practice the most used things, in about a minute."""
from . import chimes, manners, speech, ui
from .bubble import Bubble
from .store import UserError, load, save, voices_of
from .voices import name_of
from .wizard import Cancelled, ask

PROJECT = "my project"
LONG = ("Here is something long, so you have time to stop me. I could go on about the weather. It has been mild, with some cloud. "
        "I could list every file in the project, one at a time, in alphabetical order. I could read you the license. "
        "It is a short license, but I would read it slowly. Still here? Then I will stop by myself.")


def step(number, title, about):
    ui.console.print(f"\n[bold {ui.ACCENT}]{number} of 4  {title}[/]\n  {about}")


def say(kind, settings):
    """An example message, exactly as you'd get it."""
    voice, line = voices_of(settings)[0], speech.fill(settings["lines"][kind], settings, PROJECT)
    with Bubble(settings, PROJECT, name_of(voice)) as bubble:
        speech.speak(line, voice, settings, before=chimes.before(kind, settings), caption=bubble.say)


def hear(settings):
    step(1, "It speaks up", "You're in another window, and Claude gets stuck on a question:")
    say("needs", settings)
    while ask("confirm", "Hear it again?", default=False):
        say("needs", settings)
    ui.console.print("  [dim]If Claude's window is already at the front, it stays quiet.[/]")


def see(settings):
    step(2, "You can see it too", "The bubble shows the words. Click × to close it, or anywhere else on it to go to Claude:")
    say("done", settings | {"bubble": True})
    if not settings["bubble"] and ask("confirm", "Keep the bubble on?", default=True):
        settings = save(bubble=True)
    if settings["bubble"]:
        ui.console.print("  [dim]During full screen you only hear it. To see what was said once you're back: tap bubble catchup on[/]")
    return settings


def stop(settings):
    key = settings["hotkey"]
    if not key:
        step(3, "Stop it", "tap hush stops it mid-sentence. To use a key instead: tap hotkey ctrl+alt+x")
        return
    while True:
        step(3, "Stop it", f"It's going to ramble. Press [bold]{key}[/] to stop it, from any window:")
        with manners.Interruptible(key) as pressed:
            speech.speak(LONG, voices_of(settings)[0], settings, pressed)
        if pressed.is_set():
            ui.ok("That's it")
            return
        if not ask("confirm", "It didn't notice the key. Try again?", default=True):
            ui.console.print("  [dim]Another app may be using it. Pick a different one with:[/] tap hotkey pause")
            return


def run():
    settings = load()
    ui.panel("The four things you'll use most. About a minute.\n\n[dim]Press Ctrl+C to leave at any time.[/]", "tap tour")
    try:
        hear(settings)
        settings = see(settings)
        stop(settings)
        step(4, "Catch up, or get some peace", "Missed something? [bold]tap again[/] repeats it. Busy? [bold]tap mute 1h[/] keeps it quiet for an hour.")
        ask("text", "Press Enter for the list to keep")
    except Cancelled:
        raise UserError("Tour stopped. Start it again any time with: tap tour")
    ui.essentials(settings)
    speech.speak(speech.fill("That's everything, {you}. I'll keep you posted.", settings), voices_of(settings)[0], settings)
