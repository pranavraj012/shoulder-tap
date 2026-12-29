"""Voices, chimes, music and silly noises for the video, plus the timings the pictures follow."""
import io, json
from pathlib import Path
import numpy as np
from shoulder_tap import bubble, chimes, speech, store, styles
R, here, S, B = 24000, Path(__file__).parent, store.DEFAULTS, 60 / 116
fill = lambda t, you="Boss": t.format(you=you, project="pizza tracker")
def clip(text, voice, speed=1.0, kind=None):
    s = S | {"voice": voice, "speed": speed, "chime_volume": 130}
    c = speech.synthesize(text, voice, s)
    c = speech.joined(chimes.before(kind, s), c) if kind else c
    a = speech.read_wav(io.BytesIO(c))[0]
    return a / np.abs(a).max() * .8, bubble.levels(c)
voices, beats, says, track = [], {"job": 0.0, "pizza": 2.3, "wait": 4.1}, {}, []
def put(t, a, gain=1.0): track.append((int(t * R), a * gain))
def say(key, at, text, who, voice, speed=1.0, kind=None):
    a, levels = clip(text, voice, speed, kind); put(at, a); voices.append((at, at + len(a) / R))
    says[key] = {"who": who, "text": text, "from": at, "to": at + len(a) / R, "levels": levels}
    return at + len(a) / R
beats["bites"] = [round(4.6 + sum((.62, .56, .5, .45, .4, .36, .34)[:i]), 3) for i in range(8)]
beats["empty"] = beats["bites"][-1] + .35; beats["rewind"] = beats["empty"] + 1.75; beats["tell"] = beats["rewind"] + 1.0
beats["bite1"] = beats["tell"] + .25
beats["done"] = say("needs", beats["tell"] + .75, fill(S["lines"]["needs"]), "Heart", "af_heart", kind="needs") + .75
e = say("done", beats["done"] + .3, fill(S["lines"]["done"]), "Puck", "am_puck", kind="done")
beats["talk"] = e + .55
e = say("you", beats["talk"] + .55, "Now add extra cheese.", "You", "af_bella")
beats["letgo"] = e + .15; beats["sent"] = beats["letgo"] + 1.0; at = beats["who"] = beats["sent"] + 1.0
beats["acts"] = []
at += 1.0
for name in ("newsreader", "mission-control", "butler"):
    st = styles.STYLES[name]; beats["acts"].append([name, at, st["about"]])
    at = say(name, at + .12, fill(st["lines"]["done"], "sir" if name == "butler" else "Boss"), {"bf_emma": "Emma", "am_michael": "Michael", "bm_george": "George"}[st["voice"]], st["voice"], st["speed"]) + .3
beats["end"] = at; beats["stop"] = at + 4.2
N = int(beats["stop"] * R); rng = np.random.default_rng(5)
# music: a little marimba tune, quiet under the voices and silent when the pizza runs out
def pluck(hz, secs=.5, k=8, over=.12): t = np.arange(int(secs * R)) / R; return (np.sin(2 * np.pi * hz * t) + over * np.sin(8 * np.pi * hz * t)) * np.exp(-t * k) * np.minimum(t / .004, 1)
note = lambda n: 440 * 2 ** ((n - 69) / 12)
music = np.zeros(N + R * 2); chords = [(48, (64, 67, 72)), (45, (64, 69, 72)), (41, (65, 69, 72)), (43, (62, 67, 71))]; hat = lambda: rng.normal(size=int(.03 * R)) * np.exp(-np.arange(int(.03 * R)) / R * 170)
def add(t, a, g): i = int(t * R); music[i:i + len(a)] += a[:max(0, len(music) - i)] * g
for step in range(int(beats["stop"] / (B / 2)) + 1):
    t = step * B / 2; bass, up = chords[step // 8 % 4]
    if beats["empty"] - .05 < t < beats["tell"] or t > beats["end"] + 3 * B: continue
    if step % 4 in (0, 3): add(t, pluck(note(bass), .5, 6, .05), .5)
    if step % 8 in (0, 2, 3, 5, 6): add(t, pluck(note(up[(step * 2 + step // 8) % 3])), .3)
    if step % 2: add(t, hat(), .05)
for i, n in enumerate((60, 64, 67, 72)): add(beats["end"] + 3.2 * B + i * .07, pluck(note(n), 1.2, 3.5), .4)
duck = np.ones(len(music))
for a, b in voices: duck[int((a - .1) * R):int((b + .15) * R)] = .28
duck = np.convolve(duck, np.ones(2400) / 2400, "same"); music = (music * duck)[:N] * .42
# noises
for i, c in enumerate("Add dark mode to the settings page"):
    if c != " ": n = int(.03 * R); put(.3 + i * .038, np.convolve(rng.normal(size=n), np.ones(9) / 9, "same") * np.exp(-np.arange(n) / R * 220), .16)
def crunch():
    out = np.zeros(int(.16 * R))
    for _ in range(7):
        n, i = int(.022 * R), rng.integers(0, int(.12 * R)); out[i:i + n] += np.convolve(rng.normal(size=n), np.ones(4) / 4, "same") * np.exp(-np.arange(n) / R * 150)
    return out
for t in (*beats["bites"], beats["bite1"]): put(t, crunch(), .3)
for i, n in enumerate((64, 60, 55)): put(beats["empty"] + .3 + i * .3, pluck(note(n), .8, 5), .3)  # oh no
n = int(.95 * R); f = np.linspace(200, 1100, n); put(beats["rewind"], np.sin(np.cumsum(2 * np.pi * f / R) + 3 * np.sin(np.arange(n) / R * 2 * np.pi * 26)) * np.hanning(n), .16)  # rewind
for t, g in ((beats["talk"], .3), (beats["letgo"], .2)): put(t, pluck(190, .06, 70, .5), g)  # keys
for hz, d in ((784, 0), (1047, .09)): put(beats["sent"] + d, pluck(hz, .4, 9), .22)
total = music
for i, a in track: total[i:i + len(a)] += a[:max(0, N - i)]
total *= min(1, .89 / np.abs(total).max())
(here / "public/sound.wav").write_bytes(speech.to_wav(total, R))
(here / "src/timing.json").write_text(json.dumps({"beats": beats, "says": says, "themes": bubble.THEMES, "colors": bubble.COLORS}))
print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in beats.items()})
