import io, json, re, sys, time, uuid
from datetime import datetime, timedelta, timezone

import pytest

from shoulder_tap import bubble, chimes, cli, events, hooks, manners, speech, store, styles, talk, tour, voices, watcher, wizard


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path / "data")
    monkeypatch.setattr(store, "CONFIG", tmp_path / "data/config.json")
    monkeypatch.setattr(hooks, "DATA", tmp_path / "data")
    monkeypatch.setattr(hooks, "SETTINGS", tmp_path / "claude/settings.json")
    monkeypatch.setattr(events, "NOTES", tmp_path / "data/events")
    monkeypatch.setattr(events, "PID", tmp_path / "data/watcher.pid")
    monkeypatch.setattr(manners, "HUSH", tmp_path / "data/hush")
    monkeypatch.setattr(talk, "DATA", tmp_path / "data")
    monkeypatch.setattr(talk, "TALKING", tmp_path / "data/talking")
    monkeypatch.setattr(talk, "CLAUDE", tmp_path / "claude")
    said = []
    monkeypatch.setattr(speech, "play", lambda clip, stop=None: None)
    monkeypatch.setattr(speech, "speak", lambda text, voice=None, settings=None, stop=None, before=None, caption=None: said.append((voice, text)))
    return said


def spoken(note):
    return " ".join(speech.compose_event(note)).strip()


def recap(text, cwd):
    return " ".join(speech.compose_recap(text, cwd)).strip()


def entry(when=None, text="You did x.", **extra):
    when = when or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    d = {"type": "system", "subtype": "away_summary", "content": text, "timestamp": when, "uuid": str(uuid.uuid4()), "cwd": "C:\\x\\my-app"}
    return json.dumps(d | extra, separators=(",", ":")) + "\n"


def test_tail_speaks_only_new_complete_recaps(tmp_path):
    f = tmp_path / "p/a.jsonl"
    f.parent.mkdir()
    old, new = entry("2026-01-01T00:00:00.000Z"), None
    f.write_text(old)
    tail = watcher.Tail(tmp_path)
    assert list(tail.poll()) == [] and tail.folders == ["C:\\x\\my-app"]
    new = entry()
    with f.open("a") as h:
        h.write(new[:40])
    assert list(tail.poll()) == []
    with f.open("a") as h:
        h.write(new[40:])
    assert list(tail.poll()) == [("You did x.", "C:\\x\\my-app", False, "a")]
    (tmp_path / "p/fork.jsonl").write_text(old + new + entry(text="Fresh."))  # a resumed session copies old entries
    assert [r[0] for r in tail.poll()] == ["Fresh."]


def test_typed_recap(tmp_path):
    tail = watcher.Tail(tmp_path)
    (tmp_path / "p").mkdir()
    out = "<local-command-stdout>All done.</local-command-stdout>"
    lines = entry(text=out, subtype="local_command", commandRun={"command": "recap", "args": ""})
    lines += entry(text=out, subtype="local_command", commandRun={"command": "cost", "args": "recap"})
    lines += entry(text="<local-command-stderr>No</local-command-stderr>", subtype="local_command", commandRun={"command": "recap", "args": ""})
    (tmp_path / "p/a.jsonl").write_text(lines)
    assert [(r[0], r[2]) for r in tail.poll()] == [("All done.", True)]


@pytest.mark.parametrize("raw, spoken", [
    ("Done at out/hype.mp4. (turn off recaps in /config)", "Done at hype dot mp4."),
    (r"Edited C:\a\b\main.py and/or `foo_bar`, v2.1.3.", "Edited main dot py and/or foo bar, v2.1.3."),
    ("See https://example.com/x?y=1 now", "See a link now"),
])
def test_clean(raw, spoken):
    assert speech.clean(raw) == spoken


def test_greeting_fills_in_and_never_repeats():
    store.save(call_me=["boss"], greetings=["{you}, about {project}.", "Hi {you}. {project}."])
    lines = [recap("Done.", "C:\\x\\my-app") for _ in range(20)]
    assert set(lines) == {"Boss, about my app. Done.", "Hi boss. My app. Done."}
    assert all(a != b for a, b in zip(lines, lines[1:]))
    store.save(greetings=[])
    assert recap("Done.", "C:\\x") == "Done."


def test_find_voice():
    assert voices.find("Michael") == "am_michael"
    assert voices.find("bf_emma") == "bf_emma"
    assert len(voices.VOICES) == 29
    with pytest.raises(store.UserError):
        voices.find("nobody")


def test_commands_save_settings(sandbox):
    cli.cmd_use(["heart", "puck"])
    assert store.load()["voice"] == ["af_heart", "am_puck"]
    cli.cmd_use(["puck"])
    cli.cmd_speed(["1.2"])
    cli.cmd_speed(["slower"])
    cli.cmd_callme(["chief", "big cheese"])
    cli.cmd_pronounce(["Nguyen", "Win"])
    cli.cmd_greetings(["add", "Hey {you}."])
    s = store.load()
    assert (s["voice"], s["speed"], s["call_me"], s["pronounce"]) == ("am_puck", 1.1, ["chief", "big cheese"], {"Nguyen": "Win"})
    assert s["greetings"][-1] == "Hey {you}."
    cli.cmd_greetings(["remove", str(len(s["greetings"]))])
    assert store.load()["greetings"] == store.DEFAULTS["greetings"]
    for bad in ("9", "fast", "nan"):
        with pytest.raises(store.UserError):
            cli.cmd_speed([bad])


def test_autostart_leaves_other_settings_alone():
    theirs = {"theme": "dark", "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo hi"}]}], "Stop": []}}
    hooks.SETTINGS.parent.mkdir()
    hooks.SETTINGS.write_text(json.dumps(theirs))
    hooks.set_enabled("autostart", True)
    hooks.set_enabled("autostart", True)
    now = json.loads(hooks.SETTINGS.read_text())
    assert hooks.enabled("autostart") and len(now["hooks"]["SessionStart"]) == 2 and now["theme"] == "dark"
    hooks.set_enabled("autostart", False)
    assert json.loads(hooks.SETTINGS.read_text()) == theirs
    hooks.SETTINGS.write_text("{broken")
    with pytest.raises(store.UserError):
        hooks.set_enabled("autostart", True)
    assert hooks.SETTINGS.read_text() == "{broken"


def test_wizard(sandbox, monkeypatch):
    from shoulder_tap import wizard
    answers = iter([["chief", "name"], "Nguyen", False, "WIN", True, "butler", True, True, "af_bella", False, "am_puck", True, True, "bf_emma", True, 1.15, ["needs"], True, False, False, False])
    monkeypatch.setattr(wizard, "ask", lambda *a, **k: next(answers))
    monkeypatch.setattr(speech, "ready", lambda: True)
    wizard.run()
    s = store.load()
    assert (s["call_me"], s["name"], s["pronounce"], s["voice"], s["speed"]) == (["chief"], "Nguyen", {"Nguyen": "WIN"}, ["am_puck", "bf_emma"], 1.15)
    assert s["style"] == "butler" and s["greetings"] == styles.STYLES["butler"]["greetings"]
    assert not s["recaps"] and hooks.enabled("needs") and not hooks.enabled("done")
    assert s["wait"] and not hooks.enabled("autostart")


