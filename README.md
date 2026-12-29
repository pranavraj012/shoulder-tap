# shoulder-tap

**Claude Code finishes while you're in another window. This tells you, out loud.**

> 🔊 "Welcome back, boss. Here's where we are with my app. The login page is done, and the tests are passing. Next, check it on your phone."

<img src="docs/status.svg" width="640" alt="The voice command showing recaps on, with Heart and Puck taking turns">

## Why this exists

When you step away, Claude Code writes a one-line recap of what it did and what's next. It's useful, but it's silent: you only see it if you go back and look.

Claude Code can run your own scripts on many events, but a recap isn't one of them. So this runs a small program in the background that notices each new recap and reads it to you.

- **Private.** The voice runs on your PC, so your recaps aren't sent to a speech service.
- **Free.** No API key, and the voice doesn't use your Claude usage.
- **Quick.** It starts talking about a second after the recap appears.

## Install

You need **Windows** and [Claude Code](https://code.claude.com/docs). Open PowerShell and run these one at a time:

```powershell
winget install astral-sh.uv
```

Close PowerShell and open it again, then:

```powershell
uv tool install "https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
voice setup
```

Setup downloads the voices (about 350 MB), then asks what to call you and lets you hear voices before you pick one.

If `voice` isn't found, run `uv tool update-shell` and reopen PowerShell.

## Use it in Claude Code

Put `!` in front of any command:

```
! voice start
```

Now type `/recap` to hear one straight away. After that, leave Claude Code for 3 minutes and it speaks up by itself, once the session has at least three turns.

**Left the PC?** By default it speaks anyway. Run `voice wait on` and it holds automatic recaps until you touch the mouse or keyboard again. A `/recap` you type is always read right away.

It stops a couple of minutes after you close Claude Code. To start it every time, run `voice autostart on`.

## Make it yours

| You want | Run |
|---|---|
| A different voice | `voice puck` |
| Two voices taking turns | `voice heart puck` |
| To hear some first | `voice preview emma george` |
| Faster speech | `voice speed 1.2` |
| To be called something else | `voice callme chief` |
| Your name said properly | `voice pronounce Nguyen Win` |
| Your own greeting | `voice greetings add "Hey {you}, news on {project}."` |

<details>
<summary><b>All commands</b></summary>
<br>
<img src="docs/help.svg" width="760" alt="Every voice command, grouped by what it does">
</details>

<details>
<summary><b>All voices</b></summary>
<br>
<img src="docs/voices.svg" width="640" alt="Table of 29 voices with accent and quality grade">

Eponine is an optional extra, because it needs about 800 MB more:

```powershell
uv tool install --reinstall "voice-recaps[pocket] @ https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
```

</details>

## Using Claude Code from your phone

With [Remote Control](https://code.claude.com/docs/en/remote-control), Claude Code still runs on your PC, so **the voice comes from the PC, not the phone**.

- `/recap` works from the phone, and the PC reads it out.
- `! voice` commands don't run from the phone. Ask Claude instead: "run `voice stop`".
- Cloud sessions don't run on your PC, so they stay silent.

## If it's silent

Run `voice doctor`. It checks each part and plays a test sound.

This reads the session files Claude Code saves on your PC. Their format isn't official, so a Claude Code update could break it. If that happens, please open an issue.

## Update or remove

Run `voice stop` first, then:

```powershell
# Update
uv tool install --reinstall "https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"

# Remove
voice uninstall
uv tool uninstall voice-recaps
```

## Credits

Voices by [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), run with [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), and [Kyutai Pocket TTS](https://github.com/kyutai-labs/pocket-tts). This is an unofficial project, not made by Anthropic. [MIT licensed](LICENSE).
