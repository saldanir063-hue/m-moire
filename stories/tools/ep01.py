"""Episode 1 'Goodnight' - code-drawn dark cartoon. python3 -I tools/ep01.py <work_dir>"""
import cairo, json, math, os, random, subprocess, sys
from multiprocessing import Pool
W, H, FPS = 1080, 1920, 30
WORK = sys.argv[1]
TIM = json.load(open(f"{WORK}/timings.json"))
END = TIM[-1]["end"] + 2.5
INK, SKIN, CYAN, RED = (0.04, 0.05, 0.08), (0.85, 0.72, 0.62), (0.3, 0.85, 1.0), (1.0, 0.15, 0.2)

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def fs(c, rgb, lw=6, a=1):
    c.set_source_rgba(*rgb, a); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()
def font(c, size, bold=True):
    c.select_font_face("DejaVu Sans", 0, 1 if bold else 0); c.set_font_size(size)

def line_at(t):
    for i, l in enumerate(TIM):
        if l["start"] <= t < (TIM[i+1]["start"] if i+1 < len(TIM) else END): return i
    return len(TIM) - 1

# ---------- props ----------
def room(c, t, dark=0.0):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .07, .09, .16); g.add_color_stop_rgb(1, .03, .04, .08)
    c.set_source(g); c.rectangle(0, 0, W, H + 300); c.fill()
    # window + moonlight
    c.set_source_rgba(.6, .75, 1, .10 * (1 - dark)); c.move_to(120, 680); c.line_to(420, 680); c.line_to(700, 1760); c.line_to(0, 1760); c.close_path(); c.fill()
    rr(c, 120, 560, 300, 380, 10); fs(c, (.12, .16, .28)); c.set_source_rgb(*INK); c.set_line_width(8)
    c.move_to(270, 560); c.line_to(270, 940); c.move_to(120, 750); c.line_to(420, 750); c.stroke()
    c.set_source_rgba(.9, .93, 1, .9); c.arc(350, 640, 34, 0, 7); c.fill()  # moon
    c.set_source_rgb(.05, .06, .1); c.rectangle(0, 1450, W, H + 300); c.fill()  # floor
def bed(c, t, eyes_open=1.0, scared=0.0, ghost=0.0):
    rr(c, 90, 1000, 900, 300, 30); fs(c, (.16, .12, .1))  # headboard
    rr(c, 70, 1180, 940, 330, 40); fs(c, (.2, .25, .45))   # mattress/blanket
    for x in (170, 640): rr(c, x, 1130, 270, 110, 50); fs(c, (.85, .85, .9))  # pillows
    # Daniel (right side)
    sh = math.sin(t * 40) * 3 * scared
    c.arc(775 + sh, 1165, 78, 0, 7); fs(c, SKIN); c.set_source_rgb(.2, .13, .08); c.arc(775 + sh, 1150, 80, math.pi * 1.05, math.pi * 1.95); c.fill()
    for dx in (-28, 28):
        if eyes_open > .5:
            c.set_source_rgb(1, 1, 1); c.arc(775 + dx + sh, 1170, 16 + 6 * scared, 0, 7); c.fill()
            c.set_source_rgb(*INK); c.arc(775 + dx + sh - 6 * scared, 1172, 6, 0, 7); c.fill()
        else:
            c.set_source_rgb(*INK); c.set_line_width(5); c.move_to(775 + dx - 14, 1172); c.line_to(775 + dx + 14, 1172); c.stroke()
    rr(c, 70, 1220, 940, 290, 40); fs(c, (.22, .28, .5))  # blanket over
    if ghost > 0:  # something under the blanket on the left
        c.save(); c.move_to(150, 1240); c.curve_to(180, 1080, 460, 1080, 500, 1240); c.close_path()
        c.set_source_rgba(.22, .28, .5, ghost); c.fill(); c.restore()
        for dx in (-35, 35):
            c.set_source_rgba(1, 1, 1, ghost); c.arc(320 + dx, 1160, 13, 0, 7); c.fill()
            c.set_source_rgba(*RED, ghost); c.arc(320 + dx, 1160, 5, 0, 7); c.fill()
def speaker(c, x, y, t, col=CYAN, glow=1.0):
    rr(c, x - 85, 1260, 170, 190, 10); fs(c, (.14, .1, .09))  # nightstand
    rr(c, x - 50, y - 70, 100, 140, 30); fs(c, (.15, .16, .2))
    g = cairo.RadialGradient(x, y - 70, 0, x, y - 70, 160); g.add_color_stop_rgba(0, *col, .55 * glow); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y - 70, 160, 0, 7); c.fill()
    c.set_source_rgba(*col, glow); c.set_line_width(10); c.save(); c.translate(x, y - 66); c.scale(1, .3); c.arc(0, 0, 44, 0, 7); c.restore(); c.stroke()
