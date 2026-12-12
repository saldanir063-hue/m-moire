"""Narration with VibeVoice (open source), one line at a time so a bad take can be redone.
Run with the VibeVoice venv:  HF_HUB_DISABLE_XET=1 ~/vv/bin/python vv_lines.py script.txt out_dir [voice] [seed] [only_idx,...]
Writes out_dir/line_XX.wav. Speech text is normalised (ellipses, quotes, times) for stable reading."""
import os, re, sys, torch
from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
src, out = sys.argv[1], sys.argv[2]
voice = sys.argv[3] if len(sys.argv) > 3 else "Carter"
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
only = {int(x) for x in sys.argv[5].split(",")} if len(sys.argv) > 5 else None
VOICES = os.path.expanduser("~/vv-src/VibeVoice/demo/voices")
vpath = next(os.path.join(VOICES, f) for f in os.listdir(VOICES) if voice.lower() in f.lower())
def speech(t):
    t = t.replace("3:12 AM", "three twelve A M").replace("...", ",").replace('"', "").replace("’", "'")
    return re.sub(r"\s+", " ", t).strip()
lines = [l.strip() for l in open(src) if l.strip()]
os.makedirs(out, exist_ok=True)
proc = VibeVoiceProcessor.from_pretrained("vibevoice/VibeVoice-1.5B")
model = VibeVoiceForConditionalGenerationInference.from_pretrained("vibevoice/VibeVoice-1.5B", torch_dtype=torch.float32, device_map="cpu", attn_implementation="sdpa")
model.eval(); model.set_ddpm_inference_steps(num_steps=10)
for i, l in enumerate(lines):
    if only is not None and i not in only: continue
    torch.manual_seed(seed * 1000 + i)
    inp = proc(text=[f"Speaker 1: {speech(l)}"], voice_samples=[[vpath]], padding=True, return_tensors="pt", return_attention_mask=True)
    o = model.generate(**inp, max_new_tokens=None, cfg_scale=1.6, tokenizer=proc.tokenizer, generation_config={"do_sample": False}, verbose=False, is_prefill=True)
    proc.save_audio(o.speech_outputs[0], output_path=f"{out}/line_{i:02d}.wav")
    print(i, round(o.speech_outputs[0].shape[-1] / 24000, 2), speech(l), flush=True)
