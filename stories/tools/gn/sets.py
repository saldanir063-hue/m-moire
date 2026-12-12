"""3D sets for 'Goodnight': bedroom, attic crawlspace, house front. Muted flat colours."""
import math, random, cairo
from toon3d import box, prism, room, quad, Card, Face, INK

WALL, WALL2, FLOOR, CEIL = (.80, .74, .64), (.74, .69, .60), (.52, .37, .26), (.86, .83, .77)
WOOD, WOOD2 = (.50, .33, .22), (.42, .27, .18)

def window_decal(moon=True):
    def d(c, light):
        g = cairo.LinearGradient(0, 0, 0, 1); g.add_color_stop_rgb(0, .07, .09, .22); g.add_color_stop_rgb(1, .2, .17, .38)
        c.set_source(g); c.paint()
        rnd = random.Random(2); c.set_source_rgba(1, 1, .9, .8)
        for _ in range(18): c.arc(rnd.random(), rnd.random() * .8, .006, 0, 7); c.fill()
        if moon: c.set_source_rgb(.95, .95, .88); c.arc(.7, .28, .09, 0, 7); c.fill()
        c.set_source_rgb(*WOOD2); c.rectangle(0, 0, 1, .05); c.rectangle(0, .95, 1, .05); c.rectangle(0, 0, .05, 1); c.rectangle(.95, 0, .05, 1); c.rectangle(.475, 0, .05, 1); c.rectangle(0, .475, 1, .05); c.fill()
    return d
def frame_decal(c, light):
    c.set_source_rgb(.3, .22, .16); c.paint(); c.set_source_rgb(.55, .66, .62); c.rectangle(.08, .08, .84, .84); c.fill()
    c.set_source_rgb(.38, .5, .45); c.move_to(.08, .92); c.line_to(.35, .45); c.line_to(.55, .7); c.line_to(.72, .5); c.line_to(.92, .92); c.close_path(); c.fill()
def door_decal(c, light):
    c.set_source_rgb(.56, .38, .26); c.paint(); c.set_source_rgba(0, 0, 0, .15)
    for y in (.08, .55): c.rectangle(.12, y, .76, .38); c.fill()
    c.set_source_rgb(.85, .7, .3); c.arc(.85, .52, .04, 0, 7); c.fill()
def closet_decal(c, light):
    c.set_source_rgb(.62, .45, .3); c.paint(); c.set_source_rgb(.3, .2, .14); c.rectangle(.495, 0, .01, 1); c.fill()
    c.set_source_rgba(0, 0, 0, .12)
    for x in (.06, .56):
        for y in (.06, .52): c.rectangle(x, y, .38, .42); c.fill()
    c.set_source_rgb(.85, .7, .3); c.arc(.46, .5, .02, 0, 7); c.arc(.54, .5, .02, 0, 7); c.fill()
def switch_decal(on):
    def d(c, light):
        c.set_source_rgb(.95, .94, .9); c.paint(); c.set_source_rgb(.7, .7, .7); c.rectangle(.3, .2 if on else .5, .4, .3); c.fill()
    return d
def panel_decal(crack, open_k=0.0):
    def d(c, light):
        c.set_source_rgb(*CEIL); c.paint(); c.set_source_rgba(0, 0, 0, .35); c.set_line_width(.025); c.rectangle(.03, .03, .94, .94); c.stroke()
        if open_k > 0: c.set_source_rgb(.02, .02, .03); c.rectangle(.03, .03, .94 * open_k, .94); c.fill()
        rnd = random.Random(9); c.set_source_rgb(.15, .1, .1); c.set_line_cap(1)
        for k in range(int(16 * crack)):
            x, y = rnd.uniform(.05, .95), rnd.choice([.04, .96]) if k % 2 else rnd.uniform(.05, .95)
            c.set_line_width(.012 + .01 * rnd.random()); c.move_to(x, y)
            for _ in range(3): x += rnd.uniform(-.12, .12); y += rnd.uniform(-.12, .12); c.line_to(x, y)
            c.stroke()
    return d
def rug_decal(c, light):
    c.set_source_rgb(.55, .25, .28); c.save(); c.translate(.5, .5); c.scale(.5, .5); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
    c.set_source_rgb(.68, .35, .36); c.save(); c.translate(.5, .5); c.scale(.38, .38); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
def footprint_decal(c, light):
    c.set_source_rgba(.88, .9, .95, .8); c.save(); c.translate(.5, .62); c.scale(.32, .38); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
    for i, (x, y) in enumerate([(.3, .2), (.42, .14), (.55, .13), (.67, .17), (.76, .24)]): c.arc(x, y, .07 - i * .006, 0, 7); c.fill()

