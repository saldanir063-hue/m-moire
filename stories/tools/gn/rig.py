"""Cutout puppet rigs: jointed parts with thick ink outlines, flat colours + one shadow tone.
Units: feet at (0,0), about 910 units tall. Angles in radians, 0 = limb hanging straight down."""
import math, cairo
INK = (.10, .08, .12); OL = 7.0

def ink_line(c, pts, w, col):
    c.set_line_cap(1); c.set_line_join(1)
    for lw, cc in ((w + 2 * OL, INK), (w, col)):
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.set_source_rgb(*cc); c.set_line_width(lw); c.stroke()
def ink_fill(c, col, lw=OL):
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.set_line_join(1); c.stroke()
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def chain(x, y, a1, l1, a2, l2):
    """joint chain hanging from (x,y); a1 absolute angle of upper segment, a2 relative bend."""
    ex, ey = x + l1 * math.sin(a1), y + l1 * math.cos(a1)
    b = a1 + a2; return [(x, y), (ex, ey), (ex + l2 * math.sin(b), ey + l2 * math.cos(b))]
def dark(col, k=.8): return tuple(v * k for v in col)

EMO = {  # brow lift, brow tilt (+ = worried), eye scale, pupil scale, mouth
    "neutral": (0, 0, 1, 1, "flat"), "smile": (2, 0, 1, 1, "smile"), "worried": (-4, .35, 1.05, .9, "frown"),
    "scared": (-12, .55, 1.25, .65, "o"), "shock": (-16, .25, 1.35, .55, "scream"), "angry": (6, -.5, .9, 1, "grit"),
    "sleepy": (0, 0, 1, 1, "flat"), "talk": (0, 0, 1, 1, "talk")}

