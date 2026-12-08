"""Polished 2D animation (soft light, depth of field, parallax, particles, 60 fps).
python3 -I premium.py <voice_dir> out.mp4      |  python3 -I premium.py <voice_dir> still.png <t>"""
import cairo, json, math, os, random, subprocess, sys
W, H, FPS = 1080, 1920, 60
V, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
TIM = json.load(open(f"{V}/timings.json")); WORDS = json.load(open(f"{V}/words.json"))
END = TIM[-1]["end"] + 1.2
LINE = (.10, .07, .09)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def mix(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def line_at(t):
    for i in range(len(TIM) - 1, -1, -1):
        if t >= TIM[i]["start"]: return i
    return 0
TALK = [(w["s"], w["e"]) for w in WORDS if w["w"].strip(',."').lower() in ("goodnight", "sarah", "daniel")
        and any(TIM[i]["start"] - .1 <= w["s"] <= TIM[i]["end"] + .1 for i in (3, 6))]
def talking(t): return any(s <= t <= e + .12 for s, e in TALK)
LIGHTS_OFF = next(w["e"] for w in WORDS if w["w"].lower().startswith("lights"))
def lamp_level(t):
    if t < LIGHTS_OFF: return 1.0
    d = t - LIGHTS_OFF
    if d > .7: return 0.0
    return (1 - d / .7) * (1 if math.sin(d * 70) > -.2 else .15)

def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def vgrad(y0, y1, c0, c1):
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *c0); g.add_color_stop_rgb(1, *c1); return g
def shape(c, src, lw=3.5):
    c.set_source(src) if isinstance(src, cairo.Pattern) else c.set_source_rgb(*src)
    c.fill_preserve(); c.set_source_rgba(*LINE, .85); c.set_line_width(lw); c.set_line_join(1); c.stroke()
def glow(c, x, y, r, col, a):
    if a <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.4, *col, a * .35); g.add_color_stop_rgba(1, *col, 0)
    c.save(); c.set_operator(cairo.OPERATOR_ADD); c.set_source(g); c.arc(x, y, r, 0, 7); c.fill(); c.restore()

# ---------------- camera ----------------
SHOTS = {0: [(600, 900, 1.12), (600, 900, 1.22)], 1: [(800, 820, 1.35), (690, 840, 1.55)], 3: [(600, 860, 1.25), (620, 860, 1.35)],
         4: [(565, 860, 2.0), (565, 860, 2.15)], 5: [(600, 780, 1.5), (590, 780, 1.6)], 6: [(680, 800, 1.3), (565, 860, 2.2)], 2: [(540, 900, 1.0), (540, 900, 1.08)]}
def camera(t):
    i = line_at(t); l = TIM[i]; dur = (TIM[i + 1]["start"] if i + 1 < len(TIM) else END) - l["start"]
    a, b = SHOTS[i]; k = ease((t - l["start"]) / dur)
    if i == 6:  # hold wide, snap in on "Daniel"
        dn = next((s for s, e in TALK if s > TIM[6]["start"] + 1.0), l["start"] + 1.5); k = ease((t - dn + .1) / .35)
    cam = mix(a, b, k)
    # smooth hand-over from previous shot
    if i > 0 and i - 1 in SHOTS and i != 2 and i - 1 != 2:
        pa, pb = SHOTS[i - 1]; tr = ease((t - l["start"]) / .6); cam = mix(pb, cam, tr)
    return cam

