# Every command

The same text as `tap <command> --help`. In Claude Code, put `!` in front: `! tap start`.

## Everyday

### tap start

Turn it on.

| Type | |
|---|---|
| `tap start` | Until you close Claude Code |
| `tap start --stay` | Until you run tap stop |

It covers every Claude Code session on this PC. To start it by itself, see tap autostart --help.

### tap stop

Turn it off. Your settings are kept.

| Type | |
|---|---|
| `tap stop` |  |

### tap status

Show what's set now.

| Type | |
|---|---|
| `tap` | The same as tap status |

## What it tells you

### tap needs

Tells you when Claude is stuck waiting for you, for permission or an answer.

| Type | |
|---|---|
| `tap needs on` |  |
| `tap needs off` |  |

It speaks once you haven't typed for about 6 seconds. It stays quiet if Claude's window is at the front.

### tap done

Tells you when Claude finishes a task that took a while.

| Type | |
|---|---|
| `tap done on` | Tasks of 2 minutes or more, or the time you last set |
| `tap done 5` | Tasks of 5 minutes or more |
| `tap done 0` | Every reply |
| `tap done off` |  |

It stays quiet if Claude's window is at the front.

### tap recaps

Reads the short recap Claude Code writes when you step away.

| Type | |
|---|---|
| `tap recaps on` |  |
| `tap recaps off` |  |

Recaps come after 3 minutes away, in sessions with at least three turns. A /recap you type is always read.

## Use it with anything

### tap run

Runs a command as usual, then says whether it worked.

| Type | |
|---|---|
| `tap run npm test` |  |
| `tap run "npm test && npm run build"` | Use quotes with && or pipes |

It passes on the command's exit code. It only speaks while tap is on.

### tap send

Says a message. Made for scripts.

| Type | |
|---|---|
| `tap send "Backup finished"` | Boss, backup finished |
| `tap send "Tea is ready, {you}."` | Choose where your name goes |

It only speaks while tap is on. To keep it on without Claude Code: tap start --stay

## Keep it quiet

### tap hush

Stops what it's saying right now.

| Type | |
|---|---|
| `tap hush` |  |

The hotkey does the same, from any app. See tap hotkey --help.

### tap again

Repeats the last message, even one you missed while it was muted.

| Type | |
|---|---|
| `tap again` |  |

It remembers one message, until it's turned off. To do it with a key, even in a game: tap hotkey again ctrl+alt+r

### tap mute

Silence for a while.

| Type | |
|---|---|
| `tap mute 1h` | Or 30m, or 1h30m |
| `tap mute` | Until you run tap unmute |
| `tap mute here` | Only the project you're in |
| `tap mute here 1h` |  |
| `tap mute off` | The same as tap unmute |

It doesn't save up what you missed, but tap again gives you the last message. tap mute here covers the folder you're in and the folders inside it, and lasts even if you restart tap. A /recap you type there is still read, and tap again skips what that project would have said.

### tap quiet

Hours when it never speaks. Off unless you set them.

| Type | |
|---|---|
| `tap quiet 11pm-8am` |  |
| `tap quiet 23:00-8:00` |  |
| `tap quiet off` |  |

tap again gives you the last message you missed.

### tap calls

What to do while you're on a call.

| Type | |
|---|---|
| `tap calls quiet` | Hold messages until it's over |
| `tap calls speak` | Speak anyway. This is the default |

A call means any app is using your microphone, so game voice chat counts too. It never listens.

### tap hotkey

The key that stops it mid-sentence, and one that repeats the last message. Both work from any app.

| Type | |
|---|---|
| `tap hotkey ctrl+shift+f9` | Stops it |
| `tap hotkey pause` |  |
| `tap hotkey off` |  |
| `tap hotkey again ctrl+alt+r` | Repeats the last message. Off unless you set it |
| `tap hotkey again off` |  |

The stop key is normally ctrl+alt+x. It's only taken while something is being said, so it works as usual in other apps the rest of the time. The again key is taken for as long as tap is on. A few games keep every key to themselves, and neither works there.

## Personality

### tap style