def bedroom(st):
    """st: dict(lamp=0..1, ring=(r,g,b), ring_k, crack, panel_open, switch_on, steps=n footprints, extra=[...])"""
    F = room(-2.2, 2.2, 0, 2.7, -2.4, 2.8, FLOOR, WALL, CEIL, WALL2)
    F += quad((-1.45, .02, -.4), (.35, .02, -.4), (.35, .02, 1.1), (-1.45, .02, 1.1), (.55, .25, .28), draw=rug_decal, layer=.4)
    F += quad((.95, 2.0, -2.39), (1.85, 2.0, -2.39), (1.85, 1.0, -2.39), (.95, 1.0, -2.39), (.2, .2, .3), draw=window_decal())
    F += quad((-1.15, 2.0, -2.39), (-.35, 2.0, -2.39), (-.35, 1.45, -2.39), (-1.15, 1.45, -2.39), (.3, .3, .3), draw=frame_decal)
    F += quad((2.19, 2.2, -1.7), (2.19, 2.2, -.2), (2.19, 0, -.2), (2.19, 0, -1.7), WOOD, draw=closet_decal)
    F += quad((1.55, 2.69, -1.15), (1.98, 2.69, -1.15), (1.98, 2.69, -.72), (1.55, 2.69, -.72), CEIL, draw=panel_decal(st.get("crack", 0), st.get("panel_open", 0)))
    F += quad((-2.19, 2.1, 1.7), (-2.19, 2.1, .7), (-2.19, 0, .7), (-2.19, 0, 1.7), WOOD, draw=door_decal)
    F += quad((-2.19, 1.32, .5), (-2.19, 1.32, .38), (-2.19, 1.14, .38), (-2.19, 1.14, .5), (.95, .94, .9), draw=switch_decal(st.get("switch_on", True)))
    for i in range(st.get("steps", 0)):  # footprints from the closet to the bed
        x, z = 1.85 - i * .34, -.55 - .25 * math.sin(i * .9) + (.1 if i % 2 else -.1)
        F += quad((x - .09, .015, z - .13), (x + .09, .015, z - .13), (x + .09, .015, z + .13), (x - .09, .015, z + .13), (.3, .25, .25), draw=footprint_decal, layer=.45)
    # bed
    F += box(-1.5, .1, 0, 1.15, -2.4, -2.28, WOOD)
    F += box(-1.5, .1, 0, .3, -2.28, -.3, WOOD2)
    F += box(-1.46, .06, .3, .5, -2.27, -.32, (.92, .92, .94))
    F += box(-1.38, -.78, .5, .64, -2.24, -1.96, (.97, .97, 1))
    F += box(-.66, -.06, .5, .64, -2.24, -1.96, (.97, .97, 1))
    F += box(-1.53, .13, .36, .6, -1.8, -.28, (.33, .45, .72), layer=2, top=(.38, .5, .78))
    # nightstands, speaker, lamp
    F += box(.25, .8, 0, .55, -2.4, -1.95, WOOD)
    F += prism(.52, -2.17, .09, .55, .79, (.2, .21, .25), top=(.12, .12, .15))
    F += box(-2.15, -1.62, 0, .55, -2.4, -1.95, WOOD)
    F += prism(-1.88, -2.17, .05, .55, .8, (.6, .55, .45))
    lamp = st.get("lamp", 1)
    F += prism(-1.88, -2.17, .17, .8, 1.02, (1, .88, .6) if lamp > .5 else (.55, .5, .42), sides=8)
    return F + st.get("extra", [])

def attic(st):
    F = []
    F.append(Face([(-3, 0, 1.5), (-3, 0, -5), (3, 0, -5), (3, 0, 1.5)], (.32, .25, .2), (0, 1, 0), 0, False))
    for side in (-1, 1):  # sloped roof planes
        pts = [(0, 1.7, 1.5), (0, 1.7, -5), (side * 3, .0, -5), (side * 3, .0, 1.5)]
        if side > 0: pts = pts[::-1]
        F.append(Face(pts, (.4, .3, .22), (-side * .5, -.86, 0), 0, False))
    F.append(Face([(-3, 0, -5), (0, 1.7, -5), (3, 0, -5)], (.36, .27, .2), (0, 0, 1), 0, False))
    for z in [x * .6 for x in range(-8, 3)]:  # rafters
        for side in (-1, 1):
            a, b = (0, 1.68, z), (side * 2.9, .02, z)
            F.append(Face([a, (a[0], a[1], z + .08), (b[0], b[1], z + .08), b], (.5, .37, .26), (0, -.9, .1), .3, False, two_sided=True))
    for x in [i * .55 - 2.2 for i in range(9)]:  # floor joists + insulation
        F += box(x, x + .1, 0, .12, -5, 1.5, (.5, .38, .27), layer=.6)
        if x < 2:
            F += quad((x + .12, .04, -5), (x + .53, .04, -5), (x + .53, .04, 1.5), (x + .12, .04, 1.5), (.85, .55, .58), layer=.35)
    F += box(-.12, .12, 1.66, 1.72, -5, 1.5, (.45, .33, .23), layer=.2)
    return F + st.get("extra", [])

def house_front(st):
    F = [Face([(-6, 0, 4), (-6, 0, -6), (6, 0, -6), (6, 0, 4)], (.22, .32, .24), (0, 1, 0), 0, False),
         Face([(-6, 0, -6), (-6, 6, -6), (6, 6, -6), (6, 0, -6)], (.08, .09, .18), (0, 0, 1), 0, False)]
    F += box(-3.2, 3.2, 0, 3.0, -4, -1, (.55, .6, .68), layer=.9)
    F += [Face([(-3.5, 3.0, -.8), (3.5, 3.0, -.8), (0, 4.6, -2.5)], (.35, .22, .2), (0, .5, .86), .92, True)]
    F += quad((-.55, 2.15, -.99), (.55, 2.15, -.99), (.55, 0, -.99), (-.55, 0, -.99), (1, .85, .55), layer=.95)
    for x in (-2.3, 1.4):
        F += quad((x, 2.3, -.99), (x + .9, 2.3, -.99), (x + .9, 1.3, -.99), (x, 1.3, -.99), (1, .85, .5) if st.get("lit", True) else (.15, .15, .2), layer=.95)
    F += box(-1.0, 1.0, 0, .18, -1, -.4, (.5, .5, .52), layer=.97)
    return F + st.get("extra", [])
