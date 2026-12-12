"""Generated dark ambient score + synced sound effects + final mix.
~/cb/bin/python audio.py work_dir   (needs work_dir/vo.wav, events.json) -> work_dir/mix.wav"""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly

WORK = sys.argv[1]; SR = 48000
rng = np.random.default_rng(7)
EV = json.load(open(f"{WORK}/events.json")); END = EV["end"]
N = int(END * SR)
def T(d): return np.arange(int(d * SR)) / SR
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)
def env(n, a, r):  # attack / exp release (s)
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(r, 1e-4))
def reverb(x, dur=1.6, wet=.25):
    ir = rng.standard_normal(int(dur * SR)) * np.exp(-np.arange(int(dur * SR)) / SR * 4.5 / dur); ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    n = len(x) + len(ir) - 1; m = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n]
    return np.concatenate([x, np.zeros(len(ir) - 1)]) * (1 - wet) + y * wet
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:len(buf) - i]; buf[i:i + len(x)] += x * g

# ---------------- SFX ----------------
def whoosh(d=.45, up=True):
    n = int(d * SR); x = rng.standard_normal(n); f = np.linspace(400, 3500, n) if up else np.linspace(3500, 400, n)
    out = np.zeros(n); blk = 512
    for k in range(0, n, blk): out[k:k + blk] = bp(x[k:k + blk + 0], max(80, f[k] * .6), min(20000, f[k] * 1.6), 1)[:len(out[k:k + blk])]
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return lp(out, 6000) * e * .5
def glitch_sfx():
    n = int(.2 * SR); x = rng.standard_normal(n) * .5
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(rng.choice([180, 420, 900, 1600], n // 1200 + 1).repeat(1200)[:n]) / SR)) * .25
    y = (x + sq); y = np.round(y * 6) / 6
    gate = (rng.random(n // 600 + 1) > .35).repeat(600)[:n]
    return hp(y * gate * env(n, .005, .12), 200) * .35
def pop():
    t = T(.12); f = 900 * np.exp(-t * 25) + 380; return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), .003, .045) * .55
def click():
    t = T(.06); return (hp(rng.standard_normal(len(t)), 1500) * env(len(t), .001, .006) + np.sin(2 * np.pi * 2400 * t) * env(len(t), .001, .01)) * .6
def thump(f0=70, d=.35, g=1.0):
    t = T(d); f = f0 * (1 + 1.5 * np.exp(-t * 30)); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), .002, d / 4) + lp(rng.standard_normal(len(t)), 300) * env(len(t), .001, .03) * .5) * g
def step():
    return thump(90, .25, .8) + lp(hp(rng.standard_normal(int(.25 * SR)), 300), 1800) * env(int(.25 * SR), .002, .03) * .25
def impact():
    t = T(2.2); f = 42 * (1 + 2 * np.exp(-t * 12)); boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), .003, .55)
    crack = lp(rng.standard_normal(len(t)), 2500) * env(len(t), .001, .08)
    return reverb(boom * .9 + crack * .6, 2.0, .3)[:int(2.6 * SR)]
def heartbeat():
    return np.concatenate([thump(55, .22, 1), np.zeros(int(.12 * SR)), thump(50, .3, .75)])
def static(d=1.0):
    n = int(d * SR); x = hp(rng.standard_normal(n), 2000) * .25; cr = (rng.random(n) > .9985) * rng.standard_normal(n) * 1.2
    return (x + cr) * np.minimum(1, np.linspace(0, 8, n)) * np.minimum(1, np.linspace(8, 0, n))
def chime():
    t = T(1.4); return reverb((np.sin(2 * np.pi * 1318.5 * t) * env(len(t), .003, .35) + np.sin(2 * np.pi * 1975.5 * t) * env(len(t), .003, .3) * .5) * .35, 1.2, .3)
def speaker_tone():  # smart speaker "listening" chime: two soft rising notes
    a = np.sin(2 * np.pi * 784 * T(.18)) * env(int(.18 * SR), .01, .08); b = np.sin(2 * np.pi * 1047 * T(.4)) * env(int(.4 * SR), .01, .15)
    return reverb(np.concatenate([a, b]) * .3, 1.0, .35)
def creak(d=1.2):
    t = T(d); f = 140 + 60 * np.sin(2 * np.pi * .9 * t) + 25 * rng.standard_normal(len(t)).cumsum() / SR * 30
    pulses = (np.sin(2 * np.pi * np.cumsum(f) / SR) > .97).astype(float)
    return bp(pulses * 3, 200, 2500) * np.sin(np.linspace(0, np.pi, len(t))) * .4
def crackle(d=1.0):
    n = int(d * SR); y = np.zeros(n)
    for _ in range(int(40 * d)):
        k = rng.integers(0, n - 2000); y[k:k + 1500] += hp(rng.standard_normal(1500), 1200) * env(1500, .0005, .004) * rng.uniform(.3, 1)
    return y * .6 + creak(d) * .5
def riser(d=1.6):
    t = T(d); f = 200 * 2 ** (t / d * 3); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * .15
    nz = hp(rng.standard_normal(len(t)), 1500) * .2; e = (t / d) ** 2.2
    return (tone + nz) * e
def sub_drop():
    t = T(1.5); f = 90 * np.exp(-t * 1.6) + 30; return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), .01, .6) * .9
def buzz():  # phone vibrating twice on a table
    out = []
    for _ in range(2):
        t = T(.32); x = np.tanh(3 * np.sin(2 * np.pi * 165 * t)) * (1 + .5 * np.sin(2 * np.pi * 23 * t)) * env(len(t), .01, .2)
        out += [lp(x, 2500) * .5, np.zeros(int(.12 * SR))]
    return np.concatenate(out)
