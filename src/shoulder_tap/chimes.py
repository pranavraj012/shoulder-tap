"""The short sound before it speaks."""
import re, wave
from pathlib import Path

from . import store
from .store import UserError

RATE = 24000
KINDS = {"needs": "Claude needs you", "done": "Claude finished", "recap": "Recaps", "message": "tap send and tap run"}
ALIASES = {"finished": "done", "recaps": "recap", "messages": "message", "send": "message", "run": "message"}
# name: (about, notes, seconds between notes, seconds each, fade in, fade out speed, overtones)
# The notes go up when Claude needs you, down when it has finished, and a single one covers the rest.
SOUNDS = {
    "wooden": ("Two quick taps, like a marimba", (392, 523.25), 0.13, 0.55, 0.006, 9, ((1, 1), (4, 0.08))),
    "glow": ("Two warm notes that fade in", (349.23, 440), 0.16, 0.8, 0.06, 5, ((1, 1), (2, 0.12))),
    "note": ("One short, low note", (392, 523.25), 0, 0.4, 0.012, 12, ((1, 1),)),
    "bell": ("Two bright bell notes", (659, 988), 0.16, 0.8, 0.008, 6, ((1, 1), (2, 0.3))),
    "harp": ("Three light plucks", (392, 493.88, 587.33), 0.09, 0.7, 0.004, 7, ((1, 1), (2, 0.35), (3, 0.12))),
    "knock": ("Two soft knocks", (165, 185), 0.17, 0.25, 0.003, 30, ((1, 1), (2.3, 0.35))),
}


def kind_of(kind):
    return kind if kind in KINDS else "message"


def chosen(settings, kind):
    """The sound picked for this kind of message, or "off"."""
    return (store.DEFAULTS["chime"] | settings["chime"])[kind_of(kind)]


def _own(name):
    return store.DATA / "sounds" / f"{name}.wav"


def _build(name, kind):
    import numpy as np
    _, notes, gap, seconds, attack, decay, overtones = SOUNDS[name]
    if name == "note":
        notes = notes[1:] if kind == "needs" else notes[:1]
    elif kind == "done":
        notes = notes[::-1]
    elif kind != "needs":
        notes = notes[:1]
    t = np.arange(int(RATE * seconds)) / RATE
    step, out = int(RATE * gap), np.zeros(int(RATE * gap) * (len(notes) - 1) + len(t))
    for i, hz in enumerate(notes):
        tone = sum(size * np.sin(2 * np.pi * hz * times * t) * np.exp(-t * decay * (1 + 0.5 * (times - 1))) for times, size in overtones)
        out[i * step:i * step + len(t)] += tone * np.minimum(t / attack, 1) * np.minimum((seconds - t) / 0.05, 1)
    return out


def clip(name, kind, settings):
    from .speech import read_wav, to_wav
    import numpy as np
    audio = _build(name, kind_of(kind)) if name in SOUNDS else read_wav(_own(name))[0]
    return to_wav(audio / max(np.abs(audio).max(), 1e-6) * 0.22 * settings["chime_volume"] / 100, RATE)


def before(kind, settings):
    """What to play before the voice, or None."""
    name = chosen(settings, kind)
    if not settings["chime_on"] or name == "off":
        return None
    return clip(name if name in SOUNDS or _own(name).exists() else "wooden", kind, settings)


def alone(kind, settings):
    """For tap detail chime, where the sound is all there is, so it's never off."""
    return before(kind, settings | {"chime_on": True}) or clip("wooden", kind, settings)


def find(name):
    """The name of a sound. A .wav file is copied in first, so it still works if the file moves."""
    key = name.lower()
    if key in SOUNDS or key == "off" or re.fullmatch(r"my-[\w-]+", key) and _own(key).exists():
        return key
    path = Path(name)
    if path.suffix.lower() != ".wav":
        own = [p.stem for p in sorted((store.DATA / "sounds").glob("my-*.wav"))]
        raise UserError(f'There is no sound called "{name}". Choose from: {", ".join([*SOUNDS, *own])}, or give it your own .wav file')
    if not path.is_file():
        raise UserError(f"There is no file at {path}")
    from .speech import read_wav, to_wav
    import numpy as np
    try:
        if path.stat().st_size > 20_000_000:
            raise ValueError
        audio, rate = read_wav(path)
        if not len(audio) or not np.abs(audio).max():
            raise ValueError
    except (OSError, EOFError, ValueError, wave.Error):
        raise UserError(f"{path.name} can't be used. It needs to be an ordinary .wav file with sound in it")
    if len(audio) > rate * 3:
        raise UserError(f"{path.name} is {len(audio) / rate:.0f} seconds long. Keep it to 3 or less, or it gets tiring")
    audio = np.interp(np.arange(int(len(audio) * RATE / rate)) * rate / RATE, np.arange(len(audio)), audio)
    key = "my-" + (re.sub(r"[^\w-]+", "-", path.stem.lower()).strip("-") or "sound")
    _own(key).parent.mkdir(parents=True, exist_ok=True)
    _own(key).write_bytes(to_wav(audio, RATE))
    return key


def summary(settings):
    if not settings["chime_on"]:
        return "off"
    names = {k: chosen(settings, k) for k in KINDS}
    return names["needs"] if len(set(names.values())) == 1 else ", ".join(f"{n} ({k})" for k, n in names.items())
