"""Wording, speech and playback."""
import functools, hashlib, importlib.util, io, logging, os, queue, random, re, threading, time, urllib.request, wave

from .store import DATA, MODELS, UserError, for_folder, load, voices_of
from .voices import POCKET

_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {
    "kokoro-v1.0.onnx": (325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}


def ready():
    return all((MODELS / n).is_file() and (MODELS / n).stat().st_size == size for n, (size, _) in FILES.items())


def download(progress=lambda done: None):
    MODELS.mkdir(parents=True, exist_ok=True)
    for name, (size, digest) in FILES.items():
        target = MODELS / name
        if target.is_file() and target.stat().st_size == size:
            progress(size)
            continue
        part, sha = target.with_name(name + ".part"), hashlib.sha256()
        try:
            with urllib.request.urlopen(_URL + name, timeout=60) as r, open(part, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
                    sha.update(chunk)
                    progress(len(chunk))
        except OSError as e:
            raise UserError(f"The download failed ({e}). Check your connection and run: tap setup")
        if sha.hexdigest() != digest:
            part.unlink()
            raise UserError("The download was incomplete or altered. Run again: tap setup")
        part.replace(target)


# --- wording -----------------------------------------------------------------

def clean(text):
    """Turn recap text into something that sounds right when read out."""
    text = re.sub(r"\s*\((?:turn off|disable) recaps in /config\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # links: keep the words
    text = re.sub(r"[`*]", "", text).replace("e.g.", "for example").replace("i.e.", "that is")
    text = re.sub(r"https?://\S+", "a link", text)
    # Paths: keep only the file name.
    text = re.sub(r"(?:[A-Za-z]:)?(?:[\w.~-]*[\\/])+([\w-]+(?:\.\w+)+)", r"\1", text)
    text = re.sub(r"(?<=\w)\.(?=[A-Za-z])", " dot ", text)
    return re.sub(r"\s+", " ", text.replace("_", " ")).strip()


_last_you = None


def address(settings):
    """What to call you this time: never the same twice in a row if there's a choice."""
    global _last_you
    options = settings["call_me"] + [settings["name"]] * bool(settings["name"]) or ["boss"]
    _last_you = random.choice([o for o in options if o != _last_you] or options)
    return _last_you


def fill(greeting, settings, project=None, you=None):
    project = project or project_name(os.getcwd())
    text = greeting.replace("{you}", you or address(settings) if "{you}" in greeting else "").replace("{project}", project)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), text)


def project_name(cwd):
    """The name you gave this folder, or else the project's own folder name.

    Claude Code often works in a subfolder, and "src" wouldn't tell you which project
    it means, so this looks upwards for the folder with .git in it.
    """
    if name := for_folder(load()["projects"], cwd):
        return name
    cwd = re.split(r"[\\/]\.claude[\\/]worktrees[\\/]", cwd)[0].rstrip("\\/")  # a worktree belongs to its project
    home = os.path.normcase(os.path.expanduser("~"))
    if os.path.normcase(cwd) == home:
        return "your home folder"
    folder = cwd
    while folder != os.path.dirname(folder) and os.path.normcase(folder) != home:
        if os.path.exists(os.path.join(folder, ".git")):
            cwd = folder
            break
        folder = os.path.dirname(folder)
    return re.sub(r"[-_]+", " ", re.split(r"[\\/]", cwd)[-1]).strip() or "your session"


def headline(message):
    """The first sentence of Claude's reply, if it's fit to be read out."""
    message = re.sub(r"```.*?(```|$)", "", message, flags=re.S)
    for line in message.splitlines():
        if line.strip() and not re.match(r"\s*([#|>]|[-*+] |\d+\.|-{3,})", line):
            sentence = re.split(r"(?<=[.!?:])\s", clean(line))[0]
            return re.sub(r":$", ".", sentence) if len(sentence) <= 200 else ""
    return ""


def compose_event(note):
    """(opening, the rest) for a note from events.py."""
    settings = load()
    if note["kind"] == "message":
        text = note["message"].strip()
        return clean(fill(text if "{you}" in text else "{you}, " + text, settings, project_name(note["cwd"]))), ""
    return fill(settings["lines"][note["kind"]], settings, project_name(note["cwd"])), headline(note.get("message", ""))


_last_greeting = None


def compose_recap(recap, cwd):
    """(greeting, the recap)."""
    global _last_greeting
    settings = load()
    options = settings["greetings"]
    if not options:
        return "", clean(recap)
    _last_greeting = random.choice([g for g in options if g != _last_greeting] or options)
    return fill(_last_greeting, settings, project_name(cwd)), clean(recap)


def shorten(kind, opening, rest):
    """The one-line version."""
    return " ".join([opening, re.split(r"(?<=[.!?])\s", rest)[0] if kind == "recap" else ""]).strip()


# --- speech ------------------------------------------------------------------

@functools.cache
def _kokoro():
    if not ready():
        raise UserError("The voices aren't downloaded yet. Run this in a terminal: tap setup")
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))