def test_holds_until_the_moment_is_right():
    inbox = watcher.Inbox()
    assert inbox.due([("a", "app", False)], hold=False) == [("a", "app")]
    assert inbox.due([("old", "app", False)], hold=True) == []
    assert inbox.due([("new", "app", False), ("b", "site", False)], hold=True) == []
    assert inbox.due([("asked", "docs", True)], hold=True) == [("asked", "docs")]  # typed: right away
    assert inbox.due([], hold=False) == [("new", "app"), ("b", "site")]  # the latest per project
    assert inbox.due([], hold=False) == []


def test_when_to_hold(monkeypatch):
    idle, call = [0], [False]
    monkeypatch.setattr(watcher, "idle_seconds", lambda: idle[0])
    monkeypatch.setattr(watcher, "on_a_call", lambda: call[0])
    off, wait, calls = store.DEFAULTS, store.DEFAULTS | {"wait": True}, store.DEFAULTS | {"calls": True}
    assert not any(map(watcher.should_hold, (off, wait, calls)))
    idle[0], call[0] = watcher.AWAY_SECONDS + 1, True
    assert [watcher.should_hold(s) for s in (off, wait, calls)] == [False, True, True]


def test_needs_and_done_hooks(sandbox, tmp_path, monkeypatch):
    (tmp_path / "my-project").mkdir()
    monkeypatch.chdir(tmp_path / "my-project")
    cli.cmd_needs(["on"])
    cli.cmd_done(["5"])
    saved = json.loads(hooks.SETTINGS.read_text())["hooks"]
    assert set(saved) == {"Notification", "Stop"} and saved["Stop"][0]["hooks"][0]["async"]
    assert store.load()["done_after"] == 5
    assert [text for _, text in sandbox] == ["Boss, Claude needs you in my project.",
                                             "Boss, Claude has finished in my project. The tests are passing."]
    cli.cmd_needs(["off"])
    cli.cmd_done(["off"])
    assert json.loads(hooks.SETTINGS.read_text()) == {}
    for bad in ([], ["-1"], ["soon"], ["nan"], ["5", "6"]):
        with pytest.raises(store.UserError):
            cli.cmd_done(bad)


def stop_event(tmp_path, minutes_ago, **extra):
    began = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    f = tmp_path / "s.jsonl"
    f.write_text(json.dumps({"promptId": "other", "timestamp": "2026-01-01T00:00:00Z"}) + "\n"
                 + json.dumps({"promptId": "p1", "timestamp": began.isoformat()}) + "\n")
    return {"hook_event_name": "Stop", "cwd": "C:\\x\\my-app", "transcript_path": str(f), "prompt_id": "p1",
            "last_assistant_message": "Done.", "background_tasks": []} | extra


def test_only_long_finished_tasks_are_worth_a_tap(tmp_path):
    settings = store.DEFAULTS
    assert events.note_for(stop_event(tmp_path, 3), settings)["kind"] == "done"
    assert events.note_for(stop_event(tmp_path, 1), settings) is None
    assert events.note_for(stop_event(tmp_path, 3, background_tasks=[{"type": "subagent"}]), settings) is None
    assert events.note_for(stop_event(tmp_path, 3, background_tasks=[{"type": "shell"}]), settings)
    asks = {"hook_event_name": "Notification", "message": "Claude needs your permission"}
    assert events.note_for(asks, settings)["kind"] == "needs"


def test_hook_leaves_notes_only_when_useful(tmp_path, monkeypatch):
    looking = [False]
    monkeypatch.setattr(events, "looking", lambda: looking[0])
    monkeypatch.delenv("CLAUDE_CODE_ENTRYPOINT", raising=False)

    def fire(raw=None):
        raw = raw or json.dumps(stop_event(tmp_path, 3)).encode()
        monkeypatch.setattr(events.sys, "stdin", type("In", (), {"buffer": io.BytesIO(raw)}))
        events.main()
        return len(events.collect())

    assert fire() == 0  # not running
    events.PID.parent.mkdir(exist_ok=True)
    events.PID.touch()
    assert fire() == 1
    assert fire(b"garbage") == 0  # and no crash
    looking[0] = True
    assert fire() == 0
    store.save(look=False)
    assert fire() == 1  # told not to check
    looking[0] = False
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "sdk-cli")
    assert fire() == 0
    events.leave({"kind": "done", "cwd": "", "at": 0})
    assert events.collect() == [] and not list(events.NOTES.iterdir())  # too old to matter


@pytest.mark.parametrize("message, spoken", [
    ("**Fixed.** See [the log](x.md).", "Fixed."),
    ("## Result\n\n| a | b |\n\n```py\nx = 1\n```\nAll tests pass now. More.", "All tests pass now."),
    ("Here's what changed:\n- a", "Here's what changed."),
    ("", ""), ("word " * 60, ""),
])
def test_headline(message, spoken):
    assert speech.headline(message) == spoken


def test_titles_and_name_take_turns(sandbox):
    cli.cmd_callme(["boss", "chief", "sir"])
    cli.cmd_name(["Siobhan", "shi-VAWN"])
    s = store.load()
    assert (s["name"], s["pronounce"]) == ("Siobhan", {"Siobhan": "shi-VAWN"})
    called = [speech.address(s) for _ in range(60)]
    assert set(called) == {"boss", "chief", "sir", "Siobhan"} and all(a != b for a, b in zip(called, called[1:]))
    cli.cmd_name(["off"])
    assert store.load()["name"] == ""


def test_send_and_run(tmp_path, monkeypatch, capfd):
    on = [False]
    monkeypatch.setattr(watcher, "running", lambda: on[0])
    monkeypatch.chdir(tmp_path)

    def run(*args):
        with pytest.raises(SystemExit) as end:
            cli.cmd_run(list(args))
        return end.value.code, [spoken(n) for n in events.collect()]

    project = speech.project_name(str(tmp_path))
    cli.cmd_send(["hi"])
    assert events.collect() == []
    assert run(sys.executable, "-c", "print('out')") == (0, [])
    assert "out" in capfd.readouterr().out
    on[0] = True
    cli.cmd_send(["Backup finished"])
    cli.cmd_send(["Tea, {you}."])
    first, second = events.collect()
    assert first["key"] != second["key"]
    assert [spoken(n) for n in (first, second)] == ["Boss, Backup finished", "Tea, boss."]
    assert run("cmd", "/c", "exit 3") == (3, [f"Boss, cmd /c exit failed, in {project}."])
    assert run("echo test && echo two") == (0, [f"Boss, echo test and the rest passed, in {project}."])
    with pytest.raises(store.UserError):
        cli.cmd_run(["no-such-program"])


@pytest.mark.parametrize("sound, yes", [("shi-VAWN", True), ("/ʃɪˈvɔːn/", True), ("WIN", True), ("Shivawn", False), ("koo ber netties", False)])
def test_is_phonetic(sound, yes):
    assert speech.is_phonetic(sound) == yes