A whole personality: voice, speed and wording. It never changes your name.

| Type | |
|---|---|
| `tap style` | See the ready-made ones |
| `tap style test butler` | Hear one |
| `tap style butler` | Use it |
| `tap style undo` | Back to how it was before |
| `tap style save my-style` | Make a file to share |
| `tap style my-style.json` | Use a file somebody sent you |

A saved file leaves out your name, titles and project names.

### tap detail

How much it says.

| Type | |
|---|---|
| `tap detail full` | Everything |
| `tap detail short` | One line |
| `tap detail chime` | Only a sound |

tap again always gives you the whole message. A /recap you type is always read in full.

### tap bubble

Shows what it's saying in a small window. Off unless you turn it on.

| Type | |
|---|---|
| `tap bubble` | See the choices, and what's set |
| `tap bubble on` |  |
| `tap bubble top-right` | Or bottom-left, top-left, top, bottom |
| `tap bubble large` | Or small, normal |
| `tap bubble light` | Or dark, or auto to match Windows |
| `tap bubble color teal` | Or your own, like "#3366ff" |
| `tap bubble color here teal` | Only the project you're in. off goes back to an automatic one |
| `tap bubble color same` | One color for every project. tap bubble color each undoes it |
| `tap bubble background "#14213d"` | Your own background. The words stay readable |
| `tap bubble wave` | What moves with the voice: bars, wave, dots, ring or none |
| `tap bubble top large light wave` | Several at once |
| `tap bubble catchup off` | Don't show what you missed during full screen |
| `tap bubble off` |  |

Each project gets its own color, starting with your usual one, and keeps it. Click the × to close it, which also stops it talking. Click anywhere else on it to go to Claude's window. It never takes your typing, and stays hidden while anything is full screen. You still hear it then, and the bubble shows what was said once you're back. If you share your screen, others can see it.

### tap talk

Hold a key to reply to Claude by voice, from any window. Off unless you turn it on.

| Type | |
|---|---|
| `tap talk on` | Explains it, then asks |
| `tap talk off` |  |
| `tap talk key` | Press the key you'd like |
| `tap talk key rightctrl` | Or name it. Also mouse4, f9, rightctrl+rightalt |

It works for 15 seconds after it speaks, in the session that spoke. It uses Claude Code's /voice, so your voice goes to Anthropic while you hold the key. Don't want to reply? Click the ×, or just go back to Claude. It won't touch text you were typing or answer a question, and it's off while anything is full screen.

### tap chime

The short sound before it speaks.

| Type | |
|---|---|
| `tap chime` | See the sounds, and what's set |
| `tap chime test glow` | Hear one |
| `tap chime glow` | Use it for everything |
| `tap chime done glow` | Only for one kind: needs, done, recaps or messages |
| `tap chime done off` | No sound for that kind |
| `tap chime ding.wav` | Your own sound, up to 3 seconds |
| `tap chime volume 60` | 10 to 300. 100 is normal |
| `tap chime off` | No sounds. tap chime on brings them back |

It's skipped when you ask for something yourself, with /recap or tap again. To hear only the sound and no voice: tap detail chime

## Voice

### Choosing a voice

Choose the voice. Just type its name.

| Type | |
|---|---|
| `tap puck` | One voice |
| `tap heart puck` | Two or more take turns |

To hear voices first, see tap preview --help.

### tap here

Uses a different voice in the folder you're in, and the folders inside it.

| Type | |
|---|---|
| `tap here emma` |  |
| `tap here emma george` | Take turns |
| `tap here off` | Back to your usual voice |

Handy for telling projects apart without listening to the name.

### tap list

Shows every voice, with its accent and quality grade.

| Type | |
|---|---|
| `tap list` |  |

### tap preview

Lets you hear voices without switching.

| Type | |
|---|---|
| `tap preview emma george` |  |
| `tap preview` | Every voice. Ctrl+C stops it |

### tap speed

Sets how fast it talks. 1 is normal.

| Type | |
|---|---|
| `tap speed 1.2` | Anything from 0.5 to 2 |
| `tap speed faster` |  |
| `tap speed slower` |  |
| `tap speed normal` |  |