# ---------------- layers ----------------
def background(c, t, night):
    c.set_source(vgrad(0, 1200, mix((.36, .30, .40), (.10, .12, .24), night), mix((.24, .19, .24), (.06, .07, .15), night))); c.rectangle(-400, -400, 1900, 1700); c.fill()
    c.set_source_rgba(1, 1, 1, .025)
    for x in range(-400, 1500, 60): c.rectangle(x, -400, 22, 1700); c.fill()
    # window with sky, stars, clouds, moon
    c.save(); rr(c, 90, 210, 340, 440, 16); c.clip()
    c.set_source(vgrad(210, 650, (.05, .07, .2), (.22, .16, .38))); c.paint()
    rnd = random.Random(3)
    for _ in range(40):
        x, y = rnd.uniform(90, 430), rnd.uniform(210, 650); tw = .5 + .5 * math.sin(t * rnd.uniform(1, 3) + x)
        c.set_source_rgba(1, 1, .95, .3 + .6 * tw); c.arc(x, y, rnd.uniform(1, 2.6), 0, 7); c.fill()
    glow(c, 330, 330, 140, (.85, .9, 1), .5); c.set_source_rgb(.96, .97, 1); c.arc(330, 330, 44, 0, 7); c.fill()
    c.set_source_rgba(.85, .87, .95, .35); c.arc(318, 322, 9, 0, 7); c.arc(342, 345, 6, 0, 7); c.fill()
    for k, (y, sp) in enumerate([(300, 9), (420, 14), (520, 7)]):
        x = (t * sp + k * 160) % 520 + 20
        c.set_source_rgba(.25, .25, .4, .75)
        for dx, r in ((0, 34), (36, 44), (78, 30)): c.arc(x + dx, y, r, 0, 7); c.fill()
    c.restore()
    c.set_source_rgb(.18, .12, .1); c.set_line_width(14)
    rr(c, 90, 210, 340, 440, 16); c.stroke(); c.set_line_width(10); c.move_to(260, 210); c.line_to(260, 650); c.move_to(90, 430); c.line_to(430, 430); c.stroke()
    # curtains with sway
    for side, x0 in ((-1, 70), (1, 450)):
        sw = math.sin(t * 1.4 + side) * 12
        c.move_to(x0, 190); c.curve_to(x0 - side * 40 + sw, 380, x0 + side * 10 - sw, 560, x0 - side * 30 + sw, 720)
        c.line_to(x0 + side * 70, 720); c.line_to(x0 + side * 70, 190); c.close_path()
        c.set_source(vgrad(190, 720, mix((.62, .22, .28), (.25, .1, .18), night), mix((.4, .12, .18), (.14, .05, .1), night))); c.fill()
    # framed picture + shelf
    rr(c, 690, 300, 250, 190, 6); c.set_source_rgb(.2, .14, .1); c.fill(); rr(c, 708, 318, 214, 154, 4); c.set_source(vgrad(318, 472, (.4, .5, .55), (.25, .3, .28))); c.fill()
    c.set_source_rgba(.15, .2, .18, .9); c.move_to(708, 472); c.line_to(780, 380); c.line_to(840, 440); c.line_to(880, 400); c.line_to(922, 472); c.fill()
    # floor
    c.set_source(vgrad(1150, 1700, mix((.33, .22, .17), (.11, .09, .12), night), mix((.2, .13, .1), (.05, .04, .07), night))); c.rectangle(-400, 1150, 1900, 700); c.fill()
    c.set_source_rgba(0, 0, 0, .15); c.set_line_width(3)
    for x in range(-400, 1500, 110): c.move_to(x, 1150); c.line_to(x - 200, 1700); c.stroke()

def lamp(c, t, lv, night):
    rr(c, 30, 960, 200, 230, 14); shape(c, vgrad(960, 1190, mix((.5, .32, .22), (.2, .14, .14), night), mix((.32, .2, .14), (.1, .08, .09), night)))
    c.set_source_rgba(0, 0, 0, .25); c.rectangle(45, 1040, 170, 6); c.fill(); c.set_source_rgb(.8, .65, .3); c.arc(130, 1080, 7, 0, 7); c.fill()
    c.move_to(110, 960); c.line_to(150, 960); c.line_to(140, 880); c.line_to(120, 880); c.close_path(); shape(c, (.55, .5, .45))
    c.move_to(70, 880); c.line_to(190, 880); c.line_to(165, 790); c.line_to(95, 790); c.close_path()
    shape(c, vgrad(790, 880, mix((.45, .4, .35), (1, .9, .65), lv), mix((.35, .3, .28), (1, .78, .45), lv)))

