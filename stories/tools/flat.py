"""Flat 2D vector style (big top title, full-body characters, glow, centre captions), 60 fps.
python3 -I flat.py <voice_dir> out.mp4 "TITLE"   |   python3 -I flat.py <voice_dir> still.png "TITLE" <t>"""
import cairo, json, math, os, random, subprocess, sys
W, H, FPS = 1080, 1920, 60
V, OUT, TITLE = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3]
TIM = json.load(open(f"{V}/timings.json")); WORDS = json.load(open(f"{V}/words.json"))
END = TIM[-1]["end"] + 1.2
INK = (.09, .06, .12)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def back(x): x = max(0., min(1., x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def mix(a, b, k): return tuple(p + (q - p) * k for p, q in zip(a, b))
def line_at(t):
    for i in range(len(TIM) - 1, -1, -1):
        if t >= TIM[i]["start"]: return i
    return 0
TALK = [(w["s"], w["e"]) for w in WORDS if w["w"].strip(',."').lower() in ("goodnight", "sarah", "daniel")
        and any(TIM[i]["start"] - .1 <= w["s"] <= TIM[i]["end"] + .1 for i in (3, 6))]
def talking(t): return any(s <= t <= e + .12 for s, e in TALK)
LIGHTS_OFF = next(w["e"] for w in WORDS if w["w"].lower().startswith("lights"))
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def fill(c, col, lw=5):
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.set_line_join(1); c.stroke()
def glow(c, x, y, r, col, a):
    if a <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.45, *col, a * .4); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y, r, 0, 7); c.fill()
def limb(c, pts, w, col):
    c.set_line_cap(1); c.set_line_join(1)
    for lw, cc in ((w + 10, INK), (w, col)):
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.set_source_rgb(*cc); c.set_line_width(lw); c.stroke()
def arm(sx, sy, a1, a2, l1=150, l2=140):
    ex, ey = sx + l1 * math.sin(a1), sy + l1 * math.cos(a1)
    return [(sx, sy), (ex, ey), (ex + l2 * math.sin(a2), ey + l2 * math.cos(a2))]

# ---------------- scene pieces ----------------
def backdrop(c, t, dark, tint):
    top = mix((.27, .17, .45), (.10, .07, .2), dark); bot = mix((.12, .07, .22), (.04, .03, .08), dark)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); c.set_source(g); c.paint()
    glow(c, 640, 1050, 760, tint, .55)
    # dim room silhouettes (window, wardrobe, bed) like the reference's building shapes
    sil = mix((.2, .12, .33), (.07, .05, .14), dark)
    c.set_source_rgb(*sil); rr(c, 60, 560, 300, 380, 10); c.fill()
    c.set_source_rgb(*mix((.33, .25, .55), (.12, .12, .3), dark)); rr(c, 85, 585, 250, 330, 6); c.fill()
    c.set_source_rgb(*sil); c.rectangle(205, 585, 10, 330); c.rectangle(85, 745, 250, 10); c.fill()
    c.set_source_rgba(.95, .95, 1, .85 - .3 * dark); c.arc(285, 650, 26, 0, 7); c.fill()
    c.set_source_rgb(*sil); rr(c, 880, 700, 240, 800, 12); c.fill()
    rr(c, -60, 1290, 420, 220, 30); c.fill(); rr(c, -60, 1200, 90, 300, 20); c.fill()
    c.set_source_rgb(*mix((.36, .26, .55), (.14, .12, .28), dark)); c.rectangle(0, 1500, W, 6); c.fill()
    c.set_source_rgb(*mix((.16, .1, .28), (.05, .04, .1), dark)); c.rectangle(0, 1506, W, 500); c.fill()
    rnd = random.Random(5)
    for _ in range(26):  # floating particles
        x0, y0 = rnd.uniform(0, W), rnd.uniform(400, 1500); sp = rnd.uniform(10, 30)
        y = (y0 - t * sp) % 1200 + 380; a = .25 + .25 * math.sin(t * 2 + x0)
        c.set_source_rgba(*mix((1, .9, .7), tint, .5), a); c.arc(x0 + 12 * math.sin(t + x0), y, rnd.uniform(2, 4), 0, 7); c.fill()