def test_project_names(tmp_path, monkeypatch):
    app = tmp_path / "my-app"
    (app / "src").mkdir(parents=True)
    monkeypatch.chdir(app)
    assert speech.project_name(str(app)) == "my app"
    cli.cmd_project(["The", "Shop"])
    assert speech.project_name(str(app)) == speech.project_name(str(app / "src")) == speech.project_name(str(app).upper()) == "The Shop"
    assert speech.project_name(str(tmp_path / "other")) == "other"
    cli.cmd_project(["off"])
    assert speech.project_name(str(app)) == "my app"


def test_every_command_has_help(monkeypatch, capsys):
    from shoulder_tap.helptext import PAGES
    assert set(PAGES) == set(cli.COMMANDS) | {"use"}

    def tap(*args):
        monkeypatch.setattr(sys, "argv", ["tap", *args])
        try:
            cli.main()
        except SystemExit:
            pass
        return capsys.readouterr().out

    monkeypatch.setattr(cli.ui.console, "_file", None)
    for name in cli.COMMANDS:
        assert PAGES[name][0][:20] in tap(name, "--help") and PAGES[name][0][:20] in tap("help", name)
    assert store.load() == store.DEFAULTS  # asking for help changes nothing
    assert all("Everyday" in tap(*a) for a in (["--help"], ["-h"], ["help"]))
    assert "take turns" in tap("puck", "--help")
    assert "tap speed" in tap("sped")
    ran = []
    monkeypatch.setitem(cli.COMMANDS, "run", ran.append)
    tap("run", "npm", "--help")
    assert ran == [["npm", "--help"]]


def test_quiet_times():
    at = lambda h, m=0: datetime(2026, 5, 1, h, m)
    night = store.DEFAULTS | {"quiet": manners.parse_hours("11pm-8am")}
    assert night["quiet"] == ["23:00", "08:00"] == manners.parse_hours("23 to 8:00")
    assert [bool(manners.quiet_reason(night, at(h))) for h in (22, 23, 3, 8)] == [False, True, True, False]
    day = store.DEFAULTS | {"quiet": manners.parse_hours("9:30-12am")}
    assert day["quiet"] == ["09:30", "00:00"] and manners.quiet_reason(day, at(23, 59)) and not manners.quiet_reason(day, at(0))
    muted = store.DEFAULTS | {"mute_until": at(12).timestamp()}
    assert manners.quiet_reason(muted, at(11, 59)) == "muted" and not manners.quiet_reason(muted, at(12))
    assert not manners.quiet_reason(store.DEFAULTS, at(3))  # off unless asked for
    assert [manners.parse_duration(t) for t in ("1h", "30m", "1h30m", "45", "2 hours")] == [3600, 1800, 5400, 2700, 7200]
    for bad in ("", "soon", "0m", "999h"):
        with pytest.raises(store.UserError):
            manners.parse_duration(bad)
    for bad in ("11pm", "25-8", "8-8", "13pm-8am", "a-b"):
        with pytest.raises(store.UserError):
            manners.parse_hours(bad)


def test_hotkeys():
    assert manners.parse_hotkey("Ctrl+Alt+S") == (3, 0x53) and manners.parse_hotkey("pause") == (0, 0x13) and manners.parse_hotkey("f9") == (0, 0x78)
    for bad in ("s", "shift+s", "ctrl", "ctrl+banana", "hyper+s", ""):
        with pytest.raises(store.UserError):
            manners.parse_hotkey(bad)


def test_taken_hotkey_is_swapped(monkeypatch):
    monkeypatch.setattr(manners, "hotkey_free", lambda k: k != "ctrl+alt+x")
    assert manners.free_hotkey("pause") == "pause" and manners.free_hotkey("ctrl+alt+x") == "ctrl+alt+h"
    with pytest.raises(store.UserError):
        cli.cmd_hotkey(["ctrl+alt+x"])


def test_choosing_the_again_key(monkeypatch):
    monkeypatch.setattr(manners, "hotkey_free", lambda k: k == "ctrl+alt+r")
    monkeypatch.setattr(watcher, "running", lambda: False)
    assert store.load()["again_key"] == ""  # it takes a key all the time, so only if you ask
    cli.cmd_hotkey(["again", "Ctrl", "+", "Alt", "+", "R"])
    assert store.load()["again_key"] == "ctrl+alt+r" and store.load()["hotkey"] == "ctrl+alt+x"
    for bad in (["alt+ctrl+r"], ["again", "alt+ctrl+x"], ["again", "ctrl+alt+j"], ["again", "r"], ["again"]):  # the same key twice, taken, not a combination, nothing
        with pytest.raises(store.UserError):
            cli.cmd_hotkey(bad)
    monkeypatch.setattr(manners, "hotkey_free", lambda k: False)
    monkeypatch.setattr(watcher, "running", lambda: True)
    cli.cmd_hotkey(["again", "ctrl+alt+r"])  # taken, but by us
    cli.cmd_hotkey(["again", "off"])
    assert store.load()["again_key"] == "" and store.load()["hotkey"] == "ctrl+alt+x"


def wait_for(what):
    end = time.monotonic() + 5
    while not what() and time.monotonic() < end:
        time.sleep(0.01)
    return what()


def test_the_again_key_is_held_and_let_go(monkeypatch):
    calls, taken, presses = [], [True], []

    class User:
        def RegisterHotKey(self, window, number, modifiers, key):
            calls.append(("take", key))
            return not (taken and taken.pop())

        def UnregisterHotKey(self, window, number):
            calls.append(("let go",))

        def PeekMessageW(self, *_):
            return bool(presses and presses.pop())

    monkeypatch.setattr(manners, "_user32", User)
    monkeypatch.setattr(manners.AgainKey, "RETRY", 0.01)
    again = manners.AgainKey()
    again.use("")
    again.use("banana")  # typed by hand into the settings file
    assert not calls
    again.use("ctrl+alt+r")
    again.use("ctrl+alt+r")
    assert wait_for(lambda: len(calls) == 2) and calls == [("take", 0x52)] * 2  # another app had it, then didn't
    assert not again.pressed.is_set()
    presses.append(True)
    assert again.pressed.wait(5)
    again.use("")
    assert wait_for(lambda: calls[-1] == ("let go",))


def watch_until_interrupted(monkeypatch, tmp_path, speak, recaps=()):
    """Run the real loop, with a pretend voice, until speak raises KeyboardInterrupt."""
    for name in ("LOCK", "LOG", "PID"):
        monkeypatch.setattr(watcher, name, tmp_path / "data" / name.lower())
    monkeypatch.setattr(watcher, "DATA", tmp_path / "data")
    monkeypatch.setattr(watcher, "speak", speak)
    monkeypatch.setattr(watcher, "synthesize", lambda *_: None)
    monkeypatch.setattr(watcher, "prepare_one", lambda *_: None)
    monkeypatch.setattr(watcher, "_full_speed", lambda: None)
    monkeypatch.setattr(watcher, "Interruptible", lambda key: manners.Interruptible(""))
    monkeypatch.setattr(watcher, "POLL_SECONDS", 0.01)
    waiting = list(recaps)
    monkeypatch.setattr(watcher, "Tail", lambda: type("T", (), {"root": "", "folders": [], "poll": lambda self: waiting.pop(0) if waiting else []})())
    handlers = list(watcher.log.handlers)
    try:
        with pytest.raises(KeyboardInterrupt):
            watcher.watch()
    finally:
        for handler in set(watcher.log.handlers) - set(handlers):
            watcher.log.removeHandler(handler)
            handler.close()