def bed(c, t, night):
    breathe = math.sin(t * 2.0) * 5
    rr(c, 230, 600, 640, 360, 40); shape(c, vgrad(600, 960, mix((.55, .35, .24), (.22, .16, .2), night), mix((.36, .22, .15), (.12, .09, .12), night)), 4)
    for x in range(290, 850, 90): rr(c, x, 650, 50, 230, 20); c.set_source_rgba(0, 0, 0, .12); c.fill()
    rr(c, 210, 880, 680, 300, 40); shape(c, vgrad(880, 1180, mix((.95, .94, .96), (.45, .5, .62), night), mix((.82, .8, .85), (.3, .33, .45), night)))
    rr(c, 260, 800, 220, 120, 55); shape(c, vgrad(800, 920, mix((1, 1, 1), (.55, .6, .72), night), mix((.85, .86, .9), (.38, .42, .55), night)))
    return breathe

def blanket(c, t, breathe, night):
    c.move_to(200, 950 - breathe); c.curve_to(400, 920 - breathe * 1.4, 700, 930 - breathe, 900, 950)
    c.line_to(910, 1200); c.line_to(190, 1200); c.close_path()
    shape(c, vgrad(920, 1200, mix((.32, .45, .85), (.18, .24, .48), night), mix((.2, .28, .6), (.1, .13, .3), night)), 4)
    c.set_source_rgba(1, 1, 1, .08); c.set_line_width(10)
    for x in range(260, 900, 130): c.move_to(x, 960 - breathe); c.curve_to(x + 20, 1040, x - 30, 1120, x - 10, 1195); c.stroke()
    c.set_source_rgba(1, 1, 1, .18); c.set_line_width(4); c.move_to(210, 958 - breathe); c.curve_to(400, 928 - breathe * 1.4, 700, 938 - breathe, 895, 958); c.stroke()

