# 60-Second Horror

Short original horror stories (~1 min, 9:16) with a free open-source voice (Kokoro) and code-drawn dark cartoon visuals.

| # | Story | Video |
|---|-------|-------|
| 1 | Goodnight (smart speaker) | videos/ep01_goodnight.mp4 |

Rebuild an episode (needs `pip install kokoro-onnx soundfile pycairo`, ffmpeg, and the Kokoro model files in `~/kok`):

    python3 -I tools/tts.py scripts/ep01_goodnight.txt <work_dir> am_michael   # voice + timings
    python3 -I tools/ep01.py <work_dir>                                          # video

One line of the script = one subtitle.
