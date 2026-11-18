"""Code-drawn 2D cartoon Reel for "Could you survive Jaws?".
Renders 9 scenes with cairo, overlays the existing text cards, muxes the voiceover.
Usage: python3 -I reels/tools/cartoon.py   (needs pycairo + ffmpeg; paths are relative to this file)
"""
import math, os, random, subprocess, sys
from multiprocessing import Pool
import cairo

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, OUT = f"{R}/audio", f"{R}/build_cartoon"
os.makedirs(OUT, exist_ok=True)
W, H, FPS, TEMPO = 1080, 1920, 30, 1.07
CUTS = [0, 3.35, 5.5, 9.0, 14.8, 22.0, 27.3, 33.0, 38.9, 40.4]  # voiceover beat boundaries
CARDS = [("40 KM/H", "a great white"), ("YOU: 4 KM/H", ""), ("COULD YOU SURVIVE JAWS?", ""),
         ("SECOND 1", "it attacks from below"), ("SECOND 2", "usually just one bite"),
         ("SECOND 10", "hit the eyes & gills"), ("MINUTE 5", "stop the bleeding"),
         ("VERDICT: YOU'D PROBABLY SURVIVE", "lightning kills more people"), ("COMMENT THE NEXT MOVIE", "")]

def hx(c, a=1.0):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

INK = hx("#14202A")
SHARK, BELLY, MOUTH = hx("#7D8E9B"), hx("#EEF2F4"), hx("#7A1020")
SKIN, SHORTS, HAIR = hx("#F2C29B"), hx("#E63946"), hx("#3B2A20")
RED, YEL = hx("#E63946"), hx("#FFD23F")

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def lerp(a, b, x):
    return a + (b - a) * x

def fill_stroke(ctx, fill, lw, stroke=INK):
    ctx.set_source_rgba(*fill); ctx.fill_preserve()
    ctx.set_source_rgba(*stroke); ctx.set_line_width(lw); ctx.stroke()

def font(ctx, size):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)

def label(ctx, text, x, y, size, color=(1, 1, 1, 1), outline=True):
    font(ctx, size)
    ext = ctx.text_extents(text)
    ctx.move_to(x - ext.width / 2 - ext.x_bearing, y)
    ctx.text_path(text)
    if outline:
        ctx.set_source_rgba(*INK); ctx.set_line_width(size * 0.12); ctx.stroke_preserve()
    ctx.set_source_rgba(*color); ctx.fill()