def servo(d=1.4):  # security camera motor turning
    t = T(d); f = 520 + 40 * np.sin(2 * np.pi * 3 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .2 + bp(rng.standard_normal(len(t)), 900, 3000) * .15
    return lp(x, 4000) * np.minimum(1, t / .08) * np.minimum(1, (d - t) / .1)
def whisper_bed(d):
    n = int(d * SR); x = bp(rng.standard_normal(n), 1800, 6500); am = .5 + .5 * np.abs(np.sin(2 * np.pi * np.linspace(0, d * 2.3, n)) * np.sin(2 * np.pi * np.linspace(0, d * .7, n)))
    return reverb(x * am * .08, 1.4, .4)[:n]
SFX = {"whoosh": lambda: whoosh(), "glitch": glitch_sfx, "pop": pop, "click": click, "step": step, "impact": impact, "heartbeat": heartbeat,
       "static": lambda: static(.9), "chime": chime, "speaker": speaker_tone, "crackle": lambda: crackle(1.1), "riser": lambda: riser(1.4),
       "drop": sub_drop, "buzz": buzz, "servo": lambda: servo(1.4), "thump": lambda: thump(60, .4, 1), "tap": lambda: click() * .6, "creak": lambda: creak(1.5)}
PEAK_DB = {"whoosh": -19, "glitch": -21, "pop": -21, "click": -17, "step": -14, "impact": -6, "heartbeat": -10, "static": -22, "chime": -18, "speaker": -15,
           "crackle": -15, "riser": -15, "drop": -9, "thump": -11, "tap": -22, "creak": -17, "buzz": -14, "servo": -20}

# ---------------- score ----------------
def note(f, d, kind="pad"):
    t = T(d)
    if kind == "pad":
        x = sum(np.sin(2 * np.pi * f * m * (1 + dt) * t + p) / (1 + m) for m, dt, p in ((1, 0, 0), (1, .004, 1), (2, -.003, 2), (3, .002, .5)))
        return lp(x, 1400) * np.minimum(1, t / 1.5) * np.minimum(1, (d - t) / 1.5)
    if kind == "box":  # music box
        x = np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 6) + .15 * np.sin(2 * np.pi * f * 4.2 * t) * np.exp(-t * 12)
        return x * env(len(t), .002, .6)
A = 220.0
def hz(semi): return A * 2 ** (semi / 12)
music = np.zeros(N + SR * 3)
# drone (A1 + E2, slow beating)
t = np.arange(len(music)) / SR
drone = (np.sin(2 * np.pi * 55 * t) + .6 * np.sin(2 * np.pi * 55.35 * t) + .4 * np.sin(2 * np.pi * 82.4 * t)) * (.6 + .4 * np.sin(2 * np.pi * .07 * t))
music += lp(drone, 300) * .35
# pad chords every 4 s: Am, F, Dm, E
chords = [(-12, -9, -5), (-16, -12, -9), (-19, -16, -12), (-17, -13, -10)]
for k, ts in enumerate(np.arange(0, END, 4.0)):
    for s in chords[k % 4]: add(music, note(hz(s), 4.6, "pad") * .12, ts)
# music box lullaby (A minor), sparse
mel = [12, 15, 19, 17, 15, 14, 12, None, 10, 12, 14, 15, 12, None, None, None]
for k, ts in enumerate(np.arange(0.3, END, .62)):
    s = mel[k % len(mel)]
    if s is not None: add(music, note(hz(s), 1.6, "box") * .18, ts)
music = reverb(music, 2.5, .35)[:len(music)]
# intensity envelope: duck to silence right before twists, swell at the end
ient = np.ones(len(music))
for a, b, lvl in EV.get("music_dips", []):
    i0, i1 = int(a * SR), int(b * SR); ient[i0:i1] = lvl
ient = lp(ient, 2.0, 1)
music *= ient

# ---------------- mix ----------------
vo, vsr = sf.read(f"{WORK}/vo.wav", dtype="float32")
vo = resample_poly(vo, SR, vsr) if vsr != SR else vo
voice = np.zeros(len(music)); voice[:min(len(vo), len(voice))] = vo[:len(voice)]
voice = hp(voice, 70)
act = np.abs(voice) > .02
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
v_rms = rms(voice[act]); target = 10 ** (-17 / 20)  # voice ~ -17 dBFS rms
voice *= target / v_rms
music *= (target * 10 ** (-13 / 20)) / rms(music[: N])
sfx = np.zeros(len(music))
for tm, kind in EV["sfx"]:
    x = SFX[kind](); add(sfx, x / (np.abs(x).max() + 1e-9) * 10 ** (PEAK_DB[kind] / 20), tm)
for a, b in EV.get("whispers", []):
    x = whisper_bed(b - a); add(sfx, x / (np.abs(x).max() + 1e-9) * 10 ** (-24 / 20), a)
# light sidechain: music ducks a little more under speech
duck = lp((np.abs(voice) > .01).astype(float), 3, 1); music *= 1 - .12 * np.clip(duck * 3, 0, 1)
mix = voice + music + sfx
mix = mix[:N]
fade = int(.6 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
pk = np.abs(mix).max(); mix = np.tanh(mix / pk * 1.4) / np.tanh(1.4) * .93 if pk > .93 else mix
sf.write(f"{WORK}/mix.wav", mix.astype(np.float32), SR)
print("sfx peak", round(20 * np.log10(np.abs(sfx).max() + 1e-9), 1), "dB; mix done", round(len(mix) / SR, 2), "s, voice rms", round(20 * np.log10(rms(voice[act[:len(voice)]]) + 1e-9), 1), "dB, music rms", round(20 * np.log10(rms(music[:N]) + 1e-9), 1), "dB")
