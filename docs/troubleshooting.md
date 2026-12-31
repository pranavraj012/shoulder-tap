# When something's wrong

**Start here:** `tap doctor`. It checks each part, says how to fix what's broken, and plays a test sound.

## It's silent

| Check | How |
|---|---|
| Is it on? | `tap` shows it. It turns off a couple of minutes after Claude Code closes. `tap autostart on` starts it every time |
| Can you hear the test? | `tap test`. If not, look at the output device and volume in Windows |
| Is it muted, or in quiet hours? | `tap` shows that too. `tap unmute`, `tap quiet off` |
| Is only that project muted? | `tap` lists them. In its folder: `tap unmute here` |
| Is it waiting for you? | `tap calls quiet` and `tap wait on` hold messages back |

## It didn't tell me about something

- **Claude's window was at the front.** Then it stays quiet, and other tabs in the same window count too. `tap look off` makes it speak anyway.
- **The task was short.** "Finished" is only for tasks of 2 minutes or more. `tap done 0` covers every reply.
- **You were still typing.** "Claude needs you" comes once you haven't typed for about 6 seconds.
- **There was no recap.** Claude Code writes one after 3 minutes away, in sessions with at least three turns, if Session recap is on in `/config`. Typing `/recap` always works.
- **It's a cloud session.** Those don't run on your PC, so it can't hear about them.

## The key doesn't work

- **To stop it:** another app may be using the key. `tap hotkey ctrl+shift+f9` picks a different one, and `tap hush` always works.
- **To hear it again:** it's off until you set one with `tap hotkey again ctrl+alt+r`. `tap again` always works.
- **Only in one game?** A few games keep every key to themselves, so neither key works there. There's no way around that.

## The bubble doesn't appear

It stays away while anything is full screen, and shows what you missed afterwards. Otherwise, check that `tap bubble` says it's on.

## Holding the key to reply does nothing

- It works for **15 seconds** after it speaks, while the bubble says "Hold ... to reply".
- Claude must be waiting for a message. If it's asking a question, or you've started typing, it won't touch it.
- You need a claude.ai sign-in, and `/voice hold` turned on in Claude Code.
- If Windows is blocking the microphone: Settings, Privacy & security, Microphone.

## It says a word wrong

`tap pronounce nginx engine-x`. See [spelling out a sound](customize.md#names-and-pronunciation).

## `tap` isn't found

Run `uv tool update-shell`, then close the terminal and open it again.

## It stopped working after a Claude Code update

It reads recaps from the session files Claude Code saves on your PC, and their format isn't official, so an update could break that. Try `tap update` first.

## Still stuck?

[Open an issue](https://github.com/pranavraj012/shoulder-tap/issues) and say what `tap doctor` shows. The log is at `%LOCALAPPDATA%\shoulder-tap\watcher.log`. It has times, voice names and errors, not what was said, but error details can include folder names, so have a look before you paste it.
