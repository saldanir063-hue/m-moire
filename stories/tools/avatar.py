"""Profile picture for Nobody Upstairs: red eyes and fingers in an ajar ceiling hatch.
python3 avatar.py out.png"""
import math, sys, cairo

W = 1080
INK = (.06, .04, .09)
CEIL = (.20, .18, .30)
CEIL_D = (.15, .13, .23)
TRIM = (.42, .38, .52)
PANEL = (.33, .30, .43)
PANEL_D = (.26, .23, .35)
VOID = (.015, .01, .025)
SKIN = (.80, .78, .82)
SKIN_D = (.62, .60, .67)

s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, W)
c = cairo.Context(s)
c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)

def rrect(x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()

def fill_ink(col, lw=16):
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()

# ceiling boards
c.set_source_rgb(*CEIL); c.paint()
for i, y in enumerate(range(-40, W + 120, 150)):
    c.rectangle(0, y, W, 150); c.set_source_rgb(*(CEIL if i % 2 else CEIL_D)); c.fill()
    c.move_to(0, y); c.line_to(W, y); c.set_source_rgba(*INK, .55); c.set_line_width(6); c.stroke()

# hatch opening
X0, Y0, S = 180, 165, 720
rrect(X0 - 34, Y0 - 34, S + 68, S + 68, 18); fill_ink(TRIM, 16)
c.rectangle(X0, Y0, S, S); fill_ink(VOID, 14)

# red glow inside the gap
EY = Y0 + 165
g = cairo.RadialGradient(W / 2, EY, 10, W / 2, EY, 330)
g.add_color_stop_rgba(0, .9, .05, .08, .28); g.add_color_stop_rgba(1, .9, .05, .08, 0)
c.save(); c.rectangle(X0 + 7, Y0 + 7, S - 14, S - 14); c.clip(); c.set_source(g); c.paint(); c.restore()

def eye(cx, cy, flip):
    w, h = 150, 68
    c.save(); c.translate(cx, cy); c.scale(-1 if flip else 1, 1); c.rotate(.16)
    glow = cairo.RadialGradient(0, 0, 5, 0, 0, 170)
    glow.add_color_stop_rgba(0, 1, .15, .12, .7); glow.add_color_stop_rgba(1, 1, .1, .1, 0)
    c.set_source(glow); c.arc(0, 0, 170, 0, 2 * math.pi); c.fill()
    c.move_to(-w / 2, 0); c.curve_to(-w / 4, -h * .95, w / 3, -h * .9, w / 2, h * .12)
    c.curve_to(w / 4, h * .75, -w / 4, h * .7, -w / 2, 0); c.close_path()
    core = cairo.RadialGradient(0, 0, 4, 0, 0, w / 2)
    core.add_color_stop_rgb(0, 1, .78, .62); core.add_color_stop_rgb(.45, 1, .2, .14); core.add_color_stop_rgb(1, .72, .02, .06)
    c.set_source(core); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    c.move_to(0, -h * .55); c.curve_to(9, -10, 9, 10, 0, h * .5); c.curve_to(-9, 10, -9, -10, 0, -h * .55)
    c.set_source_rgb(*INK); c.fill()
    c.restore()

eye(W / 2 - 140, EY, False)
eye(W / 2 + 140, EY, True)

# panel pushed up and slid down, leaving the gap at the top
PY = Y0 + 345
c.save(); c.rectangle(X0 - 40, Y0, S + 80, S + 60); c.clip()
c.rectangle(X0 - 6, PY - 4, S + 12, 34); c.set_source_rgba(0, 0, 0, .55); c.fill()
c.restore()
rrect(X0 + 10, PY, S - 20, S - 290, 10); fill_ink(PANEL, 14)
c.rectangle(X0 + 10, PY + 30, S - 20, 26); c.set_source_rgb(*PANEL_D); c.fill()
for k in (1, 2):
    xx = X0 + 10 + (S - 20) * k / 3
    c.move_to(xx, PY + 60); c.line_to(xx, PY + S - 300); c.set_source_rgba(*INK, .6); c.set_line_width(6); c.stroke()

# bony fingers hanging over the panel edge
def finger(x, y, ln, ang):
    c.save(); c.translate(x, y); c.rotate(ang)
    c.move_to(-17, -20); c.line_to(17, -20); c.curve_to(16, ln * .5, 13, ln * .85, 8, ln)
    c.curve_to(4, ln + 9, -4, ln + 9, -8, ln); c.curve_to(-13, ln * .85, -16, ln * .5, -17, -20); c.close_path()
    fill_ink(SKIN, 8)
    c.move_to(3, -20); c.curve_to(14, ln * .5, 11, ln * .8, 7, ln - 2); c.line_to(2, ln - 2); c.close_path()
    c.set_source_rgba(*SKIN_D, .9); c.fill()
    c.move_to(-9, ln - 20); c.line_to(9, ln - 20); c.line_to(5, ln + 7); c.line_to(-5, ln + 7); c.close_path()
    c.set_source_rgb(.30, .26, .34); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    for ky in (ln * .25, ln * .55):
        c.move_to(-8, ky); c.curve_to(-3, ky + 4, 3, ky + 4, 8, ky); c.set_source_rgba(*INK, .55); c.set_line_width(3.5); c.stroke()
    c.restore()

for side in (-1, 1):
    for k, (dx, ln) in enumerate(((150, 62), (190, 80), (230, 84), (270, 70))):
        finger(W / 2 + side * dx, PY + 4, ln, side * (-.05 + .04 * k))

# vignette
v = cairo.RadialGradient(W / 2, W / 2, W * .3, W / 2, W / 2, W * .72)
v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, .6)
c.set_source(v); c.paint()

s.write_to_png(sys.argv[1])
