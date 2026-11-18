"""Day 2 - Could you survive Jurassic Park? Code-drawn cartoon, reuses helpers from cartoon.py."""
import math, os, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairo
from cartoon import (W, H, FPS, INK, SKIN, SHORTS, HAIR, RED, YEL, hx, ease, lerp, fill_stroke,
                     label, gauge, burst, walker)

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, OUT = f"{R}/audio", f"{R}/build_jp"
os.makedirs(OUT, exist_ok=True)
TEMPO = 1.07
CUTS = [0, 2.55, 6.1, 14.0, 24.75, 29.3, 32.1, 36.5, 38.24]
CARDS = [("YOU > T. REX", "probably"), ("COULD YOU SURVIVE JURASSIC PARK?", ""),
         ("SECOND 1", "don't freeze"), ("SECOND 5", "RUN"), ("SECOND 10", "you can sprint faster"),
         ("VERDICT: YOU'D SURVIVE", ""), ("THE REAL VELOCIRAPTOR", "turkey-sized"),
         ("COMMENT THE NEXT MOVIE", "")]

REX, REXB, REXD = hx("#5E8C4A"), hx("#B5CF86"), hx("#3F6633")
SHIRT = hx("#2E86DE")

def limb(ctx, pts, w, col, lw=6):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.set_source_rgba(*INK); ctx.set_line_width(w + 2 * lw); ctx.stroke_preserve()
    ctx.set_source_rgba(*col); ctx.set_line_width(w); ctx.stroke()

def rex_leg(ctx, ph, col):
    a = 0.65 * math.sin(ph)
    hip = (0, 10)
    knee = (hip[0] + 85 * math.sin(a) + 25, hip[1] + 75 * math.cos(a))
    lift = max(0, math.cos(ph)) * 30
    ankle = (knee[0] - 40, knee[1] + 70 - lift)
    toe = (ankle[0] + 55, ankle[1] + 8)
    limb(ctx, [hip, knee], 58, col); limb(ctx, [knee, ankle, toe], 30, col)