class Puppet:
    def __init__(self, kind):
        self.kind = kind
        if kind == "daniel":
            self.skin, self.hair = (.97, .80, .66), (.27, .18, .13)
            self.shirt, self.pants, self.shoe = (.52, .64, .82), (.24, .29, .48), (.86, .86, .9)
            self.sleeve = "short"
        elif kind == "officer":
            self.skin, self.hair = (.72, .52, .40), (.12, .1, .1)
            self.shirt, self.pants, self.shoe = (.17, .24, .40), (.13, .15, .24), (.08, .08, .1)
            self.sleeve = "long"
        elif kind == "sarah":
            self.skin, self.hair = (.86, .87, .9), (.06, .05, .08)
            self.shirt, self.pants, self.shoe = (.88, .87, .84), (.88, .87, .84), (.86, .87, .9)
            self.sleeve = "long"
        elif kind == "man":  # the barefoot stranger: pale skin, dark clothes, hair over the face
            self.skin, self.hair = (.84, .84, .87), (.07, .06, .08)
            self.shirt, self.pants, self.shoe = (.22, .22, .26), (.15, .15, .18), None
            self.sleeve = "long"
        self.marks = {}

    def draw(self, c, t, p):
        """p: pose dict. keys: lean, head, ls, le, rs, re, lh, lk, rh, rk, emo, look, blink_off, squash, prop, alpha, bust, eyes_glow"""
        g = p.get; c.save()
        sq = g("squash", 0); c.scale(1 + sq * .5, 1 - sq)
        if g("alpha", 1) < 1: c.push_group()
        bust = g("bust", False)
        if bust: c.rectangle(-1500, -3000, 3000, 3000 - 790); c.clip()  # only what shows above the blanket
        if g("clip_y") is not None: c.rectangle(-1500, -3000, 3000, 3000 + g("clip_y")); c.clip()  # e.g. seated: hide below the hips
        hipy = -470
        # ---- legs (identical, mirrored) ----
        if not bust:
            for side, a, k, lift in ((-1, g("lh", 0), g("lk", 0), g("llift", 0)), (1, g("rh", 0), g("rk", 0), g("rlift", 0))):
                hx = side * 44
                pts = chain(hx, hipy, side * .035 + side * a, 235 - 40 * lift, -side * k, 225 - 70 * lift)
                if self.kind == "sarah":
                    continue
                ink_line(c, pts, 64, self.pants)
                fx, fy = pts[2]
                c.save(); c.translate(fx, fy + 6); c.scale(side, 1)
                if self.shoe is None:  # bare foot with toes
                    c.move_to(-22, -22); c.curve_to(-22, -34, 24, -30, 42, -10); c.curve_to(54, 4, 48, 16, 34, 16); c.line_to(-22, 16); c.close_path()
                    ink_fill(c, self.skin)
                    c.set_source_rgb(*INK); c.set_line_width(3.5)
                    for tx in (18, 28, 38): c.move_to(tx, 4); c.line_to(tx + 3, 15); c.stroke()
                else:
                    c.move_to(-26, -18); c.curve_to(-26, -34, 30, -34, 48, -14); c.curve_to(62, 0, 60, 16, 40, 18); c.line_to(-26, 18); c.close_path()
                    ink_fill(c, self.shoe)
                c.restore()
            if self.kind == "sarah":  # nightgown to the ankles + bare feet
                for side in (-1, 1):
                    c.save(); c.translate(side * 40, -4); c.scale(side, 1); c.move_to(-20, -16); c.curve_to(-20, -30, 26, -30, 40, -10); c.curve_to(48, 6, 30, 14, -20, 14); c.close_path(); ink_fill(c, self.skin); c.restore()
                sway = math.sin(t * 1.3) * 10
                c.move_to(-90, hipy - 40); c.curve_to(-120, -250, -150 + sway, -80, -140 + sway, -22); c.line_to(140 + sway, -22); c.curve_to(150 + sway, -80, 120, -250, 90, hipy - 40); c.close_path()
                ink_fill(c, self.shirt)
                c.set_source_rgba(0, 0, 0, .08); c.move_to(20, hipy - 30); c.curve_to(60, -250, 90 + sway, -100, 100 + sway, -24); c.line_to(140 + sway, -22); c.curve_to(150 + sway, -80, 120, -250, 90, hipy - 40); c.close_path(); c.fill()
        # ---- torso (rotates around the pelvis) ----
        c.save(); c.translate(0, hipy); c.rotate(g("lean", 0)); c.translate(0, -hipy)
        top = -755
        if self.kind == "sarah":
            c.save(); c.translate(0, top - 40); c.rotate(g("head", 0)); c.translate(0, -(top - 40)); hy = -868
            c.move_to(-96, hy - 30); c.curve_to(-150, hy + 140, -140, hy + 300, -120, hy + 360); c.line_to(120, hy + 360); c.curve_to(140, hy + 300, 150, hy + 140, 96, hy - 30); c.close_path(); ink_fill(c, self.hair); c.restore()
        c.move_to(-92, top); c.line_to(92, top); c.curve_to(96, -640, 82, -540, 76, hipy + 8); c.line_to(-76, hipy + 8); c.curve_to(-82, -540, -96, -640, -92, top); c.close_path()
        ink_fill(c, self.shirt)
        c.save(); c.move_to(-92, top); c.line_to(92, top); c.curve_to(96, -640, 82, -540, 76, hipy + 8); c.line_to(-76, hipy + 8); c.curve_to(-82, -540, -96, -640, -92, top); c.close_path(); c.clip()
        c.set_source_rgb(*dark(self.shirt, .84)); c.rectangle(32, top - 10, 80, 320); c.fill(); c.restore()
        c.move_to(-92, top); c.line_to(92, top); c.curve_to(96, -640, 82, -540, 76, hipy + 8); c.line_to(-76, hipy + 8); c.curve_to(-82, -540, -96, -640, -92, top); c.close_path()
        c.set_source_rgb(*INK); c.set_line_width(OL); c.stroke()
        if self.kind == "officer":
            rr(c, -80, hipy - 30, 160, 34, 6); ink_fill(c, (.08, .08, .1), 5)
            c.set_source_rgb(.85, .7, .2); rr(c, -16, hipy - 26, 32, 26, 4); c.fill()
            c.move_to(-50, -690); c.line_to(-30, -700); c.line_to(-26, -662); c.line_to(-40, -650); c.line_to(-54, -662); c.close_path(); ink_fill(c, (.95, .78, .25), 4)
            c.set_source_rgb(*INK); c.set_line_width(4); c.move_to(0, top); c.line_to(0, hipy - 30); c.stroke()
            for yy in (-700, -640, -580): c.arc(10, yy, 5, 0, 7); c.fill()
        elif self.kind == "daniel":
            c.set_source_rgb(*dark(self.shirt, .7)); c.set_line_width(5); c.move_to(-34, top + 2); c.curve_to(-20, top + 34, 20, top + 34, 34, top + 2); c.stroke()
            rr(c, -82, hipy - 22, 164, 30, 10); ink_fill(c, self.pants, 5)
        # ---- arms ----
        for side, a, e in ((-1, g("ls", .12), g("le", .1)), (1, g("rs", .12), g("re", .1))):
            sx = side * 86
            pts = chain(sx, top + 22, side * a, 168, side * e, 158)
            ink_line(c, pts, 44, self.skin if self.sleeve == "short" else self.shirt)
            if self.sleeve == "short":
                mx, my = (pts[0][0] * .45 + pts[1][0] * .55), (pts[0][1] * .45 + pts[1][1] * .55)
                ink_line(c, [pts[0], (mx, my)], 58, self.shirt)
            hx, hy = pts[2]
            c.arc(hx, hy, 27, 0, 7); ink_fill(c, self.skin)
            self.marks["lhand" if side < 0 else "rhand"] = c.user_to_device(hx, hy)
            prop = g("prop")
            if prop and prop[0] == ("l" if side < 0 else "r"):
                self._prop(c, t, prop[1], hx, hy, side * a + side * e)
        # ---- neck + head ----
        ink_line(c, [(0, top + 10), (0, top - 40)], 50, dark(self.skin, .88))
        c.save(); c.translate(0, top - 40); c.rotate(g("head", 0)); c.translate(0, -(top - 40))
        hy = -868
        self._head(c, t, p, hy)
        c.restore()
        c.restore()  # torso rotation
        if g("alpha", 1) < 1: c.pop_group_to_source(); c.paint_with_alpha(g("alpha", 1))
        c.restore()

    def _prop(self, c, t, what, x, y, ang):
        c.save(); c.translate(x, y); c.rotate(-ang)
        if what == "flashlight":
            rr(c, -14, -10, 28, 110, 8); ink_fill(c, (.2, .2, .24), 5); rr(c, -22, 90, 44, 34, 8); ink_fill(c, (.3, .3, .35), 5)
            self.marks["beam"] = c.user_to_device(0, 124)
        elif what == "phone":
            rr(c, -36, -70, 72, 124, 12); ink_fill(c, (.1, .1, .12), 5); rr(c, -28, -60, 56, 100, 6); c.set_source_rgb(.75, .88, 1); c.fill()
        elif what == "suitcase":
            rr(c, -70, 10, 140, 120, 14); ink_fill(c, (.6, .25, .2), 6); rr(c, -24, -10, 48, 26, 8); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        c.restore()

    def _head(self, c, t, p, hy):
        g = p.get; R = 84
        lift, tilt, esc, psc, mouth = EMO[g("emo", "neutral")]
        lx, ly = g("look", (0, 0)); self.marks["eyes"] = []
        for sx in (-1, 1):
            c.arc(sx * (R - 4), hy + 8, 20, 0, 7); ink_fill(c, self.skin, 6)
        c.arc(0, hy, R, 0, 7); ink_fill(c, self.skin)
        c.save(); c.arc(0, hy, R, 0, 7); c.clip(); c.set_source_rgb(*dark(self.skin, .9)); c.arc(R * .95, hy + 10, R * .85, 0, 7); c.fill(); c.restore()
        c.arc(0, hy, R, 0, 7); c.set_source_rgb(*INK); c.set_line_width(OL); c.stroke()
        # eyes
        blink = (not g("blink_off")) and ((t + hash(self.kind) % 7 * .37) % 3.4) < .1
        for sx in (-1, 1):
            ex, ey = sx * 31, hy + 4
            if self.kind == "man":  # hollow sockets; eyeshine = night-vision reflection
                c.set_source_rgb(.1, .08, .12); c.save(); c.translate(ex, ey + 4); c.scale(1, 1.2); c.arc(0, 0, 15, 0, 7); c.restore(); c.fill()
                sh = g("eyeshine", 0)
                c.set_source_rgba(1, 1, 1, .5 + .5 * sh); c.arc(ex, ey + 4, 3 + 5 * sh, 0, 7); c.fill()
                self.marks.setdefault("eyes", []).append(c.user_to_device(ex, ey + 4))
                continue
            if g("eyes_glow"):
                ex = ex * .55; gg = cairo.RadialGradient(ex, ey, 0, ex, ey, 46); gg.add_color_stop_rgba(0, 1, .1, .1, .9 * g("eyes_glow")); gg.add_color_stop_rgba(1, 1, .1, .1, 0)
                c.set_source(gg); c.arc(ex, ey, 46, 0, 7); c.fill()
                c.set_source_rgba(1, .25, .2, g("eyes_glow")); c.save(); c.translate(ex * .55, ey); c.scale(1.3, .7); c.arc(0, 0, 8, 0, 7); c.restore(); c.fill(); continue
            if blink or g("emo") == "sleepy":
                c.set_source_rgb(*INK); c.set_line_width(5); c.set_line_cap(1); c.move_to(ex - 15, ey + 2); c.curve_to(ex - 5, ey + 9, ex + 5, ey + 9, ex + 15, ey + 2); c.stroke()
            else:
                c.save(); c.translate(ex, ey); c.scale(esc * .85, esc * 1.05); c.arc(0, 0, 19, 0, 7); c.restore(); ink_fill(c, (1, 1, 1), 4)
                px, py = ex + lx * 8, ey + ly * 8
                c.set_source_rgb(.08, .06, .08); c.arc(px, py, 9 * psc, 0, 7); c.fill()
                c.set_source_rgb(1, 1, 1); c.arc(px - 3, py - 4, 3.2 * psc, 0, 7); c.fill()
            c.set_source_rgb(*dark(self.hair, 1) if self.kind != "sarah" else INK); c.set_line_width(7); c.set_line_cap(1)
            by = ey - 32 - lift; tl = tilt * 14 * sx
            c.move_to(ex - 16, by + tl); c.line_to(ex + 16, by - tl); c.stroke()
        if self.kind not in ("sarah", "man"):
            c.set_source_rgba(1, .45, .45, .25); [c.arc(sx * 52, hy + 34, 13, 0, 7) or c.fill() for sx in (-1, 1)]
            c.set_source_rgb(*dark(self.skin, .7)); c.set_line_width(4); c.move_to(2, hy + 14); c.line_to(8, hy + 30); c.line_to(-2, hy + 32); c.stroke()
        # mouth
        my = hy + 52; c.set_source_rgb(*INK); c.set_line_width(5); c.set_line_cap(1)
        if (self.kind == "sarah" and g("eyes_glow")) or self.kind == "man":
            pass
        elif mouth == "smile": c.move_to(-20, my - 4); c.curve_to(-8, my + 8, 8, my + 8, 20, my - 4); c.stroke()
        elif mouth == "frown": c.move_to(-16, my + 4); c.curve_to(-6, my - 4, 6, my - 4, 16, my + 4); c.stroke()
        elif mouth == "o": c.save(); c.translate(0, my + 2); c.scale(1, 1.3); c.arc(0, 0, 11, 0, 7); c.restore(); ink_fill(c, (.45, .1, .14), 4)
        elif mouth == "scream": c.save(); c.translate(0, my + 6); c.scale(1, 1.5); c.arc(0, 0, 15, 0, 7); c.restore(); ink_fill(c, (.45, .1, .14), 4)
        elif mouth == "grit": rr(c, -18, my - 6, 36, 14, 4); ink_fill(c, (1, 1, 1), 4)
        else: c.move_to(-14, my); c.line_to(14, my); c.stroke()
        # hair / hat
        if self.kind == "daniel":
            c.move_to(-90, hy - 2)
            spikes = [(-98, hy - 56), (-74, hy - 70), (-84, hy - 108), (-40, hy - 96), (-26, hy - 130), (8, hy - 100), (34, hy - 128), (46, hy - 92), (86, hy - 100), (78, hy - 58), (96, hy - 30), (90, hy - 2)]
            for k, (x, y) in enumerate(spikes): c.line_to(x + math.sin(t * 2.2 + k) * 1.5, y)
            c.curve_to(64, hy - 46, 20, hy - 52, -10, hy - 50); c.curve_to(-46, hy - 48, -72, hy - 30, -90, hy - 2); c.close_path(); ink_fill(c, self.hair)
            c.set_source_rgba(1, 1, 1, .2); c.set_line_width(6); c.move_to(-52, hy - 82); c.line_to(-20, hy - 96); c.stroke()
        elif self.kind == "officer":
            c.move_to(-86, hy - 20); c.curve_to(-80, hy - 70, 80, hy - 70, 86, hy - 20); c.line_to(-86, hy - 20); c.close_path(); ink_fill(c, self.hair)
            rr(c, -92, hy - 118, 184, 80, 22); ink_fill(c, self.shirt)
            c.move_to(-96, hy - 44); c.curve_to(-40, hy - 20, 40, hy - 20, 104, hy - 44); c.line_to(100, hy - 30); c.curve_to(40, hy - 4, -40, hy - 4, -96, hy - 30); c.close_path(); ink_fill(c, (.06, .06, .08), 5)
            c.move_to(0, hy - 104); c.line_to(16, hy - 86); c.line_to(0, hy - 64); c.line_to(-16, hy - 86); c.close_path(); ink_fill(c, (.95, .78, .25), 4)
            c.move_to(-26, hy + 40); c.curve_to(-10, hy + 30, 10, hy + 30, 26, hy + 40); c.curve_to(10, hy + 48, -10, hy + 48, -26, hy + 40); c.close_path(); c.set_source_rgb(.12, .08, .06); c.fill()
        elif self.kind == "man":  # long greasy hair, ragged fringe down to the eyes
            c.move_to(-98, hy + 70); c.curve_to(-112, hy - 40, -90, hy - 100, -20, hy - 104); c.curve_to(50, hy - 108, 104, hy - 70, 100, hy + 70)
            pts = [(84, hy + 96), (74, hy + 20), (58, hy - 8), (44, hy - 30), (30, hy - 6), (16, hy - 38), (0, hy - 14), (-14, hy - 40), (-30, hy - 10), (-44, hy - 34), (-60, hy - 4), (-74, hy + 24), (-84, hy + 100)]
            for k, (x, y) in enumerate(pts): c.line_to(x + math.sin(t * 1.7 + k) * 1.2, y)
            c.close_path(); ink_fill(c, self.hair)
        elif self.kind == "sarah":  # two curtains of hair, face only visible through the parting
            for sx in (-1, 1):
                c.move_to(0, hy - 96); c.curve_to(sx * 70, hy - 100, sx * 110, hy - 60, sx * 104, hy + 20)
                c.curve_to(sx * 100, hy + 120, sx * 96, hy + 200, sx * 90, hy + 250); c.line_to(sx * 50, hy + 250)
                c.curve_to(sx * 56, hy + 120, sx * 54, hy + 40, sx * 46, hy - 20); c.curve_to(sx * 36, hy - 60, sx * 14, hy - 84, 0, hy - 90); c.close_path(); ink_fill(c, self.hair)

def walk_pose(t, speed=1.0, amp=1.0):
    """front-facing walk: alternating knee lift, arm swing, body bob and sway"""
    ph = t * 2 * math.pi * 1.0 * speed; s = math.sin(ph)
    return {"llift": max(0, s) * amp, "rlift": max(0, -s) * amp, "lh": .04 * s, "rh": .04 * s,
            "ls": .14 + .22 * s * amp, "rs": .14 - .22 * s * amp, "le": .25, "re": .25,
            "bob": -abs(s) * 16 * amp, "lean": .03 * s * amp}

def idle(t, k=0.0):
    b = math.sin(t * 2.1 + k)
    return {"ls": .12 + .02 * b, "rs": .12 - .02 * b, "le": .12, "re": .12, "bob": b * 4, "lean": .012 * math.sin(t * 1.3 + k)}