def test_a_muted_project_is_skipped(monkeypatch, tmp_path):
    said, muted, other = [], str(tmp_path / "noisy"), str(tmp_path / "shop")
    store.save(muted_here={store.os.path.normcase(muted): manners.FOREVER})

    def speak(text, *_):
        said.append(text)
        if len(said) == 2:
            events.leave({"kind": "again", "at": time.time()})
        elif len(said) == 3:
            raise KeyboardInterrupt

    watch_until_interrupted(monkeypatch, tmp_path, speak, [
        [("Typed.", muted, True, "")], [("Heard.", other, False, ""), ("Unheard.", muted, False, "")]])
    assert "Typed." in said[0] and "Heard." in said[1] and said[2] == said[1]


def test_the_again_key_repeats_once(monkeypatch, tmp_path, sandbox):
    keys, said = [], sandbox

    class Key(manners.AgainKey):
        def __init__(self):
            super().__init__()
            keys.append(self)

        def use(self, key):
            self.key = key

    def speak(text, *_):
        said.append(text)
        if len(said) == 1:
            store.save(mute_until=manners.FOREVER)  # you asked for it, so a mute doesn't matter
            keys[0].pressed.set()
        elif len(said) == 2:
            keys[0].pressed.set()  # pressed again before the voice started
            events.leave({"kind": "message", "message": "Second", "at": time.time()})
            store.save(mute_until=0)
        else:
            raise KeyboardInterrupt

    monkeypatch.setattr(manners, "AgainKey", Key)
    collect = iter([[], [{"kind": "message", "message": "First", "cwd": "", "at": 0}]])
    real = events.collect
    monkeypatch.setattr(events, "collect", lambda: next(collect, None) or real())
    watch_until_interrupted(monkeypatch, tmp_path, speak)
    assert "First" in said[0] and said[1] == said[0] and "Second" in said[2]


def test_common_lines_are_prepared_once(monkeypatch):
    made = []
    monkeypatch.setattr(speech, "synthesize", lambda text, voice, settings: made.append(text) or b"clip")
    monkeypatch.setattr(speech, "_prepared", {})
    s = store.DEFAULTS | {"call_me": ["boss", "sir"]}
    lines = speech.common_lines(["needs"], ["C:\\x\\my-app"], s)
    for _ in range(4):
        speech.prepare_one(lines, s)
    assert made == ["Boss, Claude needs you in my app.", "Sir, Claude needs you in my app."]
    speech.prepare_one([], s)
    assert speech._prepared == {}


def test_ready_made_styles_are_sound():
    for name, style in styles.STYLES.items():
        assert styles._checked(style, name) == styles.find(name)[1]
        assert set(re.findall(r"{(.*?)}", json.dumps([style["greetings"], style["lines"]]).replace('{"', ""))) <= {"you", "project"}


def test_style_can_be_undone_and_shared(tmp_path, monkeypatch, sandbox):
    monkeypatch.chdir(tmp_path)
    store.save(greetings=["Hi Nguyen, boss. {project}.", "Boss, news on The Shop."], name="Nguyen", projects={"x": "The Shop"}, voice="am_puck")
    before = store.load()
    cli.cmd_style(["butler"])
    cli.cmd_style(["buddy"])
    s = store.load()
    assert (s["style"], s["voice"], s["name"]) == ("buddy", "am_puck", "Nguyen") and s["greetings"] != before["greetings"]
    cli.cmd_style(["undo"])
    assert store.load() == before
    cli.cmd_style(["save", "mine"])
    shared = (tmp_path / "mine.json").read_text()
    assert json.loads(shared)["greetings"] == ["Hi {you}, {you}. {project}.", "{you}, news on {project}."]
    cli.cmd_style(["mine.json"])
    assert store.load()["style"] == "mine"
    with pytest.raises(store.UserError):  # never overwrites
        cli.cmd_style(["save", "mine"])
    for bad in ('{"voice": "nobody"}', '{"speed": 99}', '{"greetings": "hi"}', '{"lines": {}}', "[]", "nope", '{"hooks": 1}'):
        (tmp_path / "bad.json").write_text(bad)
        with pytest.raises(store.UserError):
            cli.cmd_style(["bad.json"])


def test_voice_for_a_folder(tmp_path, monkeypatch):
    (tmp_path / "app/src").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "app")
    cli.cmd_here(["emma"])
    s = store.load()
    assert store.voices_of(s, str(tmp_path / "app/src")) == ["bf_emma"] and store.voices_of(s, str(tmp_path)) == store.voices_of(s) == ["af_heart"]
    assert {v for _, v in speech.common_lines(["done"], [str(tmp_path / "app")], s)} == {"bf_emma"}
    cli.cmd_here(["off"])
    assert store.load()["voices_here"] == {}


def test_muting_one_project(tmp_path, monkeypatch, capsys):
    app = tmp_path / "App"
    (app / "src").mkdir(parents=True)
    (app / ".git").mkdir()
    quiet = lambda path, now=None: bool(manners.mutes(store.load(), str(path), now))
    monkeypatch.chdir(app)
    cli.cmd_mute(["here"])
    assert quiet(app) and quiet(app / "src") and quiet(str(app).upper()) and quiet(str(app) + "\\")
    assert not quiet(tmp_path) and not quiet(tmp_path / "app2") and not quiet("")
    assert not manners.quiet_reason(store.load())  # everything else carries on
    monkeypatch.chdir(app / "src")
    cli.cmd_mute(["here", "1h"])
    assert "src is muted" in capsys.readouterr().out  # not the whole project
    assert quiet(app / "src", time.time() + 7200)  # the hour is over, but the project's own mute isn't
    capsys.readouterr()
    cli.cmd_unmute([])
    assert quiet(app) and "Still muted" in capsys.readouterr().out
    cli.cmd_unmute(["here"])  # from a folder inside it
    assert "App" in capsys.readouterr().out
    assert store.load()["muted_here"] == {}
    cli.cmd_mute(["here", "30m"])
    assert quiet(app / "src") and not quiet(app / "src", time.time() + 1801) and not quiet(app)
    cli.cmd_mute(["here", "off"])
    assert not quiet(app / "src")
    for bad in (cli.cmd_mute, ["here", "banana"]), (cli.cmd_unmute, ["banana"]):
        with pytest.raises(store.UserError):
            bad[0](bad[1])


