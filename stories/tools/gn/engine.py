"""Shared engine for the animated horror shorts: timing from the narration, text helpers, cards,
subtitles, labels, glitch cut, and the render / preview / events command line.

An episode script builds an Episode, defines its shots, then calls run():
    E = Episode(work_dir, line_map)
    ...
    run(E, shots, labels, title_fn, events_fn)
"""
import sys, os, json, math, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cairo, numpy as np
from toon3d import Cam, glow, W, H, INK
from rig import rr, ink_fill

FPS = 60
FONT = "Montserrat Black"
CYAN, RED, YEL, WHITE, GREEN = (.35, .9, 1), (1, .2, .25), (1, .84, .25), (1, 1, 1), (.35, .95, .55)

# ---------------- timing ----------------
class Missing(Exception): pass

class Episode:
    """Narration timing. line_map maps the episode's own line ids to line numbers in timings.json."""
    def __init__(self, work, line_map=None, tail=1.3):
        self.work = work
        self.TIM = json.load(open(f"{work}/timings.json")); self.WORDS = json.load(open(f"{work}/words.json"))
        self.MAP = line_map or {i: i for i in range(len(self.TIM))}
        self.END = self.TIM[-1]["end"] + tail
    def _m(self, i):
        if i not in self.MAP: raise Missing(i)
        return self.MAP[i]
    def L(self, i): return self.TIM[self._m(i)]["start"]
    def LE(self, i): return self.TIM[self._m(i)]["end"]
    def wt(self, i, word, occ=0, end=False):
        k = 0; li = self._m(i)
        for w in self.WORDS:
            if w["line"] == li and w["w"].lower().strip(".,?!:\"'").startswith(word.lower()):
                if k == occ: return w["e"] if end else w["s"]
                k += 1
        raise Missing((i, word))
    def labels(self, defs):
        out = []
        for l, w, txt, col, off in defs:
            try: out.append((self.wt(l, w) + off, txt, col))
            except Missing: pass
        return sorted(out)

def opt(f):
    try: return f()
    except Missing: return []

# ---------------- motion ----------------
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def spring(t):
    if t <= 0: return 0.
    return 1 - math.exp(-8 * t) * math.cos(14 * t)
def lerp(a, b, k): return a + (b - a) * k
def lerp3(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))
def dolly(lt, dur, p0, p1, t0, t1, fov=58, roll=0):
    k = ease(lt / max(dur, .01)); return Cam(lerp3(p0, p1, k), lerp3(t0, t1, k), fov, roll)
def shake(t, amt):
    r = random.Random(int(t * 60)); return (r.uniform(-amt, amt), r.uniform(-amt, amt))

# ---------------- 2D helpers ----------------
def font(c, size): c.select_font_face(FONT, 0, 0); c.set_font_size(size)
def fit(c, text, size, maxw):
    font(c, size)
    while c.text_extents(text).x_advance > maxw and size > 30: size -= 4; font(c, size)
    return size
def outlined_text(c, text, x, y, size, col, ow=12, anchor="c", maxw=980):
    size = fit(c, text, size, maxw)
    e = c.text_extents(text); tx = x - e.x_advance / 2 if anchor == "c" else x
    c.move_to(tx, y); c.text_path(text)
    c.set_source_rgb(*INK); c.set_line_width(ow); c.set_line_join(1); c.stroke_preserve(); c.set_source_rgb(*col); c.fill()
    return e.x_advance
def pop_scale(c, x, y, s):
    s = max(s, 1e-3); c.translate(x, y); c.scale(s, s); c.translate(-x, -y)
def card_box(c, x, y, w, h, fill=(.12, .1, .18), edge=YEL):
    rr(c, x, y, w, h, 26); c.set_source_rgba(*fill, .94); c.fill_preserve(); c.set_source_rgb(*edge); c.set_line_width(7); c.stroke()
def dark_overlay(c, a, spot=None, r=380):
    if spot:
        g = cairo.RadialGradient(spot[0], spot[1], r * .3, spot[0], spot[1], r); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
        c.set_source(g)
    else: c.set_source_rgba(0, 0, 0, a)
    c.paint()
def waveform(c, t, x, y, w, h, col, amp=1.0):
    n = 34
    for i in range(n):
        a = (.25 + .75 * abs(math.sin(t * 9 + i * .7) * math.sin(t * 3.3 + i * .23))) * amp
        bh = max(10, h * a); c.set_source_rgb(*col); rr(c, x + i * w / n, y - bh / 2, w / n * .6, bh, w / n * .3); c.fill()

# ---------------- reusable cards ----------------
def stat_card(c, t0, t, title, value, col=WHITE, edge=YEL, y=1150):
    """title over a big value (number, time...), popping in at t0"""
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, y, k)
    card_box(c, 170, y - 140, 740, 290, edge=edge)
    outlined_text(c, title, 540, y - 60, 46, WHITE, 8, maxw=660)
    s = 1 + .35 * math.exp(-6 * (t - t0))
    c.save(); pop_scale(c, 540, y + 70, s); outlined_text(c, value, 540, y + 110, 140, col, 12, maxw=680); c.restore()
    c.restore()
