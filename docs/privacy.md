# What it can see

It is not watching you. Exactly what it looks at:

| What | Why | Turn it off |
|---|---|---|
| Is Claude's window at the front? | To stay quiet if you're already looking. It's checked once, when Claude needs you or finishes, and while the bubble is waiting for a reply. The answer is yes or no: it doesn't read which other app you're using, or any window title. | `tap look off` |
| How long since the mouse or keyboard was touched? | To hold messages until you're back, and to show what you missed in full screen once you're there to see it. Only the time, never what you typed. | Off unless you run `tap wait on` or `tap bubble catchup on` |
| Is something full screen? | To keep the bubble off games and films, and show what was said afterwards if you asked for that. Windows answers yes or no, not which app it is. | Off unless you run `tap bubble on` |
| Is any app using the microphone? | To wait until your call is over. It asks Windows' sound system for a yes or no, and never listens. | Off unless you run `tap calls quiet` |
| Was the stop key pressed? | Windows reports that one combination, only while it's talking. It can't see your other keys. | `tap hotkey off` |
| Was the again key pressed? | Windows reports that one combination, for as long as tap is on. It can't see your other keys. | Off unless you run `tap hotkey again` |
| Is the talk key held? | Checked for that key only, for 15 seconds after it speaks. | Off unless you run `tap talk on` |
| The text on Claude Code's screen | To show your words, and to avoid touching anything else. Only when you can reply, and only that session. | Off unless you run `tap talk on` |
| Claude Code's session files on your PC | To find recaps, and when a task began. | `tap stop` |
| Is Claude Code still running? | To close itself when you close Claude Code. | `tap start --stay` |

Nothing is sent anywhere, except your voice if you turn on [replying by voice](guide.md#reply-by-voice). It only goes online to download the voices, and when you run `tap update`. Its log has times, voice names and errors, not what it said.

The last message is kept in memory for `tap again`, and messages from full screen until they're shown. Neither is saved to disk.

With the bubble on, it remembers which color each project got: the project's folder, the color, and when it last spoke. That's a small file on your PC, `colors.json`, and `tap bubble color same` stops it.