def daniel(c, t, look, scared, sit, cast, cast_col):
    hx, hy = 565, 860 - 190 * ease(sit)
    sh = math.sin(t * 60) * 3.5 * max(0, scared - .5)
    c.save(); c.translate(hx + sh, hy)
    if sit > 0:  # torso
        rr(c, -120, 70, 240, 300, 80); shape(c, vgrad(70, 370, (.3, .5, .8), (.18, .3, .55)))
        c.move_to(-30, 75); c.curve_to(-10, 100, 10, 100, 30, 75); c.set_source_rgba(0, 0, 0, .25); c.set_line_width(4); c.stroke()
    # neck/ear
    c.arc(-86, 10, 20, 0, 7); shape(c, (.88, .66, .52))
    sk = cairo.RadialGradient(-25, -35, 10, 0, 0, 105); sk.add_color_stop_rgb(0, 1, .86, .74); sk.add_color_stop_rgb(1, .86, .64, .5)
    c.arc(0, 0, 88, 0, 7); shape(c, sk)
    if cast > 0:  # coloured light from the speaker / phone on the face
        g = cairo.RadialGradient(cast_col[3], cast_col[4], 10, cast_col[3], cast_col[4], 140); g.add_color_stop_rgba(0, *cast_col[:3], .55 * cast); g.add_color_stop_rgba(1, *cast_col[:3], 0)
        c.save(); c.arc(0, 0, 88, 0, 7); c.clip(); c.set_operator(cairo.OPERATOR_ADD); c.set_source(g); c.paint(); c.restore()
    # blush, nose
    for dx in (-48, 48): c.set_source_rgba(1, .45, .45, .18 + .1 * (1 - scared)); c.save(); c.translate(dx, 35); c.scale(1.4, 1); c.arc(0, 0, 14, 0, 7); c.restore(); c.fill()
    c.set_source_rgba(.6, .35, .28, .8); c.set_line_width(4); c.move_to(4, 12); c.curve_to(12, 28, 4, 34, -4, 32); c.stroke()
    # hair
    c.move_to(-92, -2); c.curve_to(-105, -110, 40, -150, 92, -40); c.curve_to(96, -10, 90, 0, 86, 4)
    c.curve_to(70, -50, 10, -70, -30, -55); c.curve_to(-60, -45, -80, -30, -92, -2); c.close_path()
    shape(c, vgrad(-140, 0, (.36, .24, .16), (.2, .12, .08)))
    c.set_source_rgba(1, .9, .8, .22); c.set_line_width(6); c.move_to(-50, -95); c.curve_to(-10, -118, 30, -112, 60, -90); c.stroke()
    # eyes
    blink = ((t % 3.1) < .09 or (t % 7.3) < .07) and scared < .6
    er = 21 + 8 * scared
    for dx in (-33, 33):
        c.save(); c.translate(dx, 0)
        if blink:
            c.set_source_rgba(*LINE, 1); c.set_line_width(5); c.move_to(-16, 2); c.curve_to(-5, 8, 5, 8, 16, 2); c.stroke()
        else:
            c.save(); c.scale(1, 1.12); c.arc(0, 0, er, 0, 7); c.restore(); shape(c, vgrad(-er, er, (1, 1, 1), (.88, .88, .92)), 3)
            px, py = look[0] * 8, look[1] * 8
            ir = cairo.RadialGradient(px, py, 2, px, py, 13); ir.add_color_stop_rgb(0, .45, .3, .18); ir.add_color_stop_rgb(1, .22, .13, .07)
            c.set_source(ir); c.arc(px, py, 13 - 3 * scared, 0, 7); c.fill()
            c.set_source_rgb(.03, .02, .02); c.arc(px, py, 6 - 2 * scared, 0, 7); c.fill()
            c.set_source_rgb(1, 1, 1); c.arc(px - 4, py - 5, 3.5, 0, 7); c.fill(); c.arc(px + 4, py + 3, 1.6, 0, 7); c.fill()
        # brows: worried tilt grows with fear
        c.set_source_rgb(.22, .14, .09); c.set_line_width(7); c.set_line_cap(1)
        lift = -36 - 10 * scared; tilt = 12 * scared * (1 if dx < 0 else -1)
        c.move_to(-17, lift + tilt); c.curve_to(-5, lift - 6, 5, lift - 6, 17, lift - tilt); c.stroke()
        c.restore()
    # mouth
    c.set_source_rgba(*LINE, 1); c.set_line_width(5)
    if scared > .6:
        c.save(); c.translate(0, 56); c.scale(1, 1.35); c.arc(0, 0, 13, 0, 7); c.restore(); c.set_source_rgb(.35, .08, .1); c.fill_preserve(); c.set_source_rgba(*LINE, 1); c.stroke()
    elif scared > .25: c.move_to(-16, 58); c.curve_to(-6, 52, 6, 52, 16, 58); c.stroke()
    else: c.move_to(-18, 52); c.curve_to(-6, 60, 6, 60, 18, 52); c.stroke()
    if scared > .4:
        y = (t * 70) % 70
        c.set_source_rgba(.65, .88, 1, .9); c.move_to(98, -40 + y); c.curve_to(86, -12 + y, 116, -12 + y, 104, -40 + y); c.close_path(); c.fill()
    c.restore()
    return hx, hy

def phone(c, t, k, hx, hy):
    if k <= 0: return
    px, py = hx + 15, hy + 200
    c.save(); c.translate(px, py); c.rotate(-.12)
    rr(c, -66, -112, 132, 224, 22); shape(c, (.08, .08, .1), 4)
    rr(c, -55, -100, 110, 200, 14); c.set_source(vgrad(-100, 100, (.85, .93, 1), (.6, .75, 1))); c.fill()
    c.set_source_rgb(.08, .1, .2); c.select_font_face("Inter", 0, 1); c.set_font_size(17); c.move_to(-44, -40); c.show_text("RESETTING...")
    p = min(1, k); rr(c, -44, -18, 88, 14, 7); c.set_source_rgba(1, 1, 1, .7); c.fill(); rr(c, -44, -18, 88 * p, 14, 7); c.set_source_rgb(.15, .45, 1); c.fill()
    c.restore()
    glow(c, px, py - 60, 320, (.45, .7, 1), .30 * min(1, k * 2))
    for dx in (-62, 70): c.arc(px + dx, py + 70, 30, 0, 7); shape(c, (.95, .75, .62))

