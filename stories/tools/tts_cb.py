"""Free natural voiceover with Chatterbox (open source, MIT). Runs in ~/cb venv.
Usage: HF_HUB_DISABLE_XET=1 ~/cb/bin/python tools/tts_cb.py story.txt out_dir [max_lines]
One line of story.txt = one subtitle. Writes vo.wav + timings.json."""
import sys, json, os, torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS
src, out = sys.argv[1], sys.argv[2]
lines = [l.strip() for l in open(src) if l.strip()][: int(sys.argv[3]) if len(sys.argv) > 3 else None]
os.makedirs(out, exist_ok=True)
torch.manual_seed(7)
m = ChatterboxTTS.from_pretrained(device="cpu")
parts, t, tim = [], 0.0, []
for l in lines:
    w = m.generate(l, exaggeration=0.6, cfg_weight=0.4)
    pause = 0.7 if l.endswith(("...", "\"", "?")) else 0.35
    d = w.shape[-1] / m.sr
    tim.append({"text": l, "start": round(t, 3), "end": round(t + d, 3)})
    parts += [w, torch.zeros(1, int(m.sr * pause))]
    t += d + pause
ta.save(f"{out}/vo.wav", torch.cat(parts, dim=-1), m.sr)
json.dump(tim, open(f"{out}/timings.json", "w"), indent=1)
print(f"{len(lines)} lines, {t:.1f}s")
