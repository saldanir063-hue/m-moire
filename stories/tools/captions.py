"""Word-by-word TikTok captions (ASS). python3 captions.py words.json out.ass [y]
words.json = [{"w","s","e"}] (from faster-whisper word timestamps)."""
import json, sys
words = json.load(open(sys.argv[1])); y = int(sys.argv[3]) if len(sys.argv) > 3 else 1250
PLAIN = "--plain" in sys.argv  # white mixed-case captions (no karaoke highlight)
def ts(t): t = max(0, t); return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
chunks, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w["w"][-1] in ".,?!:\"" : chunks.append(cur); cur = []
if cur: chunks.append(cur)
size = 84 if PLAIN else 96
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Inter Black,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,9,4,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for ci, ch in enumerate(chunks):
    end_chunk = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else ch[-1]["e"] + 1.0
    end_chunk = min(end_chunk, ch[-1]["e"] + 0.6)
    for wi, w in enumerate(ch):
        s = w["s"]; e = ch[wi + 1]["s"] if wi + 1 < len(ch) else end_chunk
        parts = []
        for k, x in enumerate(ch):
            t = x["w"].replace('"', "") if PLAIN else x["w"].upper().replace('"', "")
            if PLAIN: parts.append(t if k <= wi else r"{\alpha&HFF&}" + t + r"{\alpha&H00&}")
            else: parts.append(r"{\c&H2BD9FF&\fscx112\fscy112}" + t + r"{\c&HFFFFFF&\fscx100\fscy100}" if k == wi else t)
        pop = r"{\fad(0,0)\t(0,80,\fscx104\fscy104)\t(80,160,\fscx100\fscy100)}" if wi == 0 else ""
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},C,,0,0,0,,{{\\pos(540,{y})}}{pop}" + " ".join(parts))
open(sys.argv[2], "w").write(head + "\n".join(ev) + "\n")
print(len(chunks), "chunks")