def test_detail():
    assert speech.shorten("recap", "Hi boss.", "It works. Next, ship it.") == "Hi boss. It works."
    assert speech.shorten("done", "Boss, done.", "The tests pass.") == "Boss, done."
    cli.cmd_detail(["short"])
    assert store.load()["detail"] == "short"
    off = store.load() | {"chime_on": False}
    assert len({chimes.alone(k, off) for k in ("needs", "done", "recap")}) == 3  # the sound is all there is here


def test_subfolders_are_called_after_their_project(tmp_path):
    for project in ("shop-api", "blog"):
        (tmp_path / project / "src/lib").mkdir(parents=True)
        (tmp_path / project / ".git").mkdir()
    name = lambda *parts: speech.project_name(str(tmp_path.joinpath(*parts)))
    assert name("shop-api", "src", "lib") == name("shop-api") == "shop api"
    assert name("blog", "src") == "blog"
    assert name("blog", ".claude", "worktrees", "fix-login") == "blog"
    assert name("loose", "notes") == "notes"  # no .git anywhere: the folder itself


def test_menu(monkeypatch, sandbox):
    from shoulder_tap import menu
    labels = [r[0] if r else None for r in menu.rows(store.load())]
    go = lambda label: labels.index(label)
    answers = iter([go("Style"), "butler", go("Speed"), "1.3", go("Tells you about"), ["needs"], go("Quiet hours"), "nonsense",
                    go("Quiet hours"), "11pm-8am", go("Finished means"), 10, go("During calls"), "quiet", go("Calls you"), "chief, big cheese", "leave"])
    monkeypatch.setattr(menu, "ask", lambda *a, **k: next(answers))
    menu.run()
    s = store.load()
    assert (s["style"], s["speed"], s["recaps"], s["done_after"], s["calls"]) == ("butler", 1.3, False, 10, True)
    assert s["quiet"] == ["23:00", "08:00"] and s["call_me"] == ["chief", "big cheese"] and hooks.enabled("needs")
    menu.rows(s)


def test_update(monkeypatch):
    from shoulder_tap import update
    assert update.newer("1.10.0", "1.9.3") and not update.newer("1.1.0", "1.1.0")
    text = update.script("C:\\it's\\uv.exe", update.ZIP, True, 42)
    assert "'C:\\it''s\\uv.exe'" in text and text.index("Wait-Process -Id 42") < text.index("tool install") < text.index("tap.exe")
    assert "tap.exe" not in update.script("uv", update.ZIP, False, 42)


def test_messages_sent_in_the_same_instant_all_arrive(monkeypatch):
    monkeypatch.setattr(watcher, "running", lambda: True)
    monkeypatch.setattr(events.time, "time_ns", lambda: 1)
    for n in range(12):
        cli.deliver(f"message {n}")
    notes = events.collect()
    assert [n["message"] for n in notes] == [f"message {n}" for n in range(12)] and len({n["key"] for n in notes}) == 12


def test_name_only_toggle(sandbox):
    with pytest.raises(store.UserError):
        cli.cmd_name(["only"])  # no name yet
    cli.cmd_callme(["boss", "chief"])
    cli.cmd_name(["Siobhan"])
    cli.cmd_name(["only"])
    assert store.names_of(store.load()) == ["Siobhan"] and {speech.address(store.load()) for _ in range(9)} == {"Siobhan"}
    cli.cmd_name(["mix"])
    assert store.names_of(store.load()) == ["boss", "chief", "Siobhan"]
    cli.cmd_name(["only"])
    cli.cmd_callme(["sir"])  # asking for a title turns titles back on
    assert store.names_of(store.load()) == ["sir", "Siobhan"]
    cli.cmd_name(["only"])
    cli.cmd_name(["off"])
    assert store.names_of(store.load()) == ["sir"]


def test_chime_choices():
    seconds = lambda c: len(speech.read_wav(io.BytesIO(c))[0]) / 24000
    s = store.load()
    for name in chimes.SOUNDS:
        clips = [chimes.clip(name, k, s) for k in ("needs", "done", "recap")]
        assert clips[0] != clips[1] and all(0.2 < seconds(c) < 1.1 for c in clips), name
    cli.cmd_chime(["glow"])
    cli.cmd_chime(["finished", "bell"])
    cli.cmd_chime(["recaps", "off"])
    s = store.load()
    assert [chimes.chosen(s, k) for k in chimes.KINDS] == ["glow", "bell", "off", "glow"]
    assert chimes.before("recap", s) is None and chimes.before("needs", s)
    cli.cmd_chime(["off"])
    assert chimes.before("needs", store.load()) is None
    cli.cmd_chime(["on"])
    assert chimes.chosen(store.load(), "done") == "bell"  # off keeps your choices
    before = chimes.before("needs", store.load())
    cli.cmd_chime(["volume", "50"])
    peak = lambda c: abs(speech.read_wav(io.BytesIO(c))[0]).max()
    assert peak(chimes.before("needs", store.load())) == pytest.approx(peak(before) / 2, rel=0.01)
    for bad in (["gong"], ["needs"], ["glow", "bell"], ["volume", "5"], ["volume"], ["missing.wav"], ["test", "gong"]):
        with pytest.raises(store.UserError):
            cli.cmd_chime(bad)


@pytest.mark.parametrize("width, channels, rate", [(1, 1, 8000), (2, 2, 44100), (3, 2, 48000), (4, 1, 24000)])
def test_your_own_chime(tmp_path, width, channels, rate):
    import wave
    import numpy as np
    wavy = np.repeat(np.sin(np.arange(rate) * 2 * np.pi * 440 / rate) * 0.5, channels)
    raw = ((wavy + 1) * 127).astype(np.uint8).tobytes() if width == 1 else (wavy * 2**31).astype("<i4").view(np.uint8).reshape(-1, 4)[:, 4 - width:].tobytes()
    def write(path, sound):
        with wave.open(str(path), "wb") as f:
            f.setnchannels(channels), f.setsampwidth(width), f.setframerate(rate), f.writeframes(sound)
    f = tmp_path / "My Ding!.wav"
    write(f, raw)
    cli.cmd_chime(["needs", str(f)])
    f.unlink()  # it keeps its own copy
    s = store.load()
    assert chimes.chosen(s, "needs") == "my-my-ding"
    audio, _ = speech.read_wav(io.BytesIO(chimes.before("needs", s)))
    assert len(audio) == pytest.approx(24000, abs=5)
    assert np.abs(np.fft.rfft(audio)).argmax() == pytest.approx(440, abs=2)  # still the same note
    write(tmp_path / "long.wav", raw * 4)
    (tmp_path / "fake.wav").write_bytes(b"not a sound")
    for bad in ("long.wav", "fake.wav"):
        with pytest.raises(store.UserError):
            cli.cmd_chime([str(tmp_path / bad)])


def test_chime_and_voice_are_one_clip():
    import numpy as np
    a, b = speech.to_wav(np.full(2400, 0.5), 24000), speech.to_wav(np.full(4800, 0.25), 24000)
    audio, rate = speech.read_wav(io.BytesIO(speech.joined(a, b)))
    assert rate == 24000 and len(audio) == 2400 + 2400 + 4800 and audio[0] > 0.4 and audio[3000] == 0 and 0.2 < audio[-1] < 0.3