def speaker(c, t, x, y, k, col, pulse, flick=1.0):
    if k <= 0: return
    c.save(); bob = math.sin(t * 1.8) * 10; c.translate(x, y + bob + 300 * (1 - back(k))); s = .9 + .1 * k; c.scale(s, s)
    glow(c, 0, -60, 430 + 120 * pulse, col, (.55 + .35 * pulse) * flick)
    c.set_source_rgba(0, 0, 0, .3); c.save(); c.translate(0, 470 - bob); c.scale(1, .18); c.arc(0, 0, 160, 0, 7); c.restore(); c.fill()
    rr(c, -140, -230, 280, 470, 90); fill(c, (.2, .22, .3), 7)
    c.save(); rr(c, -140, -230, 280, 470, 90); c.clip(); c.set_source_rgb(.14, .15, .22); c.rectangle(40, -240, 120, 500); c.fill()
    c.set_source_rgba(1, 1, 1, .07)
    for yy in range(-150, 230, 16):
        for xx in range(-120, 130, 16): c.arc(xx + (8 if (yy // 16) % 2 else 0), yy, 3, 0, 7); c.fill()
    c.restore()
    c.save(); c.translate(0, -222); c.scale(1, .3); c.arc(0, 0, 122, 0, 7); c.restore(); fill(c, (.12, .13, .18), 6)
    c.save(); c.translate(0, -222); c.scale(1, .3); c.arc(0, 0, 100, 0, 7); c.restore()
    c.set_source_rgba(*col, .4 + .6 * flick); c.set_line_width(14); c.stroke()
    # face-like light slit (gives it a presence)
    c.set_source_rgba(*col, .7 * flick); rr(c, -70, -120, 140, 16, 8); c.fill()
    if pulse > 0:
        for kk in range(3):
            r = 170 + ((t * 220 + kk * 70) % 210)
            c.set_source_rgba(*col, .7 * (1 - (r - 170) / 210)); c.set_line_width(8); c.arc(0, -140, r, math.pi * 1.1, math.pi * 1.9); c.stroke()
    c.restore()

def ghost(c, t, x, y, k):
    if k <= 0: return
    c.save(); c.translate(x, y + math.sin(t * 1.3) * 12); c.push_group()
    glow(c, 0, 0, 380, (1, .1, .15), .45)
    c.move_to(-110, -150); c.curve_to(-150, 100, -190, 380, -230, 560); c.line_to(230, 560); c.curve_to(190, 380, 150, 100, 110, -150); c.close_path(); fill(c, (.88, .88, .92), 6)
    for kk in range(5):
        c.set_source_rgba(.7, .7, .78, .6); c.set_line_width(5); xx = -130 + kk * 65; c.move_to(xx * .6, 0); c.curve_to(xx * .8, 200, xx, 400, xx * 1.1, 555); c.stroke()
    c.move_to(-130, -330); c.curve_to(-200, -100, -190, 150, -150, 320); c.line_to(150, 320); c.curve_to(190, 150, 200, -100, 130, -330); c.curve_to(60, -420, -60, -420, -130, -330); c.close_path(); fill(c, (.05, .04, .07), 6)
    c.save(); c.translate(0, -230); c.scale(1, 1.25); c.arc(0, 0, 70, 0, 7); c.restore(); fill(c, (.93, .92, .95), 5)
    c.set_source_rgb(.05, .04, .07); c.move_to(-75, -300); c.curve_to(-20, -250, 30, -240, 75, -290); c.line_to(80, -340); c.line_to(-80, -340); c.close_path(); c.fill()
    for dx in (-26, 26):
        glow(c, dx, -230, 40, (1, .1, .1), .9); c.set_source_rgb(1, .2, .2); c.save(); c.translate(dx, -230); c.scale(1.4, .7); c.arc(0, 0, 9, 0, 7); c.restore(); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(k); c.restore()

def daniel(c, t, x, pose, scared, look, phone_k=0., tag=0.):
    by = math.sin(t * 2.4) * 4; sh = math.sin(t * 50) * 3 * max(0, scared - .6)
    c.save(); c.translate(x + sh, by)
    SK, SKD = (.98, .82, .68), (.9, .68, .54); SH, SHD = (.92, .93, .97), (.76, .78, .86); PA, PAD = (.22, .3, .55), (.15, .21, .42)
    # legs + slippers
    for dx in (-42, 42):
        limb(c, [(dx, 1190), (dx * 1.05, 1340), (dx * 1.1, 1462)], 58, PA)
        c.save(); c.translate(dx * 1.12 + (14 if dx > 0 else -14), 1478); c.scale(1.6, .75); c.arc(0, 0, 34, 0, 7); c.restore(); fill(c, (.75, .2, .25), 5)
    # arms behind torso when hanging
    sx = 92
    poses = {"idle": ((.25, .12), (-.25, -.12)), "scared": ((.9, 2.2), (-.9, -2.2)), "point": ((.25, .1), (-.6, -2.3)),
             "phone": ((.5, 2.0), (-.5, -2.0)), "shrug": ((.9, 2.6), (-.9, -2.6))}
    (a1, a2), (b1, b2) = poses[pose]
    wob = math.sin(t * 3) * .05
    # torso
    rr(c, -105, 900, 210, 310, 60); fill(c, SH, 6)
    c.save(); rr(c, -105, 900, 210, 310, 60); c.clip()
    c.set_source_rgb(*SHD); c.rectangle(30, 890, 90, 330); c.fill()
    c.set_source_rgba(.35, .45, .8, .55)
    for xx in range(-95, 110, 42): c.rectangle(xx, 890, 14, 330); c.fill()
    c.restore()
    c.set_source_rgb(*INK); c.set_line_width(4); c.move_to(0, 915); c.line_to(0, 1205); c.stroke()
    for yy in (980, 1050, 1120): c.arc(10, yy, 6, 0, 7); c.fill()
    rr(c, -110, 1170, 220, 50, 20); fill(c, PA, 5)
    if tag > 0:
        c.save(); c.translate(-40, 1010); c.rotate(-.1); s = back(tag); c.scale(s, s)
        rr(c, -95, -48, 190, 96, 12); fill(c, (1, 1, 1), 4); c.save(); rr(c, -95, -48, 190, 34, 12); c.clip(); c.set_source_rgb(.85, .1, .15); c.paint(); c.restore()
        c.select_font_face("Inter", 0, 1); c.set_font_size(15); c.set_source_rgb(1, 1, 1); c.move_to(-78, -25); c.show_text("HELLO, MY NAME IS")
        c.set_font_size(36); c.set_source_rgb(*INK); c.move_to(-70, 34); c.show_text("DANIEL"); c.restore()
    # arms
    for (p1, p2), sgn in (((a1 + wob, a2 + wob), 1), ((b1 - wob, b2 - wob), -1)):
        pts = arm(sgn * sx, 935, p1, p2); limb(c, pts[:2], 56, SH); limb(c, pts[1:], 46, SK)
        c.arc(*pts[2], 30, 0, 7); fill(c, SK, 5)
    if phone_k > 0:
        c.save(); c.translate(0, 1030); c.rotate(-.05)
        glow(c, 0, -60, 260, (.45, .75, 1), .5 * min(1, phone_k * 2))
        rr(c, -62, -100, 124, 200, 20); fill(c, (.08, .08, .1), 5); rr(c, -52, -88, 104, 176, 12); c.set_source_rgb(.85, .93, 1); c.fill()
        c.select_font_face("Inter", 0, 1); c.set_font_size(16); c.set_source_rgb(.1, .12, .25); c.move_to(-46, -35); c.show_text("RESETTING...")
        rr(c, -42, -15, 84, 14, 7); c.set_source_rgb(.7, .76, .9); c.fill(); rr(c, -42, -15, 84 * min(1, phone_k), 14, 7); c.set_source_rgb(.15, .45, 1); c.fill()
        c.restore()
        for dx in (-70, 70): c.arc(dx, 1080, 30, 0, 7); fill(c, SK, 5)
    # neck + head
    rr(c, -28, 840, 56, 80, 20); fill(c, SKD, 5)
    tilt = look[0] * .06
    c.save(); c.translate(0, 770); c.rotate(tilt)
    for dx in (-92, 92): c.arc(dx, 15, 24, 0, 7); fill(c, SK, 5)
    c.arc(0, 0, 100, 0, 7); fill(c, SK, 6)
    c.save(); c.arc(0, 0, 100, 0, 7); c.clip(); c.set_source_rgb(*SKD); c.arc(110, 20, 95, 0, 7); c.fill(); c.restore()
    c.arc(0, 0, 100, 0, 7); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    # messy original hairstyle
    c.move_to(-108, 10)
    for k, (hx, hy) in enumerate([(-120, -60), (-95, -95), (-110, -140), (-55, -125), (-40, -175), (5, -130), (45, -170), (60, -120), (115, -125), (95, -70), (118, -30), (104, 10)]):
        c.line_to(hx + math.sin(t * 2 + k) * 2, hy)
    c.curve_to(80, -45, 30, -60, -10, -55); c.curve_to(-50, -50, -85, -35, -108, 10); c.close_path(); fill(c, (.24, .16, .3), 6)
    c.set_source_rgba(1, 1, 1, .18); c.set_line_width(7); c.move_to(-60, -100); c.line_to(-20, -118); c.stroke()
    # eyes
    blink = ((t % 3.2) < .09) and scared < .6
    er = 25 + 8 * scared
    for dx in (-38, 38):
        c.save(); c.translate(dx, 5)
        if blink:
            c.set_source_rgb(*INK); c.set_line_width(5); c.move_to(-18, 2); c.curve_to(-6, 9, 6, 9, 18, 2); c.stroke()
        else:
            c.save(); c.scale(.9, 1.1); c.arc(0, 0, er, 0, 7); c.restore(); fill(c, (1, 1, 1), 4)
            px, py = look[0] * 9, look[1] * 9
            c.set_source_rgb(.2, .55, .6); c.arc(px, py, 15 - 4 * scared, 0, 7); c.fill()
            c.set_source_rgb(.04, .04, .06); c.arc(px, py, 7 - 2 * scared, 0, 7); c.fill()
            c.set_source_rgb(1, 1, 1); c.arc(px - 5, py - 6, 4.5, 0, 7); c.fill()
        c.set_source_rgb(.24, .16, .3); c.set_line_width(8); c.set_line_cap(1)
        ly = -40 - 10 * scared; tl = 12 * scared * (1 if dx < 0 else -1)
        c.move_to(-18, ly + tl); c.line_to(18, ly - tl); c.stroke()
        c.restore()
    for dx in (-60, 60): c.set_source_rgba(1, .5, .5, .3); c.save(); c.translate(dx, 45); c.scale(1.5, 1); c.arc(0, 0, 13, 0, 7); c.restore(); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(5)
    if scared > .6:
        c.save(); c.translate(0, 62); c.scale(1, 1.4); c.arc(0, 0, 15, 0, 7); c.restore(); c.set_source_rgb(.4, .08, .12); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    elif scared > .25: c.move_to(-18, 64); c.curve_to(-6, 56, 6, 56, 18, 64); c.stroke()
    else: c.move_to(-22, 56); c.curve_to(-8, 68, 8, 68, 22, 56); c.stroke()
    if scared > .4:
        y = (t * 80) % 80; c.set_source_rgba(.6, .88, 1, .95); c.move_to(108, -50 + y); c.curve_to(96, -18 + y, 126, -18 + y, 114, -50 + y); c.close_path(); c.fill()
    c.restore(); c.restore()

def bubble(c, text, x, y, pop, col=(.12, .42, .85), tail=1):
    if pop <= 0: return
    c.select_font_face("Inter", 0, 1); c.set_font_size(46); e = c.text_extents(text); w, h = e.width + 70, 100
    c.save(); c.translate(x, y); s = back(pop); c.scale(s, s)
    rr(c, -w / 2, -h / 2, w, h, 44); c.move_to(tail * (w / 2 - 70), h / 2 - 2); c.line_to(tail * (w / 2 + 10), h / 2 + 55); c.line_to(tail * (w / 2 - 130), h / 2 - 2)
    fill(c, (1, 1, 1), 5); c.set_source_rgb(*col); c.move_to(-e.width / 2 - e.x_bearing, 16); c.show_text(text); c.restore()

def calendar(c, t, k):
    if k <= 0: return
    c.save(); c.translate(560, 600); s = back(k) * .8; c.scale(s, s); c.rotate(.06 * math.sin(t * 2))
    rr(c, -170, -190, 340, 380, 26); fill(c, (.98, .97, .94), 6)
    c.save(); rr(c, -170, -190, 340, 100, 26); c.clip(); c.set_source_rgb(.86, .14, .2); c.paint(); c.restore()
    c.select_font_face("Inter", 0, 1); c.set_source_rgb(1, 1, 1); c.set_font_size(52); e = c.text_extents("TUESDAY"); c.move_to(-e.width / 2 - e.x_bearing, -122); c.show_text("TUESDAY")
    c.set_source_rgb(*INK); c.set_font_size(180); e = c.text_extents("13"); c.move_to(-e.width / 2 - e.x_bearing, 120); c.show_text("13")
    c.restore()

def title(c, text):
    c.select_font_face("Inter", 0, 1); size = 132
    c.set_font_size(size)
    while c.text_extents(text).x_advance > 980: size -= 4; c.set_font_size(size)
    e = c.text_extents(text); x, y = (W - e.x_advance) / 2, 330
    for d in range(14, 0, -2):  # 3D extrusion
        c.move_to(x + d * .35, y + d); c.text_path(text); c.set_source_rgb(.33, .2, .02); c.fill()
    c.move_to(x, y); c.text_path(text); c.set_source_rgb(.15, .08, 0); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    g = cairo.LinearGradient(0, y - size * .75, 0, y); g.add_color_stop_rgb(0, 1, .93, .45); g.add_color_stop_rgb(1, .98, .7, .08); c.set_source(g); c.fill()

def draw(surf, t):
    c = cairo.Context(surf); i = line_at(t); lt = t - TIM[i]["start"]
    dark = 0 if t < LIGHTS_OFF else min(1, (t - LIGHTS_OFF) / .4) * (1 if t > LIGHTS_OFF + .4 or math.sin(t * 70) > 0 else .3)
    red = i == 6 and lt > 1.2
    tint = (.85, .1, .15) if red else mix((.75, .5, 1), (.25, .7, 1), dark)
    pulse = (.5 + .5 * math.sin(t * 26)) if talking(t) else 0
    # camera: slow push per line, snap in when Daniel's name is said
    snap = 0
    dn = [s for s, e in TALK if s > TIM[6]["start"] + 1.0]
    if dn: snap = ease((t - dn[0] + .1) / .3)
    z = 1.1 + .04 * ease(lt / 4) + .12 * snap
    fx, fy = mix((550, 1130), (580, 1000), snap)
    c.save(); c.translate(W / 2, 1100); c.scale(z, z); c.translate(-fx, -fy)
    if i == 6 and lt > 1.2: c.translate(random.Random(int(t * 60)).uniform(-9, 9), random.Random(int(t * 60) + 1).uniform(-9, 9))
    backdrop(c, t, dark, tint)
    gk = ease((t - TIM[6]["start"] - 1.2) / 1.0) if i == 6 else 0
    ghost(c, t, 810, 830, gk)
    sk = 0 if i == 0 else ease((t - TIM[1]["start"] - .3) / .8)
    flick = (.15 if math.sin(t * 40) > 0 else .9) if i == 5 and lt > 1.0 else 1
    speaker(c, t, 760, 1050, sk, (1, .15, .2) if red else (.3, .85, 1), pulse, flick)
    pose = {0: "idle", 1: "idle", 2: "shrug", 3: "idle", 4: "point", 5: "phone", 6: "scared"}[i]
    scared = {0: 0, 1: .3, 2: .1, 3: .5 if lt > 1.3 else .2, 4: .55, 5: .3, 6: 1 if lt > 1.2 else .6}[i]
    look = (1, -.3) if i in (1, 3, 6) or talking(t) else ((0, .9) if i == 5 else (0, 0))
    dx = 540 - 210 * ease((t - TIM[1]["start"]) / .6)
    daniel(c, t, dx, pose, scared, look, phone_k=lt / 1.4 if i == 5 else 0, tag=ease(lt * 3) if i == 4 else 0)
    if i == 2: calendar(c, t, lt * 2.5)
    if i == 3:
        q = next((s for s, e in TALK if s >= TIM[3]["start"]), TIM[3]["start"]); bubble(c, "Goodnight, Sarah.", 640, 720, (t - q) * 4)
    if i == 6:
        qs = [s for s, e in TALK if s >= TIM[6]["start"]]
        if qs: bubble(c, "Goodnight, Sarah.", 420, 505, (t - qs[0]) * 4)
        if len(qs) > 2: bubble(c, "Goodnight, Daniel.", 420, 620, (t - qs[2]) * 4, (.85, .08, .12))
    c.restore()
    if red: c.set_source_rgba(.7, 0, .05, .12 + .08 * math.sin(t * 10)); c.paint()
    g = cairo.RadialGradient(W / 2, H * .55, 500, W / 2, H * .55, 1300); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .6); c.set_source(g); c.paint()
    title(c, TITLE)
    if t < .4: c.set_source_rgba(0, 0, 0, 1 - t / .4); c.paint()

def chunk(k):
    n = int(END * FPS); a, b = n * k // 4, n * (k + 1) // 4; out = f"{OUT}.part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "fast", out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b): draw(s, f / FPS); s.flush(); p.stdin.write(s.get_data())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    if len(sys.argv) > 4:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw(s, float(sys.argv[4])); s.write_to_png(OUT); sys.exit()
    from multiprocessing import Pool
    parts = Pool(4).map(chunk, range(4))
    open(f"{OUT}.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}.txt", "-i", f"{V}/vo.wav",
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.5:d={END:.2f}",
        "-filter_complex", f"[0:v]ass={V}/captions_flat.ass[v];[2:a]lowpass=f=300,volume=0.07[n];[1:a]loudnorm=I=-15[vo];[vo][n]amix=inputs=2:normalize=0[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-t", f"{END:.2f}", OUT], check=True)
    for p in parts + [f"{OUT}.txt"]: os.remove(p)
    print("done", OUT)