def has_pocket():
    return importlib.util.find_spec("pocket_tts") is not None


@functools.cache
def _pocket(voice):
    if not has_pocket():
        raise UserError("Eponine needs an optional extra. The README shows how to add it.")
    marker = DATA / f"{voice}.ready"
    if marker.exists():  # downloaded before, so stay offline
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    from pocket_tts import TTSModel
    model = TTSModel.load_model()
    state = model.get_state_for_audio_prompt(voice)
    marker.touch()
    return model, state


def is_phonetic(sound):
    """shi-VAWN and /ʃɪˈvɔːn/ are phonetic; Shivawn is just a different spelling."""
    return "-" in sound or (len(sound) > 2 and sound[0] == sound[-1] == "/") or (sound.isupper() and len(sound) > 1)


def phonetic(sound, lang):
    """Kokoro's phonemes for a phonetic spelling."""
    tokenizer = _kokoro().tokenizer
    if sound.startswith("/"):
        ipa = sound.strip("/").replace("r", "ɹ").replace("g", "ɡ").replace(".", "")
        # Dictionaries put the stress mark before the syllable, Kokoro before its vowel.
        ipa = re.sub(r"([ˈˌ])([^aeiouæɑɐɒɔəɚɛɜɪʊʌy]+)", r"\2\1", ipa)
        return "".join(c for c in ipa if c in tokenizer.vocab)
    syllables = [s for s in re.split(r"[-\s]+", sound) if s]
    stressed = next((i for i, s in enumerate(syllables) if s.isupper()), 0)
    spoken = [re.sub("[ˈˌ]", "", p) if i != stressed else p
              for i, p in enumerate(tokenizer.phonemize(s.lower(), lang) for s in syllables)]
    return "".join(spoken)


def with_phonetics(text, sounds, lang):
    """The whole text as phonemes, with some words said a particular way."""
    words = {w.lower(): phonetic(s, lang) for w, s in sounds.items()}
    out = ""
    for part in re.split(rf"\b({'|'.join(map(re.escape, sounds))})\b", text, flags=re.I):
        if part.lower() in words:
            out += words[part.lower()]
            continue
        if part.startswith(("'s", "’s")):
            out, part = out + "z", part[2:]
        if part.strip():
            out += " " * part[0].isspace() + _kokoro().tokenizer.phonemize(part, lang) + " " * part[-1].isspace()
        else:
            out += part
    return out


def synthesize(text, voice=None, settings=None):
    import numpy as np
    settings = settings or load()
    voice = voice or voices_of(settings)[0]
    sounds = {}
    for word, sounds_like in settings["pronounce"].items():
        if is_phonetic(sounds_like) and re.search(rf"\b{re.escape(word)}\b", text, re.I):
            if voice not in POCKET:
                sounds[word] = sounds_like
                continue
            sounds_like = word if sounds_like.startswith("/") else sounds_like.replace("-", "").capitalize()
        text = re.sub(rf"\b{re.escape(word)}\b", lambda _: sounds_like, text, flags=re.I)
    if voice in POCKET:  # no speed control
        model, state = _pocket(voice)
        audio, rate = model.generate_audio(state, text).numpy(), model.sample_rate
    else:
        lang = "en-gb" if voice.startswith("b") else "en-us"
        audio, rate = _kokoro().create(with_phonetics(text, sounds, lang) if sounds else text, voice=voice,
                                       speed=settings["speed"], lang=lang, is_phonemes=bool(sounds))
    audio = np.asarray(audio).squeeze()
    # The same loudness for every voice.
    return to_wav(audio * (0.08 / max(float(np.sqrt((audio**2).mean())), 1e-6)), rate)


