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

Setup downloads the voices (about 350 MB), then asks what to call you and lets you hear voices before you pick one.

If `tap` isn't found, run `uv tool update-shell` and reopen PowerShell.

<details>
<summary><b>Rather do it by hand?</b> Add the voices yourself, or skip uv</summary>
<br>

**Add the voices yourself.** Install as above, but instead of `tap setup`, put these two files in `%LOCALAPPDATA%\shoulder-tap\models`:

- [kokoro-v1.0.onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx) (326 MB)
- [voices-v1.0.bin](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin) (28 MB)

Use your browser, or PowerShell:

```powershell
$models = "$env:LOCALAPPDATA\shoulder-tap\models"
$from = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
mkdir $models -Force
curl.exe -L "$from/kokoro-v1.0.onnx" -o "$models\kokoro-v1.0.onnx"
curl.exe -L "$from/voices-v1.0.bin" -o "$models\voices-v1.0.bin"
```

To check them, run `Get-FileHash "$models\*"`. You should see:

```
7D5DF8ECF7D4B1878015A32686053FD0EEBE2BC377234608764CC0EF3636A6C5  kokoro-v1.0.onnx
BCA610B8308E8D99F32E6FE4197E7EC01679264EFED0CAC9140FE9C29F1FBF7D  voices-v1.0.bin
```

That's all: run `tap start`. It begins with recaps only, so add `tap needs on` and `tap done on` if you want them. `tap help` lists the rest.

