"""Check each narration line with Whisper, join them with pauses, and write word timings.
~/cb/bin/python assemble_vo.py script.txt vo_dir work_dir   ->  work_dir/{vo.wav,timings.json,words.json,check.txt}"""
import os, sys, json, re, difflib, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
from scipy.signal import resample_poly

script, vo, work = sys.argv[1:4]
LINES = [l.strip() for l in open(script) if l.strip()]
SR = 24000
def spoken(tok):
    t = tok.strip('".,?!:…').lower()
    if t == "3:12": return ["three", "twelve"]
    if t == "am" and tok.isupper(): return ["a", "m"]
    return [t.replace("’", "'")]
def norm(w): return re.sub(r"[^a-z0-9']", "", w.lower())

model = WhisperModel("small.en", device="cpu", compute_type="int8")
out, timings, words, report = [], [], [], []
t = 0.4; out.append(np.zeros(int(.4 * SR), np.float32))
for i, line in enumerate(LINES):
    a, sr = sf.read(f"{vo}/line_{i:02d}.wav", dtype="float32")
    if a.ndim > 1: a = a.mean(1)
    assert sr == SR
    env = np.abs(a) > .012; idx = np.where(env)[0]
    a = a[max(0, idx[0] - int(.05 * SR)): idx[-1] + int(.12 * SR)]
    a = a / max(1e-6, np.abs(a).max()) * .89
    segs, _ = model.transcribe(resample_poly(a, 2, 3).astype(np.float32), language="en", word_timestamps=True, beam_size=5)
    ww = [w for s in segs for w in s.words]
    heard = " ".join(w.word.strip() for w in ww)
    disp = line.split()
    sp = []  # (display index, spoken token)
    for di, tok in enumerate(disp):
        for s in spoken(tok): sp.append((di, s))
    hv = [norm(w.word) for w in ww]
    sm = difflib.SequenceMatcher(a=[s for _, s in sp], b=hv, autojunk=False)
    ratio = sm.ratio()
    tim = [None] * len(sp)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): tim[blk.a + k] = (ww[blk.b + k].start, ww[blk.b + k].end)
    # interpolate gaps
    known = [k for k, v in enumerate(tim) if v]
    dur = len(a) / SR
    for k in range(len(tim)):
        if tim[k]: continue
        prv = max([j for j in known if j < k], default=None); nxt = min([j for j in known if j > k], default=None)
        s0 = tim[prv][1] if prv is not None else 0.0; s1 = tim[nxt][0] if nxt is not None else dur
        n = (nxt if nxt is not None else len(tim)) - (prv if prv is not None else -1) - 1
        pos = k - (prv if prv is not None else -1) - 1
        tim[k] = (s0 + (s1 - s0) * pos / n, s0 + (s1 - s0) * (pos + 1) / n)
    for di, tok in enumerate(disp):
        ks = [k for k, (d, _) in enumerate(sp) if d == di]
        words.append({"line": i, "w": tok, "s": round(t + tim[ks[0]][0], 3), "e": round(t + tim[ks[-1]][1], 3)})
    timings.append({"line": i, "start": round(t, 3), "end": round(t + dur, 3), "text": line})
    report.append(f"{i:2d} {ratio:.2f} {dur:5.2f}s | {heard}")
    out.append(a); t += dur
    pause = .65 if line.rstrip().endswith(("...", "?", ".\"", "?\"")) else .4
    pause *= float(os.environ.get("PAUSE", "1"))  # <1 = tighter, more energetic pacing
    if i == len(LINES) - 1: pause = .6
    out.append(np.zeros(int(pause * SR), np.float32)); t += pause
sf.write(f"{work}/vo.wav", np.concatenate(out), SR)
json.dump(timings, open(f"{work}/timings.json", "w"), indent=1)
json.dump(words, open(f"{work}/words.json", "w"))
open(f"{work}/check.txt", "w").write("\n".join(report))
print("\n".join(report)); print("total", round(t, 2))