def checklist(c, t0, t, title, items, y0=560, x0=170, w=740, fs=1.0):
    """items: [(time, text)], each ticked green at its time"""
    k = spring(t - t0)
    if k <= 0: return
    row = 95 * fs; cx = x0 + w / 2
    c.save(); pop_scale(c, cx, y0 + 140, k)
    card_box(c, x0, y0, w, 110 * fs + row * len(items))
    outlined_text(c, title, cx, y0 + 80 * fs, 50 * fs, YEL, 8, maxw=w - 40)
    for j, (ti, lab) in enumerate(items):
        kk = spring(t - ti)
        if kk <= 0: continue
        c.save(); y = y0 + 160 * fs + j * row; tx = x0 + 60 * fs; pop_scale(c, tx + 30, y, kk)
        c.set_source_rgb(*GREEN); c.set_line_width(12 * fs); c.set_line_cap(1); c.move_to(tx, y - 10 * fs); c.line_to(tx + 25 * fs, y + 14 * fs); c.line_to(tx + 65 * fs, y - 30 * fs); c.stroke()
        outlined_text(c, lab, tx + 100 * fs, y + 18 * fs, 52 * fs, WHITE, 8, anchor="l", maxw=w - 140 * fs); c.restore()
    c.restore()
def comment_bubble(c, t0, t):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 1060, k)
    rr(c, 330, 960, 420, 190, 50); ink_fill(c, (1, 1, 1), 10); c.move_to(420, 1140); c.line_to(400, 1210); c.line_to(480, 1145); c.close_path(); ink_fill(c, (1, 1, 1), 10)
    rr(c, 334, 964, 412, 175, 46); c.set_source_rgb(1, 1, 1); c.fill()
    for j in range(3): c.set_source_rgb(*INK); c.arc(460 + j * 80, 1055, 18, 0, 7); c.fill()
    c.restore()
def follow_button(c, t0, t):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 1270, k); rr(c, 260, 1215, 560, 110, 55); ink_fill(c, RED, 9); outlined_text(c, "+ FOLLOW", 540, 1290, 64, WHITE, 8); c.restore()
def next_part(c, t0, t, n):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 440, k); rr(c, 300, 370, 480, 140, 30); ink_fill(c, YEL, 10)
    outlined_text(c, f"PART {n} >>", 540, 468, 84, WHITE, 10); c.restore()

def title_card(c, t, part, lines, dur=3.4):
    """big stacked title with a 3D extrusion; lines = [(text, colour), ...]; optional PART pill above"""
    if t > dur: return
    out = ease((dur - t) / .3)
    c.save(); c.push_group()
    if part:
        kk = spring(t - .25); c.save(); pop_scale(c, 540, 235, kk); rr(c, 380, 185, 320, 100, 50); ink_fill(c, YEL, 9)
        outlined_text(c, f"PART {part}", 540, 257, 62, WHITE, 8); c.restore()
    for j, (txt, col) in enumerate(lines):
        y = 470 + j * 170
        c.save(); kk = spring(t - .05 - j * .15); pop_scale(c, 540, y - 50, kk)
        size = fit(c, txt, 170, 960); e = c.text_extents(txt)
        for d in range(16, 0, -2): c.move_to(540 - e.x_advance / 2 + d * .4, y + d); c.text_path(txt); c.set_source_rgb(.25, .02, .05); c.fill()
        outlined_text(c, txt, 540, y, size, col, 16); c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(out); c.restore()

# ---------------- subtitles / labels ----------------
def make_groups(words):
    groups, cur = [], []
    for w in words:
        if cur and cur[-1]["line"] != w["line"]: groups.append(cur); cur = []
        cur.append(w)
        if len(cur) == 2 or w["w"].strip('"')[-1:] in ".,?!:" or (len(cur) == 1 and len(w["w"]) > 9): groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups
def subtitle_layer(c, t, groups):
    for gi, g in enumerate(groups):
        s = g[0]["s"]; e = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + .5
        e = min(e, g[-1]["e"] + .5)
        if s <= t < e:
            txt = " ".join(w["w"].strip('"') for w in g)
            k = 1 + .12 * math.exp(-14 * (t - s)) * math.cos(20 * (t - s))
            c.save(); pop_scale(c, 540, 1440, k); outlined_text(c, txt, 540, 1475, 92, WHITE, 14, maxw=940); c.restore(); return
def label_layer(c, t, labels, cuts=()):
    """one label at a time; it leaves at the next label, after 2.2 s, or at the next cut"""
    cur = None
    for i, (ti, txt, col) in enumerate(labels):
        nxt = labels[i + 1][0] if i + 1 < len(labels) else 1e9
        end = min([nxt, ti + 2.2] + [ct for ct in cuts if ct > ti + .25])
        if ti <= t < end: cur = (ti, txt, col, end)
    if not cur: return
    ti, txt, col, end = cur; k = spring(t - ti); out = ease((end - t) / .2)
    c.save(); c.push_group(); pop_scale(c, 540, 420, k); outlined_text(c, txt, 540, 455, 96, col, 14, maxw=960); c.pop_group_to_source(); c.paint_with_alpha(out); c.restore()