**Skip uv.** With [Python](https://www.python.org/downloads/) 3.12 or 3.13 already installed:

```powershell
py -3.13 -m venv "$env:LOCALAPPDATA\shoulder-tap-app"
& "$env:LOCALAPPDATA\shoulder-tap-app\Scripts\python.exe" -m pip install "https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
Set-Alias tap "$env:LOCALAPPDATA\shoulder-tap-app\Scripts\tap.exe"
```

The last line only lasts until you close PowerShell. To use `tap` everywhere, Claude Code included, add `%LOCALAPPDATA%\shoulder-tap-app\Scripts` to your PATH. `tap update` needs uv, so to update, run the `pip` line again with `--force-reinstall --no-deps` at the end. To remove it, run `tap uninstall`, then delete the `shoulder-tap-app` folder.

</details>

## Use it in Claude Code

Put `!` in front of any command:

```
! tap start
```

Now type `/recap` to hear one straight away. After that, work in another window and it speaks up by itself.

| To choose what it tells you | Run |
|---|---|
| When Claude needs you | `tap needs on` or `off` |
| When Claude finishes | `tap done on` or `off` |
| Only for tasks of 5 minutes or more (normally 2) | `tap done 5` |
| Recaps | `tap recaps on` or `off` |

Claude Code writes a recap after you've been away for 3 minutes, in sessions with at least three turns.

**Left the PC?** By default it speaks anyway. Run `tap wait on` and it holds messages until you touch the mouse or keyboard again. A `/recap` you type is always read right away.

It stops a couple of minutes after you close Claude Code. To start it every time, run `tap autostart on`.

## Use it with anything

```powershell
tap run npm test            # runs it as usual, then: "Boss, npm test passed in pizza tracker."
tap send "Backup finished"  # say something from any script
```

`tap run` shows the command's normal output and passes on its exit code. With `&&` or pipes, put the whole command in quotes.

These need it to be on. It normally turns off when Claude Code closes, so to use them without Claude Code, run `tap start --stay`.

## Keep it quiet

| You want | Run |
|---|---|
| It to stop talking right now | Press `Ctrl+Alt+X`, or run `tap hush` |
| To hear the last message again | `tap again` |
| Silence for a while | `tap mute 1h` |
| No talking at night | `tap quiet 11pm-8am` |
| It to wait while you're on a call | `tap calls quiet` |

Quiet hours and waiting for calls are off unless you turn them on. If another app already uses that key, setup picks a free one, and `tap hotkey` changes it.

## Several projects at once

It always says which project it means, using the project's folder name, even when Claude is working in a subfolder. If two finish together, you hear them one after the other.

- `tap project "Pizza Tracker"` gives a project a better name.
- `tap here emma` gives it its own voice, so you know which one it is straight away.

Run both inside the project's folder.

## Give it a personality

<img src="docs/styles.svg" width="560" alt="The ready-made styles: secretary, butler, buddy, mission-control, newsreader and minimal">

A style sets the voice, speed and wording. You start with the secretary. `tap style test butler` lets you hear one, `tap style butler` uses it, and `tap style undo` goes back.

**Share yours:** `tap style save my-style` makes a small file without your name in it. A friend uses it with `tap style my-style.json`.

**The chime before it speaks:** a short sound, so you don't miss the first word. It goes up when Claude needs you and down when it has finished. `tap chime` shows the choices, and `tap chime off` turns it off.

| You want | Run |
|---|---|
| To hear one | `tap chime test glow` |
| To use it for everything | `tap chime glow` |
| A different one for finished tasks | `tap chime done glow` |
| Your own sound (a `.wav`, up to 3 seconds) | `tap chime "C:\Sounds\ding.wav"` |
| It quieter | `tap chime volume 60` |

**See it too:** `tap bubble on` shows the words in a small window while it talks. Click the × to close it, or anywhere else on it to go to Claude's window. It never takes your typing, and stays hidden while anything is full screen. If you share your screen, others can see it.

| You want | Run |
|---|---|
| It somewhere else | `tap bubble top-right` |
| It bigger or smaller | `tap bubble large`, `tap bubble small` |
| It light, or matching Windows | `tap bubble light`, `tap bubble auto` |
| Another color | `tap bubble color teal`, or your own: `tap bubble color "#3366ff"` |

**Too chatty?** `tap detail short` keeps it to one line, and `tap detail chime` to a sound. `tap again` gives you the whole message either way.

## Reply by voice

Off unless you turn it on with `tap talk on`. After it speaks, **hold Right Ctrl + Right Alt, talk, and let go**. Your words appear in the bubble, then go to the session that spoke. You never leave the window you're in.

> **While you hold the key, your microphone is on and your voice is sent to Anthropic to be turned into text.** It uses Claude Code's own dictation, the same as `/voice`. The microphone is off the rest of the time.

- **You need** a claude.ai sign-in, and `/voice hold` turned on in Claude Code.
- **Don't want to reply?** Click the ×, or just go back to Claude's window and it closes by itself.
- **Changed your mind?** Press the key again within 2 seconds of letting go, and nothing is sent.
- **Another key:** run `tap talk key` and press the one you'd like, such as a side mouse button.
- **It's careful.** It works for 15 seconds after it speaks. It won't touch text you were typing or answer a question Claude is asking, and it's off while anything is full screen.

## Make it yours

| You want | Run |
|---|---|
| A different voice | `tap puck` |
| Two voices taking turns | `tap heart puck` |
| A different voice for one project | `tap here emma`, in its folder |
| To hear some first | `tap preview emma george` |
| Faster speech | `tap speed 1.2` |
| To be called something else | `tap callme boss chief sir` (they take turns) |
| It to use your name | `tap name Siobhan` |
| Only your name, or titles too | `tap name only`, `tap name mix` |
| Your name said properly | `tap name Siobhan shi-VAWN` |
| A project called something else | `tap project "Pizza Tracker"`, in its folder |
| A project's name said properly | `tap project Drowsea DROW-zee`, in its folder |
| Another word said properly | `tap pronounce nginx engine-x` |
| Your own greeting | `tap greetings add "Hey {you}, news on {project}."` |

**Spelling out a sound:** split it into syllables with hyphens and put the stressed one in capitals, like `shi-VAWN`. If you know IPA, `/ʃɪˈvɔːn/` works too.

**Prefer a menu?** Run `tap settings` in a normal terminal.

Run `tap help` to see every command, or `tap speed --help` for one command with examples.

<details>
<summary><b>All commands</b></summary>
<br>
<img src="docs/help.svg" width="760" alt="Every tap command, grouped by what it does">
</details>

<details>
<summary><b>All voices</b></summary>
<br>
<img src="docs/voices.svg" width="640" alt="Table of 29 voices with accent and quality grade">

Eponine is an optional extra, because it needs about 800 MB more:

```powershell
uv tool install --reinstall "shoulder-tap[pocket] @ https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
```

</details>

## Using Claude Code from your phone

With [Remote Control](https://code.claude.com/docs/en/remote-control), Claude Code still runs on your PC, so **the voice comes from the PC, not the phone**.

- `/recap` works from the phone, and the PC reads it out.
- `! tap` commands don't run from the phone. Ask Claude instead: "run `tap stop`".
- Cloud sessions don't run on your PC, so they stay silent.

## What it can see

It is not watching you. Exactly what it looks at:

| What | Why | Turn it off |
|---|---|---|
| Is Claude's window at the front? | To stay quiet if you're already looking. It's checked once, when Claude needs you or finishes, and while the bubble is waiting for a reply. The answer is yes or no: it doesn't read which other app you're using, or any window title. | `tap look off` |
| How long since the mouse or keyboard was touched? | To hold messages until you're back. Only the time, never what you typed. | Off unless you run `tap wait on` |
| Is something full screen? | To keep the bubble off games and films. Windows answers yes or no, not which app it is. | Off unless you run `tap bubble on` |
| Is any app using the microphone? | To wait until your call is over. It asks Windows' sound system for a yes or no, and never listens. | Off unless you run `tap calls quiet` |
| Was the stop key pressed? | Windows reports that one combination, only while it's talking. It can't see your other keys. | `tap hotkey off` |
| Is the talk key held? | Checked for that key only, for 15 seconds after it speaks. | Off unless you run `tap talk on` |
| The text on Claude Code's screen | To show your words, and to avoid touching anything else. Only when you can reply, and only that session. | Off unless you run `tap talk on` |
| Claude Code's session files on your PC | To find recaps, and when a task began. | `tap stop` |
| Is Claude Code still running? | To close itself when you close Claude Code. | `tap start --stay` |

Nothing is sent anywhere, except your voice if you turn on [replying by voice](#reply-by-voice). It only goes online to download the voices, and when you run `tap update`. Its log has times, voice names and errors, not what it said.

## Is it safe to install?

- **Everything runs on your PC,** apart from [replying by voice](#reply-by-voice), which is off unless you turn it on. There's no account, no tracking and no server of ours.
- **It doesn't need administrator rights,** and it doesn't touch Windows settings.
- **All the code is here to read,** and every change is [tested on a fresh Windows machine](https://github.com/pranavraj012/shoulder-tap/actions).
- **To remove it,** see the end of this page. It takes its hooks and voices with it.

You shouldn't see a security warning. The exception is a PC with **Smart App Control** on, which can block unsigned apps, and this is a small unsigned project. If that happens, please leave Smart App Control on.

## If it's silent

Run `tap doctor`. It checks each part and plays a test sound.

`tap needs`, `tap done` and `tap autostart` add hooks to Claude Code's `settings.json`, and take them out again when you turn them off.

The rest comes from the session files Claude Code saves on your PC. Their format isn't official, so a Claude Code update could break it. If that happens, please open an issue.

## Update or remove

To update, run `tap update`. It keeps your settings. To remove it:

```powershell
tap uninstall
uv tool uninstall shoulder-tap
```

## Credits

Voices by [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), run with [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), and [Kyutai Pocket TTS](https://github.com/kyutai-labs/pocket-tts). This is an unofficial project, not made by Anthropic. [MIT licensed](LICENSE).