def bubble(c, text, x, y, col, pop):
    if pop <= 0: return
    font(c, 44); e = c.text_extents(text); w, h = e.width + 60, 100
    c.save(); c.translate(x, y); s = .6 + .4 * ease(pop); c.scale(s, s)
    rr(c, -w / 2, -h / 2, w, h, 40); fs(c, (1, 1, 1), 5)
    c.move_to(w / 2 - 70, h / 2 - 2); c.line_to(w / 2 - 20, h / 2 + 50); c.line_to(w / 2 - 120, h / 2 - 2); c.set_source_rgb(1, 1, 1); c.fill()
    c.set_source_rgb(*col); c.move_to(-e.width / 2 - e.x_bearing, 16); c.show_text(text); c.restore()
def phone(c, t, mode, lt):
    rr(c, 220, 380, 640, 1180, 70); fs(c, (.08, .08, .1), 10)
    rr(c, 250, 420, 580, 1100, 50); c.set_source_rgb(.95, .96, .98); c.fill()
    c.set_source_rgb(.1, .1, .15); font(c, 46); c.move_to(290, 520); c.show_text("Voice Profiles" if mode == 0 else "Voice sample")
    if mode == 0:
        rows = [("Daniel", "created 2 years ago", (.25, .5, .95)), ("Sarah", "created 3:12 AM", RED)]
        for i, (n, s, col) in enumerate(rows):
            a = ease((lt - .3 - i * .8) / .4); y = 600 + i * 220
            if a <= 0: continue
            rr(c, 280, y, 520, 180, 30); c.set_source_rgba(1, 1, 1, a); c.fill_preserve()
            c.set_source_rgba(*(col if i else (.8, .8, .85)), a); c.set_line_width(6 if i else 3); c.stroke()
            c.set_source_rgba(*col, a); c.arc(370, y + 90, 50, 0, 7); c.fill()
            c.set_source_rgba(1, 1, 1, a); font(c, 54); c.move_to(352, y + 110); c.show_text("?" if i else "D")
            c.set_source_rgba(.1, .1, .15, a); font(c, 48); c.move_to(450, y + 85); c.show_text(n)
            c.set_source_rgba(*(col if i else (.4, .4, .45)), a); font(c, 32, i == 1); c.move_to(450, y + 135); c.show_text(s)
        if lt > 3:  # pulse warning
            p = .5 + .5 * math.sin(t * 8); c.set_source_rgba(*RED, p); font(c, 120); c.move_to(500, 1300); c.show_text("!")
    else:
        rr(c, 280, 600, 520, 180, 30); c.set_source_rgb(1, .93, .93); c.fill()
        c.set_source_rgb(*RED); c.arc(370, 690, 50, 0, 7); c.fill(); c.set_source_rgb(1, 1, 1); font(c, 54); c.move_to(352, 710); c.show_text("?")
        c.set_source_rgb(.1, .1, .15); font(c, 48); c.move_to(450, 705); c.show_text("Sarah")
        random.seed(int(t * 12))
        for i in range(24):
            hgt = 20 + random.random() * 200 * (.4 + .6 * abs(math.sin(t * 3 + i)))
            c.set_source_rgb(*RED); rr(c, 300 + i * 20, 1050 - hgt / 2, 12, hgt, 6); c.fill()
        c.set_source_rgb(.4, .4, .45); font(c, 34, False); c.move_to(330, 1400); c.show_text("whispering...  0:%02d" % (int(lt) % 60))
def closet(c, t, lt, crack):
    c.set_source_rgb(.04, .04, .06); c.paint()
    # ceiling perspective
    c.set_source_rgb(.18, .17, .2); c.move_to(0, 0); c.line_to(W, 0); c.line_to(900, 900); c.line_to(180, 900); c.close_path(); c.fill()
    c.set_source_rgb(.1, .1, .12); c.move_to(0, 0); c.line_to(180, 900); c.line_to(180, H); c.line_to(0, H); c.fill()
    c.move_to(W, 0); c.line_to(900, 900); c.line_to(900, H); c.line_to(W, H); c.fill()
    # flashlight cone
    sw = math.sin(lt * 1.3) * 60
    g = cairo.RadialGradient(540 + sw, 470, 10, 540 + sw, 470, 330); g.add_color_stop_rgba(0, 1, .97, .8, .75); g.add_color_stop_rgba(1, 1, .97, .8, 0)
    c.set_source(g); c.move_to(700, H); c.line_to(200 + sw, 300); c.line_to(880 + sw, 300); c.close_path(); c.fill()
    c.set_source(g); c.arc(540 + sw, 470, 330, 0, 7); c.fill()
    # panel
    c.set_source_rgb(*INK); c.set_line_width(8); c.rectangle(400, 340, 280, 240); c.stroke()
    random.seed(4)
    for k in range(int(14 * crack)):
        x, y = 400 + random.random() * 280, 340 + random.random() * 240
        c.set_line_width(4); c.move_to(x, y)
        for _ in range(4): x += random.uniform(-40, 40); y += random.uniform(-40, 40); c.line_to(x, y)
        c.stroke()
    if crack > .9:  # fingers through the gap
        a = ease((lt - 2) / 1.5)
        for i in range(4):
            c.set_source_rgba(.75, .7, .65, a); rr(c, 470 + i * 38, 560, 26, 50 + 25 * a, 12); c.fill()