def test_bubble_text_and_place():
    assert bubble.written("Edited main dot py.") == "Edited main.py."
    assert len(bubble.written("word " * 100)) <= 221
    area = (0, 0, 1000, 800)
    spots = {p: bubble.place(p, (400, 100), area, 20) for p in bubble.PLACES}
    assert spots["bottom-right"] == (580, 680) and spots["top-left"] == (20, 20) and spots["top"] == (300, 20)
    assert len(set(spots.values())) == 6
    loud = bubble.levels(chimes.clip("wooden", "needs", store.load()))
    assert max(loud) == 1 and min(loud) >= 0


def test_bubble_setting(monkeypatch):
    opened = []
    monkeypatch.setattr(bubble.subprocess, "Popen", lambda *a, **k: opened.append(a) or (_ for _ in ()).throw(OSError("no window")))
    monkeypatch.setattr(bubble, "full_screen", lambda: False)
    with bubble.Bubble(store.load(), "blog", "Puck") as b:
        b.say("Off by default.")
    assert not opened
    cli.cmd_bubble(["top"])  # the window can't open, and that must not stop the voice
    assert opened and store.load()["bubble"] and store.load()["bubble_at"] == "top"
    opened.clear()
    monkeypatch.setattr(bubble, "full_screen", lambda: True)
    with bubble.Bubble(store.load(), "blog", "Puck") as b:
        b.say("Hidden during a game.")
    assert not opened
    cli.cmd_bubble(["off"])
    with pytest.raises(store.UserError):
        cli.cmd_bubble(["middle"])


LINE = "─" * 60


@pytest.mark.parametrize("rows, cursor, seen", [
    (["❯ old message", LINE, '❯\xa0Try "fix lint errors"          =(✻ ω ✻)=', LINE, "  auto mode"], (2, 2), ("box", 'Try "fix lint errors"', True)),
    ([LINE, "❯\xa0add dark mode, then run all        \\\\_//", "  of the tests                       =(✻ ω ✻)=", LINE], (14, 2), ("box", "add dark mode, then run all of the tests", False)),
    ([LINE, "❯\xa0                    =(✻ ω ✻)=", LINE], (2, 1), ("box", "", True)),
    ([LINE, " Do you want to create a.txt?", " ❯ 1. Yes", "   2. No"], (1, 2), ("question", "", False)),
    ([LINE, "❯\xa0", LINE, "a menu"], (0, 3), ("unknown", "", False)),
    (["PS C:\\> "], (8, 0), ("unknown", "", False)),
    ([LINE, ">\xa0                    =(✻ ω ✻)=", LINE + "   (_)", "  auto mode"], (2, 1), ("box", "", True)),
    ([LINE, ">\xa0half a tho", LINE], (12, 1), ("box", "half a tho", False)),
    ([LINE, " Do you want to create a.txt?", " > 1. Yes", "   2. No"], (1, 2), ("question", "", False)),
    ([">", "> quoted in an answer", "", LINE, ">\xa0hi", LINE], (4, 4), ("box", "hi", False)),
])
def test_understand_the_screen(rows, cursor, seen):
    assert talk.understand(rows, cursor) == seen


class FakeSession:
    """A message box that hears one word for every few Space repeats."""

    def __init__(self, words="run the tests", text="", at_start=True, suggestion="fix the login", dictation=True):
        self.heard, self.text, self.home, self.suggestion, self.dictation = words.split(), text, at_start, suggestion, dictation
        self.sent, self.spaces, self.down, self.kind = [], 0, False, "box"

    def look(self):
        if self.kind != "box":
            return self.kind, "", False
        return "box", self.text.strip() or ("" if self.text else self.suggestion), self.home or not self.text

    def press(self, vk, char, times=1):
        if vk == 8:
            self.text = self.text[1:] if self.home and self.text[:1] == "x" else self.text[:-times] if not self.home else self.text
        elif vk == 13:
            self.sent.append(self.text)
            self.text = ""
        else:
            self.text, self.home = (char + self.text, True) if self.home and self.text else (char, False)

    def space(self, down):
        self.down = down
        if down:
            self.spaces += 1
            if not self.dictation:
                self.text, self.home = self.text + " ", False
            elif self.spaces % 10 == 0 and self.heard:
                self.text, self.home = (self.text + " " + self.heard.pop(0)).strip(), False


def reply(session, holds, seconds=25, during=None):
    """Run a reply, holding the key during each (from, to)."""
    now = [0.0]
    held = lambda: any(a <= now[0] < b for a, b in holds)
    r = talk.Reply(session, held, "rightctrl", clock=lambda: now[0], wait=lambda s: now.__setitem__(0, now[0] + s))
    views = []
    while now[0] < seconds and (view := r.step()) is not None:
        views.append(view)
        if during:
            during(now[0], r)
        now[0] += 0.03
    assert not session.down and not talk.talking()  # never left recording
    return views


def test_reply_is_sent_once_after_a_moment():
    s = FakeSession()
    views = reply(s, [(1, 4)])
    assert s.sent == ["run the tests"] and views[0]["hint"] == "Hold Right Ctrl to reply" and views[-1]["text"] == "Sent"
    s = FakeSession()
    reply(s, [(1, 1.2)])  # just a tap
    assert s.sent == [] and s.spaces == 0
    s = FakeSession()
    reply(s, [(16, 20)])  # too late
    assert s.spaces == 0


def test_reply_can_be_cancelled():
    s = FakeSession()
    views = reply(s, [(1, 4), (5, 5.5)])
    assert s.sent == [] and s.text == "" and views[-1]["text"].startswith("Cancelled")


@pytest.mark.parametrize("session, says", [
    (FakeSession(text="please do not del", at_start=False), "already something"),
    (FakeSession(text="please do not del", at_start=True), "already something"),
])
def test_reply_leaves_your_own_text_alone(session, says):
    views = reply(session, [(1, 4)])
    assert says in views[-1]["text"] and session.text == "please do not del" and not session.sent and not session.spaces


def test_reply_never_answers_a_question():
    s = FakeSession()
    s.kind = "question"
    assert "question" in reply(s, [(1, 4)])[-1]["text"] and not s.sent and not s.spaces
    s = FakeSession()  # one appears while you're talking
    def ask(now, r):
        s.kind = "question" if now > 2.5 else "box"
    assert "Nothing was sent" in reply(s, [(1, 4)], during=ask)[-1]["text"] and not s.sent
    s = FakeSession()  # or just before it's sent
    def ask(now, r):
        s.kind = "question" if now > 5 else "box"
    reply(s, [(1, 4)], during=ask)
    assert not s.sent


def test_reply_when_dictation_is_off_or_silent():
    s = FakeSession(dictation=False)
    assert "/voice hold" in reply(s, [(1, 6)])[-1]["text"] and s.text.strip() == "" and not s.sent
    s = FakeSession(words="")
    assert "didn't catch" in reply(s, [(1, 4)])[-1]["text"] and not s.sent