# ---------------- signature cut ----------------
def glitch(arr, t, cuts, extra=()):
    """RGB split + sliced horizontal tearing + flash, ~0.2 s around each cut; extra = [(t0, t1, strength)] glitch windows"""
    d = min((abs(t - ct) for ct in cuts), default=9)
    k = max(0, 1 - d / .11) if d <= .11 else 0
    for a, b, s in extra:
        if a <= t <= b: k = max(k, s * (.6 + .4 * random.Random(int(t * 60) + 7).random()))
    if k <= 0: return arr
    r = random.Random(int(t * 60))
    out = arr.copy(); off = int(26 * k)
    out[:, :, 2] = np.roll(arr[:, :, 2], off, axis=1); out[:, :, 0] = np.roll(arr[:, :, 0], -off, axis=1)
    for _ in range(int(10 * k)):
        y0 = r.randrange(0, H - 80); h = r.randrange(20, 140); out[y0:y0 + h] = np.roll(out[y0:y0 + h], r.randrange(-120, 120), axis=1)
    if d < .025: out[:, :, :3] = np.minimum(255, out[:, :, :3].astype(np.int16) + 90).astype(np.uint8)
    return out

# ---------------- command line ----------------
_JOB = {}  # filled by run(); forked workers inherit it
def _chunk(k, n_chunks):
    E, frame = _JOB["E"], _JOB["frame"]
    n = int(E.END * FPS); a, b = n * k // n_chunks, n * (k + 1) // n_chunks; out = f"{E.work}/part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "medium", out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b): p.stdin.write(frame(s, f / FPS).tobytes())
    p.stdin.close(); p.wait(); return out

def run(E, shots, labels, title_fn, events_fn, glitch_extra=()):
    """argv: work_dir [preview all|t1,t2 out.png] | [events] ; no option = full render to work_dir/video_silent.mp4"""
    cuts = [s for s, _ in shots[1:]]
    groups = make_groups(E.WORDS)
    def shot_at(t):
        for i in range(len(shots) - 1, -1, -1):
            if t >= shots[i][0]: return i
        return 0
    def frame(surf, t):
        c = cairo.Context(surf); c.set_source_rgb(0, 0, 0); c.paint()
        i = shot_at(t); st, fn = shots[i]; en = shots[i + 1][0] if i + 1 < len(shots) else E.END
        c.save(); fn(c, t, t - st, en - st); c.restore()
        g = cairo.RadialGradient(W / 2, H * .5, 520, W / 2, H * .5, 1250); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .45); c.set_source(g); c.paint()
        title_fn(c, t); label_layer(c, t, labels, cuts); subtitle_layer(c, t, groups)
        surf.flush()
        arr = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        return glitch(arr, t, cuts, glitch_extra)
    def write_events():
        ev = []
        for ct in cuts: ev += [(ct - .22, "whoosh"), (ct - .04, "glitch")]
        ev += [(ti, "pop") for ti, _, _ in labels]
        ev += [(.05, "drop"), (.25, "pop")]
        extra = events_fn()
        ev += extra.get("sfx", [])
        json.dump({"end": E.END, "sfx": sorted(ev), "music_dips": extra.get("dips", []), "whispers": extra.get("whispers", [])}, open(f"{E.work}/events.json", "w"))
    argv = sys.argv
    if len(argv) > 2 and argv[2] == "events": write_events(); return
    if len(argv) > 2 and argv[2] == "preview":
        from PIL import Image
        if argv[3] == "all":
            ts = []
            for i, (st, _) in enumerate(shots):
                en = shots[i + 1][0] if i + 1 < len(shots) else E.END
                ts += [round(st + .15, 2), round((st + en) / 2, 2), round(en - .15, 2)]
            print(ts)
        else: ts = [float(x) for x in argv[3].split(",")]
        ims = []; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        for t in ts:
            a = frame(s, t); ims.append(Image.frombuffer("RGBA", (W, H), a.tobytes(), "raw", "BGRA", 0, 1).convert("RGB").resize((270, 480)))
        cols = 8; sh = Image.new("RGB", (270 * min(cols, len(ims)), 480 * ((len(ims) + cols - 1) // cols)))
        for j, im in enumerate(ims): sh.paste(im, ((j % cols) * 270, (j // cols) * 480))
        sh.save(argv[4]); return
    if len(argv) > 2 and argv[2] == "still":  # one full-size frame: still t out.png
        from PIL import Image
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); a = frame(s, float(argv[3]))
        Image.frombuffer("RGBA", (W, H), a.tobytes(), "raw", "BGRA", 0, 1).convert("RGB").save(argv[4]); return
    import multiprocessing as mp
    NP = os.cpu_count() or 4
    _JOB.update(E=E, frame=frame)
    with mp.get_context("fork").Pool(NP) as pool: parts = pool.starmap(_chunk, [(k, NP) for k in range(NP)])
    open(f"{E.work}/parts.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{E.work}/parts.txt", "-c", "copy", f"{E.work}/video_silent.mp4"], check=True)
    write_events()
    print("video done", E.END)
