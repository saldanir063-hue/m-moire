"""Narration with Qwen3-TTS 1.7B CustomVoice (Apache-2.0, free), one line at a time so a bad take can be redone.
Run with the Qwen venv:  HF_HUB_DISABLE_XET=1 ~/qw/bin/python qw_lines.py script.txt out_dir [speaker] [seed] [only_idx,...]
speaker: aiden (fast, energetic) or ryan (deeper, more dramatic). Writes out_dir/line_XX.wav at 24 kHz.
The instruction below sets the delivery; edit INSTRUCT to change the acting."""
import os, re, sys, torch, numpy as np, soundfile as sf
from qwen_tts import Qwen3TTSModel

INSTRUCT = ("Fast-paced, energetic viral TikTok horror storyteller. Speak quickly with urgency and rising tension, "
            "punchy and gripping, never slow or flat.")
script, out = sys.argv[1], sys.argv[2]
speaker = sys.argv[3] if len(sys.argv) > 3 else "aiden"
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
only = {int(x) for x in sys.argv[5].split(",")} if len(sys.argv) > 5 else None
def speech(t):  # spoken form of the display text
    t = t.replace("3:12 AM", "three twelve A M").replace("’", "'")
    return re.sub(r"\s+", " ", t).strip()
lines = [l.strip() for l in open(script) if l.strip()]
os.makedirs(out, exist_ok=True); torch.set_num_threads(os.cpu_count() or 4)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", device_map="cpu", dtype=torch.float32)
for i, l in enumerate(lines):
    if only is not None and i not in only: continue
    torch.manual_seed(seed * 1000 + i)
    wavs, sr = m.generate_custom_voice(text=speech(l), speaker=speaker, language="English", instruct=INSTRUCT, do_sample=True, temperature=.8)
    w = np.asarray(wavs[0], np.float32); sf.write(f"{out}/line_{i:02d}.wav", w, sr)
    print(i, round(len(w) / sr, 2), l, flush=True)
