"""Free voiceover with Kokoro (open source). Usage: python3 tts.py story.txt out_dir [voice]
One line of story.txt = one subtitle. Writes vo.wav + timings.json."""
import sys, json, os, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = os.path.expanduser("~/kok")
src, out = sys.argv[1], sys.argv[2]
voice = sys.argv[3] if len(sys.argv) > 3 else "am_michael"
os.makedirs(out, exist_ok=True)
k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
lines = [l.strip() for l in open(src) if l.strip()]
audio, t, tim = [], 0.0, []
for l in lines:
    pause = 0.9 if l.endswith(("...", ".\"", "'")) else 0.45
    s, sr = k.create(l, voice=voice, speed=0.92, lang="en-us")
    audio += [s, np.zeros(int(sr * pause), dtype=s.dtype)]
    d = len(s) / sr
    tim.append({"text": l, "start": round(t, 3), "end": round(t + d, 3)})
    t += d + pause
sf.write(f"{out}/vo.wav", np.concatenate(audio), sr)
json.dump(tim, open(f"{out}/timings.json", "w"), indent=1)
print(f"{len(lines)} lines, {t:.1f}s")