def nightstand(c, t, night, glow_k, red, pulse):
    rr(c, 870, 900, 200, 290, 14); shape(c, vgrad(900, 1190, mix((.5, .32, .22), (.2, .14, .14), night), mix((.32, .2, .14), (.1, .08, .09), night)))
    c.set_source_rgba(0, 0, 0, .25); c.rectangle(885, 1010, 170, 6); c.fill(); c.set_source_rgb(.8, .65, .3); c.arc(970, 1060, 7, 0, 7); c.fill()
    x, y = 970, 820
    rr(c, x - 55, y - 75, 110, 150, 34); shape(c, vgrad(y - 75, y + 75, (.24, .25, .3), (.1, .1, .13)))
    c.set_source_rgba(1, 1, 1, .06)
    for yy in range(y - 30, y + 70, 9): c.rectangle(x - 48, yy, 96, 3); c.fill()
    col = (1, .12, .18) if red else (.3, .85, 1)
    glow(c, x, y - 72, 260 + 120 * pulse, col, (.35 + .45 * pulse) * glow_k)
    c.save(); c.translate(x, y - 70); c.scale(1, .28); c.arc(0, 0, 48, 0, 7); c.restore()
    c.set_source_rgba(*col, .3 + .7 * glow_k); c.set_line_width(11); c.stroke()
    if pulse > 0:
        for k in range(3):
            r = 90 + ((t * 160 + k * 50) % 150)
            c.set_source_rgba(*col, .55 * (1 - (r - 90) / 150)); c.set_line_width(6); c.arc(x, y - 70, r, math.pi * .95, math.pi * 1.45); c.stroke()

def bubble(c, text, x, y, pop, col=(.12, .42, .85)):
    if pop <= 0: return
    c.select_font_face("Inter", 0, 1); c.set_font_size(50); e = c.text_extents(text); w, h = e.width + 76, 112
    c.save(); c.translate(x, y); s = ease(pop) * (1 + .12 * math.sin(min(1, pop) * math.pi)); c.scale(s, s)
    c.set_source_rgba(0, 0, 0, .25); rr(c, -w / 2 + 6, -h / 2 + 10, w, h, 46); c.fill()
    rr(c, -w / 2, -h / 2, w, h, 46); c.move_to(w / 2 - 70, h / 2 - 2); c.line_to(w / 2 + 6, h / 2 + 58); c.line_to(w / 2 - 125, h / 2 - 2)
    shape(c, (1, 1, 1), 4)
    c.set_source_rgb(*col); c.move_to(-e.width / 2 - e.x_bearing, 17); c.show_text(text); c.restore()

def foreground(c, t, night):
    # out-of-focus bedpost and blanket edge close to the camera
    c.set_source_rgb(*mix((.25, .3, .6), (.07, .08, .16), night)); c.move_to(-200, 1500); c.curve_to(200, 1380, 500, 1460, 700, 1600); c.line_to(700, 2100); c.line_to(-200, 2100); c.close_path(); c.fill()

def dust(c, t, night):
    rnd = random.Random(11)
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    for _ in range(45):
        x0, y0, sp = rnd.uniform(100, 800), rnd.uniform(300, 1200), rnd.uniform(6, 20)
        x = x0 + math.sin(t * .4 + x0) * 30 + t * sp * .4; y = y0 + math.cos(t * .3 + y0) * 25 - t * sp * .3
        a = (.15 + .25 * night) * (.5 + .5 * math.sin(t * 2 + x0))
        c.set_source_rgba(.85, .9, 1, a); c.arc(x % 1000, (y % 1100) + 200, rnd.uniform(1.5, 4), 0, 7); c.fill()
    c.restore()