@functools.cache
def chime(kind):
    """A short sound: rising when Claude needs you, settling when it's finished, one note otherwise."""
    import numpy as np
    rate, notes = 24000, {"needs": (659, 988), "done": (784, 523)}.get(kind, (659,))
    out = np.zeros(int(rate * (0.16 * len(notes) + 0.7)))
    for i, hz in enumerate(notes):
        t = np.arange(int(rate * 0.8)) / rate
        note = (np.sin(2 * np.pi * hz * t) + 0.3 * np.sin(4 * np.pi * hz * t)) * np.exp(-6 * t) * np.minimum(t / 0.008, 1)
        at = int(rate * 0.16 * i)
        out[at:at + len(note)] += note[:len(out) - at]
    out *= 0.35 / np.abs(out).max()
    return to_wav(out, rate)


def to_wav(audio, rate):
    import numpy as np
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


_prepared = {}  # clips made ahead of time, so common lines start at once


def _clip_key(text, voice, settings):
    return text, voice, settings["speed"], tuple(settings["pronounce"].items())


def common_lines(kinds, folders, settings):
    """The (sentence, voice) pairs that could be needed at any moment."""
    names = settings["call_me"] + [settings["name"]] * bool(settings["name"]) or ["boss"]
    return [(fill(settings["lines"][k], settings, project_name(f), you), v)
            for f in folders for k in kinds for you in names for v in voices_of(settings, f)]


def prepare_one(lines, settings):
    """Make the first missing clip, and forget those no longer needed."""
    wanted = {_clip_key(text, voice, settings): (text, voice) for text, voice in lines}
    for key in _prepared.keys() - wanted.keys():
        del _prepared[key]
    for key, (text, voice) in wanted.items():
        if key not in _prepared:
            _prepared[key] = synthesize(text, voice, settings)
            return


def play(clip, stop=None):
    """Play a clip, returning early if stop is set."""
    import ctypes
    winmm = ctypes.WinDLL("winmm")
    winmm.PlaySoundW.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_uint]
    with wave.open(io.BytesIO(clip)) as w:
        ends = time.monotonic() + w.getnframes() / w.getframerate() + 0.12
    try:
        if not winmm.PlaySoundW(clip, None, 0x7):  # from memory, in the background, no system beep
            raise UserError("Windows couldn't play the sound. Check that an output device is connected.")
        while (left := ends - time.monotonic()) > 0 and not (stop and stop.is_set()):
            time.sleep(min(left, 0.03))
    finally:
        winmm.PlaySoundW(None, None, 0)


def speak(text, voice=None, settings=None, stop=None):
    """Play sentence by sentence, preparing the next one while the current one plays."""
    clips, settings = queue.Queue(), settings or load()
    voice = voice or voices_of(settings)[0]

    def prepare():
        try:
            for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
                if stop and stop.is_set():
                    break
                if re.search(r"\w", sentence):
                    clips.put(_prepared.get(_clip_key(sentence, voice, settings)) or synthesize(sentence, voice, settings))
        except Exception as e:
            clips.put(e)
        clips.put(None)

    began, first = time.monotonic(), True
    threading.Thread(target=prepare, daemon=True).start()
    while (clip := clips.get()) is not None:
        if isinstance(clip, Exception):
            raise clip
        if first:
            logging.getLogger("shoulder_tap").info("first sound after %.1fs", time.monotonic() - began)
            first = False
        play(clip, stop)
        if stop and stop.is_set():
            break
