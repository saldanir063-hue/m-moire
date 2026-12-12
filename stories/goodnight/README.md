# Goodnight (hybrid 2D cutout + toon 3D)

Fiction horror short, 9:16, 1080x1920, 60 fps, ~92 s.

Pipeline (all free and run locally):
1. `script.txt`: one narration line per row.
2. Voice: VibeVoice 1.5B, voice "Carter":
   `HF_HUB_DISABLE_XET=1 ~/vv/bin/python ../tools/vv_lines.py script.txt WORK/vo Carter 1`
   (redo a bad line with another seed: `... Carter 2 4,15`)
3. Check every take with Whisper, join with pauses, get word timings:
   `~/cb/bin/python ../tools/gn/assemble_vo.py script.txt WORK/vo WORK`
4. Animation (cutout puppets in toon-shaded 3D sets, labels, subtitles, glitch cut):
   `python3 ../tools/gn/film.py WORK preview all WORK/sheet.png` (check framing)
   `python3 ../tools/gn/film.py WORK` (full render -> WORK/video_silent.mp4)
5. Music + sound effects + mix (music ~13 dB under the voice):
   `python3 ../tools/gn/film.py WORK events && ~/cb/bin/python ../tools/gn/audio.py WORK`
6. Mux with loudness normalised to -14 LUFS.

`caption.txt` holds the TikTok caption.

## Two-part version (voice: Qwen3-TTS "aiden")
- `part1.txt` / `part2.txt`: the story split in two (Part 1 ends on the cliffhanger, Part 2 opens with a recap hook).
- Narration: `HF_HUB_DISABLE_XET=1 ~/qw/bin/python ../tools/qw_lines.py partN.txt WORK/vo aiden 1`, then `PAUSE=0.7 ~/cb/bin/python ../tools/gn/assemble_vo.py partN.txt WORK/vo WORK`.
- Animation and sound: `PART=N python3 ../tools/gn/film.py WORK` (also `preview all ...` and `events`), then `audio.py WORK`.
- Outputs: `goodnight_part1.mp4` (56 s), `goodnight_part2.mp4` (43 s); captions in `caption_part1.txt` / `caption_part2.txt`.