def calendar_scene(c, t, lt):
    c.set_source(vgrad(0, H, (.12, .13, .25), (.04, .04, .1))); c.paint()
    glow(c, 540, 820, 700, (.5, .55, .9), .25)
    c.save(); c.translate(540, 860); c.rotate(math.sin(t * 1.5) * .015)
    c.set_source_rgba(0, 0, 0, .35); rr(c, -305, -340, 630, 690, 34); c.fill()
    rr(c, -320, -360, 640, 700, 34); shape(c, vgrad(-360, 340, (.98, .97, .94), (.86, .85, .82)), 5)
    c.save(); rr(c, -320, -360, 640, 170, 34); c.clip(); c.set_source(vgrad(-360, -190, (.9, .18, .22), (.65, .08, .12))); c.paint(); c.restore()
    for x in (-200, 0, 200): c.arc(x, -360, 18, 0, 7); shape(c, (.75, .75, .78), 4)
    c.select_font_face("Inter", 0, 1); c.set_source_rgb(1, 1, 1); c.set_font_size(82)
    e = c.text_extents("TUESDAY"); c.move_to(-e.width / 2 - e.x_bearing, -245); c.show_text("TUESDAY")
    c.set_source_rgb(.12, .12, .15); c.set_font_size(320); e = c.text_extents("13"); c.move_to(-e.width / 2 - e.x_bearing, 210); c.show_text("13")
    for k in range(4):  # torn pages falling with rotation
        p = (lt - k * .15) / .6
        if p >= 1: continue
        c.save()
        if p > 0: c.translate(80 * p * (1 if k % 2 else -1), 700 * p * p); c.rotate(.9 * p * (1 if k % 2 else -1))
        rr(c, -320, -190, 640, 530, 20); shape(c, vgrad(-190, 340, (.95, .94, .9), (.82, .8, .76)), 4)
        c.set_source_rgba(.3, .3, .35, .5); c.set_font_size(240); n = str(9 + k); e = c.text_extents(n); c.move_to(-e.width / 2 - e.x_bearing, 170); c.show_text(n)
        c.restore()
    c.restore()

def world(c, t, layer):
    i = line_at(t); lt = t - TIM[i]["start"]; night = 1 - lamp_level(t)
    if layer == "bg": background(c, t, night)
    elif layer == "mid":
        lv = lamp_level(t)
        lamp(c, t, lv, night)
        b = bed(c, t, night)
        sit = ease(lt / .6) if i == 5 else 0
        look = (1, -.35) if (talking(t) or i in (1, 3)) else ((.2, .9) if i == 5 else ((-.2, .2) if i == 4 else (0, 0)))
        scared = {0: 0, 1: .25, 3: .45 if lt > 1.3 else .1, 4: .65, 5: .3, 6: 1 if lt > 1.2 else .7}.get(i, 0)
        red = i == 6 and lt > 1.2
        pulse = (.5 + .5 * math.sin(t * 28)) if talking(t) else 0
        glow_k = .35 if i == 0 else 1
        cast = (.4 + .6 * pulse) * (night * .8 + .2) if i not in (5,) else 0
        if sit == 0: blanket(c, t, b, night)
        hx, hy = daniel(c, t, look, scared, sit, cast, ((1, .15, .2) if red else (.3, .85, 1)) + (90, -30))
        if sit > 0: blanket(c, t, b, night)
        phone(c, t, lt / 1.6 if i == 5 else 0, hx, hy)
        nightstand(c, t, night, glow_k, red, pulse)
        glow(c, 130, 830, 620, (1, .75, .4), .38 * lv)
        if i == 3:
            q = next((s for s, e in TALK if s >= TIM[3]["start"]), TIM[3]["start"]); bubble(c, "Goodnight, Sarah.", 700, 570, (t - q) * 4)
        if i == 4:
            p = ease(lt * 3); c.save(); c.translate(560, 715); c.scale(p * .7, p * .7); c.rotate(-.06)
            c.set_source_rgba(0, 0, 0, .3); rr(c, -184, -54, 380, 120, 18); c.fill()
            rr(c, -190, -60, 380, 120, 18); shape(c, (1, 1, 1), 4); c.save(); rr(c, -190, -60, 380, 46, 18); c.clip(); c.set_source_rgb(.85, .1, .15); c.paint(); c.restore()
            c.select_font_face("Inter", 0, 1); c.set_source_rgb(1, 1, 1); c.set_font_size(26); c.move_to(-150, -28); c.show_text("HELLO, MY NAME IS")
            c.set_source_rgb(.1, .1, .12); c.set_font_size(50); c.move_to(-95, 48); c.show_text("DANIEL"); c.restore()
        # night grade: cool multiply once the lamp is off
        if night > 0:
            c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_rgba(.45, .5, .85, .35 * night); c.rectangle(-500, -500, 2100, 2600); c.fill(); c.restore()
        dust(c, t, night)
    elif layer == "fg": foreground(c, t, night)

