# How it works

```
Claude Code ── hooks ──────────> a note in a folder ──┐
            └─ session files ──> recaps ──────────────┤
tap send, tap run ─────────────> a note ──────────────┤
                                                      v
                                          the background program
                                            │              │
                                       chime + voice     bubble
```

1. **Claude Code runs a hook** when it needs you or finishes. The hook checks whether it's worth a tap, leaves a small note, and ends straight away, so it never holds Claude up.
2. **Recaps have no hook,** so the background program follows the session files and picks up new ones.
3. **The background program** looks twice a second. It decides whether to speak now, wait or stay quiet, then says it.
4. **The voice** is Kokoro, running on your processor. Sentences are prepared while the one before is playing, and common lines are prepared ahead, so it starts quickly.
5. **The bubble is a separate program,** open only while there's something to show. If it breaks, you still hear the voice.
6. **Replying by voice** presses Claude Code's own dictation key in the session that spoke, then Enter. The recording is Claude Code's, not ours.

## Where things are

| File in `src/shoulder_tap` | What it does |
|---|---|
| `cli.py`, `helptext.py`, `ui.py` | The `tap` commands, their help, and how they look |
| `wizard.py`, `tour.py`, `menu.py` | Setup, the tour and the settings menu |
| `hooks.py`, `events.py` | Adding hooks to Claude Code, and what they run |
| `watcher.py` | The background program |
| `speech.py`, `voices.py`, `chimes.py`, `styles.py` | What it says, and how it sounds |
| `bubble.py`, `talk.py` | The small window, and replying by voice |
| `manners.py` | Mute, quiet hours, calls, and the stop and again keys |
| `store.py` | Settings, and where everything is saved |

Settings, voices and the log are in `%LOCALAPPDATA%\shoulder-tap`. Hooks go in Claude Code's `settings.json` when you turn on `needs`, `done` or `autostart`, and come out when you turn them off.

## Change it

```powershell
git clone https://github.com/pranavraj012/shoulder-tap
cd shoulder-tap
uv run tap setup        # your copy, not the installed one
uv run pytest           # quick, and silent
uv run docs/commands.py # after changing a help page
uv run docs/screenshots.py
uv run --with pillow docs/bubbles.py  # shows five bubbles for a few seconds
```

Your copy shares its settings with an installed `tap`. To keep them apart, set `SHOULDER_TAP_HOME` to another folder first.
