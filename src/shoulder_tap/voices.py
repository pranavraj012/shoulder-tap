"""The voices, with the quality grades published by Kokoro's authors."""
import difflib

from .helptext import PAGES
from .store import UserError

_GRADES = {
    "af": "heart A, bella A-, nicole B-, aoede C+, kore C+, sarah C+, alloy C, nova C, sky C-, jessica D, river D",
    "am": "fenrir C+, michael C+, puck C+, echo D, eric D, liam D, onyx D, santa D-, adam F+",
    "bf": "emma B-, isabella C, alice D, lily D",
    "bm": "fable C, george C, lewis D+, daniel D",
}
_ACCENT = {"a": "American", "b": "British"}
_GENDER = {"f": "female", "m": "male"}

# id -> (first name, accent, gender, grade)
VOICES = {
    f"{group}_{name}": (name.title(), _ACCENT[group[0]], _GENDER[group[1]], grade)
    for group, entries in _GRADES.items()
    for name, grade in (entry.split() for entry in entries.split(", "))
}
POCKET = {"eponine"}  # Kyutai Pocket TTS, an optional extra
VOICES["eponine"] = ("Eponine", "British", "female", "")

SUGGESTED = ["af_heart", "af_bella", "bf_emma", "am_michael", "am_puck", "am_fenrir", "bm_george"]


def name_of(voice):
    return VOICES[voice][0] if voice in VOICES else voice


def find(name):
    """Accept a first name or a full id: michael -> am_michael."""
    key = name.lower()
    for voice in VOICES:
        if key in (voice, voice.split("_")[-1]):
            return voice
    known = [v[0].lower() for v in VOICES.values()] + list(PAGES)
    close = difflib.get_close_matches(key, known, 1)
    if close:
        raise UserError(f'There is no voice or command called "{name}". Did you mean: tap {close[0]}')
    raise UserError(f'There is no voice or command called "{name}". Try: tap list, or tap help')
