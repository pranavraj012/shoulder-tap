# shoulder-tap

**Claude Code needs you, or finishes, while you're in another window. This tells you, out loud.**

> 🔊 "Welcome back, boss. Here's where we are with pizza tracker. The map is done, and the tests are passing. Next, try it on your phone."

[<img src="docs/demo.png" width="720" alt="Watch the 38-second demo, with sound">](docs/demo.mp4)

*Click to watch the demo (38 seconds, with sound).*

<img src="docs/status.svg" width="640" alt="The tap command showing it is on, with Heart and Puck taking turns">

## Why this exists

You give Claude Code a job and switch to something else. Ten minutes later you look back, and it has been waiting for a yes since the first minute. Or it finished long ago.

This runs quietly in the background and speaks up when it matters:

| It tells you | For example |
|---|---|
| **Claude needs you** | "Boss, Claude needs you in pizza tracker." |
| **Claude finished** | "Boss, Claude has finished in pizza tracker. The tests are passing." |
| **Where things stand** | The short recap Claude Code writes when you step away |

If you're already looking at Claude's window, the first two stay quiet.

- **Private.** The voice runs on your PC, so nothing is sent to a speech service. (Replying by voice is the one exception. It's off unless you turn it on.)
- **Free.** No API key, and the voice doesn't use your Claude usage.
- **Quick.** It starts talking within a second or two, or a little longer when your PC is busy.

## Install

You need **Windows** and [Claude Code](https://code.claude.com/docs). Open PowerShell and run these one at a time:

```powershell
winget install astral-sh.uv
```

Close PowerShell and open it again, then:

```powershell
uv tool install "https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
tap setup
```

Setup takes about two minutes, plus a 350 MB download for the voices. It asks what to call you, lets you hear a few personalities, then offers a one-minute tour.

If `tap` isn't found, run `uv tool update-shell` and reopen PowerShell.

No installer, or no `uv`? [Install it by hand](docs/install-by-hand.md).

## Your first five minutes

**1. Turn it on.** In Claude Code, type this with the `!`:

```
! tap start
```

**2. Hear it.** Type `/recap`, and it reads out where things stand.

**3. Forget about it.** Give Claude a job and go to another window. It speaks up when Claude needs you or has finished something that took a while.

Then these are the ones worth remembering:

| You want | Do this |
|---|---|
| It to stop talking right now | Press `Ctrl+Alt+X`, from any app |
| To hear the last message again | `! tap again` |
| An hour of silence | `! tap mute 1h` |
| Another voice | `! tap puck`. `! tap list` shows all 29 |
| To see the words as well | `! tap bubble on` |
| It on whenever Claude Code is | `! tap autostart on` |
| To turn it off | `! tap stop` |

**Practice them:** run `tap tour` in a normal terminal. It takes a minute.

## What else it can do

- **[A personality](docs/customize.md#personality).** A butler, mission control, a newsreader. `tap style` shows them.
- **[Your name, said properly](docs/customize.md#names-and-pronunciation).** `tap name Siobhan shi-VAWN`. It works for projects too.
- **[A voice and a color for each project](docs/guide.md#several-projects-at-once).** `tap here emma`, inside its folder. The bubble picks the colors by itself.
- **[A key to hear it again](docs/guide.md#keep-it-quiet),** even in a full-screen game. `tap hotkey again ctrl+alt+r`
- **[A small window with the words](docs/guide.md#the-bubble).** It also shows what you missed during a full-screen game or film.
- **[Replying by voice](docs/guide.md#reply-by-voice).** Hold a key, talk, let go. Off unless you turn it on, and the one thing that sends anything out: your voice, to Anthropic.
- **[Quiet hours, and waiting while you're on a call](docs/guide.md#keep-it-quiet).** Both off until you ask.
- **[Any other command](docs/guide.md#use-it-with-anything).** `tap run npm test` tells you how it ended.

<img src="docs/styles.svg" width="560" alt="The ready-made styles: secretary, butler, buddy, mission-control, newsreader and minimal">

## Read more

| | |
|---|---|
| [Guide](docs/guide.md) | How to use it, with examples |
| [Customize it](docs/customize.md) | Voices, names, styles, chimes, colors, and every setting |
| [Everything it has](docs/features.md) | The whole list on one page |
| [Every command](docs/commands.md) | The full list. Also `tap help`, or `tap speed --help` for one |
| [When something's wrong](docs/troubleshooting.md) | It's silent, it missed something, the key doesn't work |
| [What it can see](docs/privacy.md) | Exactly what it looks at, why, and how to turn each part off |
| [How it works](docs/how-it-works.md) | For the curious, and anyone who wants to change it |

## Is it safe to install?

- **Everything runs on your PC,** apart from [replying by voice](docs/guide.md#reply-by-voice), which is off unless you turn it on. There's no account, no tracking and no server of ours.
- **It isn't watching you.** [Here is everything it looks at](docs/privacy.md).
- **It doesn't need administrator rights,** and it doesn't touch Windows settings.
- **All the code is here to read,** and every change is [tested on a fresh Windows machine](https://github.com/pranavraj012/shoulder-tap/actions).

You shouldn't see a security warning. The exception is a PC with **Smart App Control** on, which can block unsigned apps, and this is a small unsigned project. If that happens, please leave Smart App Control on.

## Update or remove

To update, run `tap update`. It keeps your settings. To remove it:

```powershell
tap uninstall
uv tool uninstall shoulder-tap
```

## Credits

Voices by [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), run with [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), and [Kyutai Pocket TTS](https://github.com/kyutai-labs/pocket-tts). This is an unofficial project, not made by Anthropic. [MIT licensed](LICENSE).
