"""Wording, speech and playback."""
import functools, hashlib, importlib.util, io, logging, os, queue, random, re, threading, time, urllib.request, wave

from .store import DATA, MODELS, UserError, for_folder, load, names_of, voices_of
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
    options = names_of(settings)
    _last_you = random.choice([o for o in options if o != _last_you] or options)
    return _last_you


def fill(greeting, settings, project=None, you=None):
    project = project or project_name(os.getcwd())
    text = greeting.replace("{you}", you or address(settings) if "{you}" in greeting else "").replace("{project}", project)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), text)


def project_folder(cwd, settings):
    """The one folder that stands for this project, wherever in it Claude is working."""
    named, folder = settings["projects"], os.path.normcase(cwd.rstrip("\\/"))
    while folder and folder != os.path.dirname(folder):
        if folder in named:
            return folder
        folder = os.path.dirname(folder)
    return os.path.normcase(_root(cwd))


def _root(cwd):
    """The folder with .git in it, or else this one."""
    cwd = re.split(r"[\\/]\.claude[\\/]worktrees[\\/]", cwd)[0].rstrip("\\/")  # a worktree belongs to its project
    folder, home = cwd, os.path.normcase(os.path.expanduser("~"))
    while folder != os.path.dirname(folder) and os.path.normcase(folder) != home:
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        folder = os.path.dirname(folder)
    return cwd


def project_name(cwd):
    """The name you gave this folder, or else the project's own folder name.

    Claude Code often works in a subfolder, and "src" wouldn't tell you which project
    it means, so this looks upwards for the folder with .git in it.
    """
    if name := for_folder(load()["projects"], cwd):
        return name
    cwd = _root(cwd)
    if os.path.normcase(cwd) == os.path.normcase(os.path.expanduser("~")):
        return "your home folder"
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
def read_wav(source):
    """(samples from -1 to 1 in mono, rate) from a plain .wav file."""
    import numpy as np
    with wave.open(source if hasattr(source, "read") else str(source)) as f:
        width, channels, rate, raw = f.getsampwidth(), f.getnchannels(), f.getframerate(), f.readframes(f.getnframes())
    if width == 1:
        audio = np.frombuffer(raw, np.uint8) / 128.0 - 1
    else:  # put the bytes at the top of a 32-bit number, whatever the width
        wide = np.zeros((len(raw) // width, 4), np.uint8)
        wide[:, 4 - width:] = np.frombuffer(raw, np.uint8).reshape(-1, width)
        audio = wide.reshape(-1).view("<i4") / 2.0 ** 31
    return audio.reshape(-1, channels).mean(axis=1), rate


def joined(first, second):
    """Two clips as one, so nothing can come between them."""
    import numpy as np
    (a, rate), (b, other) = read_wav(io.BytesIO(first)), read_wav(io.BytesIO(second))
    if rate != other:
        a = np.interp(np.arange(int(len(a) * other / rate)) * rate / other, np.arange(len(a)), a)
    return to_wav(np.concatenate([a, np.zeros(other // 10), b]), other)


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
    return [(fill(settings["lines"][k], settings, project_name(f), you), v)
            for f in folders for k in kinds for you in names_of(settings) for v in voices_of(settings, f)]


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
    """Play a clip to its real end, or stop at once if stop is set.

    Windows starts sounds late, and later still on a busy PC, so the clip's length doesn't say
    when it's over. This asks the sound device instead.
    """
    import ctypes
    from ctypes import wintypes as w

    class Format(ctypes.Structure):
        _fields_ = [("tag", w.WORD), ("channels", w.WORD), ("rate", w.DWORD), ("bytes_per_second", w.DWORD),
                    ("block", w.WORD), ("bits", w.WORD), ("extra", w.WORD)]

    class Header(ctypes.Structure):
        _fields_ = [("data", ctypes.c_char_p), ("length", w.DWORD), ("recorded", w.DWORD), ("user", ctypes.c_void_p),
                    ("flags", w.DWORD), ("loops", w.DWORD), ("next", ctypes.c_void_p), ("reserved", ctypes.c_void_p)]

    with wave.open(io.BytesIO(clip)) as f:
        rate, sound = f.getframerate(), f.readframes(f.getnframes())
    sound += bytes(rate // 5 * 2)  # a little silence, so nothing audible is lost when the device closes
    winmm, device = ctypes.WinDLL("winmm"), w.HANDLE()
    winmm.waveOutOpen.argtypes = [ctypes.POINTER(w.HANDLE), w.UINT, ctypes.POINTER(Format), ctypes.c_void_p, ctypes.c_void_p, w.DWORD]
    for name in ("waveOutPrepareHeader", "waveOutWrite", "waveOutUnprepareHeader"):
        getattr(winmm, name).argtypes = [w.HANDLE, ctypes.POINTER(Header), w.UINT]
    winmm.waveOutReset.argtypes = winmm.waveOutClose.argtypes = [w.HANDLE]
    problem = UserError("Windows couldn't play the sound. Check that an output device is connected.")
    if winmm.waveOutOpen(device, 0xFFFFFFFF, Format(1, 1, rate, rate * 2, 2, 16, 0), None, None, 0):
        raise problem
    header, size = Header(sound, len(sound)), ctypes.sizeof(Header)
    try:
        if winmm.waveOutPrepareHeader(device, header, size) or winmm.waveOutWrite(device, header, size):
            raise problem
        give_up = time.monotonic() + len(sound) / rate / 2 + 10  # in case the device disappears
        while not header.flags & 1 and not (stop and stop.is_set()) and time.monotonic() < give_up:  # 1: finished
            time.sleep(0.02)
    finally:
        winmm.waveOutReset(device)
        winmm.waveOutUnprepareHeader(device, header, size)
        winmm.waveOutClose(device)


def speak(text, voice=None, settings=None, stop=None, before=None, caption=None):
    """Play sentence by sentence, preparing the next one while the current one plays. before is a chime to open with.

    caption is called with each sentence and its sound, just before it's played.
    """
    clips, settings = queue.Queue(), settings or load()
    voice = voice or voices_of(settings)[0]

    def prepare():
        try:
            for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
                if stop and stop.is_set():
                    break
                if re.search(r"\w", sentence):
                    clips.put((sentence, _prepared.get(_clip_key(sentence, voice, settings)) or synthesize(sentence, voice, settings)))
        except Exception as e:
            clips.put(e)
        clips.put(None)

    began, first = time.monotonic(), True
    threading.Thread(target=prepare, daemon=True).start()
    while (ready_one := clips.get()) is not None:
        if isinstance(ready_one, Exception):
            raise ready_one
        sentence, clip = ready_one
        if first:
            logging.getLogger("shoulder_tap").info("first sound after %.1fs", time.monotonic() - began)
            first = False
            if before:
                clip = joined(before, clip)
        if caption:
            caption(sentence, clip)
        play(clip, stop)
        if stop and stop.is_set():
            break
