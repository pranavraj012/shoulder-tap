# Guide

Commands are written as you'd type them in a normal terminal. In Claude Code, put `!` in front: `! tap start`.

- [What it tells you](#what-it-tells-you)
- [Keep it quiet](#keep-it-quiet)
- [The bubble](#the-bubble)
- [Full-screen games and films](#full-screen-games-and-films)
- [Reply by voice](#reply-by-voice)
- [Several projects at once](#several-projects-at-once)
- [Voices](#voices)
- [Personality](#personality)
- [Names and pronunciation](#names-and-pronunciation)
- [Use it with anything](#use-it-with-anything)
- [Using Claude Code from your phone](#using-claude-code-from-your-phone)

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
| Silence for a while | `tap mute 1h` |
| No talking at night | `tap quiet 11pm-8am` |
| It to wait while you're on a call | `tap calls quiet` |

Quiet hours and waiting for calls are off unless you turn them on. If another app already uses that key, setup picks a free one, and `tap hotkey` changes it.

**Too chatty?** `tap detail short` keeps it to one line, and `tap detail chime` to a sound. `tap again` gives you the whole message either way.

## The bubble

`tap bubble on` shows the words in a small window while it talks. Click the × to close it, or anywhere else on it to go to Claude's window. It never takes your typing, and stays hidden while anything is full screen. If you share your screen, others can see it.

| You want | Run |
|---|---|
| It somewhere else | `tap bubble top-right` |
| It bigger or smaller | `tap bubble large`, `tap bubble small` |
| It light, or matching Windows | `tap bubble light`, `tap bubble auto` |
| Another color | `tap bubble color teal`, or your own: `tap bubble color "#3366ff"` |
| Another background | `tap bubble background "#14213d"` |
| Another animation | `tap bubble wave`. Also `bars`, `dots`, `ring` or `none` |
| Several changes at once | `tap bubble top-right large light wave` |

With your own background, the words turn light or dark by themselves so you can always read them.

<img src="bubbles.png" width="640" alt="Five bubbles: bars in coral, a teal wave on navy, gold dots, a pink ring on a light background, and one with no animation">

## Full-screen games and films

You still hear the chime and the voice. The bubble stays away, so it never covers what you're doing, and hold to talk is off.

**When you come back**, the bubble shows what was said while you were full screen: the latest message for each project, up to three. Click it to go to Claude. This needs `tap bubble on`, and `tap bubble catchup off` turns it off.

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

Run both inside the project's folder.

## Voices

| You want | Run |
|---|---|
| A different voice | `tap puck` |
| Two voices taking turns | `tap heart puck` |
| To hear some first | `tap preview emma george` |
| Faster speech | `tap speed 1.2` |

<img src="voices.svg" width="640" alt="Table of 29 voices with accent and quality grade">

Eponine is an optional extra, because it needs about 800 MB more:

```powershell
uv tool install --reinstall "shoulder-tap[pocket] @ https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
```

## Personality

A style sets the voice, speed and wording. You start with the secretary. `tap style test butler` lets you hear one, `tap style butler` uses it, and `tap style undo` goes back.

**Share yours:** `tap style save my-style` makes a small file without your name in it. A friend uses it with `tap style my-style.json`.

### The chime

A short sound plays before it speaks, so you don't miss the first word. It goes up when Claude needs you and down when it has finished. `tap chime` shows the choices, and `tap chime off` turns it off.

| You want | Run |
|---|---|
| To hear one | `tap chime test glow` |
| To use it for everything | `tap chime glow` |
| A different one for finished tasks | `tap chime done glow` |
| Your own sound (a `.wav`, up to 3 seconds) | `tap chime "C:\Sounds\ding.wav"` |
| It quieter | `tap chime volume 60` |

## Names and pronunciation

| You want | Run |
|---|---|
| To be called something else | `tap callme boss chief sir` (they take turns) |
| It to use your name | `tap name Siobhan` |
| Only your name, or titles too | `tap name only`, `tap name mix` |
| Your name said properly | `tap name Siobhan shi-VAWN` |
| A project called something else | `tap project "Pizza Tracker"`, in its folder |
| A project's name said properly | `tap project Drowsea DROW-zee`, in its folder |
| Another word said properly | `tap pronounce nginx engine-x` |
| Your own greeting | `tap greetings add "Hey {you}, news on {project}."` |

**Spelling out a sound:** split it into syllables with hyphens and put the stressed one in capitals, like `shi-VAWN`. If you know IPA, `/ʃɪˈvɔːn/` works too.

A sound you set once works everywhere: every folder, every session and every voice.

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