def test_talk_settings(tmp_path, monkeypatch, capsys):
    (tmp_path / "claude").mkdir(exist_ok=True)
    with pytest.raises(store.UserError, match="/voice hold"):
        cli.cmd_talk(["on", "--yes"])
    settings = tmp_path / "claude/settings.json"
    settings.write_text('{"voice": {"enabled": true, "mode": "hold"}}')
    with pytest.raises(store.UserError, match="--yes"):
        cli.cmd_talk(["on"])  # it explains first
    assert not store.load()["talk"] and "sent to Anthropic" in " ".join(capsys.readouterr().out.replace("│", " ").split())
    cli.cmd_talk(["on", "--yes"])
    assert store.load()["talk"] and store.load()["bubble"]
    cli.cmd_talk(["key", "Right Ctrl+Right-Alt"])
    assert store.load()["talk_key"] == "rightctrl+rightalt"
    for bad in ("space", "a", "enter", "leftctrl", "leftctrl+c", "mouse1", ""):
        with pytest.raises(store.UserError):
            cli.cmd_talk(["key", bad])
    cli.cmd_bubble(["off"])
    assert not store.load()["talk"]
    settings.write_text('{"voice": {"enabled": true, "mode": "tap"}}')
    assert talk.problem()
    settings.write_text('{"voiceEnabled": true}')
    assert talk.problem() is None


def test_find_the_session(tmp_path):
    folder = tmp_path / "claude/sessions"
    folder.mkdir(parents=True)
    (folder / "12.json").write_text('{"pid": 12, "sessionId": "abc"}')
    (folder / "13.json").write_text("half a fi")
    assert talk.session_pid("abc") == 12 and talk.session_pid("nope") == 0


def test_nothing_speaks_over_you():
    assert not watcher.should_hold(store.load())
    talk.TALKING.parent.mkdir(parents=True, exist_ok=True)
    talk.TALKING.touch()
    assert watcher.should_hold(store.load())


def test_bubble_looks():
    cli.cmd_bubble(["Top-Right", "large", "light"])
    cli.cmd_bubble(["color", "teal"])
    s = store.load()
    assert (s["bubble"], s["bubble_at"], s["bubble_size"], s["bubble_theme"], s["bubble_color"]) == (True, "top-right", "large", "light", "teal")
    assert bubble.appearance(s) == (1.3, *bubble.THEMES["light"], bubble.COLORS["teal"][1])
    cli.cmd_bubble(["colour", "#3366FF"])
    assert bubble.appearance(store.load())[-1] == "#3366ff"
    assert bubble.appearance(store.load() | {"bubble_theme": "auto"})[1] in ("#1f2226", "#fbfaf7")
    before = store.load()
    for bad in (["huge"], ["color", "red; rm"], ["color"], ["top", "huge"]):
        with pytest.raises(store.UserError):
            cli.cmd_bubble(bad)
    assert store.load() == before

    contrast = bubble.contrast
    for i, (panel, ink, dim) in enumerate(bubble.THEMES.values()):
        assert all(contrast(panel, c) >= 4.5 for c in (ink, dim, *(pair[i] for pair in bubble.COLORS.values())))  # easy to read


def test_project_name_and_sound_together(tmp_path, monkeypatch, sandbox):
    monkeypatch.chdir(tmp_path)
    cli.cmd_project(["Drowsea", "DROW-zee"])
    assert store.load()["pronounce"] == {"Drowsea": "DROW-zee"} and speech.project_name(str(tmp_path)) == "Drowsea"
    cli.cmd_project(["Nginx Proxy", "EN-jin-ex PROK-see"])
    assert store.load()["pronounce"]["Nginx Proxy"] == "EN-jin-ex PROK-see" and store.load()["pronounce"]["Drowsea"]
    cli.cmd_project(["Pizza", "Tracker"])  # a name without quotes still works
    assert speech.project_name(str(tmp_path)) == "Pizza Tracker" and "Pizza" not in store.load()["pronounce"]
    cli.cmd_project(["My", "API"])
    assert speech.project_name(str(tmp_path)) == "My API"
    with pytest.raises(store.UserError):
        cli.cmd_project([" "])


def test_catching_up_after_full_screen():
    missed = bubble.Missed()
    assert not missed.due(False, 100)
    missed.add("blog", "Boss, Claude needs you in blog.", 1)
    missed.add("shop", "Boss, Claude has finished in shop.", 2)
    missed.add("blog", "Boss, Claude has finished in blog.", 3)  # replaces the older one
    assert not missed.due(True, 100) and not missed.due(False, 101)
    assert not missed.due(True, 102) and not missed.due(False, 103)  # only a loading screen: start counting again
    assert not missed.due(False, 104) and missed.due(False, 105)
    assert missed.take() == "Boss, Claude has finished in shop.\nBoss, Claude has finished in blog." and missed.pid == 3
    assert not missed.due(False, 200)
    for i in range(5):
        missed.add(i, f"Message {i}. " + "Quite long. " * 20, 0)
    text = missed.take()
    assert text.endswith("And 2 more") and "Message 1" not in text and "Message 4" in text
    assert bubble.written(text) == text  # it fits


def test_catch_up_setting(sandbox):
    store.save(bubble_catch_up=True)  # left over from 1.5.0 and before, when it was on by default
    assert not store.load()["after_full_screen"]
    cli.cmd_bubble(["catchup", "off"])
    assert not store.load()["after_full_screen"] and not store.load()["bubble"]
    cli.cmd_bubble(["catchup", "on"])
    assert store.load()["after_full_screen"]
    with pytest.raises(store.UserError):
        cli.cmd_bubble(["catchup"])


def test_tour(sandbox, monkeypatch, capsys):
    import contextlib
    shown = []

    class Window(contextlib.nullcontext):
        def __init__(self, settings, *_):
            super().__init__(self)
            shown.append(settings["bubble"])
        say = None

    class Pressed(contextlib.nullcontext):
        def __init__(self, key):
            super().__init__(self)
        is_set = lambda self: next(presses)

    answers, presses = iter([True, False, True, True, ""]), iter([False, True])  # again, enough, keep the bubble, retry the key, Enter
    monkeypatch.setattr(tour, "ask", lambda *a, **k: next(answers))
    monkeypatch.setattr(tour, "Bubble", Window)
    monkeypatch.setattr(manners, "Interruptible", Pressed)
    tour.run()
    assert shown == [False, False, True] and store.load()["bubble"]
    assert "needs you" in sandbox[0][1] and "finished" in sandbox[2][1] and sandbox[3][1] == sandbox[4][1] == tour.LONG
    assert next(answers, "none left") == "none left"

    def leave(*a, **k):
        raise wizard.Cancelled
    monkeypatch.setattr(tour, "ask", leave)
    with pytest.raises(store.UserError, match="Tour stopped"):
        tour.run()
    monkeypatch.setattr(speech, "ready", lambda: True)
    monkeypatch.setattr(cli, "interactive", lambda: False)
    monkeypatch.setattr(cli.ui.console, "_file", None)
    cli.cmd_tour([])
    assert "/recap" in capsys.readouterr().out