# ---------- characters ----------
def shark_side(ctx, x, y, s, facing=1.0, mouth=0.0, wig=0.0, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s * facing, s)
    lw = 6 / s
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # tail
    ctx.save(); ctx.translate(-105, 0); ctx.rotate(0.28 * math.sin(wig))
    ctx.move_to(0, -8); ctx.curve_to(-25, -20, -50, -55, -64, -78)
    ctx.curve_to(-52, -32, -46, -12, -36, 0)
    ctx.curve_to(-46, 16, -52, 32, -60, 52); ctx.curve_to(-40, 36, -20, 18, 0, 8); ctx.close_path()
    fill_stroke(ctx, SHARK, lw); ctx.restore()
    # dorsal + pectoral fins
    ctx.move_to(-18, -36); ctx.curve_to(-6, -70, 6, -96, 16, -104); ctx.curve_to(16, -72, 26, -50, 42, -36); ctx.close_path()
    fill_stroke(ctx, SHARK, lw)
    ctx.move_to(18, 26); ctx.curve_to(2, 50, -18, 76, -30, 88); ctx.curve_to(2, 72, 32, 46, 48, 28); ctx.close_path()
    fill_stroke(ctx, SHARK, lw)
    # body
    def body():
        ctx.move_to(132, 6); ctx.curve_to(112, -30, 62, -46, 0, -43); ctx.curve_to(-50, -39, -90, -21, -110, -7)
        ctx.line_to(-110, 8); ctx.curve_to(-80, 26, -30, 46, 20, 45); ctx.curve_to(70, 43, 116, 31, 132, 6); ctx.close_path()
    body(); ctx.set_source_rgba(*SHARK); ctx.fill()
    ctx.move_to(130, 9); ctx.curve_to(112, 31, 70, 43, 20, 45); ctx.curve_to(-30, 46, -80, 26, -110, 8)
    ctx.curve_to(-62, 12, -12, 22, 22, 14); ctx.curve_to(54, 6, 84, 8, 130, 9); ctx.close_path()
    ctx.set_source_rgba(*BELLY); ctx.fill()
    body(); ctx.set_source_rgba(*INK); ctx.set_line_width(lw); ctx.stroke()
    # gills
    ctx.set_line_width(lw * 0.7)
    for gx in (44, 54, 64):
        ctx.move_to(gx, -18); ctx.curve_to(gx - 6, -6, gx - 6, 6, gx, 16); ctx.stroke()
    # mouth
    if mouth < 0.08:
        ctx.move_to(124, 16); ctx.curve_to(108, 25, 86, 27, 70, 22); ctx.set_line_width(lw * 0.8); ctx.stroke()
        for tx in (114, 103, 92, 81):
            ctx.move_to(tx - 4, 21); ctx.line_to(tx, 29); ctx.line_to(tx + 4, 21); ctx.close_path()
            fill_stroke(ctx, (1, 1, 1, 1), lw * 0.4)
    else:
        top = (128, 10); hinge = (66, 18); low = (120, 12 + 62 * mouth)
        ctx.move_to(*top); ctx.line_to(*hinge); ctx.line_to(*low); ctx.close_path()
        fill_stroke(ctx, MOUTH, lw)
        for k in range(1, 5):
            f = k / 5.0
            px, py = lerp(top[0], hinge[0], f), lerp(top[1], hinge[1], f)
            ctx.move_to(px - 5, py); ctx.line_to(px, py + 11); ctx.line_to(px + 5, py); ctx.close_path()
            fill_stroke(ctx, (1, 1, 1, 1), lw * 0.4)
            qx, qy = lerp(hinge[0], low[0], f), lerp(hinge[1], low[1], f)
            ctx.move_to(qx - 5, qy); ctx.line_to(qx, qy - 11); ctx.line_to(qx + 5, qy); ctx.close_path()
            fill_stroke(ctx, (1, 1, 1, 1), lw * 0.4)
    # eye with angry brow
    ctx.arc(90, -13, 7.5, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.arc(92.5, -15.5, 2.4, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
    ctx.move_to(78, -26); ctx.line_to(102, -20); ctx.set_source_rgba(*INK); ctx.set_line_width(lw * 0.9); ctx.stroke()
    ctx.restore()

def shark_below(ctx, x, y, s, wig=0.0, alpha=0.92):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    col = hx("#0A1A26", alpha)
    ctx.move_to(-36, -6); ctx.line_to(-125, 46); ctx.line_to(-28, 32); ctx.close_path()
    ctx.move_to(36, -6); ctx.line_to(125, 46); ctx.line_to(28, 32); ctx.close_path()
    ctx.set_source_rgba(*col); ctx.fill()
    ctx.save(); ctx.translate(0, 130); ctx.rotate(0.18 * math.sin(wig))
    ctx.move_to(-10, 0); ctx.line_to(-48, 72); ctx.line_to(0, 38); ctx.line_to(48, 72); ctx.line_to(10, 0); ctx.close_path()
    ctx.set_source_rgba(*col); ctx.fill(); ctx.restore()
    ctx.move_to(0, -135); ctx.curve_to(48, -100, 52, 40, 0, 142); ctx.curve_to(-52, 40, -48, -100, 0, -135); ctx.close_path()
    ctx.set_source_rgba(*col); ctx.fill()
    ctx.restore()

def swimmer_below(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.set_source_rgba(*hx("#0A1A26", 0.85)); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(16)
    k = math.sin(t * 9) * 14; a = math.sin(t * 4) * 12
    for seg in [((0, -24), (0, 30)), ((0, -14), (-52, -34 + a)), ((0, -14), (52, -34 - a)),
                ((0, 30), (-18, 82 + k)), ((0, 30), (18, 82 - k))]:
        ctx.move_to(*seg[0]); ctx.line_to(*seg[1]); ctx.stroke()
    ctx.arc(0, -44, 18, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

def swimmer_side(ctx, x, y, s, t, kick=True):
    """Horizontal swimmer at the surface, head to the right. y = waterline."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    lw = 5 / s; ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    k = math.sin(t * 10) * 16 if kick else 0
    for dy in (k, -k):  # legs
        ctx.move_to(-38, 10); ctx.line_to(-105, 14 + dy)
        ctx.set_source_rgba(*INK); ctx.set_line_width(22); ctx.stroke()
        ctx.move_to(-38, 10); ctx.line_to(-105, 14 + dy)
        ctx.set_source_rgba(*SKIN); ctx.set_line_width(14); ctx.stroke()
    ctx.move_to(-45, 0); ctx.line_to(30, 0); ctx.line_to(30, 22); ctx.line_to(-45, 22); ctx.close_path()  # torso
    fill_stroke(ctx, SKIN, lw)
    ctx.rectangle(-48, -1, 26, 24); fill_stroke(ctx, SHORTS, lw)
    ang = t * 5  # arm stroke
    ctx.move_to(18, 6); ctx.line_to(18 + 55 * math.cos(ang), 6 - 55 * abs(math.sin(ang)))
    ctx.set_source_rgba(*INK); ctx.set_line_width(20); ctx.stroke()
    ctx.move_to(18, 6); ctx.line_to(18 + 55 * math.cos(ang), 6 - 55 * abs(math.sin(ang)))
    ctx.set_source_rgba(*SKIN); ctx.set_line_width(12); ctx.stroke()
    ctx.arc(52, -6, 22, 0, 2 * math.pi); fill_stroke(ctx, SKIN, lw)  # head
    ctx.arc(52, -6, 22, math.pi * 0.95, math.pi * 1.9); ctx.close_path(); fill_stroke(ctx, HAIR, lw)
    ctx.arc(62, -6, 3.5, 0, 2 * math.pi); ctx.set_source_rgba(*INK); ctx.fill()
    ctx.restore()

def walker(ctx, x, y, s, t, moving=True):
    """Standing cartoon person (beach), y = feet."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    lw = 5 / s; ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sw = math.sin(t * 7) * 18 if moving else 0
    for dx in (sw, -sw):
        ctx.move_to(0, -90); ctx.line_to(dx, 0); ctx.set_source_rgba(*INK); ctx.set_line_width(24); ctx.stroke()
        ctx.move_to(0, -90); ctx.line_to(dx, 0); ctx.set_source_rgba(*SKIN); ctx.set_line_width(15); ctx.stroke()
    ctx.rectangle(-26, -190, 52, 100); fill_stroke(ctx, SKIN, lw)
    ctx.rectangle(-28, -110, 56, 32); fill_stroke(ctx, SHORTS, lw)
    for side in (-1, 1):
        ctx.move_to(side * 24, -180); ctx.line_to(side * (40 + 8 * math.sin(t * 7)), -100)
        ctx.set_source_rgba(*INK); ctx.set_line_width(20); ctx.stroke()
        ctx.move_to(side * 24, -180); ctx.line_to(side * (40 + 8 * math.sin(t * 7)), -100)
        ctx.set_source_rgba(*SKIN); ctx.set_line_width(12); ctx.stroke()
    ctx.arc(0, -222, 32, 0, 2 * math.pi); fill_stroke(ctx, SKIN, lw)
    ctx.arc(0, -222, 32, math.pi, 2 * math.pi); ctx.close_path(); fill_stroke(ctx, HAIR, lw)
    ctx.restore()

# ---------- backgrounds ----------
rng = random.Random(7)
BUBBLES = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 22), rng.uniform(60, 160)) for _ in range(40)]

def underwater(ctx, t, surface=None, deep=False):
    top = surface if surface is not None else 0
    g = cairo.LinearGradient(0, top, 0, H)
    g.add_color_stop_rgb(0, *hx("#1D8FC2" if not deep else "#145F86")[:3]); g.add_color_stop_rgb(1, *hx("#041F33")[:3])
    ctx.set_source(g); ctx.paint()
    if surface is not None:
        sk = cairo.LinearGradient(0, 0, 0, surface)
        sk.add_color_stop_rgb(0, *hx("#7CC6EA")[:3]); sk.add_color_stop_rgb(1, *hx("#C9ECFA")[:3])
        ctx.set_source(sk); ctx.rectangle(0, 0, W, surface); ctx.fill()
        ctx.move_to(0, surface)
        for xx in range(0, W + 40, 40):
            ctx.line_to(xx, surface + 10 * math.sin(xx / 70 + t * 3))
        ctx.line_to(W, surface + 30); ctx.line_to(0, surface + 30); ctx.close_path()
        ctx.set_source_rgba(*hx("#2FA6D8")); ctx.fill()
        ctx.move_to(0, surface)
        for xx in range(0, W + 40, 40):
            ctx.line_to(xx, surface + 10 * math.sin(xx / 70 + t * 3))
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.set_line_width(6); ctx.stroke()
    for i in range(5):  # light rays
        cx = 140 + i * 210 + 40 * math.sin(t * 0.6 + i)
        ctx.move_to(cx - 30, top); ctx.line_to(cx + 30, top); ctx.line_to(cx + 160, H); ctx.line_to(cx - 40, H); ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.045); ctx.fill()
    for bx, by, br, sp in BUBBLES:
        yy = (by - t * sp) % H
        if surface is not None and yy < surface + 20:
            continue
        ctx.arc(bx + 8 * math.sin(t * 2 + by), yy, br * 0.5, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(3); ctx.stroke()

def from_below_bg(ctx, t):
    g = cairo.RadialGradient(W / 2, 700, 40, W / 2, 900, 1500)
    g.add_color_stop_rgb(0, *hx("#BFEFFF")[:3]); g.add_color_stop_rgb(0.25, *hx("#2B9BD0")[:3]); g.add_color_stop_rgb(1, *hx("#03182A")[:3])
    ctx.set_source(g); ctx.paint()
    for i in range(9):
        ang = -math.pi / 2 + (i - 4) * 0.22 + 0.03 * math.sin(t + i)
        ctx.move_to(W / 2, 700)
        ctx.line_to(W / 2 + 2400 * math.cos(ang - 0.04), 700 - 2400 * math.sin(ang - 0.04) * -1)
        ctx.line_to(W / 2 + 2400 * math.cos(ang + 0.04), 700 - 2400 * math.sin(ang + 0.04) * -1)
        ctx.close_path(); ctx.set_source_rgba(1, 1, 1, 0.05); ctx.fill()

def beach(ctx, t):
    g = cairo.LinearGradient(0, 0, 0, 1150)
    g.add_color_stop_rgb(0, *hx("#5B3A8C")[:3]); g.add_color_stop_rgb(0.55, *hx("#FF7E5F")[:3]); g.add_color_stop_rgb(1, *hx("#FFC371")[:3])
    ctx.set_source(g); ctx.rectangle(0, 0, W, 1150); ctx.fill()
    ctx.arc(780, 1080, 110, 0, 2 * math.pi); ctx.set_source_rgba(*hx("#FFE29A")); ctx.fill()
    ctx.rectangle(0, 1100, W, 300); ctx.set_source_rgba(*hx("#2A6F97")); ctx.fill()
    for row in range(4):
        yy = 1140 + row * 60
        ctx.move_to(0, yy)
        for xx in range(0, W + 30, 30):
            ctx.line_to(xx, yy + 8 * math.sin(xx / 50 + t * 2 + row))
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(4); ctx.stroke()
    ctx.move_to(0, 1400)
    for xx in range(0, W + 30, 30):
        ctx.line_to(xx, 1395 + 14 * math.sin(xx / 90 + t * 1.5))
    ctx.line_to(W, H); ctx.line_to(0, H); ctx.close_path(); ctx.set_source_rgba(*hx("#F2C27B")); ctx.fill()

def storm(ctx, t, flash=0.0):
    g = cairo.LinearGradient(0, 0, 0, 1250)
    g.add_color_stop_rgb(0, *hx("#121826")[:3]); g.add_color_stop_rgb(1, *hx("#3A4560")[:3])
    ctx.set_source(g); ctx.rectangle(0, 0, W, 1250); ctx.fill()
    ctx.rectangle(0, 1250, W, H - 1250); ctx.set_source_rgba(*hx("#16324A")); ctx.fill()
    for i in range(12):
        cx = (i * 130 + t * 25) % (W + 300) - 150; cy = 760 + 40 * math.sin(i * 1.7)
        ctx.arc(cx, cy, 110 + 30 * math.sin(i), 0, 2 * math.pi); ctx.set_source_rgba(*hx("#4A5570")); ctx.fill()
    for i in range(10):
        cx = (i * 150 - t * 15) % (W + 300) - 150; cy = 820 + 30 * math.cos(i * 1.3)
        ctx.arc(cx, cy, 95, 0, 2 * math.pi); ctx.set_source_rgba(*hx("#2E3850")); ctx.fill()
    if flash > 0:
        ctx.set_source_rgba(1, 1, 1, 0.55 * flash); ctx.paint()

def bolt(ctx, x, y, s, alpha=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.move_to(10, 0); ctx.line_to(-40, 120); ctx.line_to(0, 120); ctx.line_to(-30, 250); ctx.line_to(60, 90)
    ctx.line_to(18, 90); ctx.line_to(50, 0); ctx.close_path()
    fill_stroke(ctx, hx("#FFE45C", alpha), 6 / s, hx("#14202A", alpha))
    ctx.restore()

def gauge(ctx, cx, cy, r, value, vmax=50):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(cx, cy, r, math.pi, 2 * math.pi); ctx.set_source_rgba(*hx("#0B1C2A", 0.85)); ctx.set_line_width(70); ctx.stroke()
    frac = max(0, min(1, value / vmax))
    ctx.arc(cx, cy, r, math.pi, math.pi + math.pi * frac); ctx.set_source_rgba(*(RED if value > 20 else YEL)); ctx.set_line_width(46); ctx.stroke()
    for v in range(0, vmax + 1, 10):
        a = math.pi + math.pi * v / vmax
        label(ctx, str(v), cx + (r - 95) * math.cos(a), cy + (r - 95) * math.sin(a) + 14, 34, outline=False)
    a = math.pi + math.pi * frac
    ctx.move_to(cx, cy); ctx.line_to(cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a))
    ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(14); ctx.stroke()
    ctx.arc(cx, cy, 24, 0, 2 * math.pi); ctx.fill()
    label(ctx, f"{value:.0f} km/h", cx, cy + 110, 72)

def burst(ctx, x, y, r, text, size, pop):
    if pop <= 0:
        return
    sc = 0.6 + 0.4 * ease(pop * 3)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    n = 12
    for i in range(2 * n + 1):
        a = i * math.pi / n; rr = r if i % 2 == 0 else r * 0.62
        (ctx.move_to if i == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
    ctx.close_path(); fill_stroke(ctx, YEL, 7)
    label(ctx, text, 0, size * 0.35, size, color=RED)
    ctx.restore()

def reticle(ctx, x, y, r):
    ctx.set_source_rgba(*RED); ctx.set_line_width(9)
    ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    for a in range(4):
        ang = a * math.pi / 2
        ctx.move_to(x + (r - 18) * math.cos(ang), y + (r - 18) * math.sin(ang))
        ctx.line_to(x + (r + 26) * math.cos(ang), y + (r + 26) * math.sin(ang)); ctx.stroke()

# ---------- scenes (t = seconds into scene, d = scene length) ----------
def s_hook(ctx, t, d):
    underwater(ctx, t, deep=True)
    x = lerp(-300, 600, ease(t / 0.6)) + 25 * math.sin(t * 3)
    for i in range(9):  # speed lines stream past the shark
        yy = 860 + i * 30
        off = (t * 2600 + i * 337) % 1400
        x0 = W - off
        ctx.move_to(x0, yy); ctx.line_to(x0 + 160 + 40 * (i % 3), yy)
        ctx.set_source_rgba(1, 1, 1, 0.45); ctx.set_line_width(7); ctx.stroke()
    shark_side(ctx, x, 980, 1.7, mouth=0, wig=t * 18)
    gauge(ctx, W / 2, 1600, 300, 40 * ease(t / 1.2))

def s_you(ctx, t, d):
    underwater(ctx, t, surface=1050)
    swimmer_side(ctx, 420 + t * 25, 1050, 1.6, t)
    gauge(ctx, W / 2, 1650, 300, 4 * ease(t / 0.8))

def s_question(ctx, t, d):
    from_below_bg(ctx, t)
    swimmer_below(ctx, W / 2, 820, 1.0, t)
    p = ease(t / d)
    shark_below(ctx, W / 2, lerp(2150, 1300, p), lerp(0.7, 1.9, p), wig=t * 6)
    v = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1300)
    v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    ctx.set_source(v); ctx.paint()

def s_second1(ctx, t, d):
    underwater(ctx, t, surface=800)
    swimmer_side(ctx, 640, 800, 1.3, t)
    p = ease(t / (d * 0.8))
    shark_side(ctx, lerp(-150, 430, p), lerp(1900, 1180, p), 1.6, mouth=0, wig=t * 8, rot=-0.45)
    if t > d * 0.78:
        pop = (t - d * 0.78)
        ctx.save(); ctx.translate(640 + 70, 640); s = 0.6 + 0.4 * ease(pop * 4); ctx.scale(s, s)
        ctx.arc(0, 0, 70, 0, 2 * math.pi); fill_stroke(ctx, RED, 7)
        label(ctx, "!", 0, 38, 110)
        ctx.restore()

def s_second2(ctx, t, d):
    underwater(ctx, t)
    if t < 1.0:
        m = ease(t / 0.7)
    elif t < 1.25:
        m = 1 - ease((t - 1.0) / 0.25)
    else:
        m = 0
    turn_start, turn_end = 2.4, 3.2
    facing = 1.0 if t < turn_start else math.cos(math.pi * ease((t - turn_start) / (turn_end - turn_start)))
    if abs(facing) < 0.05:
        facing = 0.05 if facing >= 0 else -0.05
    x = 520 if t < turn_end else 520 - (t - turn_end) ** 2 * 260
    shark_side(ctx, x, 1250, 2.6, facing=facing, mouth=m, wig=t * 7)
    if 1.0 < t < 2.4:
        burst(ctx, 800, 900, 150, "CHOMP!", 54, t - 1.0)
    # one-bite counter
    ctx.save(); ctx.translate(W / 2, 1750)
    ctx.rectangle(-190, -60, 380, 110); fill_stroke(ctx, hx("#0B1C2A", 0.85), 6, (1, 1, 1, 0.9))
    label(ctx, "BITES: 1" if t > 1.1 else "BITES: 0", 0, 22, 66, color=YEL)
    ctx.restore()

def s_second10(ctx, t, d):
    underwater(ctx, t)
    s = 4.3; bob = 12 * math.sin(t * 2)
    sx, sy = 540 - 90 * s, 1200 + 13 * s + bob
    shark_side(ctx, sx, sy, s, mouth=0, wig=t * 4)
    pulse = 1 + 0.12 * math.sin(t * 8)
    reticle(ctx, sx + 90 * s, sy - 13 * s, 62 * pulse)
    reticle(ctx, sx + 52 * s, sy + 8, 70 * (2 - pulse))
    if 1.0 < t < 2.0:
        burst(ctx, sx + 90 * s + 150, sy - 13 * s - 170, 130, "POW!", 56, t - 1.0)
    if 2.6 < t < 3.8:
        burst(ctx, sx + 54 * s - 170, sy + 180, 130, "POW!", 56, t - 2.6)

def s_minute5(ctx, t, d):
    beach(ctx, t)
    p = ease(t / 2.6)
    walker(ctx, lerp(150, 470, p), lerp(1330, 1600, p), 1.2, t, moving=p < 1)
    if t > 2.8:
        pop = t - 2.8
        ctx.save(); ctx.translate(720, 1350); sc = 0.5 + 0.5 * ease(pop * 3); ctx.scale(sc, sc)
        ctx.arc(0, 0, 105, 0, 2 * math.pi); fill_stroke(ctx, (1, 1, 1, 1), 8)
        ctx.rectangle(-22, -70, 44, 140); ctx.set_source_rgba(*RED); ctx.fill()
        ctx.rectangle(-70, -22, 140, 44); ctx.fill()
        ctx.restore()
    ctx.save(); ctx.translate(250, 830)  # clock
    ctx.arc(0, 0, 90, 0, 2 * math.pi); fill_stroke(ctx, (1, 1, 1, 1), 8)
    ang = -math.pi / 2 + t * 1.4
    ctx.move_to(0, 0); ctx.line_to(65 * math.cos(ang), 65 * math.sin(ang)); ctx.set_line_width(9); ctx.stroke()
    ctx.move_to(0, 0); ctx.line_to(0, -45); ctx.stroke()
    ctx.restore()

def lightning_flash(t):
    f = 0.0
    for t0 in (0.3, 2.4, 4.3):
        if 0 <= t - t0 < 0.35:
            f = max(f, 1 - (t - t0) / 0.35)
    return f

def s_verdict(ctx, t, d):
    f = lightning_flash(t)
    storm(ctx, t, f)
    if f > 0:
        bolt(ctx, 600, 820, 1.4, f)
    base = 1760; p = ease((t - 0.6) / 1.6)
    for x, h, col, name, sub in ((330, 560 * p, YEL, "LIGHTNING", "thousands / year"),
                                 (750, 14 * p, hx("#9FB3C2"), "SHARKS", "about 5-10 / year")):
        ctx.rectangle(x - 120, base - h, 240, h); fill_stroke(ctx, col, 6)
        label(ctx, name, x, base + 70, 50)
        label(ctx, sub, x, base + 125, 34, color=hx("#DCE6EE"))
    if p > 0.95:
        bolt(ctx, 300, base - 560 - 230, 0.8)
        ctx.save(); ctx.translate(750, base - 40); ctx.scale(0.9, 0.9)  # tiny fin
        ctx.move_to(-40, 0); ctx.curve_to(-20, -40, 0, -80, 20, -90); ctx.curve_to(15, -50, 25, -20, 45, 0); ctx.close_path()
        fill_stroke(ctx, hx("#7D8E9B"), 6); ctx.restore()

def s_cta(ctx, t, d):
    storm(ctx, t, 0)
    ctx.set_source_rgba(0, 0, 0, 0.35); ctx.paint()
    b = 30 * abs(math.sin(t * 6))
    ctx.save(); ctx.translate(700 + b, 1180)
    ctx.move_to(-200, -40); ctx.line_to(40, -40); ctx.line_to(40, -100); ctx.line_to(170, 0)
    ctx.line_to(40, 100); ctx.line_to(40, 40); ctx.line_to(-200, 40); ctx.close_path()
    fill_stroke(ctx, YEL, 8); ctx.restore()
    ctx.save(); ctx.translate(380, 1500)  # comment bubble
    ctx.arc(0, 0, 130, 0, 2 * math.pi); fill_stroke(ctx, (1, 1, 1, 1), 8)
    ctx.move_to(-60, 100); ctx.line_to(-110, 190); ctx.line_to(-10, 120); ctx.close_path(); fill_stroke(ctx, (1, 1, 1, 1), 8)
    ctx.arc(-40, 0, 14, 0, 7); ctx.arc(0, 0, 14, 0, 7); ctx.arc(40, 0, 14, 0, 7)
    ctx.set_source_rgba(*INK); ctx.fill()
    ctx.restore()

SCENES = [s_hook, s_you, s_question, s_second1, s_second2, s_second10, s_minute5, s_verdict, s_cta]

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
    only = [int(a) for a in sys.argv[1:]]
    idx = only or list(range(len(SCENES)))
    with Pool(4) as p:
        parts = p.map(render, idx)
    if not only:
        with open(f"{OUT}/list.txt", "w") as f:
            f.writelines(f"file '{OUT}/scene{i}.mp4'\n" for i in range(len(SCENES)))
        final = f"{R}/videos/day01_jaws_cartoon.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
                        "-i", f"{A}/day01_jaws_vo.mp3", "-filter_complex", f"[1:a]atempo={TEMPO},loudnorm=I=-14:TP=-1.5[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", "-shortest", final], check=True)
        print(final)
