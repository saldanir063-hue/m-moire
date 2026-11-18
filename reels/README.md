# Could You Survive It? — Reels

Short vertical (9:16) cartoon Reels for TikTok / Instagram, drawn and animated in code.
Each video re-uses a narrated voiceover (ElevenLabs) and costs nothing else to render.

| Day | Movie | Video | Voiceover |
| --- | --- | --- | --- |
| 1 | Jaws | `videos/day01_jaws_cartoon.mp4` | `audio/day01_jaws_vo.mp3` |
| 2 | Jurassic Park | `videos/day02_jurassic_park_cartoon.mp4` | `audio/day02_jurassic_park_vo.mp3` |

## Rebuild a video

Needs Python 3, `pip install pycairo pillow`, and `ffmpeg`.

```bash
python3 -I reels/tools/cartoon.py   # Day 1 — Jaws
python3 -I reels/tools/jp.py        # Day 2 — Jurassic Park
```

- `tools/cartoon.py` — shared drawing helpers (shark, swimmer, gauge, bursts, backgrounds) and the Day 1 scenes.
- `tools/jp.py` — Day 2 scenes (T. rex, runner, turkey, Velociraptor, jungle); imports helpers from `cartoon.py`.
- `tools/text_card.py` — renders the big on-screen text overlay for each beat.

Scene timings (`CUTS`) are the pauses in each voiceover; the voice is sped up 1.07x.
Build folders (`build_*`) are scratch output and are not committed.