## Make it yours

### tap callme

Sets what it calls you. Several take turns.

| Type | |
|---|---|
| `tap callme chief` |  |
| `tap callme boss chief sir` |  |
| `tap callme "big cheese"` | Use quotes for more than one word |

To use your name as well, see tap name --help.

### tap name

Adds your name to the turns, and learns how to say it.

| Type | |
|---|---|
| `tap name Siobhan` | Hear it first |
| `tap name Siobhan shi-VAWN` | Say how it sounds |
| `tap name only` | Just your name, no titles |
| `tap name mix` | Your name and titles, taking turns |
| `tap name off` | Stop using it |

Split the sound into syllables, with the stressed one in capitals. IPA works too: /ʃɪˈvɔːn/

### tap pronounce

Fixes how it says any word.

| Type | |
|---|---|
| `tap pronounce nginx engine-x` |  |
| `tap pronounce` | See your fixes |
| `tap pronounce remove nginx` |  |

Spell it the same way as in tap name --help.

### tap project

Sets what it calls the folder you're in, and the folders inside it.

| Type | |
|---|---|
| `tap project "My App"` |  |
| `tap project Drowsea DROW-zee` | And say how it sounds |
| `tap project` | See the name now |
| `tap project off` | Back to the folder's own name |

Split the sound into syllables, with the stressed one in capitals. To fix only the sound, see tap pronounce --help.

### tap greetings

The openings it picks from before a recap.

| Type | |
|---|---|
| `tap greetings` | List them, numbered |
| `tap greetings add "Hey {you}, news on {project}."` |  |
| `tap greetings test 3` | Hear number 3 |
| `tap greetings remove 3` |  |
| `tap greetings reset` | Start over |

{you} becomes what it calls you, and {project} the project. Reset deletes the ones you added.

## Setup

### tap settings

A menu for changing everything in one place.

| Type | |
|---|---|
| `tap settings` |  |

It needs a normal terminal. Inside Claude Code, use the commands instead.

### tap setup

The guided setup. Safe to run again.

| Type | |
|---|---|
| `tap setup` |  |
| `tap setup --defaults` | No questions |

### tap tour

Practice the most used things, one by one. Takes about a minute.

| Type | |
|---|---|
| `tap tour` |  |

It needs a normal terminal. Inside Claude Code, it shows the list instead.

### tap update

Gets the latest version and keeps your settings.

| Type | |
|---|---|
| `tap update` |  |

It only checks when you run it.

### tap autostart

Starts it whenever you open Claude Code.

| Type | |
|---|---|
| `tap autostart on` |  |
| `tap autostart off` |  |

### tap look

Stays quiet while Claude's window is at the front.

| Type | |
|---|---|
| `tap look on` |  |
| `tap look off` | Don't check. It speaks even if you're looking at Claude |

It gets a yes or no. It never reads which other app you're using.

### tap wait

If you've left the PC, holds messages until you're back.

| Type | |
|---|---|
| `tap wait on` |  |
| `tap wait off` | Speak right away |

Away means no mouse or keyboard for 2 minutes. Only the latest message for each project is kept.

### tap say

Says something right now, even when tap is off.

| Type | |
|---|---|
| `tap say "Hello"` |  |

### tap doctor

Checks each part and plays a test sound. Run this if it's silent.

| Type | |
|---|---|
| `tap doctor` |  |

### tap uninstall

Deletes your settings and the downloaded voices, and removes its hooks from Claude Code.

| Type | |
|---|---|
| `tap uninstall` | Asks first |
| `tap uninstall --yes` | Doesn't ask |

Then remove the command itself with: uv tool uninstall shoulder-tap

## The rest

### tap unmute

Ends a mute.

| Type | |
|---|---|
| `tap unmute` |  |
| `tap unmute here` | Only for the project you're in |

### tap test

Says a line in your current voice and speed.

| Type | |
|---|---|
| `tap test` |  |

### tap help

Lists every command.

| Type | |
|---|---|
| `tap help` |  |
| `tap help speed` | One command, the same as tap speed --help |
