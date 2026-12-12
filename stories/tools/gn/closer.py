"""'Closer' — backyard security camera horror short, two parts.
PART=1|2 python3 -I closer.py <work_dir> [preview all|t1,t2 out.png | still t out.png | events]"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cairo
from toon3d import Cam, Light, render, Card, glow, W, H, INK, sub, norm
from rig import Puppet, idle, walk_pose, rr, ink_fill, ink_line
from sets_closer import backyard, living_room, CAM_POS, COUCH, HATCH, CORNER_CAM, MUD
import cctv
from engine import (Episode, opt, ease, spring, lerp, lerp3, dolly, shake, font, outlined_text, pop_scale, card_box,
                    dark_overlay, stat_card, checklist, comment_bubble, follow_button, next_part, title_card, run,
                    CYAN, RED, YEL, WHITE, GREEN)

PART = int(os.environ.get("PART", "1"))
E = Episode(sys.argv[1]); L, LE, wt, END = E.L, E.LE, E.wt, E.END
MAN, ME, COP = Puppet("man"), Puppet("daniel"), Puppet("officer")
ME.shirt = (.30, .46, .40)
IRL = Light(amount=1.0); DAY = Light(tint=(1, .97, .9)); NIGHT = Light(tint=(.42, .47, .82), amount=.62)
BASE = 3 * 3600 + 12 * 60  # every clip starts at 3:12 AM
STILL = dict(ls=.07, rs=.07, le=.04, re=.04, look=(0, 0))  # he never moves

# ---------------- building blocks ----------------
def man_card(pos, pose=None, t=0.0):
    return Card(pos, lambda c: (c.scale(.9, 1.08), MAN.draw(c, t, dict(pose or STILL))), layer=2.5)
def yard(c, t, cam, night, clock_off, cards=(), eyes=0, eye_size=1.0, hud_alpha=1.0, live=False, tag=None, st=None):
    MAN.marks["eyes"] = []
    cctv.feed(c, t, lambda cc: render(cc, cam, backyard(dict(st or {}, extra=list(cards))), IRL), "CAM 01  BACKYARD", night, BASE + clock_off,
              hud_alpha, live, tag, post=lambda cc: cctv.eyeshine(cc, MAN.marks.get("eyes", []), eyes, eye_size))
def yard_cam(target, fov): return Cam(CAM_POS, target, fov)
def turn_cam(yaw, pitch, fov):
    d = (math.cos(pitch) * math.sin(yaw), math.sin(pitch), -math.cos(pitch) * math.cos(yaw))
    return Cam(CAM_POS, (CAM_POS[0] + d[0], CAM_POS[1] + d[1], CAM_POS[2] + d[2]), fov)
def yaw_pitch(target):
    d = sub(target, CAM_POS); return math.atan2(d[0], -d[2]), math.atan2(d[1], math.hypot(d[0], d[2]))
def me_seated(t, pose=None, layer=2.5):
    p = dict(idle(t), clip_y=-460, rs=.35, re=-2.3, ls=.35, le=-2.3, prop=("r", "phone"), look=(0, .6), emo="neutral")
    p.update(pose or {})
    return Card((COUCH[0], COUCH[1] - .904, COUCH[2]), lambda c: ME.draw(c, t, p), layer=layer)
HEAD = (COUCH[0], COUCH[1] - .904 + 1.67, COUCH[2])
def phone_glow(c, cam, k=1.0):
    p = cam.project((HEAD[0], HEAD[1] - .35, HEAD[2] + .1))
    if p: glow(c, p[0], p[1], 2600 / p[2] * .25, (.5, .7, 1), .45 * k)
def arm_card(ext, t):
    """pale arm sliding down out of the ceiling hatch; ext 0..1"""
    def d(c):
        c.save(); c.rectangle(-400, 0, 800, 2000); c.clip()
        c.translate(0, -560 * (1 - ext))
        sw = math.sin(t * 1.4) * .04; c.rotate(sw)
        ink_line(c, [(0, -60), (6, 170)], 56, MAN.shirt)
        ink_line(c, [(6, 160), (18, 420)], 38, MAN.skin)
        c.arc(20, 450, 36, 0, 7); ink_fill(c, MAN.skin)
        for k, (dx, ln) in enumerate(((-30, 90), (-10, 112), (12, 116), (34, 98))):
            ang = (-.35 + .23 * k) + .08 * math.sin(t * 3 + k)
            x0, y0 = 20 + dx * .6, 470; ink_line(c, [(x0, y0), (x0 + math.sin(ang) * ln, y0 + math.cos(ang) * ln)], 15, MAN.skin)
        ink_line(c, [(-8, 440), (-48, 492)], 15, MAN.skin)
        c.restore()
    return Card(HATCH, d, layer=2.7)

def night_map(c, t, t0, dot_times, fifth=None, y_shift=0):
    """top-down map of the yard; red dots = where he stood each night"""
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 930 + y_shift, k); c.translate(0, y_shift)
    card_box(c, 140, 540, 800, 790, fill=(.08, .08, .12), edge=YEL)
    c.set_source_rgb(.33, .47, .30); rr(c, 170, 745, 740, 520, 10); c.fill()
    c.set_source_rgb(.29, .42, .27)
    for j in range(5): c.rectangle(170, 790 + j * 100, 740, 45); c.fill()
    c.set_source_rgb(.55, .42, .31); c.rectangle(270, 700, 540, 48); c.fill()
    rr(c, 300, 575, 480, 128, 8); ink_fill(c, (.72, .7, .66), 6)
    outlined_text(c, "HOUSE", 455, 655, 40, WHITE, 6)
    ux, uy = 650, 640; c.set_source_rgb(.25, .55, 1); c.arc(ux, uy, 20, 0, 7); c.fill(); outlined_text(c, "YOU", ux + 70, uy + 14, 32, CYAN, 5)
    c.set_source_rgb(.5, .38, .28); c.set_line_width(14); c.move_to(175, 1262); c.line_to(905, 1262); c.stroke()
    outlined_text(c, "FENCE", 820, 1245, 30, WHITE, 5)
    c.set_source_rgb(.62, .2, .2); c.set_line_width(8)
    for x in (300, 400): c.move_to(x, 990); c.line_to(x, 1030); c.stroke()
    c.move_to(296, 1000); c.line_to(404, 1000); c.stroke()
    c.set_source_rgb(.55, .48, .4); c.rectangle(800, 1100, 80, 70); c.fill()
    pts = [(517, 1222), (351, 1010), (553, 880), (688, 730), (650, 640)]
    shown = [i for i, ti in enumerate(list(dot_times) + ([fifth] if fifth is not None else [])) if t >= ti]
    if len(shown) > 1:
        c.set_source_rgba(1, .2, .25, .8); c.set_line_width(7); c.set_dash([16, 12], -t * 40)
        c.move_to(*pts[shown[0]])
        for i in shown[1:]: c.line_to(*pts[i])
        c.stroke(); c.set_dash([])
    times = list(dot_times) + ([fifth] if fifth is not None else [])
    for i in shown:
        kk = spring(t - times[i]); x, y = pts[i]
        c.save(); pop_scale(c, x, y, kk)
        if i == shown[-1]: glow(c, x, y, 90, RED, .55 + .2 * math.sin(t * 8))
        c.set_source_rgb(*RED); c.arc(x, y, 30, 0, 7); c.fill(); c.set_source_rgb(*INK); c.set_line_width(5); c.arc(x, y, 30, 0, 7); c.stroke()
        outlined_text(c, str(i + 1), x, y + 15, 40, WHITE, 6); c.restore()
    c.restore()

def phone_ui(c, t, lt, buzz_t, notif_t):
    bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, .1, .1, .2); bg.add_color_stop_rgb(1, .04, .04, .08); c.set_source(bg); c.paint()
    glow(c, 540, 1000, 700, (.4, .6, 1), .25)
    sx = (math.sin(t * 90) * 10 if 0 < t - buzz_t < .45 or 0 < t - buzz_t - .55 < .45 else 0)
    s = 1.0 + .05 * ease(lt / 4); c.save(); pop_scale(c, 540, 950, s); c.translate(540 + sx, 950); c.rotate(-.04)
    c.move_to(-260, 520); c.curve_to(-300, 200, -320, -100, -250, -200); c.line_to(-200, -150); c.curve_to(-210, 100, -200, 300, -160, 520); c.close_path(); ink_fill(c, ME.skin, 9)
    rr(c, -250, -480, 500, 940, 60); ink_fill(c, (.08, .08, .1), 10)
    rr(c, -222, -450, 444, 880, 40); c.set_source_rgb(.1, .12, .2); c.fill()
    c.save(); rr(c, -222, -450, 444, 880, 40); c.clip()
    font(c, 120); c.set_source_rgb(1, 1, 1); e = c.text_extents("3:12"); c.move_to(-e.x_advance / 2, -230); c.show_text("3:12")
    font(c, 30); e = c.text_extents("Tuesday, night 5"); c.move_to(-e.x_advance / 2, -170); c.set_source_rgba(1, 1, 1, .7); c.show_text("Tuesday, night 5")
    k = spring(t - notif_t)
    if k > 0:
        y = lerp(-520, -110, min(1, k))
        rr(c, -205, y, 410, 170, 30); c.set_source_rgba(.95, .95, .97, .97); c.fill()
        c.set_source_rgb(*RED); rr(c, -185, y + 22, 56, 56, 14); c.fill()
        c.set_source_rgb(1, 1, 1); c.arc(-157, y + 50, 12, 0, 7); c.fill()
        font(c, 22); c.set_source_rgb(.45, .45, .5); c.move_to(-115, y + 45); c.show_text("HOME CAM  ·  now")
        font(c, 32); c.set_source_rgb(.08, .08, .12); c.move_to(-185, y + 115); c.show_text("Motion detected")
        font(c, 24); c.set_source_rgb(*RED); c.move_to(-185, y + 152); c.show_text("Living Room Camera")
    c.restore()
    if 0 < t - buzz_t < 1.1:
        a = 1 - (t - buzz_t) / 1.1
        c.set_source_rgba(1, 1, 1, a); c.set_line_width(8); c.set_line_cap(1)
        for sgn in (-1, 1):
            for j in range(3): c.move_to(sgn * (290 + j * 30), -120 + j * 60); c.line_to(sgn * (310 + j * 30), -80 + j * 60); c.stroke()
    c.restore()

def padlock(c, t0, t, x=540, y=860):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, x, y, k)
    c.set_source_rgb(*INK); c.set_line_width(46); c.arc(x, y - 90, 95, math.pi, 0); c.stroke()
    c.set_source_rgb(.85, .88, .9); c.set_line_width(28); c.arc(x, y - 90, 95, math.pi, 0); c.stroke()
    rr(c, x - 150, y - 100, 300, 240, 30); ink_fill(c, GREEN, 12)
    c.set_source_rgb(*INK); c.arc(x, y, 26, 0, 7); c.fill(); c.rectangle(x - 10, y, 20, 60); c.fill()
    c.restore()

def zoom_box(c, x, y, w, h, t):
    c.save(); c.set_source_rgba(1, 1, 1, .8 + .2 * math.sin(t * 10)); c.set_line_width(5)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cx, cy = x + sx * w / 2, y + sy * h / 2
        c.move_to(cx, cy - sy * 40); c.line_to(cx, cy); c.line_to(cx - sx * 40, cy); c.stroke()
    c.restore()

# ---------------- PART 1 shots ----------------
MID, FENCE, SWINGP, PORCH = (.3, 0, -6.0), (-.5, 0, -17.4), (-4.2, 0, -9.3), (3.3, .28, -.9)
def p1_hook(c, t, lt, dur):
    eyes = ease((t - wt(0, "man") - .1) / .3)
    z = ease(lt / dur)
    cam = yard_cam(lerp3((.3, 1.0, -6.0), (.3, 1.75, -6.0), z), lerp(48, 24, z))
    yard(c, t, cam, 3, lt, [man_card(MID)], eyes, lerp(1.1, 2.0, z), hud_alpha=ease((t - 3.2) / .3))
    if t > wt(0, "3:12") - .05: stat_card(c, wt(0, "3:12") - .05, t, "CAUGHT ON CAMERA", "3:12 AM", RED, RED)
def p1_map(c, t, lt, dur):
    c.set_source_rgb(.05, .05, .08); c.paint()
    a, b = wt(0, "every"), wt(0, "closer")
    night_map(c, t, t - lt, [a + (b - a) * k / 3 for k in range(4)])
def p1_night1(c, t, lt, dur):
    z = ease(lt / dur)
    yard(c, t, yard_cam(lerp3((-1, .6, -12), (-.5, .9, -17), z), lerp(58, 40, z)), 1, 3 + lt, [man_card(FENCE)])
def p1_timelapse(c, t, lt, dur):
    z = ease(lt / dur)
    yard(c, t, yard_cam((-.5, .9, -17), 36), 1, 3 + 7200 * z, [man_card(FENCE)], tag="TIMELAPSE x240", st={"swing": .1 * math.sin(t * 9)})
    g = cairo.LinearGradient(0, 0, W, 0); ph = (lt * .8) % 1
    g.add_color_stop_rgba(max(0, ph - .2), 0, 0, 0, 0); g.add_color_stop_rgba(ph, 0, 0, 0, .25); g.add_color_stop_rgba(min(1, ph + .2), 0, 0, 0, 0)
    c.set_source(g); c.paint()
def p1_glitch(c, t, lt, dur):
    gone = t > wt(3, "glitched") + .25
    yard(c, t, yard_cam((-.5, .9, -17), 36), 1, 7203 + lt, [] if gone else [man_card(FENCE)])
    if wt(3, "glitched") + .05 < t < wt(3, "glitched") + .3:
        c.set_source_rgb(.1, .15, .5); c.paint(); cctv._txt(c, "NO SIGNAL", 540, 980, 90, anchor="c")
def p1_night2(c, t, lt, dur):
    z = ease(lt / dur)
    yard(c, t, yard_cam(lerp3((-2.5, .6, -10), (-3.8, .9, -9.6), z), lerp(52, 40, z)), 2, 2 + lt, [man_card(SWINGP)], st={"swing": .22 * math.sin(t * 1.7)})
def p1_night3(c, t, lt, dur):
    z = ease(lt / dur)
    yard(c, t, yard_cam(lerp3((.6, 1.05, -6.5), (.4, 1.25, -6.2), z), lerp(50, 40, z)), 3, 4 + lt, [man_card(MID)])
def p1_feet(c, t, lt, dur):
    z = ease(lt / .5)
    yard(c, t, yard_cam(lerp3((.4, 1.25, -6.2), (.3, .12, -6.0), z), lerp(40, 13, z)), 3, 6 + lt, [man_card(MID)], tag="ZOOM 4.0x")
    if z >= 1: zoom_box(c, 540, 1000, 600, 360, t)
POLICE_ME, POLICE_COP = (-.6, 0, -6.4), (1.7, 0, -6.9)
def p1_police(c, t, lt, dur):
    cam = dolly(lt, dur, (.5, 1.8, .5), (.5, 1.7, -.6), (.5, .9, -6.8), (.5, .85, -7.0), 48)
    cards = [Card(POLICE_COP, lambda cc: COP.draw(cc, t, dict(idle(t), emo="neutral", look=(-.5, .8))), layer=2.5),
             Card(POLICE_ME, lambda cc: ME.draw(cc, t, dict(idle(t), emo="worried", look=(1, .3))), layer=2.5)]
    render(c, cam, backyard({"night": False, "mud_prints": True, "extra": cards}), DAY)
def p1_mud(c, t, lt, dur):
    cam = dolly(lt, dur, (MUD[0] + .3, 2.4, MUD[1] + 1.9), (MUD[0] + .2, 1.6, MUD[1] + 1.2), (MUD[0], 0, MUD[1] - .2), (MUD[0], 0, MUD[1] - .1), 50)
    render(c, cam, backyard({"night": False, "mud_prints": True}), DAY)
    stat_card(c, wt(6, "mud") - .1, t, "HIS FOOTPRINTS", "0", RED, RED)
def p1_porch(c, t, lt, dur):
    st_t = wt(7, "staring"); z = ease((t - st_t + .2) / 1.2)
    cam = yard_cam(lerp3((3.3, 1.75, -.9), (3.3, 2.06, -.9), z), lerp(62, 20, z))
    sx, sy = shake(t, 6 * z)
    c.save(); c.translate(sx, sy)
    yard(c, t, cam, 4, 5 + lt, [man_card(PORCH)], ease((t - st_t) / .25), lerp(1.2, 3.2, z))
    c.restore()
def p1_couch(c, t, lt, dur):
    cam = dolly(lt, dur, (0, 1.3, 1.9), (0, 1.22, .2), (0, 1.0, -2.2), (0, 1.15, -2.2), 55)
    render(c, cam, living_room({"extra": [me_seated(t, {"emo": "worried"})]}), NIGHT)
    dark_overlay(c, .3); phone_glow(c, cam)
def p1_empty(c, t, lt, dur):
    z = ease(lt / max(dur, 1))
    yard(c, t, yard_cam(lerp3((-1, .6, -12), (-.6, .5, -9), z), lerp(58, 50, z)), 5, 10 + lt, live=True)
def p1_outro(c, t, lt, dur):
    y0, p0 = yaw_pitch((-.6, .5, -9)); y1, p1 = yaw_pitch((3.8, 3.55, 2.0))
    if y1 > y0: y1 -= 2 * math.pi  # turn left, across the yard
    k = ease((t - L(10) - .2) / 2.2)
    cam = turn_cam(lerp(y0, y1, k), lerp(p0, p1, k), lerp(50, 46, k))
    face = ease((t - wt(10, "follow") - .2) / .5) if t < END - .5 else 0
    yard(c, t, cam, 5, 13 + lt, live=True, st={"house": True, "face_up": face})
    if 0 < k < 1: cctv._txt(c, "PAN  <<<", 990, 352, 34, anchor="r")
    follow_button(c, wt(10, "follow"), t); next_part(c, wt(10, "two"), t, 2)

# ---------------- PART 2 shots ----------------
def p2_recap(c, t, lt, dur):
    a, b = .2, wt(0, "tonight") - .1
    n = min(3, int((t - a) / ((b - a) / 4))) if t > a else 0
    pos, tgt, fov = [(FENCE, (-.5, .9, -17), 36), (SWINGP, (-3.8, .9, -9.6), 40), (MID, (.4, 1.25, -6.2), 40), (PORCH, (3.3, 2.06, -.9), 20)][n]
    yard(c, t, yard_cam(tgt, fov), n + 1, 2 + lt, [man_card(pos)], 1 if n == 3 else 0, 3.2, hud_alpha=ease((t - 3.2) / .3))
def p2_vanish(c, t, lt, dur):
    z = ease(lt / dur)
    yard(c, t, yard_cam(lerp3((-1, .6, -12), (-.6, .5, -9), z), lerp(58, 50, z)), 5, 10 + lt, live=True, hud_alpha=ease((t - 3.3) / .3))
def p2_locks(c, t, lt, dur):
    w = ease(lt / (dur * .7)); x = lerp(-2.1, -1.4, w)
    cam = dolly(lt, dur, (1.0, 1.55, 2.7), (.8, 1.5, 2.4), (-1.3, 1.25, -.4), (-1.3, 1.2, -.3), 60)
    pose = dict(walk_pose(t) if w < 1 else idle(t), emo="worried", look=(-.8, 0))
    render(c, cam, living_room({"extra": [Card((x, 0, .1), lambda cc: ME.draw(cc, t, pose), layer=2.5)]}), NIGHT)
    dark_overlay(c, .25)
    checklist(c, wt(1, "front") - .3, t, "LOCKED?", [(wt(1, "front"), "FRONT DOOR"), (wt(1, "back"), "BACK DOOR"), (wt(1, "window"), "WINDOWS")],
              y0=760, x0=540, w=470, fs=.8)
def p2_locked(c, t, lt, dur):
    cam = dolly(lt, dur, (1.6, 1.2, 1.0), (2.0, 1.15, 1.05), (2.99, 1.0, 1.0), (2.99, 1.0, 1.1), 50)
    render(c, cam, living_room({}), NIGHT); dark_overlay(c, .2)
    padlock(c, wt(2, "all") - .05, t)
def p2_buzz(c, t, lt, dur):
    phone_ui(c, t, lt, wt(3, "buzzed") - .05, wt(3, "motion") - .1)
def p2_nocam(c, t, lt, dur):
    cam = dolly(lt, dur, (0, 1.35, .3), (0, 1.3, -.2), (0, 1.0, -2.2), (0, 1.02, -2.2), 44)
    render(c, cam, living_room({"extra": [me_seated(t, {"emo": "scared", "look": (0, .4)})]}), NIGHT)
    dark_overlay(c, .3); phone_glow(c, cam, 1.3)
    stat_card(c, wt(4, "have") - .05, t, "LIVING ROOM CAMERAS", "0", RED, RED, y=1240)
UNKNOWN = "CAM ??  UNKNOWN"
def corner_feed(c, t, cam, clock_off, extra=(), hatch=0.0, tag=None, post=None):
    cctv.feed(c, t, lambda cc: render(cc, cam, living_room({"extra": [me_seated(t, {"emo": "neutral"})] + list(extra), "hatch_open": hatch}), IRL),
              UNKNOWN, 5, BASE + clock_off, tag=tag, post=post)
def p2_clip(c, t, lt, dur):
    z = ease((t - wt(5, "me") + .2) / 1.0)
    cam = Cam(CORNER_CAM, lerp3((0, 1.3, -2.1), (0, 1.05, -2.2), z), lerp(74, 46, z))
    corner_feed(c, t, cam, 20 + lt)
    pl = wt(5, "opened")
    if pl - .2 < t < pl + .6:
        a = 1 - ease((t - pl) / .6); c.set_source_rgba(0, 0, 0, .5 * a); c.arc(540, 960, 110, 0, 7); c.fill()
        c.set_source_rgba(1, 1, 1, a); c.move_to(505, 900); c.line_to(600, 960); c.line_to(505, 1020); c.close_path(); c.fill()
def p2_ago(c, t, lt, dur):
    cam = Cam(CORNER_CAM, (0, 1.05, -2.2), 46)
    corner_feed(c, t, cam, 26 + lt)
    stat_card(c, wt(6, "ten") - .05, t, "RECORDED", "10 SEC AGO", RED, RED, y=1130)
def p2_hand(c, t, lt, dur):
    ext = ease((t - L(7) - .4) / (wt(7, "head") - L(7) - .2))
    z = ease((t - wt(7, "head") + .3) / .8)
    cam = Cam((CORNER_CAM[0], 2.25, CORNER_CAM[2]), lerp3((0, 1.55, -2.1), (0, 1.75, -2.15), z), lerp(56, 40, z))
    corner_feed(c, t, cam, 29 + lt, [arm_card(ext, t)], hatch=min(.45, ext * 1.5))
def p2_map5(c, t, lt, dur):
    c.set_source_rgb(.05, .05, .08); c.paint()
    a = L(8)
    night_map(c, t, a - .1, [a + .1 + k * .25 for k in range(4)], wt(8, "closer"))
def p2_outro(c, t, lt, dur):
    up = ease((t - L(9) - .1) / 1.6)
    cam = Cam((0, 1.3, lerp(.4, .2, up)), lerp3((0, 1.15, -2.2), (0, 2.25, -2.2), up), 50)
    open_k = .45 * ease((t - wt(9, "up") + .1) / .5)
    render(c, cam, living_room({"hatch_open": open_k, "extra": [me_seated(t, {"emo": "neutral"})]}), NIGHT)
    phone_glow(c, cam)
    p = cam.project(HATCH); dark_overlay(c, .55, p, 600)
    gp = cam.project((HATCH[0] - .35 + .7 * open_k / 2, HATCH[1] - .01, HATCH[2]))
    if p and gp and open_k > .05:
        r = 2600 / gp[2] * .03; blink = 0 if (t * 1.3) % 3 < .12 else 1
        for dx in (-1, 1):
            ex, ey = gp[0] + dx * r * 1.4, gp[1]
            glow(c, ex, ey, r * 4, (1, 1, 1), .7 * open_k / .45)
            c.set_source_rgb(1, 1, 1); c.save(); c.translate(ex, ey); c.scale(1, max(.08, blink)); c.arc(0, 0, r * .45, 0, 7); c.restore(); c.fill()
    comment_bubble(c, wt(9, "comments"), t); follow_button(c, wt(9, "follow"), t)

# ---------------- assembly ----------------
if PART == 1:
    SHOTS = [(0, p1_hook), (wt(0, "and") - .05, p1_map), (L(1), p1_night1), (L(2), p1_timelapse), (L(3), p1_glitch), (L(4), p1_night2),
             (L(5), p1_night3), (wt(5, "close") - .05, p1_feet), (L(6), p1_police), (wt(6, "not") - .05, p1_mud), (L(7), p1_porch),
             (L(8), p1_couch), (L(9) - .05, p1_empty), (L(10), p1_outro)]
    LABELS = E.labels([(0, "closer", "EVERY NIGHT CLOSER.", RED, 0), (1, "one", "NIGHT 1", YEL, 0), (2, "move", "DIDN'T MOVE.", WHITE, 0),
                       (2, "hours", "2 HOURS.", RED, 0), (3, "gone", "GONE.", WHITE, 0), (4, "two", "NIGHT 2", YEL, 0), (5, "three", "NIGHT 3", YEL, 0),
                       (5, "shoes", "NO SHOES.", RED, 0), (6, "police", "POLICE", CYAN, 0), (6, "footprints", "NO FOOTPRINTS.", WHITE, 0),
                       (7, "four", "NIGHT 4", YEL, 0), (7, "staring", "STARING AT ME.", RED, 0), (8, "five", "NIGHT 5", YEL, 0),
                       (8, "live", "LIVE FEED", CYAN, 0), (9, "empty", "EMPTY.", RED, 0), (10, "where", "WHERE IS HE?", RED, 0)])
    TITLE = [("EVERY NIGHT", WHITE), ("CLOSER", RED)]
    GLITCH = opt(lambda: [(wt(3, "glitched"), wt(3, "glitched") + .35, 1.0)])
else:
    SHOTS = [(0, p2_recap), (wt(0, "tonight") - .05, p2_vanish), (L(1), p2_locks), (L(2), p2_locked), (L(3), p2_buzz), (L(4), p2_nocam),
             (L(5), p2_clip), (L(6), p2_ago), (L(7), p2_hand), (L(8), p2_map5), (L(9), p2_outro)]
    LABELS = E.labels([(0, "vanished", "VANISHED.", RED, 0), (2, "all", "ALL LOCKED.", GREEN, 0), (3, "motion", "MOTION DETECTED", RED, 0),
                       (5, "ceiling", "FROM THE CEILING", RED, 0), (7, "pale", "A PALE HAND", WHITE, 0), (7, "head", "ABOVE MY HEAD.", RED, 0),
                       (8, "closer", "HE'S INSIDE.", RED, 0), (9, "look", "WOULD YOU LOOK UP?", YEL, 0)])
    TITLE = [("WHO'S", WHITE), ("WATCHING?", RED)]
    GLITCH = opt(lambda: [(wt(0, "vanished"), wt(0, "vanished") + .3, .9)])

def events():
    sfx, dips = [], []
    if PART == 1:
        a, b = wt(0, "every"), wt(0, "closer")
        groups = [
            lambda: [(wt(0, "man"), "drop"), (wt(0, "3:12") - .05, "pop")] + [(a + (b - a) * k / 3, "pop") for k in range(4)],
            lambda: [(L(1) + .05, "static"), (L(2) + .05, "static")],
            lambda: [(wt(3, "glitched"), "glitch"), (wt(3, "glitched") + .05, "static"), (wt(3, "gone"), "drop")],
            lambda: [(L(4) + .3, "creak")],
            lambda: [(wt(6, "police") + d, "thump") for d in (.15, .5)] + [(wt(6, "mud") - .1, "pop")],
            lambda: [(wt(7, "staring") - 1.3, "riser"), (wt(7, "staring"), "impact"), (wt(7, "staring") + .9, "heartbeat")],
            lambda: [(L(8) + .1, "tap"), (wt(9, "empty"), "drop")],
            lambda: [(L(10) + .3, "servo"), (wt(10, "follow") + .2, "impact")] + [(wt(10, w), "pop") for w in ("comments", "follow", "two")],
        ]
        for g in (lambda: [(wt(7, "staring") - .7, wt(7, "staring") + .05, .15)], lambda: [(L(9) - .1, LE(9) + .3, .2)],
                  lambda: [(wt(10, "follow") - .3, wt(10, "follow") + .25, .2)]):
            dips += opt(g)
    else:
        groups = [
            lambda: [(.2 + k * (wt(0, "tonight") - .3) / 4, "static") for k in range(4)] + [(wt(0, "vanished"), "glitch"), (wt(0, "vanished") + .05, "drop")],
            lambda: [(wt(1, w), "click") for w in ("front", "back", "window")] + [(wt(2, "all"), "chime")],
            lambda: [(wt(3, "buzzed") - .05, "buzz"), (wt(4, "don't"), "drop")],
            lambda: [(wt(5, "opened"), "tap"), (wt(6, "ten") - .05, "impact")],
            lambda: [(L(7) + .4, "creak"), (wt(7, "head") - 1.3, "riser"), (wt(7, "head"), "impact"), (wt(7, "head") + .8, "heartbeat")],
            lambda: [(L(8) + .1 + k * .25, "pop") for k in range(4)] + [(wt(8, "closer"), "impact")],
            lambda: [(wt(9, "up") - .1, "creak")] + [(wt(9, w), "pop") for w in ("comments", "follow")],
        ]
        for g in (lambda: [(wt(4, "don't") - .2, LE(4), .3)], lambda: [(wt(7, "head") - .6, wt(7, "head") + .05, .15)],
                  lambda: [(wt(8, "closer") - .5, wt(8, "closer") + .05, .15)]):
            dips += opt(g)
    for g in groups: sfx += opt(g)
    return {"sfx": sfx, "dips": dips}

run(E, SHOTS, LABELS, lambda c, t: title_card(c, t, PART, TITLE), events, GLITCH)