# ---------- scene direction ----------
def draw(c, t):
    i = line_at(t); l = TIM[min(i, len(TIM) - 1)]; lt = t - l["start"]
    c.save()
    z = 1 + .04 * ((t % 12) / 12); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if i <= 6 or 18 <= i:
        night = i >= 18
        c.translate(0, -260)
        room(c, t, dark=1 if night else 0)
        scared = 1 if i in (6, 19) else (.4 if night else 0)
        ghost = ease((t - TIM[19]["start"] - .5) / 2) if i >= 19 else 0
        bed(c, t, eyes_open=0 if i in (3,) and lt < .6 else 1, scared=scared, ghost=ghost)
        speaker(c, 960, 1240, t, RED if night else CYAN, 1 if i in (1, 3, 6, 18, 19) else .5)
        if i == 3: bubble(c, "Goodnight, Sarah.", 640, 880, (.1, .5, .8), lt * 3)
        if i == 6: bubble(c, "Goodnight, Sarah.", 600, 760, (.1, .5, .8), 1); bubble(c, "Goodnight, Daniel.", 640, 900, (.1, .5, .8), (lt - 1.2) * 3)
        if i == 4:
            font(c, 70); c.set_source_rgb(1, 1, 1); c.move_to(520, 900); c.show_text("?")
        if i >= 19: bubble(c, "My turn to sleep on the left.", 560, 860, (.8, .05, .1), lt * 3)
    elif i <= 12:
        c.set_source_rgb(.05, .06, .1); c.paint(); c.translate(0, -130)
        phone(c, t, 0 if i <= 11 else 1, t - TIM[7]["start"] if i <= 11 else lt)
    elif i <= 14:  # police at the door
        c.set_source_rgb(.04, .05, .09); c.paint()
        p = math.sin(t * 6) > 0
        c.set_source_rgba(*((1, .1, .1) if p else (.2, .3, 1)), .35); c.rectangle(0, 0, W, H); c.fill()
        rr(c, 300, 500, 480, 1000, 10); fs(c, (.15, .1, .08))  # doorway
        c.set_source_rgb(.06, .08, .2); c.arc(540, 820, 95, 0, 7); c.fill()  # officer head
        rr(c, 440, 700, 200, 50, 10); c.set_source_rgb(.04, .05, .12); c.fill()  # cap
        rr(c, 400, 920, 280, 580, 60); c.fill()
        c.set_source_rgb(1, .85, .2); c.arc(600, 1010, 18, 0, 7); c.fill()  # badge
    else:
        closet(c, t, t - TIM[15]["start"], crack=ease((t - TIM[17]["start"]) / 1.8) if i >= 17 else .1)
    c.restore()
    # vignette
    g = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1200); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .8)
    c.set_source(g); c.paint()
    # top tag
    rr(c, 300, 120, 480, 76, 38); c.set_source_rgb(.75, .05, .1); c.fill(); font(c, 38); c.set_source_rgb(1, 1, 1)
    e = c.text_extents("60-SECOND HORROR"); c.move_to(540 - e.width / 2 - e.x_bearing, 172); c.show_text("60-SECOND HORROR")
    # caption
    text = l["text"] if t < l["end"] + .4 or t < END - 2.4 else ""
    if t > TIM[-1]["end"] + .4: text = "Follow for tomorrow's story."
    caption(c, text, t - (l["start"] if text == l["text"] else TIM[-1]["end"] + .4), quote='"' in text)
def caption(c, text, age, quote):
    if not text: return
    font(c, 70); words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if c.text_extents(trial).x_advance > 920 and cur: lines.append(cur); cur = w
        else: cur = trial
    lines.append(cur)
    s = .85 + .15 * ease(age / .15)
    c.save(); c.translate(W / 2, 1640 - 45 * (len(lines) - 1)); c.scale(s, s)
    for k, ln in enumerate(lines):
        e = c.text_extents(ln); c.move_to(-e.x_advance / 2, k * 90); c.text_path(ln)
    c.set_source_rgb(0, 0, 0); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgb(*((1, .85, .3) if quote else (1, 1, 1))); c.fill(); c.restore()

def chunk(k):
    n = int(END * FPS); a, b = n * k // 4, n * (k + 1) // 4
    out = f"{WORK}/part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", out], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b):
        c = cairo.Context(surf); draw(c, f / FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    if len(sys.argv) > 3:  # preview stills: ep01.py work out.png t
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw(cairo.Context(s), float(sys.argv[3])); s.write_to_png(sys.argv[2]); sys.exit()
    parts = Pool(4).map(chunk, range(4))
    open(f"{WORK}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    out = os.path.join(os.path.dirname(__file__), "..", "videos", "ep01_goodnight.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{WORK}/list.txt", "-i", f"{WORK}/vo.wav",
                    "-filter_complex", "[1:a]loudnorm=I=-14,apad[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("done", out)
