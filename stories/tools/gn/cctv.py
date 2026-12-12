"""Security-camera look for the 3D sets: infrared black-and-white grade, grain, scanlines, HUD."""
import math, cairo, numpy as np
from toon3d import W, H, INK

MONO = "JetBrains Mono"
_rng = np.random.default_rng(3)
def _noise_surface():
    a = _rng.integers(0, 256, (H // 3, W // 3), dtype=np.uint8)
    rgba = np.dstack([a, a, a, np.full_like(a, 255)])
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 3, H // 3)
    np.ndarray((H // 3, W // 3, 4), np.uint8, s.get_data())[:] = rgba; s.mark_dirty(); return s
NOISE = [_noise_surface() for _ in range(6)]
SCAN = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
_sc = cairo.Context(SCAN); _sc.set_source_rgba(0, 0, 0, .13)
for _y in range(0, H, 5): _sc.rectangle(0, _y, W, 2)
_sc.fill()

def ir_grade(c, lift=.06):
    """turn what is already drawn into infrared CCTV black and white (slight cold green)"""
    c.save()
    c.set_operator(cairo.OPERATOR_HSL_SATURATION); c.set_source_rgb(.5, .5, .5); c.paint()
    c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_rgb(.88, 1, .93); c.paint()
    c.set_operator(cairo.OPERATOR_SCREEN); c.set_source_rgb(lift, lift * 1.1, lift); c.paint()
    c.restore()

def grain(c, t, a=.12):
    c.save(); c.scale(3, 3); s = NOISE[int(t * 30) % len(NOISE)]
    c.set_source_surface(s, 0, 0); c.get_source().set_filter(cairo.FILTER_GOOD)
    c.set_operator(cairo.OPERATOR_OVERLAY); c.paint_with_alpha(a); c.restore()
    c.set_source_surface(SCAN, 0, 0); c.paint()

def clock(sec):
    sec = int(sec) % 86400; h, m, s = sec // 3600, sec // 60 % 60, sec % 60
    return f"{(h % 12) or 12:02d}:{m:02d}:{s:02d} {'AM' if h < 12 else 'PM'}"

def _txt(c, text, x, y, size, col=(1, 1, 1), anchor="l", a=1.0):
    c.select_font_face(MONO, 0, 1); c.set_font_size(size); e = c.text_extents(text)
    tx = x - e.x_advance if anchor == "r" else (x - e.x_advance / 2 if anchor == "c" else x)
    c.move_to(tx, y); c.text_path(text); c.set_source_rgba(0, 0, 0, .7 * a); c.set_line_width(6); c.stroke_preserve(); c.set_source_rgba(*col, a); c.fill()

def hud(c, t, cam_name, night, clock_sec, alpha=1.0, live=False, tag=None):
    """camera overlay: corner brackets, camera name, clock, REC/LIVE, night number"""
    if alpha <= 0: return
    c.save(); c.set_source_rgba(1, 1, 1, .75 * alpha); c.set_line_width(6)
    for (x, y, dx, dy) in ((60, 170, 1, 1), (1020, 170, -1, 1), (60, 1700, 1, -1), (1020, 1700, -1, -1)):
        c.move_to(x, y + dy * 70); c.line_to(x, y); c.line_to(x + dx * 70, y); c.stroke()
    _txt(c, cam_name, 92, 245, 38, a=alpha)
    _txt(c, clock(clock_sec), 92, 300, 42, a=alpha)
    if live:
        c.set_source_rgba(1, .15, .2, alpha); c.rectangle(842, 210, 150, 48); c.fill(); _txt(c, "LIVE", 917, 247, 38, anchor="c", a=alpha)
    elif (t * 1.2) % 1 < .6:
        c.set_source_rgba(1, .15, .2, alpha); c.arc(865, 232, 15, 0, 7); c.fill(); _txt(c, "REC", 990, 247, 38, anchor="r", a=alpha)
    if night: _txt(c, f"NIGHT {night}", 990, 300, 42, (1, .85, .3), anchor="r", a=alpha)
    if tag: _txt(c, tag, 990, 352, 34, (1, 1, 1), anchor="r", a=alpha)
    c.restore()

def eyeshine(c, pts, k, size=1.0):
    """bright night-vision eye reflections at device points"""
    if k <= 0: return
    for x, y in pts:
        g = cairo.RadialGradient(x, y, 0, x, y, 70 * size); g.add_color_stop_rgba(0, 1, 1, 1, .95 * k); g.add_color_stop_rgba(.25, 1, 1, 1, .45 * k); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.arc(x, y, 70 * size, 0, 7); c.fill()
        c.set_source_rgba(1, 1, 1, k); c.arc(x, y, 7 * size, 0, 7); c.fill()

def feed(c, t, draw_scene, cam_name, night, clock_sec, hud_alpha=1.0, live=False, tag=None, lift=.06, grain_a=.12, post=None):
    """draw a 3D scene as seen through the security camera; post(c) draws on top of the grade (glows)"""
    draw_scene(c)
    ir_grade(c, lift)
    if post: post(c)
    g = cairo.RadialGradient(W / 2, H * .55, 300, W / 2, H * .55, 1150); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .6)
    c.set_source(g); c.paint()
    grain(c, t, grain_a)
    hud(c, t, cam_name, night, clock_sec, hud_alpha, live, tag)
