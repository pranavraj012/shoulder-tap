"""Wording, speech and playback."""
import functools, hashlib, importlib.util, io, logging, os, queue, random, re, threading, time, urllib.request, wave

from .store import DATA, MODELS, UserError, load, voices_of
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
            raise UserError(f"The download failed ({e}). Check your connection and run: voice setup")
        if sha.hexdigest() != digest:
            part.unlink()
            raise UserError("The download was incomplete or altered. Run again: voice setup")
        part.replace(target)


# --- wording -----------------------------------------------------------------

def clean(text):
    """Turn recap text into something that sounds right when read out."""
    text = re.sub(r"\s*\((?:turn off|disable) recaps in /config\)", "", text)
    text = re.sub(r"[`*]", "", text).replace("e.g.", "for example").replace("i.e.", "that is")
    text = re.sub(r"https?://\S+", "a link", text)
    # Paths: keep only the file name.
    text = re.sub(r"(?:[A-Za-z]:)?(?:[\w.~-]*[\\/])+([\w-]+(?:\.\w+)+)", r"\1", text)
    text = re.sub(r"(?<=\w)\.(?=[A-Za-z])", " dot ", text)
    return re.sub(r"\s+", " ", text.replace("_", " ")).strip()


def fill(greeting, settings, project="my project"):
    text = greeting.replace("{you}", random.choice(settings["call_me"] or ["boss"])).replace("{project}", project)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), text)


_last_greeting = None


def script_for(recap, cwd):
    global _last_greeting
    settings = load()
    project = re.sub(r"[-_]+", " ", re.split(r"[\\/]", cwd.rstrip("\\/"))[-1]).strip() or "your session"
    options = settings["greetings"]
    if not options:
        return clean(recap)
    _last_greeting = random.choice([g for g in options if g != _last_greeting] or options)
    return fill(_last_greeting, settings, project) + " " + clean(recap)


# --- speech ------------------------------------------------------------------

@functools.cache
def _kokoro():
    if not ready():
        raise UserError("The voices aren't downloaded yet. Run this in a terminal: voice setup")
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


def synthesize(text, voice=None, settings=None):
    import numpy as np
    settings = settings or load()
    voice = voice or voices_of(settings)[0]
    for word, sounds_like in settings["pronounce"].items():
        text = re.sub(rf"\b{re.escape(word)}\b", lambda _: sounds_like, text, flags=re.I)
    if voice in POCKET:  # no speed control
        model, state = _pocket(voice)
        audio, rate = model.generate_audio(state, text).numpy(), model.sample_rate
    else:
        lang = "en-gb" if voice.startswith("b") else "en-us"
        audio, rate = _kokoro().create(text, voice=voice, speed=settings["speed"], lang=lang)
    audio = np.asarray(audio).squeeze()
    audio = audio * (0.08 / max(float(np.sqrt((audio**2).mean())), 1e-6))  # same loudness for every voice
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def play(clip):
    import winsound
    winsound.PlaySound(clip, winsound.SND_MEMORY)


def speak(text, voice=None, settings=None):
    """Play sentence by sentence, preparing the next one while the current one plays."""
    clips = queue.Queue()

    def prepare():
        try:
            for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
                if re.search(r"\w", sentence):
                    clips.put(synthesize(sentence, voice, settings))
        except Exception as e:
            clips.put(e)
        clips.put(None)

    began, first = time.monotonic(), True
    threading.Thread(target=prepare, daemon=True).start()
    while (clip := clips.get()) is not None:
        if isinstance(clip, Exception):
            raise clip
        if first:
            logging.getLogger("voice_recaps").info("first sound after %.1fs", time.monotonic() - began)
            first = False
        play(clip)
