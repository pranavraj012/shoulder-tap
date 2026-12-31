# Everything it has

The whole list on one page, as of version 1.5.1. For how to use something, follow its link.

## What it tells you

| | On by default? |
|---|---|
| Claude needs your permission or an answer | Setup asks |
| Claude finished a task of 2 minutes or more. You choose how long | Setup asks |
| The recap Claude Code writes when you step away, or when you type `/recap` | Yes |
| How a command ended, with `tap run npm test` | When you use it |
| Anything a script wants to say, with `tap send "Backup finished"` | When you use it |

It covers every Claude Code session on the PC, says which project it means, and reads messages one at a time. [More](guide.md#what-it-tells-you)

## How it sounds

- **29 voices** that run on your PC: 28 from Kokoro, and Eponine as an optional extra. [Choose one](customize.md#voices-and-speed)
- **Several voices taking turns,** or one for each project
- **Speed** from 0.5 to 2
- **6 personalities:** secretary, butler, buddy, mission-control, newsreader, minimal. [Or write your own and share it](customize.md#write-your-own-style)
- **6 chimes, or your own sound,** with a different one for each kind of message. [Chimes](customize.md#the-chime)
- **Your name, your titles, your project's name,** and any word it gets wrong, [said properly](customize.md#names-and-pronunciation)
- **Three lengths:** everything, one line, or only a sound

## The bubble

Off until you turn it on. [More](guide.md#the-bubble)

- Shows the words while they're spoken, with an animation that follows the voice
- 6 places, 3 sizes, 5 animations, 7 colors or your own, dark, light, matching Windows, or your own background
- A different color for each project, so you can tell who's talking
- Click × to close it, or anywhere else on it to go to Claude
- Hidden during full screen. It can show what was said once you're back, if you turn that on

## Replying

Off until you turn it on. [More](guide.md#reply-by-voice)

- Hold a key, talk, let go, and your words go to the session that spoke
- Uses Claude Code's own `/voice`, so your voice goes to Anthropic while you hold the key
- Press the key again within 2 seconds to cancel
- Won't touch text you've typed, or answer a question Claude is asking

## Knowing when to be quiet

| | On by default? |
|---|---|
| Quiet when Claude's window is at the front | Yes |
| A key that stops it mid-sentence, from any app | Yes |
| A key that repeats the last message, from any app | No |
| Repeat the last message | When you ask |
| Mute for a while | When you ask |
| Mute one project | When you ask |
| Quiet hours | No |
| Wait until a call is over | No |
| Wait until you're back at the PC | No |

[More](guide.md#keep-it-quiet)

## Setting it up and looking after it

- **`tap setup`** asks a few questions and lets you hear the answers
- **`tap tour`** practices the basics in a minute
- **`tap settings`** changes most things from a menu
- **`tap help`** and `--help` on every command, with suggestions for typos
- **`tap doctor`** finds out why it's silent
- **`tap update`** gets the latest version and keeps your settings
- **`tap autostart on`** starts it with Claude Code
- **`tap uninstall`** takes its hooks, settings and voices with it

## Privacy

- The voice runs on your PC. No account, no API key, no tracking
- It asks yes or no questions, such as "is Claude's window at the front?", and never reads which app you're using
- The log has times, voice names and errors, not what was said
- [Everything it looks at, and how to turn each part off](privacy.md)

## What it needs

- Windows, and Claude Code running on that PC. Cloud sessions are silent
- About 350 MB for the voices, and 800 MB more for Eponine
- For replying by voice, a claude.ai sign-in and a microphone
