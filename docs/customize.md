# Customize it

Everything you can change, and how. Commands are written for a normal terminal. In Claude Code, put `!` in front: `! tap puck`.

- [Start here](#start-here)
- [Personality](#personality)
- [Voices and speed](#voices-and-speed)
- [Names and pronunciation](#names-and-pronunciation)
- [What it says](#what-it-says)
- [The chime](#the-chime)
- [How the bubble looks](#how-the-bubble-looks)
- [Keys](#keys)
- [One project at a time](#one-project-at-a-time)
- [Write your own style](#write-your-own-style)
- [Every setting](#every-setting)
- [Start over](#start-over)

## Start here

| You like | Do this |
|---|---|
| Picking from a menu | `tap settings`, in a normal terminal |
| Changing one thing quickly | A command from this page |
| Changing everything at once | A [ready-made style](#personality), or [your own](#write-your-own-style) |

Changes work straight away and in every Claude Code session. Most commands let you hear or see the result. `tap` shows what's set now.

## Personality

A style sets the voice, speed and wording. You start with the secretary. `tap style test butler` lets you hear one, `tap style butler` uses it, and `tap style undo` goes back.

**Share yours:** `tap style save my-style` makes a small file without your name in it. A friend uses it with `tap style my-style.json`.

<img src="styles.svg" width="560" alt="The ready-made styles: secretary, butler, buddy, mission-control, newsreader and minimal">

A style never changes your name, titles, chime or bubble.

## Voices and speed

| You want | Run |
|---|---|
| A different voice | `tap puck` |
| Two or more taking turns | `tap heart puck` |
| To hear some first | `tap preview emma george` |
| To hear them all | `tap preview`. Ctrl+C stops it |
| Faster or slower | `tap speed 1.2`. Anything from 0.5 to 2 |

<img src="voices.svg" width="640" alt="Table of 29 voices with accent and quality grade">

Eponine is an optional extra, because it needs about 800 MB more:

```powershell
uv tool install --reinstall "shoulder-tap[pocket] @ https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
```

She has no speed setting, and only gets close to [sounds you spell out](#names-and-pronunciation).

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
| To see or undo a fix | `tap pronounce`, `tap pronounce remove nginx` |

**Spelling out a sound:** split it into syllables with hyphens and put the stressed one in capitals, like `shi-VAWN`. If you know IPA, `/ʃɪˈvɔːn/` works too.

A sound you set once works everywhere: every folder and every session. It matches whole words, and capitals don't matter.

## What it says

**The opening before a recap** is picked from a list, never the same one twice in a row:

| You want | Run |
|---|---|
| To see the list | `tap greetings` |
| To add one | `tap greetings add "Hey {you}, news on {project}."` |
| To hear number 3 | `tap greetings test 3` |
| To remove number 3 | `tap greetings remove 3` |
| The original list back | `tap greetings reset`. It deletes the ones you added |

`{you}` becomes what it calls you, and `{project}` becomes the project.

**"Claude needs you" and "Claude has finished"** don't have a command yet. Change them with [your own style](#write-your-own-style), or under `lines` in the [settings file](#every-setting).

**How much it says:**

| Run | You get |
|---|---|
| `tap detail full` | Everything |
| `tap detail short` | One line |
| `tap detail chime` | Only a sound |

**What it tells you about, and when it stays quiet,** is in the guide: [what it tells you](guide.md#what-it-tells-you) and [keeping it quiet](guide.md#keep-it-quiet).

## The chime

A short sound plays before it speaks, so you don't miss the first word. It goes up when Claude needs you and down when it has finished. `tap chime` shows the choices, and `tap chime off` turns it off.

| You want | Run |
|---|---|
| To see them all | `tap chime` |
| To hear one | `tap chime test glow` |
| To use it for everything | `tap chime glow` |
| A different one for finished tasks | `tap chime done glow` |
| Your own sound (a `.wav`, up to 3 seconds) | `tap chime "C:\Sounds\ding.wav"` |
| It quieter or louder | `tap chime volume 60`. 100 is normal, up to 300 |

| Sound | What it's like |
|---|---|
| `wooden` | Two quick taps, like a marimba |
| `glow` | Two warm notes that fade in |
| `note` | One short, low note |
| `bell` | Two bright bell notes |
| `harp` | Three light plucks |
| `knock` | Two soft knocks |

You can choose separately for `needs`, `done`, `recaps` and `messages` (that's `tap send` and `tap run`), or use `off` for any of them: `tap chime recaps off`.

## How the bubble looks

Turn it on with `tap bubble on`.

| You want | Run |
|---|---|
| It somewhere else | `tap bubble top-right` |
| It bigger or smaller | `tap bubble large`, `tap bubble small` |
| It light, or matching Windows | `tap bubble light`, `tap bubble auto` |
| Another color | `tap bubble color teal`, or your own: `tap bubble color "#3366ff"` |
| One project in a color you choose | `tap bubble color here teal`, in its folder |
| Every project in one color | `tap bubble color same`. `tap bubble color each` undoes it |
| Another background | `tap bubble background "#14213d"` |
| Another animation | `tap bubble wave`. Also `bars`, `dots`, `ring` or `none` |
| Several changes at once | `tap bubble top-right large light wave` |

With your own background, the words turn light or dark by themselves so you can always read them.

<img src="bubbles.png" width="640" alt="Five bubbles: bars in coral, a teal wave on navy, gold dots, a pink ring on a light background, and one with no animation">

- **Places:** `bottom-right`, `bottom-left`, `top-right`, `top-left`, `bottom`, `top`. It always uses your main screen.
- **Colors:** coral, teal, blue, green, gold, pink, gray, or your own. The color is used for the animation, the outline and the reply hint. If it would vanish into your own background, it turns light or dark instead.
- **Each project gets its own color,** so you can tell who's talking at a glance. The first one to speak gets your usual color, and each new one gets a color that isn't taken. They keep it, even after a restart. With more projects than colors, some share.
- **The animation** follows the real voice, and lies still in the pauses.

## Keys

| Key | Normally | Change it |
|---|---|---|
| Stop it mid-sentence | Ctrl+Alt+X | `tap hotkey ctrl+shift+f9`, or `tap hotkey off` |
| Hear the last message again | None | `tap hotkey again ctrl+alt+r`, or `tap hotkey again off` |
| Hold to reply, once it's [turned on](guide.md#reply-by-voice) | Right Ctrl + Right Alt | `tap talk key`, then press the one you'd like |

The stop and again keys can be a combination, or `pause`, `insert` or an F key by itself. The reply key can be a right-hand key, a side mouse button (`mouse4`, `mouse5`), `menu`, `pause`, `insert` or an F key. Keys you type with are refused.

## One project at a time

Run these inside the project's folder. They cover the folders inside it too.

| You want | Run |
|---|---|
| Its own voice | `tap here emma` |
| A better name | `tap project "Pizza Tracker"` |
| The name and how it sounds | `tap project Drowsea DROW-zee` |
| Back to normal | `tap here off`, `tap project off` |

## Write your own style

The quick way is to set things up how you like them, then run `tap style save my-style`. It makes `my-style.json` in the folder you're in, without your name.

Or write the file yourself:

```json
{
  "voice": "bm_george",
  "speed": 0.95,
  "greetings": [
    "Ahoy, {you}. News from {project}.",
    "Land in sight, {you}. Here's {project}."
  ],
  "lines": {
    "needs": "All hands, {you}! {project} needs you.",
    "done": "{project} is safely in port, {you}."
  }
}
```

Use it with `tap style my-style.json`, and go back with `tap style undo`.

- **Leave out what you don't want to change.** Any one part is enough.
- **`voice`** is a full voice name: `af_` for American female, `am_` American male, `bf_` British female, `bm_` British male, then the name, like `am_puck`. Several take turns: `["af_heart", "am_puck"]`.
- **`speed`** is from 0.5 to 2.
- **`lines`** needs both `needs` and `done`.
- **It's only read, never run,** and anything it doesn't recognize is ignored, so a file from a friend can't do anything but change these.

## Every setting

They're in `%LOCALAPPDATA%\shoulder-tap\config.json`. Commands are safer, but you can edit the file: changes work within a second. If you make a typo, `tap` tells you where. Anything missing uses the normal value.

| Setting | Normally | What it does | Command |
|---|---|---|---|
| `voice` | `"af_heart"` | The voice, or a list that takes turns | `tap puck` |
| `speed` | `1.0` | 0.5 to 2 | `tap speed` |
| `voices_here` | none | A voice for a folder | `tap here` |
| `call_me` | `["boss"]` | What it calls you | `tap callme` |
| `name` | none | Your name, which joins the turns | `tap name` |
| `name_only` | `false` | Your name and no titles | `tap name only` |
| `pronounce` | none | How words sound | `tap pronounce` |
| `projects` | none | What to call a folder | `tap project` |
| `greetings` | 9 of them | Openings before a recap | `tap greetings` |
| `lines` | | The "needs you" and "finished" sentences | None yet |
| `style` | `"secretary"` | The style's name, for show | `tap style` |
| `before_style` | none | What `tap style undo` goes back to | |
| `detail` | `"full"` | `full`, `short` or `chime` | `tap detail` |
| `recaps` | `true` | Read recaps | `tap recaps` |
| `done_after` | `2` | Minutes before "finished" is worth saying | `tap done 5` |
| `look` | `true` | Quiet if Claude's window is at the front | `tap look` |
| `wait` | `false` | Hold messages while you're away | `tap wait` |
| `calls` | `false` | Hold messages during calls | `tap calls` |
| `quiet` | none | Quiet hours, like `["23:00", "08:00"]` | `tap quiet` |
| `mute_until` | `0` | When a mute ends | `tap mute` |
| `muted_here` | none | When a project's mute ends | `tap mute here` |
| `hotkey` | `"ctrl+alt+x"` | Stops it mid-sentence | `tap hotkey` |
| `again_key` | none | Repeats the last message | `tap hotkey again` |
| `chime_on` | `true` | A sound before it speaks | `tap chime off` |
| `chime` | `wooden` for all | The sound for each kind of message | `tap chime glow` |
| `chime_volume` | `100` | 10 to 300 | `tap chime volume` |
| `bubble` | `false` | Show the words | `tap bubble on` |
| `bubble_at` | `"bottom-right"` | Where | `tap bubble top` |
| `bubble_size` | `"normal"` | `small`, `normal`, `large` | `tap bubble large` |
| `bubble_theme` | `"dark"` | `dark`, `light`, `auto`, or a color for the background | `tap bubble light` |
| `bubble_color` | `"coral"` | A name, or your own color | `tap bubble color` |
| `bubble_by_project` | `true` | A color for each project | `tap bubble color same` |
| `colors_here` | none | A color you chose for a project | `tap bubble color here` |
| `bubble_motion` | `"bars"` | `bars`, `wave`, `dots`, `ring`, `none` | `tap bubble wave` |
| `after_full_screen` | `false` | Show what was said during full screen | `tap bubble catchup` |
| `talk` | `false` | Hold a key to reply. Turn it on with the command, which explains what's sent | `tap talk on` |
| `talk_key` | `"rightctrl+rightalt"` | Which key | `tap talk key` |

`tap needs`, `tap done` and `tap autostart` are saved in Claude Code's own `settings.json` instead, because they're hooks.

## Start over

- **One thing:** set it back with the same command, such as `tap speed normal` or `tap greetings reset`.
- **The last style:** `tap style undo`.
- **Everything:** delete `config.json`. The voices stay, so there's nothing to download again.