def test_command_list_in_the_docs_is_current():
    import runpy
    from pathlib import Path
    docs = Path(__file__).parents[1] / "docs"
    assert (docs / "commands.md").read_text(encoding="utf-8") == runpy.run_path(str(docs / "commands.py"))["build"](), "run: uv run docs/commands.py"


def test_links_in_the_docs_work():
    from pathlib import Path
    root = Path(__file__).parents[1]
    slug = lambda heading: re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
    anchors = lambda path: {slug(h) for h in re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)}
    for page in [root / "README.md", *(root / "docs").glob("*.md")]:
        for link in re.findall(r"\]\(([^)\s]+)\)|(?:src)=\"([^\"]+)\"", page.read_text(encoding="utf-8")):
            target, _, anchor = (link[0] or link[1]).partition("#")
            if target.startswith("http"):
                continue
            path = (page.parent / target).resolve() if target else page
            assert path.exists() and (not anchor or anchor in anchors(path)), f"{page.name}: {target}#{anchor}"


def test_each_project_has_a_color(tmp_path, monkeypatch, capsys):
    names = [f"p{n}" for n in range(9)]
    for name in names:
        (tmp_path / name / "src").mkdir(parents=True)
        (tmp_path / name / ".git").mkdir()
    clock = iter(range(1, 1000))
    monkeypatch.setattr(bubble.time, "time", lambda: float(next(clock)))
    color = lambda name, remember=True: bubble.color_for(store.load(), str(tmp_path / name), remember)

    assert color("p0", False) == "coral" and not (store.DATA / "colors.json").exists()  # only looking
    assert [color(n) for n in names[:7]] == list(bubble.COLORS)  # your usual one first, then all the others
    assert color("p1/src") == color("P1", False) == "teal"  # anywhere inside it
    assert color(r"p1\.claude\worktrees\fix") == "teal"
    assert color("p0") == "coral"
    assert color("p7") == "blue" and color("p2") == "blue"  # none left: shares with the one quiet the longest
    assert bubble.color_for(store.load(), "") == "coral"

    store.save(bubble_color="teal")  # your usual one changes, and whoever had that color moves
    assert color("p0") == "teal" and color("p1") == "coral"
    store.save(bubble_color="#3366ff")
    assert color("p0") == "#3366ff" and color("p1") == "coral"
    store.save(bubble_color="coral", bubble_theme="#555555")  # some would vanish into the background
    ink = bubble.appearance(store.load())[2]
    picked = {color(n) for n in names} - {"coral"}
    assert 0 < len(picked) < 6 and all(bubble.appearance(store.load() | {"bubble_color": c})[4] != ink for c in picked)

    (store.DATA / "colors.json").write_text('{"half": ')
    store.save(bubble_theme="dark")
    assert color("p3") == "coral"  # a damaged file only means starting over
    assert color("p4") == "teal"

    monkeypatch.chdir(tmp_path / "p4" / "src")
    cli.cmd_bubble(["color", "gold"])
    assert "has its own color, teal" in capsys.readouterr().out
    cli.cmd_bubble(["color", "here", "pink"])
    assert color("p4") == "pink" and color("p3") == "gold" and color("p5") == "coral"
    cli.cmd_bubble(["color", "same"])
    assert {color(n) for n in names} == {"gold"}
    cli.cmd_bubble(["color", "here", "#3366FF"])
    assert color("p4") == "#3366ff" and color("p3") == "gold"  # one you chose still counts
    cli.cmd_bubble(["color", "here", "off"])
    cli.cmd_bubble(["color", "each"])
    assert color("p4") == "teal" and store.load()["colors_here"] == {}
    for bad in (["color", "here"], ["color", "here", "mauve"], ["color", "here", "teal", "now"], ["color", "same", "now"]):
        with pytest.raises(store.UserError):
            cli.cmd_bubble(bad)


def test_the_bubble_gets_the_projects_color(tmp_path, monkeypatch):
    store.save(bubble=True)
    shown, real = [], watcher.Bubble

    class Window(real):
        def __init__(self, look, *rest):
            super().__init__(look | {"bubble": False}, *rest)
            shown.append((rest[0], look["bubble_color"]))

    def speak(*_):
        if len(shown) == 4:
            raise KeyboardInterrupt

    monkeypatch.setattr(watcher, "Bubble", Window)
    first, second = str(tmp_path / "one"), str(tmp_path / "two")
    note = lambda folder: ("Hi.", folder, False, "")
    waiting = iter([[], [{"kind": "message", "message": "Hi", "cwd": str(tmp_path / "scripts"), "at": 0}]])
    monkeypatch.setattr(events, "collect", lambda: next(waiting, []))
    watch_until_interrupted(monkeypatch, tmp_path, speak, [[], [], [], [note(first)], [note(second)], [note(first)]])
    assert shown == [("scripts", "coral"), ("one", "coral"), ("two", "teal"), ("one", "coral")]


def test_bubble_background_and_animation():
    cli.cmd_bubble(["background", "#14213D"])
    cli.cmd_bubble(["wave", "small"])
    s = store.load()
    assert (s["bubble_theme"], s["bubble_motion"], s["bubble_size"]) == ("#14213d", "wave", "small")
    assert bubble.appearance(s)[1:3] == ("#14213d", "#ffffff") and bubble.appearance(s)[4] == bubble.COLORS["coral"][0]
    for bad in (["background"], ["background", "blue"], ["background", "#12"], ["spin"]):
        with pytest.raises(store.UserError):
            cli.cmd_bubble(bad)
    for panel in ("#000000", "#ffffff", "#808080", "#767676", "#ff0000", "#00ff00", "#ffd700", "#e07a5f", "#4fb3a5"):
        for color in (*bubble.COLORS, "#3366ff"):
            _, background, ink, dim, accent = bubble.appearance(s | {"bubble_theme": panel, "bubble_color": color})
            assert background == panel and min(bubble.contrast(panel, c) for c in (ink, dim)) >= 4.5 and bubble.contrast(panel, accent) >= 3
    cli.cmd_bubble(["background", "light"])
    assert bubble.appearance(store.load())[1:4] == bubble.THEMES["light"]


def test_customize_page_is_complete(tmp_path):
    from pathlib import Path
    page = (Path(__file__).parents[1] / "docs/customize.md").read_text(encoding="utf-8")
    assert set(re.findall(r"^\| `(\w+)` \|.*\|.*\|.*\|$", page.split("## Every setting")[1], re.M)) == set(store.DEFAULTS)
    assert all(f"`{name}`" in page for name in (*chimes.SOUNDS, *bubble.PLACES, *bubble.SIZES, *bubble.MOTIONS)) and all(c in page for c in bubble.COLORS)
    (tmp_path / "example.json").write_text(re.search(r"```json\n(.*?)```", page, re.S)[1], encoding="utf-8")
    assert set(styles.find(str(tmp_path / "example.json"))[1]) == set(styles.PARTS)
