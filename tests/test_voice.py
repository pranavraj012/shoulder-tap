import json, uuid
from datetime import datetime, timezone

import pytest

from voice_recaps import autostart, cli, speech, store, voices, watcher


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA", tmp_path / "data")
    monkeypatch.setattr(store, "CONFIG", tmp_path / "data/config.json")
    monkeypatch.setattr(autostart, "DATA", tmp_path / "data")
    monkeypatch.setattr(autostart, "SETTINGS", tmp_path / "claude/settings.json")
    said = []
    monkeypatch.setattr(speech, "speak", lambda text, voice=None, settings=None: said.append((voice, text)))
    return said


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
    assert list(tail.poll()) == []
    new = entry()
    with f.open("a") as h:
        h.write(new[:40])
    assert list(tail.poll()) == []
    with f.open("a") as h:
        h.write(new[40:])
    assert list(tail.poll()) == [("You did x.", "C:\\x\\my-app", False)]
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
    lines = [speech.script_for("Done.", "C:\\x\\my-app") for _ in range(20)]
    assert set(lines) == {"Boss, about my app. Done.", "Hi boss. My app. Done."}
    assert all(a != b for a, b in zip(lines, lines[1:]))
    store.save(greetings=[])
    assert speech.script_for("Done.", "C:\\x") == "Done."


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
    autostart.SETTINGS.parent.mkdir()
    autostart.SETTINGS.write_text(json.dumps(theirs))
    autostart.set_enabled(True)
    autostart.set_enabled(True)
    now = json.loads(autostart.SETTINGS.read_text())
    assert autostart.enabled() and len(now["hooks"]["SessionStart"]) == 2 and now["theme"] == "dark"
    autostart.set_enabled(False)
    assert json.loads(autostart.SETTINGS.read_text()) == theirs
    autostart.SETTINGS.write_text("{broken")
    with pytest.raises(store.UserError):
        autostart.set_enabled(True)
    assert autostart.SETTINGS.read_text() == "{broken"


def test_wizard(sandbox, monkeypatch):
    from voice_recaps import wizard
    answers = iter(["my name", "Nguyen", False, "Win", True, "af_bella", False, "am_puck", True, True, "bf_emma", True, 1.15, True, False, False])
    monkeypatch.setattr(wizard, "ask", lambda *a, **k: next(answers))
    monkeypatch.setattr(speech, "ready", lambda: True)
    wizard.run()
    s = store.load()
    assert (s["call_me"], s["pronounce"], s["voice"], s["speed"]) == (["Nguyen"], {"Nguyen": "Win"}, ["am_puck", "bf_emma"], 1.15)
    assert s["wait"] and not autostart.enabled()


def test_waits_until_you_are_back():
    inbox, away, here = watcher.Inbox(), watcher.AWAY_SECONDS + 1, 1
    assert inbox.due([("a", "app", False)], away, wait=False) == [("a", "app")]  # off: always right away
    assert inbox.due([("a", "app", False)], here, wait=True) == [("a", "app")]  # at the PC: right away
    assert inbox.due([("old", "app", False)], away, wait=True) == []
    assert inbox.due([("new", "app", False), ("b", "site", False)], away, wait=True) == []
    assert inbox.due([("asked", "docs", True)], away, wait=True) == [("asked", "docs")]  # typed: right away
    assert inbox.due([], here, wait=True) == [("new", "app"), ("b", "site")]  # back: latest per project
    assert inbox.due([], here, wait=True) == []
    inbox.due([("c", "app", False)], away, wait=True)
    assert inbox.due([], away, wait=False) == [("c", "app")]  # switched off while holding
