# Closer (Nobody Upstairs, episode 2)

Two-part animated horror short: a backyard security camera films a barefoot man who stands a
little closer to the house every night, at 3:12 AM. Part 2 reveals he is already inside.

- `part1.txt` / `part2.txt`: narration, one line per beat (voice: Qwen3-TTS "aiden").
- `caption_part1.txt` / `caption_part2.txt`: TikTok captions.
- `closer_part1.mp4` / `closer_part2.mp4`: final videos (1080x1920, 60 fps).

## Pipeline (WORK = a scratch folder per part)
1. Narration: `HF_HUB_DISABLE_XET=1 ~/qw/bin/python ../tools/qw_lines.py partN.txt WORK/vo aiden 1`
2. Check every take with Whisper and assemble: `PAUSE=0.7 ~/cb/bin/python ../tools/gn/assemble_vo.py partN.txt WORK/vo WORK`
   (regenerate a bad line with another seed: `qw_lines.py partN.txt WORK/vo aiden 2 4,7`)
3. Preview framing: `PART=N python3 ../tools/gn/closer.py WORK preview all WORK/sheet.png`
4. Render: `PART=N python3 ../tools/gn/closer.py WORK`, then `closer.py WORK events` and `~/cb/bin/python ../tools/gn/audio.py WORK`
5. Mux with loudness normalised to -14 LUFS.

## Code
- `tools/gn/engine.py`: shared engine (timing from the narration, subtitles, labels, cards, glitch cut, render command line).
- `tools/gn/closer.py`: this episode's shots.
- `tools/gn/sets_closer.py`: backyard + house back wall, living room.
- `tools/gn/cctv.py`: security-camera look (infrared grade, grain, scanlines, HUD, eyeshine).
- `tools/gn/rig.py`: puppets, including the barefoot man (`Puppet("man")`).
