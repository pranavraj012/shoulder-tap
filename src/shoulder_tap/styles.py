"""Ready-made personalities, and sharing your own as a small file."""
import json, re
from pathlib import Path

from .store import DEFAULTS, UserError
from .voices import VOICES

PARTS = ("voice", "speed", "greetings", "lines")

STYLES = {
    "secretary": {
        "about": "Polite and professional", "voice": "af_heart", "speed": 1.0,
        "greetings": DEFAULTS["greetings"], "lines": DEFAULTS["lines"],
    },
    "butler": {
        "about": "British, unhurried, impeccable", "voice": "bm_george", "speed": 0.95,
        "greetings": [
            "Pardon the intrusion, {you}. A word on {project}.",
            "If I may, {you}. The matter of {project}.",
            "Welcome back, {you}. I have kept an eye on {project}.",
            "Your report on {project}, {you}.",
            "Whenever it suits you, {you}. News of {project}.",
        ],
        "lines": {"needs": "Forgive me, {you}, but {project} requires your attention.", "done": "The work on {project} is complete, {you}."},
    },
    "buddy": {
        "about": "Relaxed and friendly", "voice": "am_puck", "speed": 1.05,
        "greetings": [
            "Hey {you}. Quick one about {project}.",
            "Hey, you're back. Here's {project}.",
            "Okay {you}, so, {project}.",
            "Got a sec, {you}? It's about {project}.",
            "Alright {you}. Let's catch you up on {project}.",
        ],
        "lines": {"needs": "Hey {you}, Claude's stuck on {project} and needs you.", "done": "Hey {you}, {project} is ready for you."},
    },
    "mission-control": {
        "about": "Calm and clipped, like a launch", "voice": "am_michael", "speed": 1.1,
        "greetings": [
            "{you}, this is control. Status on {project}.",
            "Control to {you}. Update on {project}.",
            "{you}, we have a report from {project}.",
        ],
        "lines": {"needs": "{you}, {project} is holding for your go.", "done": "{you}, {project} has landed."},
    },
    "newsreader": {
        "about": "Crisp, like the evening news", "voice": "bf_emma", "speed": 1.05,
        "greetings": [
            "Good to have you with us, {you}. Our top story, {project}.",
            "And now, {you}, the latest from {project}.",
            "This just in, {you}. News from {project}.",
        ],
        "lines": {"needs": "Breaking news, {you}. {project} is waiting for you.", "done": "This just in, {you}. Work on {project} has finished."},
    },
    "minimal": {
        "about": "No small talk. Keeps your voice and speed",
        "greetings": ["{project}."], "lines": {"needs": "{project} needs you.", "done": "{project} is finished."},
    },
}


def _checked(style, source):
    """Only the parts we know, and only if they make sense: this may be somebody else's file."""
    def text(value):
        return isinstance(value, str) and 0 < len(value.strip()) <= 300

    try:
        out = {}
        if "greetings" in style:
            assert isinstance(style["greetings"], list) and len(style["greetings"]) <= 100 and all(map(text, style["greetings"]))
            out["greetings"] = style["greetings"]
        if "lines" in style:
            assert all(text(style["lines"][k]) for k in DEFAULTS["lines"])
            out["lines"] = {k: style["lines"][k] for k in DEFAULTS["lines"]}
        if "voice" in style:
            voices = [style["voice"]] if isinstance(style["voice"], str) else style["voice"]
            assert voices and len(voices) <= 10 and all(v in VOICES for v in voices)
            out["voice"] = style["voice"]
        if "speed" in style:
            assert type(style["speed"]) in (int, float) and 0.5 <= style["speed"] <= 2
            out["speed"] = style["speed"]
        assert out
        return out
    except (AssertionError, KeyError, TypeError):
        raise UserError(f"{source} isn't a style file this version understands")


def find(name):
    """(name, settings) for a ready-made style or a style file."""
    key = name.lower().replace(" ", "-")
    if key in STYLES:
        return key, {k: v for k, v in STYLES[key].items() if k in PARTS}
    path = Path(name)
    if path.suffix.lower() != ".json" or not path.is_file():
        raise UserError(f'There is no style or file called "{name}". Ready-made: {", ".join(STYLES)}')
    try:
        if path.stat().st_size > 100_000:
            raise ValueError
        style = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise UserError(f"{path.name} can't be read")
    return path.stem, _checked(style, path.name)


def export(settings, path):
    """Save your style to share, with your name and titles turned back into {you}."""
    path = Path(path if str(path).lower().endswith(".json") else f"{path}.json")
    if path.exists():
        raise UserError(f"{path.name} already exists. Pick another name")
    personal = [w for w in [settings["name"], *settings["call_me"], *settings["pronounce"], *settings["projects"].values()] if w]
    projects = {p.lower() for p in settings["projects"].values()}

    def neutral(text):
        for word in sorted(personal, key=len, reverse=True):
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "{project}" if word.lower() in projects else "{you}", text, flags=re.I)
        return text

    style = {"voice": settings["voice"], "speed": settings["speed"],
             "greetings": list(dict.fromkeys(map(neutral, settings["greetings"]))),
             "lines": {k: neutral(v) for k, v in settings["lines"].items()}}
    path.write_text(json.dumps(style, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