def trex(ctx, x, y, s, t, run_speed=9.0, mouth=0.0, facing=1.0):
    """Hip at (x, y); feet reach about y + 165*s."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s * facing, s)
    ph = t * run_speed
    bob = -abs(math.sin(ph)) * 8 if run_speed else 0
    ctx.translate(0, bob)
    lw = 6
    rex_leg(ctx, ph + math.pi, REXD)
    ctx.save(); ctx.rotate(0.06 * math.sin(ph))  # tail
    ctx.move_to(-20, -55); ctx.curve_to(-120, -62, -230, -34, -330, -8); ctx.curve_to(-230, 6, -120, 26, -20, 40); ctx.close_path()
    fill_stroke(ctx, REX, lw); ctx.restore()
    ctx.move_to(-45, -40); ctx.curve_to(0, -110, 90, -120, 140, -150)  # body + neck
    ctx.line_to(178, -112); ctx.curve_to(160, -50, 120, 20, 40, 45); ctx.curve_to(-10, 55, -50, 30, -45, -40); ctx.close_path()
    fill_stroke(ctx, REX, lw)
    ctx.move_to(150, -100); ctx.curve_to(130, -40, 100, 20, 40, 40); ctx.curve_to(80, 0, 110, -50, 150, -100); ctx.close_path()
    ctx.set_source_rgba(*REXB); ctx.fill()
    for sx in (-10, 30, 70):  # stripes
        ctx.move_to(sx, -88 + (sx * 0.1)); ctx.line_to(sx + 14, -60); ctx.set_source_rgba(*REXD); ctx.set_line_width(9); ctx.stroke()
    limb(ctx, [(125, -45), (155, -25), (170, -35)], 14, REX, 5)  # tiny arm
    rex_leg(ctx, ph, REX)
    # head
    ctx.save(); ctx.translate(170, -132)
    ctx.save(); ctx.rotate(0.55 * mouth)  # lower jaw
    ctx.move_to(0, 0); ctx.line_to(118, 2); ctx.curve_to(120, 18, 100, 26, 10, 24); ctx.close_path()
    fill_stroke(ctx, REXB, lw)
    for k in range(5):
        tx = 30 + k * 18
        ctx.move_to(tx - 6, 2); ctx.line_to(tx, -9); ctx.line_to(tx + 6, 2); ctx.close_path(); fill_stroke(ctx, (1, 1, 1, 1), 2.5)
    ctx.restore()
    ctx.move_to(-30, 4); ctx.curve_to(-30, -50, 30, -66, 90, -56); ctx.curve_to(128, -50, 140, -30, 138, 4); ctx.close_path()
    fill_stroke(ctx, REX, lw)
    for k in range(6):
        tx = 22 + k * 19
        ctx.move_to(tx - 6, 3); ctx.line_to(tx, 15); ctx.line_to(tx + 6, 3); ctx.close_path(); fill_stroke(ctx, (1, 1, 1, 1), 2.5)
    ctx.arc(40, -30, 9, 0, 2 * math.pi); ctx.set_source_rgba(*YEL); ctx.fill_preserve(); ctx.set_source_rgba(*INK); ctx.set_line_width(3); ctx.stroke()
    ctx.rectangle(38, -38, 4, 16); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.move_to(22, -48); ctx.line_to(60, -40); ctx.set_line_width(8); ctx.stroke()
    ctx.arc(126, -32, 4, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.restore()

def runner(ctx, x, y, s, t, speed=11.0, facing=1.0, frozen=False):
    """Side-view running person, hip at (x, y); feet at about y + 95*s."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s * facing, s)
    ph = 0 if frozen else t * speed
    lean = 0 if frozen else 0.25
    for k, col in ((math.pi, hx("#C99A78")), (0, SKIN)):
        a = 0.8 * math.sin(ph + k)
        knee = (45 * math.sin(a), 48 * math.cos(a))
        foot = (knee[0] - 30 * max(0, math.sin(-(ph + k))) - 5, knee[1] + 45)
        limb(ctx, [(0, 0), knee, foot], 15, col, 4)
    ctx.save(); ctx.rotate(lean)
    for k, col in ((0, hx("#C99A78")), (math.pi, SKIN)):
        a = 0.9 * math.sin(ph + k)
        elbow = (34 * math.sin(a), -62 + 30 * math.cos(a))
        hand = (elbow[0] + 26, elbow[1] - 12)
        limb(ctx, [(0, -78), elbow, hand], 12, col, 4)
        if k == 0:
            ctx.rectangle(-22, -95, 44, 98); fill_stroke(ctx, SHIRT, 5)
            ctx.rectangle(-23, -10, 46, 26); fill_stroke(ctx, SHORTS, 5)
    ctx.arc(4, -122, 25, 0, 2 * math.pi); fill_stroke(ctx, SKIN, 5)
    ctx.arc(4, -122, 25, math.pi, 1.95 * math.pi); ctx.close_path(); fill_stroke(ctx, HAIR, 5)
    ctx.arc(16, -122, 3.5, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.restore()
    ctx.restore()

def turkey(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    cols = [hx("#8B4513"), hx("#D2691E"), hx("#F4A460")]
    for i in range(9):  # tail fan
        a = math.pi + 0.35 + i * 0.29
        ctx.move_to(-20, -80); ctx.line_to(-20 + 120 * math.cos(a - 0.15), -80 + 120 * math.sin(a - 0.15))
        ctx.line_to(-20 + 125 * math.cos(a + 0.15), -80 + 125 * math.sin(a + 0.15)); ctx.close_path()
        fill_stroke(ctx, cols[i % 3], 4)
    limb(ctx, [(-5, -30), (-10, 0), (5, 2)], 7, hx("#E8A33A"), 3)
    limb(ctx, [(15, -30), (20, 0), (35, 2)], 7, hx("#E8A33A"), 3)
    ctx.save(); ctx.translate(0, -65); ctx.scale(1.2, 0.9); ctx.arc(0, 0, 48, 0, 2 * math.pi); ctx.restore()
    fill_stroke(ctx, hx("#6B3A1F"), 5)
    limb(ctx, [(35, -85), (50, -125)], 16, hx("#9DB4C8"), 4)
    ctx.arc(52, -132, 16, 0, 2 * math.pi); fill_stroke(ctx, hx("#9DB4C8"), 4)
    ctx.move_to(66, -134); ctx.line_to(84, -128); ctx.line_to(66, -124); ctx.close_path(); fill_stroke(ctx, YEL, 3)
    ctx.arc(62, -112, 8, 0, 2 * math.pi); fill_stroke(ctx, RED, 3)
    ctx.arc(55, -137, 3, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.restore()

def raptor(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    body, dark = hx("#C8823A"), hx("#7A4A1E")
    ph = t * 3
    limb(ctx, [(0, -45), (-12, -18), (6, 0), (24, 2)], 9, dark, 3)
    ctx.move_to(-20, -60); ctx.curve_to(-80, -70, -140, -60, -190, -50); ctx.curve_to(-140, -42, -80, -36, -20, -38); ctx.close_path()
    fill_stroke(ctx, body, 4)
    for k in range(5):  # feathers on tail
        fx = -60 - k * 25
        ctx.move_to(fx, -58); ctx.line_to(fx - 14, -72); ctx.set_source_rgba(*dark); ctx.set_line_width(5); ctx.stroke()
    ctx.save(); ctx.translate(5, -55); ctx.scale(1.4, 0.8); ctx.arc(0, 0, 32, 0, 2 * math.pi); ctx.restore()
    fill_stroke(ctx, body, 4)
    limb(ctx, [(28, -70), (50, -100 + 3 * math.sin(ph))], 12, body, 4)
    ctx.move_to(40, -100); ctx.line_to(92, -98); ctx.line_to(90, -86); ctx.line_to(42, -84); ctx.close_path()
    fill_stroke(ctx, body, 4)
    ctx.arc(55, -96, 3, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    limb(ctx, [(25, -50), (40, -40), (48, -48)], 6, dark, 3)
    limb(ctx, [(10, -45), (-2, -18), (16, 0), (34, 2)], 9, body, 3)
    ctx.move_to(16, 0); ctx.curve_to(18, -14, 28, -14, 30, -8); ctx.set_source_rgba(*INK); ctx.set_line_width(4); ctx.stroke()  # sickle claw
    ctx.restore()

# ---------- backgrounds ----------
def jungle(ctx, t, scroll=0.0, night=False):
    g = cairo.LinearGradient(0, 0, 0, H)
    if night:
        g.add_color_stop_rgb(0, *hx("#0B1426")[:3]); g.add_color_stop_rgb(1, *hx("#16263A")[:3])
    else:
        g.add_color_stop_rgb(0, *hx("#9FD3A8")[:3]); g.add_color_stop_rgb(0.6, *hx("#E9F2C0")[:3]); g.add_color_stop_rgb(1, *hx("#E9F2C0")[:3])
    ctx.set_source(g); ctx.paint()
    layers = [(0.25, 1080, "#2F5D3A" if not night else "#0F2218", 170), (0.55, 1180, "#3E7A45" if not night else "#13291D", 140)]
    for speed, base, col, r in layers:
        off = (scroll * speed) % (r * 2.4)
        ctx.set_source_rgba(*hx(col))
        for i in range(-2, 9):
            cx = i * r * 2.4 - off
            ctx.arc(cx, base - r * 0.8, r, 0, 2 * math.pi); ctx.fill()
            ctx.arc(cx + r * 1.1, base - r * 0.3, r * 0.8, 0, 2 * math.pi); ctx.fill()
        ctx.rectangle(0, base - r * 0.5, W, H); ctx.fill()
    ctx.rectangle(0, 1480, W, H - 1480); ctx.set_source_rgba(*hx("#7A5A35" if not night else "#20180F")); ctx.fill()
    off = scroll % 120
    for i in range(-1, 11):
        gx = i * 120 - off
        ctx.move_to(gx, 1480); ctx.line_to(gx + 20, 1440); ctx.line_to(gx + 40, 1480)
        ctx.set_source_rgba(*hx("#5C8A3A" if not night else "#1B3020")); ctx.fill()

def fence(ctx, t):
    for px in (90, 400, 710, 1020):
        ctx.rectangle(px - 18, 700, 36, 900); fill_stroke(ctx, hx("#6B7280"), 6)
    for wy in range(760, 1560, 110):
        ctx.move_to(0, wy); ctx.line_to(W, wy + 6); ctx.set_source_rgba(*hx("#AEB6C2")); ctx.set_line_width(5); ctx.stroke()
    if int(t * 6) % 5 == 0:
        sx, sy = 400 + 20 * math.sin(t * 40), 980
        for k in range(6):
            a = k * math.pi / 3 + t * 10
            ctx.move_to(sx, sy); ctx.line_to(sx + 45 * math.cos(a), sy + 45 * math.sin(a))
            ctx.set_source_rgba(*YEL); ctx.set_line_width(5); ctx.stroke()

# ---------- scenes ----------
def s_hook(ctx, t, d):
    jungle(ctx, t, scroll=t * 520)
    gap = lerp(240, 470, ease(t / d))
    runner(ctx, 560 + gap * 0.45, 1385, 1.15, t, speed=13)
    trex(ctx, 560 - gap * 0.55, 1300, 0.95, t, run_speed=7, mouth=0.4 + 0.3 * math.sin(t * 5))

def s_question(ctx, t, d):
    jungle(ctx, t, night=True)
    p = ease(t / d)
    ctx.save(); ctx.translate(0, lerp(80, 0, p))
    trex(ctx, 420, 1180, lerp(1.25, 1.45, p), t, run_speed=0, mouth=0.15 + 0.15 * math.sin(t * 2))
    ctx.restore()
    fence(ctx, t)
    v = cairo.RadialGradient(W / 2, 1100, 300, W / 2, 1100, 1200)
    v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.set_source(v); ctx.paint()

def icon_badge(ctx, x, y, kind, pop):
    if pop <= 0:
        return
    sc = 0.5 + 0.5 * ease(pop * 3)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.arc(0, 0, 95, 0, 2 * math.pi); fill_stroke(ctx, (1, 1, 1, 1), 7)
    if kind == "nose":
        ctx.move_to(-10, -55); ctx.curve_to(10, -10, 45, 20, 20, 35); ctx.curve_to(0, 45, -20, 40, -35, 30)
        ctx.set_source_rgba(*INK); ctx.set_line_width(10); ctx.stroke()
        for k in range(3):
            ctx.move_to(-55, -20 + k * 22); ctx.line_to(-80, -26 + k * 22); ctx.set_line_width(6); ctx.stroke()
    else:
        ctx.save(); ctx.scale(1.6, 1); ctx.arc(0, 0, 36, 0, 2 * math.pi); ctx.restore()
        fill_stroke(ctx, (1, 1, 1, 1), 8)
        ctx.arc(0, 0, 24, 0, 2 * math.pi); ctx.set_source_rgba(*YEL); ctx.fill()
        ctx.arc(0, 0, 11, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.arc(62, 62, 28, 0, 2 * math.pi); fill_stroke(ctx, hx("#2BB673"), 5)
    ctx.move_to(48, 62); ctx.line_to(58, 74); ctx.line_to(78, 50); ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(8); ctx.stroke()
    ctx.restore()

def s_second1(ctx, t, d):
    jungle(ctx, t)
    sniff = math.sin(t * 7) * 6
    trex(ctx, 120, 1260 + sniff, 1.35, t, run_speed=0, mouth=0.05)
    for k in range(3):  # sniff lines at the nostril
        ph = (t * 2 + k * 0.33) % 1
        nx = 120 + (170 + 126) * 1.35 + 20 + ph * 60
        ctx.move_to(nx, 1260 - 170 * 1.35 + k * 18); ctx.line_to(nx + 30, 1260 - 175 * 1.35 + k * 18)
        ctx.set_source_rgba(0.08, 0.13, 0.16, 1 - ph); ctx.set_line_width(6); ctx.stroke()
    runner(ctx, 850, 1330, 1.35, t, frozen=True, facing=-1)
    ctx.arc(850, 1500, 105, math.pi, 2 * math.pi); ctx.close_path(); fill_stroke(ctx, hx("#4C9A52"), 6)  # small bush in front
    if t > 1.4:  # big red X over the frozen person
        pop = ease((t - 1.4) * 4)
        ctx.save(); ctx.translate(850, 1250); ctx.scale(pop, pop)
        ctx.move_to(-90, -90); ctx.line_to(90, 90); ctx.move_to(90, -90); ctx.line_to(-90, 90)
        ctx.set_source_rgba(*INK); ctx.set_line_width(40); ctx.stroke_preserve()
        ctx.set_source_rgba(*RED); ctx.set_line_width(26); ctx.stroke(); ctx.restore()
    icon_badge(ctx, 250, 760, "nose", t - 4.9)
    icon_badge(ctx, 520, 760, "eye", t - 5.8)

def s_second5(ctx, t, d):
    jungle(ctx, t, scroll=t * 300)
    v = min(20, 20 * ease((t - 0.8) / 5.8))
    strain = t > 7.4
    if strain:
        v = 20 + 3 * abs(math.sin(t * 20)) * min(1, (t - 7.4) * 3)
    trex(ctx, 470, 1070, 0.8, t, run_speed=6.5, mouth=0.3)
    if t > 8.0:
        burst(ctx, 600, 1230, 125, "CRACK!", 46, t - 8.0)
    ctx.set_source_rgba(0, 0, 0, 0.35); ctx.rectangle(0, 1340, W, H); ctx.fill()
    gauge(ctx, W / 2, 1700, 280, v)
    label(ctx, "T. REX TOP SPEED (2017 study)", W / 2, 1360, 40, color=YEL)

def s_second10(ctx, t, d):
    jungle(ctx, t, scroll=t * 380)
    gap = lerp(260, 560, ease(t / d))
    runner(ctx, 540 + gap * 0.5, 1180, 1.0, t, speed=14)
    trex(ctx, 540 - gap * 0.5, 1110, 0.7, t, run_speed=6.5, mouth=0.3)
    ctx.set_source_rgba(0, 0, 0, 0.35); ctx.rectangle(0, 1340, W, H); ctx.fill()
    gauge(ctx, W / 2, 1700, 280, 25 * ease(t / 1.4))
    label(ctx, "YOU, SPRINTING", W / 2, 1360, 44, color=YEL)

def s_verdict(ctx, t, d):
    jungle(ctx, t, scroll=t * 250)
    trex(ctx, 330, 1290, 0.95, t, run_speed=2.5, mouth=0.6 + 0.1 * math.sin(t * 4))
    for k in range(3):  # tired puffs
        ph = (t * 1.2 + k * 0.33) % 1
        ctx.arc(330 + 300 * 0.95 + ph * 80, 1290 - 150 * 0.95 - ph * 60, 14 + ph * 20, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.7 * (1 - ph)); ctx.fill()
    runner(ctx, lerp(800, 1250, ease(t / d)), 1385, 1.0, t, speed=13)

def s_raptor(ctx, t, d):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hx("#F7E8C8")[:3]); g.add_color_stop_rgb(1, *hx("#E2C58F")[:3])
    ctx.set_source(g); ctx.paint()
    ctx.rectangle(0, 1560, W, H); ctx.set_source_rgba(*hx("#B8955E")); ctx.fill()
    for i in range(6):  # height grid
        yy = 1560 - i * 140
        ctx.move_to(40, yy); ctx.line_to(W - 40, yy); ctx.set_source_rgba(0, 0, 0, 0.08); ctx.set_line_width(3); ctx.stroke()
    pops = [ease((t - k * 0.5) * 2.5) for k in range(3)]
    if pops[0] > 0:
        walker(ctx, 150, 1560, 1.55 * pops[0], t, moving=False)
        label(ctx, "YOU", 150, 1640, 40)
    if pops[1] > 0:
        turkey(ctx, 420, 1560, 1.45 * pops[1])
        label(ctx, "TURKEY", 430, 1640, 40)
    if pops[2] > 0:
        raptor(ctx, 820, 1560, 1.3 * pops[2], t)
        label(ctx, "VELOCIRAPTOR", 800, 1640, 40, color=YEL)
    if t > 2.0:
        label(ctx, "the movie ones were based on a bigger dinosaur", W / 2, 1760, 38, color=hx("#7A4A1E"), outline=False)

def s_cta(ctx, t, d):
    jungle(ctx, t, night=True)
    ctx.set_source_rgba(0, 0, 0, 0.3); ctx.paint()
    b = 30 * abs(math.sin(t * 6))
    ctx.save(); ctx.translate(700 + b, 1180)
    ctx.move_to(-200, -40); ctx.line_to(40, -40); ctx.line_to(40, -100); ctx.line_to(170, 0)
    ctx.line_to(40, 100); ctx.line_to(40, 40); ctx.line_to(-200, 40); ctx.close_path()
    fill_stroke(ctx, YEL, 8); ctx.restore()
    ctx.save(); ctx.translate(380, 1500)
    ctx.arc(0, 0, 130, 0, 2 * math.pi); fill_stroke(ctx, (1, 1, 1, 1), 8)
    ctx.move_to(-60, 100); ctx.line_to(-110, 190); ctx.line_to(-10, 120); ctx.close_path(); fill_stroke(ctx, (1, 1, 1, 1), 8)
    for cx in (-40, 0, 40):
        ctx.arc(cx, 0, 14, 0, 7); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.restore()

SCENES = [s_hook, s_question, s_second1, s_second5, s_second10, s_verdict, s_raptor, s_cta]

def render(i):
    d = (CUTS[i + 1] - CUTS[i]) / TEMPO
    n = round(d * FPS)
    big, small = CARDS[i]
    cardp = f"{OUT}/card{i}.png"
    subprocess.run(["python3", "-I", f"{R}/tools/text_card.py", cardp, big] + ([small] if small else []), check=True)
    card = cairo.ImageSurface.create_from_png(cardp)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    out = f"{OUT}/scene{i}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        ctx = cairo.Context(surf)
        ctx.set_source_rgb(0, 0, 0); ctx.paint()
        SCENES[i](ctx, t, d)
        ctx.set_source_surface(card, 0, 0); ctx.paint()
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait()
    return out

if __name__ == "__main__":
    with Pool(4) as p:
        p.map(render, range(len(SCENES)))
    with open(f"{OUT}/list.txt", "w") as f:
        f.writelines(f"file '{OUT}/scene{i}.mp4'\n" for i in range(len(SCENES)))
    final = f"{R}/videos/day02_jurassic_park_cartoon.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
                    "-i", f"{A}/day02_jurassic_park_vo.mp3", "-filter_complex", f"[1:a]atempo={TEMPO},loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-shortest", final], check=True)
    print(final)
