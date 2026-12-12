"""3D sets for 'Closer': backyard seen from the porch security camera (with the house's back wall
behind it) and the living room. Muted flat colours."""
import math, random, cairo
from toon3d import box, prism, room, quad, Face, sub, add, mul, cross, norm, dot
from sets import door_decal, panel_decal, frame_decal

LAWN, LAWN2 = (.33, .47, .30), (.29, .42, .27)
WOOD, WOOD2, DECK = (.50, .38, .28), (.42, .31, .22), (.55, .42, .31)
SIDING = (.70, .68, .64)
CAM_POS = (4.45, 2.7, -2.35)       # porch security camera
SWING = (-4.0, 2.3, -10.0)         # top bar centre of the swing set
MUD = (.6, -7.4)

def beam(p0, p1, w, col, layer=1):
    """square beam between two points"""
    d = norm(sub(p1, p0)); a = (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)
    u = norm(cross(d, a)); v = cross(d, u); h = w / 2
    cs = lambda p: [add(p, add(mul(u, sx * h), mul(v, sy * h))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A, B = cs(p0), cs(p1); mid = mul(add(p0, p1), .5); F = []
    for i in range(4):
        j = (i + 1) % 4; pts = [A[i], A[j], B[j], B[i]]
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        cen = mul(add(add(pts[0], pts[1]), add(pts[2], pts[3])), .25)
        if dot(n, sub(cen, mid)) < 0: pts = pts[::-1]; n = mul(n, -1)
        F.append(Face(pts, col, n, layer, True))
    return F

def fence_decal(c, light):
    c.set_source_rgb(*WOOD); c.paint()
    c.set_source_rgba(0, 0, 0, .28); c.set_line_width(.004)
    for k in range(1, 60): c.move_to(k / 60, 0); c.line_to(k / 60, 1); c.stroke()
    c.set_source_rgba(0, 0, 0, .18); c.rectangle(0, .18, 1, .05); c.rectangle(0, .72, 1, .05); c.fill()
def mud_decal(prints):
    def d(c, light):
        rnd = random.Random(5); c.set_source_rgb(.30, .22, .15); c.move_to(.5 + .45, .5)
        for k in range(1, 25):
            a = k / 24 * 2 * math.pi; r = .38 + .1 * rnd.random(); c.line_to(.5 + r * math.cos(a), .5 + r * math.sin(a))
        c.close_path(); c.fill()
        c.set_source_rgba(.2, .14, .1, .8)
        for _ in range(14): c.arc(rnd.uniform(.2, .8), rnd.uniform(.2, .8), rnd.uniform(.02, .05), 0, 7); c.fill()
        if prints:  # the officer's boot prints only
            for k, (x, y) in enumerate(((.36, .78), (.52, .6), (.4, .42), (.56, .26))):
                c.save(); c.translate(x, y); c.rotate(-.2 + .3 * (k % 2)); c.set_source_rgb(.18, .12, .08)
                c.save(); c.scale(.05, .1); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
                c.set_source_rgba(.32, .24, .17, 1); c.set_line_width(.008)
                for j in range(-3, 4): c.move_to(-.035, j * .022); c.line_to(.035, j * .022); c.stroke()
                c.restore()
    return d
def deck_decal(c, light):
    c.set_source_rgb(*DECK); c.paint(); c.set_source_rgba(0, 0, 0, .22); c.set_line_width(.006)
    for k in range(1, 24): c.move_to(k / 24, 0); c.line_to(k / 24, 1); c.stroke()
def living_window(st):
    def d(c, light):
        c.set_source_rgb(.05, .05, .09); c.paint()
        if st.get("win_lit", True):
            g = cairo.RadialGradient(.45, .62, .02, .45, .62, .6); g.add_color_stop_rgba(0, .55, .7, 1, .9); g.add_color_stop_rgba(1, .1, .15, .3, .4)
            c.set_source(g); c.paint()
            c.set_source_rgb(.02, .02, .04)  # someone on the couch, head and shoulders
            c.arc(.45, .5, .085, 0, 7); c.fill(); c.move_to(.25, 1); c.curve_to(.27, .7, .33, .62, .45, .62); c.curve_to(.57, .62, .63, .7, .65, 1); c.close_path(); c.fill()
            c.set_source_rgba(.7, .85, 1, .9); c.rectangle(.42, .66, .06, .08); c.fill()  # phone
        c.set_source_rgb(.85, .85, .82); c.rectangle(0, 0, 1, .04); c.rectangle(0, .96, 1, .04); c.rectangle(0, 0, .03, 1); c.rectangle(.97, 0, .03, 1); c.rectangle(.485, 0, .03, 1); c.fill()
    return d
def upstairs_window(face):
    def d(c, light):
        c.set_source_rgb(.04, .04, .07); c.paint()
        c.set_source_rgba(.2, .2, .26, .8); c.set_line_width(.02)
        for x in (.12, .2, .8, .88): c.move_to(x, 0); c.curve_to(x + .03, .4, x - .03, .7, x, 1); c.stroke()  # curtains
        if face > 0:  # pale, tilted face behind the glass, hair over it, eyes catching the infrared
            c.save(); c.translate(.5, .5); c.rotate(.2)
            c.set_source_rgba(.8, .8, .84, face); c.save(); c.scale(.1, .19); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
            c.set_source_rgba(.03, .02, .04, face)
            c.move_to(-.13, -.08); c.curve_to(-.12, -.3, .12, -.3, .13, -.08)
            for x, y in ((.09, -.03), (.05, -.07), (.01, -.02), (-.04, -.06), (-.09, -.02)): c.line_to(x, y)
            c.close_path(); c.fill()
            for sgn in (-1, 1):
                c.move_to(sgn * .12, -.1); c.curve_to(sgn * .07, .05, sgn * .08, .2, sgn * .12, .36); c.line_to(sgn * .19, .36); c.curve_to(sgn * .18, .1, sgn * .17, -.05, sgn * .12, -.1); c.close_path(); c.fill()
            for x in (-.04, .04):
                c.save(); c.translate(x, .03); c.scale(.022, .03); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
            for x in (-.04, .04):
                g = cairo.RadialGradient(x, .03, 0, x, .03, .06); g.add_color_stop_rgba(0, 1, 1, 1, .9 * face); g.add_color_stop_rgba(1, 1, 1, 1, 0)
                c.set_source(g); c.arc(x, .03, .06, 0, 7); c.fill()
                c.set_source_rgba(1, 1, 1, face); c.arc(x, .03, .011, 0, 7); c.fill()
            c.restore()
        c.set_source_rgb(.85, .85, .82); c.rectangle(0, 0, 1, .05); c.rectangle(0, .95, 1, .05); c.rectangle(0, 0, .04, 1); c.rectangle(.96, 0, .04, 1); c.fill()
    return d

def tree(x, z, h, r, col=(.2, .3, .22)):
    F = prism(x, z, .18, 0, h * .45, WOOD2, sides=7)
    for k in range(3):
        F += prism(x, z, r * (1 - k * .28), h * (.35 + k * .22), h * (.62 + k * .2), col, sides=8)
    return F

def backyard(st):
    """st: night, swing (angle), mud_prints, house (draw back wall), win_lit, face_up, extra"""
    night = st.get("night", True)
    F = [Face([(-16, 0, 10), (-16, 0, -26), (16, 0, -26), (16, 0, 10)], LAWN, (0, 1, 0), 0, False),
         Face([(-45, 0, -27), (-45, 22, -27), (45, 22, -27), (45, 0, -27)], (.05, .06, .1) if night else (.55, .72, .9), (0, 0, 1), 0, False)]
    for k in range(6):  # mowing stripes
        z0 = -3 - k * 2.6
        F += quad((-12, .005, z0), (12, .005, z0), (12, .005, z0 - 1.3), (-12, .005, z0 - 1.3), LAWN2, layer=.2)
    for x, z, h, r in ((-10, -21, 6, 2.2), (-5.5, -22.5, 7.5, 2.6), (0, -21.5, 5.5, 2.0), (4.5, -23, 8, 2.8), (9.5, -21, 6.5, 2.3), (13, -19, 5, 1.8)):
        F += tree(x, z, h, r)
    F += quad((-13, 1.8, -18), (13, 1.8, -18), (13, 0, -18), (-13, 0, -18), WOOD, draw=fence_decal, layer=.6)
    # swing set
    sx, sy, sz = SWING
    for ex in (sx - 1.3, sx + 1.3):
        for dz in (-.8, .8): F += beam((ex, 0, sz + dz), (ex, sy, sz), .1, (.62, .2, .2))
    F += beam((sx - 1.35, sy, sz), (sx + 1.35, sy, sz), .12, (.62, .2, .2))
    for k, (cx, ang) in enumerate(((sx - .5, st.get("swing", 0)), (sx + .55, 0))):
        L = 1.75; py, pz = sy - L * math.cos(ang), sz + L * math.sin(ang)
        for dx in (-.22, .22): F += beam((cx + dx, sy, sz), (cx + dx, py, pz), .025, (.6, .6, .62))
        F += box(cx - .27, cx + .27, py - .05, py + .02, pz - .12, pz + .12, (.2, .25, .55))
    # shed
    F += box(6.2, 8.8, 0, 2.2, -15, -12.6, (.55, .48, .4))
    F += box(6.0, 9.0, 2.2, 2.4, -15.2, -12.4, (.32, .2, .18))
    F += quad((7.0, 1.8, -12.59), (8.0, 1.8, -12.59), (8.0, 0, -12.59), (7.0, 0, -12.59), WOOD2, layer=.95)
    # mud patch
    mx, mz = MUD
    F += quad((mx - 1.1, .01, mz - .9), (mx + 1.1, .01, mz - .9), (mx + 1.1, .01, mz + .9), (mx - 1.1, .01, mz + .9), (.3, .22, .15), draw=mud_decal(st.get("mud_prints", False)), layer=.3)
    # porch deck, steps, posts
    F += box(-5, 5, 0, .28, -2.6, 2.0, DECK, top=DECK)
    F += quad((-5, .281, -2.6), (5, .281, -2.6), (5, .281, 2.0), (-5, .281, 2.0), DECK, draw=deck_decal, layer=1.05)
    F += box(-1.1, 1.1, 0, .14, -3.05, -2.6, DECK)
    for px in (-4.8, 4.8): F += box(px - .09, px + .09, .28, 2.85, -2.55, -2.37, (.9, .9, .88))  # camera is on the right post
    if st.get("house", False):
        F += box(-7, 7, 0, 6.5, 2.0, 9, SIDING)
        F += [Face([(-7.5, 6.5, 2.0), (7.5, 6.5, 2.0), (7.5, 6.5, 9), (-7.5, 6.5, 9)], (.3, .2, .18), (0, 1, 0), 1, True)]
        F += quad((2.6, 2.2, 1.99), (5.0, 2.2, 1.99), (5.0, .9, 1.99), (2.6, .9, 1.99), (.1, .1, .15), draw=living_window(st), layer=1.1)
        F += quad((3.1, 4.4, 1.99), (4.5, 4.4, 1.99), (4.5, 3.4, 1.99), (3.1, 3.4, 1.99), (.05, .05, .08), draw=upstairs_window(st.get("face_up", 0)), layer=1.1)
        F += quad((-2.4, 4.4, 1.99), (-1.0, 4.4, 1.99), (-1.0, 3.4, 1.99), (-2.4, 3.4, 1.99), (.05, .05, .08), draw=upstairs_window(0), layer=1.1)
        F += quad((-1.0, 2.4, 1.99), (0.0, 2.4, 1.99), (0.0, .28, 1.99), (-1.0, .28, 1.99), WOOD, draw=door_decal, layer=1.1)
    return F + st.get("extra", [])

def blinds_decal(c, light):
    c.set_source_rgb(.08, .1, .18); c.paint(); c.set_source_rgba(.75, .75, .72, .9)
    for k in range(12): c.rectangle(0, k / 12 + .01, 1, .045); c.fill()
    c.set_source_rgb(.85, .85, .82); c.rectangle(0, 0, 1, .04); c.rectangle(0, .96, 1, .04); c.rectangle(0, 0, .03, 1); c.rectangle(.97, 0, .03, 1); c.fill()
def tv_decal(on):
    def d(c, light):
        c.set_source_rgb(.04, .04, .05); c.paint()
        if on: c.set_source_rgb(.25, .3, .5); c.rectangle(.04, .06, .92, .88); c.fill()
    return d
def lock_decal(c, light):
    c.set_source_rgb(.56, .38, .26); c.paint(); c.set_source_rgba(0, 0, 0, .15)
    for y in (.08, .55): c.rectangle(.12, y, .76, .38); c.fill()
    c.set_source_rgb(.85, .7, .3); c.arc(.85, .52, .04, 0, 7); c.fill(); c.rectangle(.8, .4, .1, .06); c.fill()

COUCH = (0, .45, -2.2)
HATCH = (0, 2.59, -2.15)
CORNER_CAM = (2.75, 2.45, 2.7)
def living_room(st):
    """st: tv, hatch_open, extra"""
    F = room(-3, 3, 0, 2.6, -3, 3, (.45, .33, .24), (.55, .58, .64), (.82, .82, .84), (.5, .53, .6))
    F += quad((-1.8, .02, -1.6), (1.8, .02, -1.6), (1.8, .02, .6), (-1.8, .02, .6), (.4, .26, .3), layer=.4)
    TEAL, TEAL2 = (.27, .44, .47), (.22, .37, .4)
    F += box(-1.35, 1.35, .1, .45, -2.85, -1.8, TEAL, top=(.3, .48, .5))
    F += box(-1.35, 1.35, .45, 1.08, -2.98, -2.62, TEAL2)
    for x0 in (-1.6, 1.35): F += box(x0, x0 + .25, .1, .72, -2.98, -1.8, TEAL2)
    F += box(-.75, .75, 0, .42, -1.25, -.6, (.5, .36, .25))
    F += prism(.35, -.9, .06, .42, .54, (.9, .9, .92))
    F += box(-1.15, 1.15, 0, .55, 2.55, 2.98, (.3, .24, .2))
    F += quad((-1.0, 1.55, 2.97), (1.0, 1.55, 2.97), (1.0, .7, 2.97), (-1.0, .7, 2.97), (.05, .05, .06), draw=tv_decal(st.get("tv", False)), layer=.6)
    F += quad((-2.99, 2.0, -1.4), (-2.99, 2.0, .4), (-2.99, 1.0, .4), (-2.99, 1.0, -1.4), (.1, .1, .2), draw=blinds_decal)
    F += quad((2.99, 2.1, .3), (2.99, 2.1, 1.3), (2.99, 0, 1.3), (2.99, 0, .3), (.56, .38, .26), draw=lock_decal)
    F += quad((-.7, 2.0, -2.99), (.7, 2.0, -2.99), (.7, 1.35, -2.99), (-.7, 1.35, -2.99), (.3, .3, .3), draw=frame_decal)
    F += prism(2.35, -2.5, .04, 0, 1.6, (.3, .3, .32))
    F += prism(2.35, -2.5, .2, 1.6, 1.9, (.95, .9, .8), sides=8)
    hx, hy, hz = HATCH
    F += quad((hx - .35, hy, hz - .35), (hx + .35, hy, hz - .35), (hx + .35, hy, hz + .35), (hx - .35, hy, hz + .35), (.82, .82, .84),
              draw=panel_decal(0, st.get("hatch_open", 0)))
    return F + st.get("extra", [])