def apply_cam(c, cam, parallax, scale=1.0):
    cx, cy, z = cam
    c.scale(scale, scale); c.translate(W / 2, H * .44)
    zz = 1 + (z - 1) * parallax; c.scale(zz, zz); c.translate(-(540 + (cx - 540) * parallax), -(900 + (cy - 900) * parallax))

def draw(surf, t):
    c = cairo.Context(surf); i = line_at(t); lt = t - TIM[i]["start"]
    if i == 2:
        calendar_scene(c, t, lt)
    else:
        cam = camera(t)
        shake = (random.Random(int(t * 60)).uniform(-10, 10), random.Random(int(t * 60) + 7).uniform(-10, 10)) if (i == 6 and lt > 1.2) else (0, 0)
        c.translate(*shake)
        # background rendered at 1/3 resolution then upscaled = soft depth of field
        small = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 3, H // 3); sc = cairo.Context(small)
        apply_cam(sc, cam, .75, 1 / 3); world(sc, t, "bg")
        c.save(); c.scale(3, 3); p = cairo.SurfacePattern(small); p.set_filter(cairo.FILTER_BILINEAR); c.set_source(p); c.paint(); c.restore()
        c.save(); apply_cam(c, cam, 1.0); world(c, t, "mid"); c.restore()
        tiny = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 10, H // 10); tc = cairo.Context(tiny)
        apply_cam(tc, cam, 1.35, 1 / 10); world(tc, t, "fg")
        c.save(); c.scale(10, 10); p = cairo.SurfacePattern(tiny); p.set_filter(cairo.FILTER_BILINEAR); c.set_source(p); c.paint_with_alpha(.95); c.restore()
        if i == 6:
            qs = [s for s, e in TALK if s >= TIM[6]["start"]]
            if qs: bubble(c, "Goodnight, Sarah.", 560, 330, (t - qs[0]) * 4)
            if len(qs) > 2: bubble(c, "Goodnight, Daniel.", 540, 480, (t - qs[2]) * 4, (.85, .08, .12))
        if i == 6 and lt > 1.2:
            c.set_source_rgba(.75, 0, .05, .16 + .1 * math.sin(t * 10)); c.paint()
    g = cairo.RadialGradient(W / 2, H * .45, 420, W / 2, H * .5, 1250); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .72)
    c.set_source(g); c.paint()
    # fade from black at start
    if t < .5: c.set_source_rgba(0, 0, 0, 1 - t / .5); c.paint()

def chunk(k):
    n = int(END * FPS); a, b = n * k // 4, n * (k + 1) // 4; out = f"{OUT}.part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "15", "-preset", "medium", out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b):
        draw(s, f / FPS); s.flush(); p.stdin.write(s.get_data())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    if len(sys.argv) > 3:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw(s, float(sys.argv[3])); s.write_to_png(OUT); sys.exit()
    from multiprocessing import Pool
    parts = Pool(4).map(chunk, range(4))
    open(f"{OUT}.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}.txt", "-i", f"{V}/vo.wav",
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.5:d={END:.2f}",
        "-filter_complex", f"[0:v]ass={V}/captions_low.ass[v];[2:a]lowpass=f=300,volume=0.08[n];[1:a]loudnorm=I=-15[vo];[vo][n]amix=inputs=2:normalize=0[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-t", f"{END:.2f}", OUT], check=True)
    for p in parts: os.remove(p)
    print("done", OUT)
