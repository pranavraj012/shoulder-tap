# Guide

Commands are written as you'd type them in a normal terminal. In Claude Code, put `!` in front: `! tap start`.

- [What it tells you](#what-it-tells-you)
- [Keep it quiet](#keep-it-quiet)
- [The bubble](#the-bubble)
- [Full-screen games and films](#full-screen-games-and-films)
- [Reply by voice](#reply-by-voice)
- [Several projects at once](#several-projects-at-once)
- [Use it with anything](#use-it-with-anything)
- [Using Claude Code from your phone](#using-claude-code-from-your-phone)

**Voices, names, styles, chimes and colors** have their own page: [customize it](customize.md).

**Prefer a menu?** `tap settings`, in a normal terminal, changes most of this in one place.

## What it tells you

| To choose what it tells you | Run |
|---|---|
| When Claude needs you | `tap needs on` or `off` |
| When Claude finishes | `tap done on` or `off` |
| Only for tasks of 5 minutes or more (normally 2) | `tap done 5` |
| Recaps | `tap recaps on` or `off` |

Claude Code writes a recap after you've been away for 3 minutes, in sessions with at least three turns.

**Left the PC?** By default it speaks anyway. Run `tap wait on` and it holds messages until you touch the mouse or keyboard again. A `/recap` you type is always read right away.

It stops a couple of minutes after you close Claude Code. To start it every time, run `tap autostart on`.

## Keep it quiet

| You want | Run |
|---|---|
| It to stop talking right now | Press `Ctrl+Alt+X`, or run `tap hush` |
| To hear the last message again | `tap again` |
| A key for that, even in a game | `tap hotkey again ctrl+alt+r` |
| Silence for a while | `tap mute 1h` |
| Silence from one project | `tap mute here`, in its folder. `tap unmute here` ends it |
| No talking at night | `tap quiet 11pm-8am` |
| It to wait while you're on a call | `tap calls quiet` |

Quiet hours and waiting for calls are off unless you turn them on. If another app already uses that key, setup picks a free one, and `tap hotkey` changes it.

The key that repeats a message is off unless you set one. While tap is on, no other app can use that combination.

**Too chatty?** `tap detail short` keeps it to one line, and `tap detail chime` to a sound. `tap again` gives you the whole message either way.

## The bubble

`tap bubble on` shows the words in a small window while it talks. Click the × to close it, or anywhere else on it to go to Claude's window. It never takes your typing, and stays hidden while anything is full screen. If you share your screen, others can see it.

Each project gets its own color, so you can tell who's talking at a glance. Place, size, colors and animation are all up to you: [how the bubble looks](customize.md#how-the-bubble-looks).

<img src="bubbles.png" width="480" alt="Five bubbles with different colors and animations">

## Full-screen games and films

You still hear the chime and the voice. The bubble stays away, so it never covers what you're doing, and hold to talk is off.

**Missed something?** `tap again` repeats the last message. You can also [set a key for it](#keep-it-quiet), which works in most games.

**Want a summary when you come back?** `tap bubble catchup on` shows what was said while you were full screen: the latest message for each project, up to three. Click it to go to Claude. It's off unless you turn it on.

- **What counts:** games, films, slideshows, and usually a browser video in full screen. A maximized window doesn't.
- **Borderless games** may not count, because Windows doesn't always report them. If the bubble appears over one, run `tap bubble off` before you play. You'll still hear the voice.
- **Playing with voice chat?** `tap calls quiet` holds messages while any app is using your microphone.

## Reply by voice

Off unless you turn it on with `tap talk on`. After it speaks, **hold Right Ctrl + Right Alt, talk, and let go**. Your words appear in the bubble, then go to the session that spoke. You never leave the window you're in.

> **While you hold the key, your microphone is on and your voice is sent to Anthropic to be turned into text.** It uses Claude Code's own dictation, the same as `/voice`. The microphone is off the rest of the time.

- **You need** a claude.ai sign-in, and `/voice hold` turned on in Claude Code.
- **Don't want to reply?** Click the ×, or just go back to Claude's window and it closes by itself.
- **Changed your mind?** Press the key again within 2 seconds of letting go, and nothing is sent.
- **Another key:** run `tap talk key` and press the one you'd like, such as a side mouse button.
- **It's careful.** It works for 15 seconds after it speaks. It won't touch text you were typing or answer a question Claude is asking, and it's off while anything is full screen.

## Several projects at once

It always says which project it means, using the project's folder name, even when Claude is working in a subfolder. If two finish together, you hear them one after the other.

- `tap project "Pizza Tracker"` gives a project a better name.
- `tap here emma` gives it its own voice, so you know which one it is straight away.
- `tap bubble color here teal` chooses its color in the bubble. Otherwise it picks one by itself.
- `tap mute here` keeps it quiet while the others carry on.

Run these inside the project's folder.

## Use it with anything

```powershell
tap run npm test            # runs it as usual, then: "Boss, npm test passed in pizza tracker."
tap send "Backup finished"  # say something from any script
```

`tap run` shows the command's normal output and passes on its exit code. With `&&` or pipes, put the whole command in quotes.

These need it to be on. It normally turns off when Claude Code closes, so to use them without Claude Code, run `tap start --stay`.

## Using Claude Code from your phone

With [Remote Control](https://code.claude.com/docs/en/remote-control), Claude Code still runs on your PC, so **the voice comes from the PC, not the phone**.

- `/recap` works from the phone, and the PC reads it out.
- `! tap` commands don't run from the phone. Ask Claude instead: "run `tap stop`".
- Cloud sessions don't run on your PC, so they stay silent.
