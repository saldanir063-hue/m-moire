"""'Goodnight' — hybrid 2D cutout + toon 3D horror short.  python3 -I film.py <work_dir> [preview t1,t2,...]"""
import sys, os, json, math, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cairo, numpy as np
from toon3d import Cam, Light, render, Card, glow, W, H, box, quad, prism, Face, INK
from sets import bedroom, attic, house_front, CEIL
from rig import Puppet, idle, walk_pose, rr, ink_fill, ink_line

WORK = sys.argv[1]; FPS = 60
TIM = json.load(open(f"{WORK}/timings.json")); WORDS = json.load(open(f"{WORK}/words.json"))
END = TIM[-1]["end"] + 1.3
FONT = "Montserrat Black"
DAN, COP, SAR = Puppet("daniel"), Puppet("officer"), Puppet("sarah")
CYAN, RED, YEL, WHITE, GREEN = (.35, .9, 1), (1, .2, .25), (1, .84, .25), (1, 1, 1), (.35, .95, .55)
DAY = Light(tint=(1, .97, .9)); NIGHT = Light(tint=(.42, .47, .82), amount=.62); REDL = Light(tint=(.9, .38, .42), amount=.6)

# ---------------- timing helpers ----------------
# PART=1 / PART=2 renders one half of the story; line numbers below always use the full script's numbering
# (0-18); 99 = Part 1's outro line, 100 = Part 2's recap hook.
PART = int(os.environ.get("PART", "0"))
MAP = ({**{i: i for i in range(12)}, 99: 12} if PART == 1 else
       {100: 0, 11: 1, 12: 2, 13: 3, 14: 4, 15: 5, 16: 6, 17: 7, 18: 8} if PART == 2 else {i: i for i in range(19)})
class Missing(Exception): pass
def _m(i):
    if i not in MAP: raise Missing(i)
    return MAP[i]
def L(i): return TIM[_m(i)]["start"]
def LE(i): return TIM[_m(i)]["end"]
def wt(i, word, occ=0, end=False):
    k = 0; li = _m(i)
    for w in WORDS:
        if w["line"] == li and w["w"].lower().strip(".,?!:\"'").startswith(word.lower()):
            if k == occ: return w["e"] if end else w["s"]
            k += 1
    raise Missing((i, word))
def opt(f):
    try: return f()
    except Missing: return []
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def spring(t):
    if t <= 0: return 0.
    return 1 - math.exp(-8 * t) * math.cos(14 * t)
def lerp(a, b, k): return a + (b - a) * k
def lerp3(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))
def dolly(lt, dur, p0, p1, t0, t1, fov=58, roll=0):
    k = ease(lt / max(dur, .01)); return Cam(lerp3(p0, p1, k), lerp3(t0, t1, k), fov, roll)
def shake(t, amt):
    r = random.Random(int(t * 60)); return (r.uniform(-amt, amt), r.uniform(-amt, amt))

# ---------------- 2D helpers ----------------
def font(c, size): c.select_font_face(FONT, 0, 0); c.set_font_size(size)
def outlined_text(c, text, x, y, size, col, ow=12, anchor="c", maxw=980):
    font(c, size)
    while c.text_extents(text).x_advance > maxw and size > 30: size -= 4; font(c, size)
    e = c.text_extents(text); tx = x - e.x_advance / 2 if anchor == "c" else x
    c.move_to(tx, y); c.text_path(text)
    c.set_source_rgb(*INK); c.set_line_width(ow); c.set_line_join(1); c.stroke_preserve(); c.set_source_rgb(*col); c.fill()
    return e.x_advance
def pop_scale(c, x, y, s):
    s = max(s, 1e-3); c.translate(x, y); c.scale(s, s); c.translate(-x, -y)
def card_box(c, x, y, w, h, fill=(.12, .1, .18), edge=YEL):
    rr(c, x, y, w, h, 26); c.set_source_rgba(*fill, .94); c.fill_preserve(); c.set_source_rgb(*edge); c.set_line_width(7); c.stroke()

# ---------------- props / cards (screen space) ----------------
def calendar(c, t0, t):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 810, 780, k * .72); c.translate(810, 780); c.rotate(.06)
    rr(c, -190, -200, 380, 400, 30); ink_fill(c, (.98, .97, .93), 9)
    c.save(); rr(c, -190, -200, 380, 110, 30); c.clip(); c.set_source_rgb(.85, .15, .2); c.paint(); c.restore()
    rr(c, -190, -200, 380, 400, 30); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke()
    outlined_text(c, "TUESDAY", 0, -122, 62, WHITE, 8)
    font(c, 200); e = c.text_extents("13"); c.move_to(-e.x_advance / 2, 140); c.set_source_rgb(*INK); c.show_text("13")
    c.restore()
def counter_card(c, t0, t, n_from, n_to, flip_t=None, title="PEOPLE LIVING HERE"):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 1150, k)
    card_box(c, 190, 1010, 700, 290, edge=RED if (flip_t and t > flip_t) else YEL)
    outlined_text(c, title, 540, 1090, 46, WHITE, 8)
    n = n_to if (flip_t is not None and t > flip_t) else n_from
    s = 1 + (.5 * math.exp(-6 * (t - flip_t)) if flip_t and t > flip_t else 0)
    c.save(); pop_scale(c, 540, 1220, s); outlined_text(c, str(n), 540, 1260, 150, RED if n == n_to and flip_t and t > flip_t else WHITE, 12); c.restore()
    c.restore()
def progress_card(c, t0, t, t_done, title="FACTORY RESET"):
    k = spring(t - t0)
    if k <= 0: return
    p = ease((t - t0 - .2) / max(.3, t_done - t0 - .2))
    c.save(); pop_scale(c, 540, 1150, k)
    card_box(c, 150, 1030, 780, 250)
    outlined_text(c, title, 540, 1110, 54, WHITE, 8)
    rr(c, 200, 1160, 680, 56, 28); c.set_source_rgb(.25, .25, .32); c.fill()
    if p > 0: rr(c, 200, 1160, max(56, 680 * p), 56, 28); c.set_source_rgb(*GREEN if p >= 1 else CYAN); c.fill()
    outlined_text(c, f"{int(p * 100)}%", 540, 1202, 40, WHITE, 6)
    c.restore()
def clock_card(c, t0, t, text="3:12 AM"):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 1200, k)
    card_box(c, 250, 1110, 580, 190, fill=(.05, .05, .08), edge=RED)
    outlined_text(c, text, 540, 1245, 120, RED, 10)
    c.restore()
def timeline_card(c, t0, t):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 1150, k)
    card_box(c, 110, 1030, 860, 250)
    c.set_source_rgb(.7, .7, .8); c.set_line_width(10); c.set_line_cap(1); c.move_to(190, 1190); c.line_to(890, 1190); c.stroke()
    m = ease((t - t0 - .3) / 1.0); x = lerp(830, 300, m)
    for xx, lab in ((830, "TODAY"), (300, "3 WEEKS AGO")):
        c.set_source_rgb(*WHITE); c.arc(xx, 1190, 14, 0, 7); c.fill(); outlined_text(c, lab, xx, 1120, 44, WHITE if lab == "TODAY" else RED, 7, maxw=420)
    c.set_source_rgb(*RED); c.arc(x, 1190, 26, 0, 7); c.fill(); c.set_source_rgb(*INK); c.set_line_width(5); c.arc(x, 1190, 26, 0, 7); c.stroke()
    c.restore()
def checklist(c, t0, t, items):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, 540, 700, k)
    card_box(c, 170, 560, 740, 110 + 95 * len(items))
    outlined_text(c, "FOUND IN THE ATTIC", 540, 640, 50, YEL, 8)
    for j, (ti, lab) in enumerate(items):
        kk = spring(t - ti)
        if kk <= 0: continue
        c.save(); y = 720 + j * 95; pop_scale(c, 260, y, kk)
        c.set_source_rgb(*GREEN); c.set_line_width(12); c.set_line_cap(1); c.move_to(230, y - 10); c.line_to(255, y + 14); c.line_to(295, y - 30); c.stroke()
        outlined_text(c, lab, 330, y + 18, 52, WHITE, 8, anchor="l"); c.restore()
    c.restore()
def name_tag(c, t0, t, x, y, name="DANIEL"):
    k = spring(t - t0)
    if k <= 0: return
    c.save(); pop_scale(c, x, y, k); c.translate(x, y); c.rotate(-.08)
    rr(c, -170, -85, 340, 170, 20); ink_fill(c, (1, 1, 1), 8)
    c.save(); rr(c, -170, -85, 340, 62, 20); c.clip(); c.set_source_rgb(.85, .12, .18); c.paint(); c.restore()
    rr(c, -170, -85, 340, 170, 20); c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
    outlined_text(c, "HELLO, MY NAME IS", 0, -42, 28, WHITE, 5); font(c, 62); e = c.text_extents(name); c.move_to(-e.x_advance / 2, 50); c.set_source_rgb(*INK); c.show_text(name)
    c.restore()
def waveform(c, t, x, y, w, h, col, amp=1.0):
    n = 34
    for i in range(n):
        a = (.25 + .75 * abs(math.sin(t * 9 + i * .7) * math.sin(t * 3.3 + i * .23))) * amp
        bh = max(10, h * a); c.set_source_rgb(*col); rr(c, x + i * w / n, y - bh / 2, w / n * .6, bh, w / n * .3); c.fill()

def phone_shot(c, t, lt, mode, cues):
    """mode 'profiles' or 'sample'. cues: dict of times."""
    bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, .12, .1, .22); bg.add_color_stop_rgb(1, .05, .04, .1); c.set_source(bg); c.paint()
    glow(c, 540, 1000, 700, (.4, .6, 1), .25)
    s = 1.0 + .06 * ease(lt / 6); c.save(); pop_scale(c, 540, 950, s); c.translate(540, 950); c.rotate(-.04 + .01 * math.sin(t))
    # hand behind phone
    c.move_to(-260, 520); c.curve_to(-300, 200, -320, -100, -250, -200); c.line_to(-200, -150); c.curve_to(-210, 100, -200, 300, -160, 520); c.close_path(); ink_fill(c, DAN.skin, 9)
    rr(c, -250, -480, 500, 940, 60); ink_fill(c, (.08, .08, .1), 10)
    rr(c, -222, -450, 444, 880, 40); c.set_source_rgb(.95, .96, .99); c.fill()
    c.save(); rr(c, -222, -450, 444, 880, 40); c.clip()
    c.set_source_rgb(.12, .12, .2); rr(c, -222, -450, 444, 120, 0); c.fill()
    font(c, 34); c.set_source_rgb(1, 1, 1); c.move_to(-180, -375); c.show_text("Voice Profiles" if mode == "profiles" else "Voice Sample")
    if mode == "profiles":
        rows = [("Daniel", "Created 2 years ago", (.25, .5, .95), cues["mine"]), ("Sarah", "Created 3 weeks ago · 3:12 AM", RED, cues["sarah"])]
        for j, (n, sub, col, hl) in enumerate(rows):
            k = spring(t - cues["two"] - j * .25)
            if k <= 0: continue
            y = -280 + j * 210
            c.save(); pop_scale(c, 0, y + 80, k)
            rr(c, -195, y, 390, 170, 26); c.set_source_rgb(1, 1, 1); c.fill_preserve()
            hot = t > hl
            c.set_source_rgb(*(col if hot else (.8, .8, .85))); c.set_line_width(8 if hot else 3); c.stroke()
            c.set_source_rgb(*col); c.arc(-120, y + 85, 48, 0, 7); c.fill()
            font(c, 52); c.set_source_rgb(1, 1, 1); c.move_to(-138, y + 104); c.show_text("?" if j else "D")
            font(c, 44); c.set_source_rgb(.1, .1, .15); c.move_to(-50, y + 78); c.show_text(n)
            if j == 0 or t > cues["created"]:
                font(c, 21); c.set_source_rgb(*(col if j else (.45, .45, .5))); c.move_to(-50, y + 122); c.show_text(sub)
            if j == 0 and hot:
                c.set_source_rgb(*GREEN); c.set_line_width(10); c.set_line_cap(1); c.move_to(130, y + 80); c.line_to(150, y + 100); c.line_to(180, y + 60); c.stroke()
            c.restore()
    else:
        c.set_source_rgb(*RED); c.arc(0, -180, 90, 0, 7); c.fill(); font(c, 100); c.set_source_rgb(1, 1, 1); c.move_to(-30, -145); c.show_text("?")
        font(c, 48); c.set_source_rgb(.1, .1, .15); e = c.text_extents("Sarah"); c.move_to(-e.x_advance / 2, -40); c.show_text("Sarah")
        playing = t > cues["play"]
        if playing: waveform(c, t, -190, 120, 380, 200 if t > cues["whisper"] else 90, RED)
        else: c.set_source_rgb(.8, .8, .85); c.rectangle(-190, 118, 380, 4); c.fill()
        pk = 1 - .2 * math.exp(-10 * (t - cues["play"])) if playing else 1
        c.save(); pop_scale(c, 0, 330, pk); c.set_source_rgb(.15, .45, 1); c.arc(0, 330, 70, 0, 7); c.fill(); c.set_source_rgb(1, 1, 1)
        if playing: c.rectangle(-22, 300, 16, 60); c.rectangle(8, 300, 16, 60); c.fill()
        else: c.move_to(-20, 295); c.line_to(35, 330); c.line_to(-20, 365); c.close_path(); c.fill()
        c.restore()
    c.restore()
    # tapping thumb
    tap = cues.get("play", 1e9) if mode == "sample" else cues["opened"]
    d = t - tap; ty = 330 if mode == "sample" else 0
    if -1 < d < .8:
        k = ease((d + 1) / .9) if d < 0 else 1 - ease(d / .8)
        c.save(); c.translate(150 - 120 * k, ty + 300 - 250 * k); c.rotate(-.6)
        rr(c, -50, -20, 100, 260, 50); ink_fill(c, DAN.skin, 9); c.restore()
    c.restore()

def house_section(c, t, lt, q_t):
    bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, .1, .12, .25); bg.add_color_stop_rgb(1, .05, .06, .14); c.set_source(bg); c.paint()
    s = 1 + .05 * ease(lt / 4); c.save(); pop_scale(c, 540, 1000, s)
    c.move_to(150, 760); c.line_to(540, 450); c.line_to(930, 760); c.close_path(); ink_fill(c, (.25, .2, .3), 10)
    rr(c, 190, 760, 700, 560, 6); ink_fill(c, (.86, .8, .7), 10)
    c.set_source_rgb(*INK); c.set_line_width(8); c.move_to(190, 1040); c.line_to(890, 1040); c.move_to(540, 760); c.line_to(540, 1320); c.stroke()
    for (x, y, lab) in ((365, 900, "BEDROOM"), (715, 900, "BATH"), (365, 1180, "KITCHEN"), (715, 1180, "LIVING")):
        outlined_text(c, lab, x, y + 15, 38, WHITE, 6)
    c.set_source_rgb(.3, .3, .4); rr(c, 260, 950, 120, 60, 8); c.fill()
    k = spring(t - q_t)
    if k > 0:
        c.save(); pop_scale(c, 540, 650, k); outlined_text(c, "?", 540, 700, 170, YEL, 12); c.restore()
        c.set_source_rgba(1, .84, .25, .25 + .15 * math.sin(t * 6)); c.move_to(170, 755); c.line_to(540, 465); c.line_to(910, 755); c.close_path(); c.fill()
    c.restore()

# ---------------- scenes ----------------
SPK = (.52, .8, -2.17)
def speaker_glow(c, cam, col, k, t, rings=False):
    p = cam.project(SPK)
    if not p: return
    r = 2000 / p[2] * .09
    glow(c, p[0], p[1], r * 9 * (1 + .15 * math.sin(t * 20) * rings), col, .6 * k)
    if rings:
        for j in range(3):
            rad = r * (2 + ((t * 2.2 + j / 3) % 1) * 7)
            c.set_source_rgba(*col, .7 * (1 - ((t * 2.2 + j / 3) % 1)) * k); c.set_line_width(max(3, r * .25)); c.arc(p[0], p[1], rad, math.pi * 1.05, math.pi * 1.95); c.stroke()
def ring_col(t): return CYAN
def bedroom_frame(c, cam, st, light, cards, t, ring=None, ring_k=1., rings=False, beam=None):
    render(c, cam, bedroom(dict(st, extra=cards)), light)
    if ring: speaker_glow(c, cam, ring, ring_k, t, rings)
    if beam: flashlight(c, *beam)
def flashlight(c, src, dst, k=1.0):
    if not src or not dst: return
    ang = math.atan2(dst[1] - src[1], dst[0] - src[0]); d = math.hypot(dst[0] - src[0], dst[1] - src[1])
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.LinearGradient(src[0], src[1], dst[0], dst[1]); g.add_color_stop_rgba(0, 1, .95, .7, .45 * k); g.add_color_stop_rgba(1, 1, .95, .7, .12 * k)
    c.set_source(g); c.move_to(*src); c.line_to(dst[0] + math.cos(ang + 1.57) * d * .18, dst[1] + math.sin(ang + 1.57) * d * .18)
    c.line_to(dst[0] - math.cos(ang + 1.57) * d * .18, dst[1] - math.sin(ang + 1.57) * d * .18); c.close_path(); c.fill(); c.restore()
    glow(c, dst[0], dst[1], d * .25, (1, .95, .75), .55 * k)
def dark_overlay(c, a, spot=None, r=380):
    if spot:
        g = cairo.RadialGradient(spot[0], spot[1], r * .3, spot[0], spot[1], r); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
        c.set_source(g)
    else: c.set_source_rgba(0, 0, 0, a)
    c.paint()
def puppet_card(p, pos, pose, t, layer=2.5, bias=0.):
    return Card(pos, lambda c: p.draw(c, t, pose), layer=layer, bias=bias)
def bed_card(p, x, pose, t, rise=0.):
    return Card((x, -1.03 + rise, -2.06), lambda c: p.draw(c, t, dict(pose, bust=True)), layer=1.5)

# individual shots: f(c, t, lt, dur)
def sh_hook(c, t, lt, dur):
    cam = dolly(lt, dur, (-.6, 1.5, 2.3), (.2, 1.1, .2), (.0, 1.0, -2.2), (.45, .85, -2.17), 58)
    eyes = ease((t - wt(0, "someone")) / .4)
    cards = [puppet_card(SAR, (.98, 0, -2.25), dict(idle(t), eyes_glow=eyes, emo="neutral", alpha=.9 * eyes), t)] if eyes > 0 else []
    bedroom_frame(c, cam, {"lamp": 0, "switch_on": False}, NIGHT, cards, t, CYAN, 1, t > wt(0, "goodnight"))
    dark_overlay(c, .35)
def sh_alone(c, t, lt, dur):
    w = ease(lt / 2.6); x = lerp(-1.7, -.1, w)
    pose = walk_pose(t) if w < 1 else idle(t); pose = dict(pose, emo="smile" if t > wt(1, "just") else "neutral", look=(.3, 0))
    cam = dolly(lt, dur, (1.0, 1.5, 3.1), (.7, 1.3, 2.4), (-.9, .95, -.6), (-.1, .85, -1.3), 60)
    bedroom_frame(c, cam, {"lamp": 1}, DAY, [puppet_card(DAN, (x, 0, .3), pose, t)], t, CYAN, .6 if t > wt(1, "speaker") else 0)
def sh_tuesday(c, t, lt, dur):
    off = wt(2, "turned", end=True) + .25
    night = t > off
    pose = dict(idle(t), rs=1.2, re=.9 if t < off - .3 else 1.3, look=(-1, -.2), emo="neutral" if not night else "worried")
    cam = dolly(lt, dur, (.4, 1.5, 2.2), (-.2, 1.45, 1.6), (-2.0, 1.1, .3), (-2.1, 1.2, .4), 55)
    bedroom_frame(c, cam, {"lamp": 0 if night else 1, "switch_on": not night}, NIGHT if night else DAY, [puppet_card(DAN, (-1.65, 0, .9), pose, t)], t)
    if night: dark_overlay(c, .25)
    calendar(c, wt(2, "last"), t) if t < off else None
def sh_goodnight1(c, t, lt, dur):
    cam = dolly(lt, dur, (.2, 1.05, -.6), (.45, .95, -1.2), (.52, .75, -2.17), (.52, .78, -2.17), 50)
    bedroom_frame(c, cam, {"lamp": 0}, NIGHT, [], t, CYAN, 1, True); dark_overlay(c, .2)
def sh_daniel(c, t, lt, dur):
    cam = dolly(lt, dur, (.75, 1.5, 1.6), (.7, 1.55, 1.1), (.75, 1.3, -.4), (.75, 1.45, -.4), 50)
    emo = "worried" if t < wt(3, "no") else "scared"
    bedroom_frame(c, cam, {"lamp": 0}, NIGHT, [puppet_card(DAN, (.75, 0, -.4), dict(idle(t), emo=emo, ls=.3, rs=.3, le=-.4, re=-.4), t)], t, CYAN, .5)
    name_tag(c, wt(3, "daniel") - .1, t, 830, 640)
    if t > wt(3, "there"): counter_card(c, wt(3, "there"), t, 1, 1)
def sh_reset(c, t, lt, dur):
    cam = dolly(lt, dur, (-.9, 1.4, 1.3), (-.6, 1.3, .7), (.6, .9, -2.0), (.65, .85, -2.1), 56)
    press = wt(4, "reset")
    pose = dict(idle(t), ls=1.25 if t > press - .4 else .3, le=.25, emo="angry" if t < wt(4, "everything") else "smile", look=(.6, .4))
    bedroom_frame(c, cam, {"lamp": 1}, DAY, [puppet_card(DAN, (.98, 0, -1.6), pose, t)], t, CYAN if t < press else (1, 1, 1), 1 if (t < press or (t * 6) % 1 < .5) else .2)
    if t > press: progress_card(c, press, t, wt(4, "everything"))
def sh_next_night(c, t, lt, dur):
    dn = wt(5, "daniel")
    k = ease((t - dn + .1) / .25)
    cam = Cam(lerp3((-.35, 1.3, .8), (-.36, .92, -1.25), ease(lt / dur) * .6 + .4 * k), lerp3((-.36, .7, -2.2), (-.36, .75, -2.1), k), 55)
    emo = "sleepy" if t < dn else "shock"
    bedroom_frame(c, cam, {"lamp": 0}, NIGHT, [bed_card(DAN, -.36, dict(idle(t), emo=emo, blink_off=t > dn), t)], t, CYAN if t < dn else RED, 1, t > wt(5, "goodnight"))
    dark_overlay(c, .25)
def sh_profiles(c, t, lt, dur):
    phone_shot(c, t, lt, "profiles", {"opened": wt(6, "opened"), "two": wt(6, "two"), "mine": wt(6, "mine"), "sarah": wt(7, "sarah"), "created": wt(7, "created")})
    if t > wt(7, "3:12"): clock_card(c, wt(7, "3:12"), t)
def sh_footsteps(c, t, lt, dur):
    fs = wt(8, "footsteps"); n = int(max(0, min(7, (t - fs) / .32 + 1))) if t > fs else 0
    cam = dolly(lt, dur, (1.2, .55, 1.6), (.6, .7, 1.2), (1.0, .1, -.8), (.2, .3, -1.5), 62)
    nb = wt(8, "neighbors")
    bedroom_frame(c, cam, {"lamp": 0, "steps": n}, NIGHT, [bed_card(DAN, -.36, dict(idle(t), emo="worried" if t < nb else "neutral", look=(1, 0)), t)], t)
    dark_overlay(c, .3)
    if t < fs: timeline_card(c, L(8), t)
def sh_sample(c, t, lt, dur):
    phone_shot(c, t, lt, "sample", {"play": wt(9, "play"), "whisper": L(10), "opened": -9})
def sh_leftside(c, t, lt, dur):
    at = wt(10, "attic")
    up = ease((t - at + .2) / .6)
    cam = Cam(lerp3((-.36, 2.2, .5), (.9, 1.5, .8), up), lerp3((-.36, .45, -1.95), (1.75, 2.7, -.95), up), 58)
    bedroom_frame(c, cam, {"lamp": 0}, NIGHT, [bed_card(DAN, -.36, dict(idle(t), emo="sleepy"), t)], t)
    dark_overlay(c, .2)
    k = spring(t - wt(10, "left"))
    if k > 0 and up < .5:
        pts = [cam.project(q) for q in ((-.68, .62, -1.95), (.1, .62, -1.95), (.1, .62, -.3), (-.68, .62, -.3))]
        if all(pts):
            cx = sum(q[0] for q in pts) / 4; cy = sum(q[1] for q in pts) / 4
            c.save(); pop_scale(c, cx, cy, k); c.move_to(*pts[0][:2])
            for q in pts[1:]: c.line_to(*q[:2])
            c.close_path(); c.set_source_rgba(1, .15, .2, .28 + .1 * math.sin(t * 8)); c.fill_preserve()
            c.set_dash([30, 18], -t * 120); c.set_source_rgb(*RED); c.set_line_width(10); c.stroke(); c.restore()
    waveform(c, t, 240, 1250, 600, 110, RED, .8)
def sh_section(c, t, lt, dur):
    house_section(c, t, lt, wt(11, "attic"))
def sh_police(c, t, lt, dur):
    cam = dolly(lt, dur, (-1.6, 1.4, 5.2), (-.4, 1.3, 3.6), (.2, 1.2, -1), (.3, 1.3, -1), 55)
    render(c, cam, house_front({"extra": [puppet_card(COP, (.95, 0, -.15), dict(idle(t), emo="neutral", look=(-1, 0)), t), puppet_card(DAN, (0, .18, -.95), dict(idle(t), emo="worried", look=(1, 0)), t)]}), NIGHT)
    for k2, col in ((0, (1, .1, .15)), (1, (.15, .3, 1))):
        on = (math.sin(t * 9 + k2 * math.pi) > 0)
        glow(c, 60 if k2 == 0 else 1020, 1250, 700, col, .55 if on else .1)
def sh_flashlight(c, t, lt, dur):
    up = ease((t - wt(12, "ceiling") + .3) / .8)
    zoom = ease((t - wt(12, "square")) / .8)
    cam = Cam(lerp3((-.8, 1.5, 2.4), (-1.0, 1.4, 2.3), up), lerp3((1.1, 1.2, -.4), (1.75, 2.55, -.95), up), lerp(60, 34, zoom))
    raise_k = ease((t - L(12) - .5) / .6)
    cards = [puppet_card(COP, (1.3, 0, -.1), dict(idle(t), rs=lerp(.2, 2.6, raise_k), re=-.1, emo="angry", look=(.5, -1), prop=("r", "flashlight")), t),
             puppet_card(DAN, (.45, 0, -.95), dict(idle(t), emo="worried", look=(.8, -.8)), t)]
    bedroom_frame(c, cam, {"lamp": 0}, NIGHT, cards, t)
    dark_overlay(c, .45, cam.project((1.76, 2.69, -.93)), 520)
    if raise_k > .5 and "beam" in COP.marks: flashlight(c, COP.marks["beam"], cam.project((1.76, 2.69, -.93)), ease((raise_k - .5) * 2))
def sh_crack(c, t, lt, dur):
    ck = ease((t - wt(13, "cracked")) / .7); ins = wt(13, "inside")
    sx, sy = shake(t, 10 * math.exp(-5 * (t - ins))) if t > ins else (0, 0)
    cam = Cam((1.4 + sx * .002, 1.4 + .1 * ease(lt / dur), -.4), (1.76, 2.7, -.94), lerp(48, 36, ease((t - ins) / .5)))
    render(c, cam, bedroom({"crack": ck * .6 + .4 * ease((t - ins) / .4)}), NIGHT)
    p = cam.project((1.76, 2.69, -.93)); dark_overlay(c, .5, p, 520)
    flashlight(c, (700, 1900), p, 1)
    if t > ins:
        rnd = random.Random(4)
        for _ in range(30):
            x0 = p[0] + rnd.uniform(-160, 160); v = rnd.uniform(300, 700); y = p[1] + (t - ins) * v
            c.set_source_rgba(.9, .85, .8, .8); c.arc(x0, y, rnd.uniform(2, 5), 0, 7); c.fill()
def sh_attic(c, t, lt, dur):
    items = [(wt(14, "blanket"), (.5, .05, -1.8)), (wt(14, "wrappers"), (-.7, .05, -1.2)), (wt(14, "charger"), (.9, .05, -.6))]
    target = (0, .2, -2.5); prev = (0, .2, -3.5)
    for ti, pos in items:
        if t > ti - .3: prev, target = target, pos
    cam = dolly(lt, dur, (0, 1.05, 1.3), (.1, .95, .2), (0, .5, -3), (.2, .3, -1.6), 62)
    extra = box(.2, .85, .04, .16, -2.1, -1.5, (.45, .28, .5))
    rnd = random.Random(1)
    for j in range(7): x, z = -.9 + rnd.random() * .5, -1.4 + rnd.random() * .4; extra += quad((x, .05, z), (x + .12, .05, z), (x + .12, .05, z + .08), (x, .05, z + .08), rnd.choice([(.9, .3, .2), (.95, .8, .2), (.2, .6, .9)]), layer=.7)
    extra += box(.85, .97, .04, .12, -.65, -.55, (.95, .95, .95))
    render(c, cam, attic({"extra": extra}), Light(amount=.75))
    sp = cam.project(target) or (540, 1100)
    dark_overlay(c, .5, sp, 600)
    flashlight(c, (880, 1950), sp, .9)
    pl = wt(14, "plugged")
    if t > pl:  # charger cable glowing toward the opening (and the wall below)
        pts = [cam.project(p) for p in [(.91, .1, -.6), (1.3, .06, -.3), (1.6, .06, .4), (1.8, .03, 1.2)]]
        pts = [p for p in pts if p]
        k = ease((t - pl) / .8); c.set_source_rgba(1, .85, .2, .95); c.set_line_width(9); c.set_line_cap(1)
        c.move_to(*pts[0][:2])
        for p in pts[1:int(1 + k * (len(pts) - 1)) + 1]: c.line_to(*p[:2])
        c.stroke()
    checklist(c, wt(14, "blanket") - .2, t, [(wt(14, "blanket"), "BLANKET"), (wt(14, "wrappers") - .3, "FOOD WRAPPERS"), (wt(14, "charger"), "PHONE CHARGER")])
    if t < wt(14, "blanket") - .2:
        k = spring(t - wt(14, "hour")); c.save(); pop_scale(c, 540, 760, k); card_box(c, 300, 660, 480, 200); outlined_text(c, "1 HOUR", 540, 800, 110, YEL, 10); c.restore()
def sh_gone(c, t, lt, dur):
    cam = dolly(lt, dur, (.1, .9, .0), (.0, 1.0, .9), (.4, .1, -1.8), (.4, .1, -1.8), 58)
    render(c, cam, attic({"extra": box(.2, .85, .04, .16, -2.1, -1.5, (.45, .28, .5))}), Light(amount=.7))
    dark_overlay(c, .85, cam.project((.5, .1, -1.8)), 380); flashlight(c, (700, 1950), cam.project((.5, .1, -1.8)), .8)
def sh_tonight(c, t, lt, dur):
    off = wt(16, "turned", end=True) + .2; night = t > off; red = t > wt(16, "speaker")
    cam = dolly(lt, dur, (-.2, 1.6, 1.6), (-.3, 1.3, .4), (-.4, .7, -2.0), (-.3, .7, -2.0), 58)
    pose = dict(idle(t), ls=.2 if night else 1.6, le=.2 if night else -.6, emo="worried" if night else "neutral", look=(1, 0) if red else (-1, 0))
    bedroom_frame(c, cam, {"lamp": 0 if night else 1}, NIGHT if night else DAY, [bed_card(DAN, -.36, pose, t)], t, RED if red else None, 1, red)
    if night: dark_overlay(c, .25)
def sh_myturn(c, t, lt, dur):
    mt = wt(17, "turn"); rise = ease((t - mt + .3) / 1.0)
    sx, sy = shake(t, 9) if t > mt else (0, 0)
    cam = Cam(lerp3((-.7, 1.3, .9), (-.7, 1.1, -.1), ease(lt / dur)), (-.7 + sx * .001, .75 + sy * .001, -2.1), 60)
    cards = [bed_card(DAN, -.36, dict(idle(t), emo="shock" if t > mt else "scared", blink_off=True, look=(-1, 0)), t)]
    if rise > 0: cards.append(bed_card(SAR, -1.07, dict(idle(t), eyes_glow=rise, head=.1), t, rise=lerp(-.5, .1, rise)))
    bedroom_frame(c, cam, {"lamp": 0, "panel_open": 1}, REDL, cards, t, RED, 1, True)
    dark_overlay(c, .25)
    if t > mt + .9: counter_card(c, mt + .9, t, 1, 2, mt + 1.5)
def sh_outro(c, t, lt, dur):
    left = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); lc = cairo.Context(left)
    cam = dolly(lt, dur, (-.7, 1.25, .2), (-.7, 1.15, -.3), (-.7, .75, -2.1), (-.7, .75, -2.1), 58)
    bedroom_frame(lc, cam, {"lamp": 0, "panel_open": 1}, NIGHT, [bed_card(DAN, -.36, dict(idle(t), emo="scared", blink_off=True), t), bed_card(SAR, -1.07, dict(idle(t), eyes_glow=1), t, rise=.1)], t)
    dark_overlay(lc, .3)
    right = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); rc = cairo.Context(right)
    cam2 = dolly(lt, dur, (1.5, 1.3, 6.5), (1.2, 1.3, 5.6), (.8, 1.1, 0), (.8, 1.1, 0), 58)
    wx = lerp(.0, 2.3, ease((t - wt(18, "leave")) / 2.5))
    render(rc, cam2, house_front({"lit": False, "extra": [puppet_card(DAN, (wx, 0, 1.0), dict(walk_pose(t) if t > wt(18, "leave") else idle(t), emo="worried", prop=("r", "suitcase")), t)]}), NIGHT)
    split = lerp(1080, 540, ease((t - wt(18, "leave") + .3) / .4))
    c.set_source_surface(left, -(1080 - split) / 2 if split < 1080 else 0, 0); c.rectangle(0, 0, split, H); c.fill()
    if split < 1080:
        c.save(); c.rectangle(split, 0, W - split, H); c.clip(); c.set_source_surface(right, split - 270, 0); c.paint(); c.restore()
        c.set_source_rgb(*WHITE); c.rectangle(split - 5, 0, 10, H); c.fill()
    for word, txt, x, col in (("stay", "STAY?", 270 if split < 1080 else 540, CYAN), ("leave", "LEAVE?", 810, YEL)):
        k = spring(t - wt(18, word))
        if k > 0: c.save(); pop_scale(c, x, 640, k); outlined_text(c, txt, x, 680, 110, col, 12, maxw=500); c.restore()
    cm = wt(18, "comments")
    if t > cm:
        k = spring(t - cm); c.save(); pop_scale(c, 540, 1060, k)
        rr(c, 330, 960, 420, 190, 50); ink_fill(c, (1, 1, 1), 10); c.move_to(420, 1140); c.line_to(400, 1210); c.line_to(480, 1145); c.close_path(); ink_fill(c, (1, 1, 1), 10)
        rr(c, 334, 964, 412, 175, 46); c.set_source_rgb(1, 1, 1); c.fill()
        for j in range(3): c.set_source_rgb(*INK); c.arc(460 + j * 80, 1055, 18, 0, 7); c.fill()
        c.restore()
    fo = wt(18, "follow")
    if t > fo:
        k = spring(t - fo); c.save(); pop_scale(c, 540, 1270, k); rr(c, 260, 1215, 560, 110, 55); ink_fill(c, RED, 9); outlined_text(c, "+ FOLLOW", 540, 1290, 64, WHITE, 8); c.restore()

def sh_hook2(c, t, lt, dur):
    cam = dolly(lt, dur, (-.6, 1.5, 2.3), (.2, 1.1, .2), (.0, 1.0, -2.2), (.45, .85, -2.17), 58)
    eyes = ease((t - wt(100, "woman")) / .4)
    cards = [puppet_card(SAR, (.98, 0, -2.25), dict(idle(t), eyes_glow=eyes, emo="neutral", alpha=.9 * eyes), t)] if eyes > 0 else []
    bedroom_frame(c, cam, {"lamp": 0, "switch_on": False}, NIGHT, cards, t, RED, 1, True)
    dark_overlay(c, .35)
    if t > wt(100, "whispering") - .1: waveform(c, t, 240, 1250, 600, 110, RED, .8)
PANEL = (1.76, 2.69, -.93)
def sh_outro1(c, t, lt, dur):
    up = ease(lt / 2.2)
    cam = Cam(lerp3((-.4, 1.4, 1.6), (-.2, 1.3, 1.2), up), lerp3((1.0, 1.4, -.9), (1.75, 2.42, -.95), up), lerp(58, 30, up))
    open_k = .35 * ease((t - wt(99, "sarah") + .2) / .5)
    bedroom_frame(c, cam, {"lamp": 0, "panel_open": open_k}, NIGHT, [], t)
    p = cam.project(PANEL); dark_overlay(c, .55, p, 520)
    gp = cam.project((1.563 + .202 * open_k, 2.685, -.935))  # middle of the opened gap
    if p and gp and open_k > .05:
        p = gp
        r = 2000 / p[2] * .03; blink = 0 if (t * 1.3) % 3 < .12 else 1
        for dx in (-1, 1):
            ex, ey = p[0] + dx * r * 1.3, p[1] + r * .2
            glow(c, ex, ey, r * 4, RED, .8 * open_k / .35)
            c.set_source_rgb(1, .25, .25); c.save(); c.translate(ex, ey); c.scale(1, max(.08, blink)); c.arc(0, 0, r * .55, 0, 7); c.restore(); c.fill()
    cm = wt(99, "comments")
    if t > cm:
        k = spring(t - cm); c.save(); pop_scale(c, 540, 1060, k)
        rr(c, 330, 960, 420, 190, 50); ink_fill(c, (1, 1, 1), 10); c.move_to(420, 1140); c.line_to(400, 1210); c.line_to(480, 1145); c.close_path(); ink_fill(c, (1, 1, 1), 10)
        rr(c, 334, 964, 412, 175, 46); c.set_source_rgb(1, 1, 1); c.fill()
        for j in range(3): c.set_source_rgb(*INK); c.arc(460 + j * 80, 1055, 18, 0, 7); c.fill()
        c.restore()
    fo = wt(99, "follow")
    if t > fo:
        k = spring(t - fo); c.save(); pop_scale(c, 540, 1270, k); rr(c, 260, 1215, 560, 110, 55); ink_fill(c, RED, 9); outlined_text(c, "+ FOLLOW", 540, 1290, 64, WHITE, 8); c.restore()
    two = wt(99, "two")
    if t > two:
        k = spring(t - two); c.save(); pop_scale(c, 540, 440, k); rr(c, 300, 370, 480, 140, 30); ink_fill(c, YEL, 10)
        outlined_text(c, "PART 2 >>", 540, 468, 84, WHITE, 10); c.restore()

if PART == 1:
    SHOTS = [
        (0, sh_hook), (L(1), sh_alone), (L(2), sh_tuesday), (wt(2, "goodnight") - .05, sh_goodnight1), (L(3), sh_daniel), (L(4), sh_reset),
        (L(5), sh_next_night), (L(6), sh_profiles), (L(8), sh_footsteps), (L(9), sh_sample), (wt(10, "he") - .05, sh_leftside),
        (L(11), sh_section), (L(99), sh_outro1)]
elif PART == 2:
    SHOTS = [
        (0, sh_hook2), (L(11), sh_section), (wt(11, "that") - .05, sh_police), (L(12), sh_flashlight), (L(13), sh_crack), (L(14), sh_attic),
        (L(15), sh_gone), (L(16), sh_tonight), (L(17), sh_myturn), (L(18), sh_outro)]
else:
    SHOTS = [
        (0, sh_hook), (L(1), sh_alone), (L(2), sh_tuesday), (wt(2, "goodnight") - .05, sh_goodnight1), (L(3), sh_daniel), (L(4), sh_reset),
        (L(5), sh_next_night), (L(6), sh_profiles), (L(8), sh_footsteps), (L(9), sh_sample), (wt(10, "he") - .05, sh_leftside),
        (L(11), sh_section), (wt(11, "that") - .05, sh_police), (L(12), sh_flashlight), (L(13), sh_crack), (L(14), sh_attic), (L(15), sh_gone),
        (L(16), sh_tonight), (L(17), sh_myturn), (L(18), sh_outro)]
CUTS = [s for s, _ in SHOTS[1:]]

LABEL_DEFS = [  # (line, word, text, colour, offset)
    (1, "alone", "ALONE.", WHITE, 0), (2, "goodnight", "\"GOODNIGHT, SARAH.\"", CYAN, 0), (3, "no", "NO SARAH.", YEL, 0),
    (4, "glitch", "A GLITCH?", CYAN, 0), (4, "everything", "EVERYTHING ERASED.", GREEN, 0),
    (5, "goodnight", "\"GOODNIGHT, SARAH.\"", CYAN, 0), (5, "daniel", "\"GOODNIGHT, DANIEL.\"", RED, -.05),
    (6, "two", "2 PROFILES", YEL, 0), (7, "sarah", "SARAH.", RED, 0), (8, "footsteps", "FOOTSTEPS.", RED, 0), (8, "neighbors", "THE NEIGHBORS?", WHITE, 0),
    (9, "play", "PLAY.", CYAN, 0), (10, "whispering", "WHISPERING...", RED, 0), (10, "left", "LEFT SIDE.", RED, 0), (10, "attic", "THE ATTIC.", YEL, 0),
    (11, "don't", "NO ATTIC?", YEL, 0), (11, "police", "POLICE", CYAN, 0), (12, "ceiling", "THE CEILING", WHITE, 0), (12, "painted", "PAINTED OVER.", YEL, 0),
    (13, "cracked", "CRACKED.", WHITE, 0), (13, "inside", "FROM THE INSIDE.", RED, 0), (15, "gone", "GONE.", WHITE, 0),
    (16, "new", "SOMETHING NEW...", RED, 0), (17, "turn", "\"MY TURN.\"", RED, 0),
    (99, "sarah", "WHO IS SARAH?", RED, 0), (100, "whispering", "WHISPERING...", RED, 0), (100, "attic", "MY ATTIC?", YEL, 0)]
LABELS = []
for _l, _w, _txt, _col, _off in LABEL_DEFS:
    try: LABELS.append((wt(_l, _w) + _off, _txt, _col))
    except Missing: pass
LABELS.sort()

def label_layer(c, t):
    cur = None
    for i, (ti, txt, col) in enumerate(LABELS):
        nxt = LABELS[i + 1][0] if i + 1 < len(LABELS) else 1e9
        if ti <= t < min(nxt, ti + 2.2): cur = (ti, txt, col)
    if not cur: return
    ti, txt, col = cur; k = spring(t - ti); out = ease((ti + 2.2 - t) / .2)
    c.save(); c.push_group(); pop_scale(c, 540, 420, k); outlined_text(c, txt, 540, 455, 96, col, 14, maxw=960); c.pop_group_to_source(); c.paint_with_alpha(out); c.restore()

GROUPS = []
cur = []
for w in WORDS:
    if cur and cur[-1]["line"] != w["line"]: GROUPS.append(cur); cur = []
    cur.append(w)
    if len(cur) == 2 or w["w"].strip('"')[-1:] in ".,?!:" or (len(cur) == 1 and len(w["w"]) > 9): GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
def subtitle_layer(c, t):
    for gi, g in enumerate(GROUPS):
        s = g[0]["s"]; e = GROUPS[gi + 1][0]["s"] if gi + 1 < len(GROUPS) else g[-1]["e"] + .5
        e = min(e, g[-1]["e"] + .5)
        if s <= t < e:
            txt = " ".join(w["w"].strip('"') for w in g)
            k = 1 + .12 * math.exp(-14 * (t - s)) * math.cos(20 * (t - s))
            c.save(); pop_scale(c, 540, 1440, k); outlined_text(c, txt, 540, 1475, 92, WHITE, 14, maxw=940); c.restore(); return

def title_layer(c, t):
    if t > 3.4: return
    k = spring(t - .05); out = ease((3.4 - t) / .3)
    c.save(); c.push_group()
    if PART:
        kk = spring(t - .25); c.save(); pop_scale(c, 540, 235, kk); rr(c, 380, 185, 320, 100, 50); ink_fill(c, YEL, 9)
        outlined_text(c, f"PART {PART}", 540, 257, 62, WHITE, 8); c.restore()
    for j, (txt, y, col) in enumerate((("WHO IS", 470, WHITE), ("SARAH?", 640, RED))):
        c.save(); kk = spring(t - .05 - j * .15); pop_scale(c, 540, y - 50, kk)
        font(c, 170); e = c.text_extents(txt)
        for d in range(16, 0, -2): c.move_to(540 - e.x_advance / 2 + d * .4, y + d); c.text_path(txt); c.set_source_rgb(.25, .02, .05); c.fill()
        outlined_text(c, txt, 540, y, 170, col, 16); c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(out); c.restore()

def shot_at(t):
    for i in range(len(SHOTS) - 1, -1, -1):
        if t >= SHOTS[i][0]: return i
    return 0

def glitch(arr, t):
    """signature cut: RGB split + sliced horizontal tearing + flash, ~0.2 s around each cut"""
    d = min((abs(t - ct) for ct in CUTS), default=9)
    if d > .11: return arr
    k = 1 - d / .11; r = random.Random(int(t * 60))
    out = arr.copy(); off = int(26 * k)
    out[:, :, 2] = np.roll(arr[:, :, 2], off, axis=1); out[:, :, 0] = np.roll(arr[:, :, 0], -off, axis=1)
    for _ in range(int(10 * k)):
        y0 = r.randrange(0, H - 80); h = r.randrange(20, 140); out[y0:y0 + h] = np.roll(out[y0:y0 + h], r.randrange(-120, 120), axis=1)
    if d < .025: out[:, :, :3] = np.minimum(255, out[:, :, :3].astype(np.int16) + 90).astype(np.uint8)
    return out

def frame(surf, t):
    c = cairo.Context(surf); c.set_source_rgb(0, 0, 0); c.paint()
    i = shot_at(t); st, fn = SHOTS[i]; en = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else END
    c.save(); fn(c, t, t - st, en - st); c.restore()
    g = cairo.RadialGradient(W / 2, H * .5, 520, W / 2, H * .5, 1250); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .45); c.set_source(g); c.paint()
    title_layer(c, t); label_layer(c, t); subtitle_layer(c, t)
    surf.flush()
    arr = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    return glitch(arr, t)

def write_events():
    E = []
    for ct in CUTS: E += [(ct - .22, "whoosh"), (ct - .04, "glitch")]
    E += [(ti, "pop") for ti, _, _ in LABELS]
    E += [(.05, "drop"), (.25, "pop")]
    groups = [
        lambda: [(wt(0, "goodnight") - .35, "speaker")],
        lambda: [(wt(100, "speaker"), "speaker"), (wt(100, "woman"), "drop")],
        lambda: [(wt(2, "turned", end=True) + .25, "click"), (wt(2, "goodnight") - .45, "speaker"), (wt(3, "daniel") - .1, "pop"), (wt(3, "there"), "pop")],
        lambda: [(wt(4, "reset"), "static"), (wt(4, "everything"), "chime"), (wt(5, "goodnight") - .45, "speaker"), (wt(5, "daniel"), "drop"), (wt(5, "daniel") + .7, "heartbeat")],
        lambda: [(wt(6, "opened") - .1, "tap"), (wt(6, "two"), "pop"), (wt(6, "two") + .25, "pop"), (wt(7, "sarah"), "drop"), (wt(7, "3:12"), "pop"), (L(8), "pop")],
        lambda: [(wt(8, "footsteps") + k * .32, "step") for k in range(7)],
        lambda: [(wt(9, "play"), "tap"), (wt(10, "attic"), "drop")],
        lambda: [(wt(11, "attic"), "pop")],
        lambda: [(wt(11, "police") + d, "thump") for d in (.1, .45, .8)],
        lambda: [(L(12) + .5, "click"), (wt(12, "square"), "creak"), (wt(13, "cracked"), "crackle"), (wt(13, "inside"), "impact")],
        lambda: [(L(14), "creak"), (wt(14, "blanket"), "pop"), (wt(14, "wrappers") - .3, "pop"), (wt(14, "charger"), "pop"), (wt(15, "gone"), "drop")],
        lambda: [(wt(16, "turned", end=True) + .2, "click"), (wt(16, "speaker") - .2, "speaker"), (wt(17, "turn") - 1.4, "riser"), (wt(17, "turn"), "impact"),
                 (wt(17, "turn") + .9, "pop"), (wt(17, "turn") + 1.5, "thump"), (wt(17, "turn") + 1.9, "heartbeat")],
        lambda: [(wt(18, w), "pop") for w in ("stay", "leave", "comments", "follow")] + [(wt(18, "leave") - .3, "whoosh")],
        lambda: [(wt(99, "think") - .2, "riser"), (wt(99, "sarah"), "impact"), (wt(99, "comments"), "pop"), (wt(99, "follow"), "pop"), (wt(99, "two"), "pop")],
    ]
    for g in groups: E += opt(g)
    dips = []
    for g in (lambda: [(wt(5, "daniel") - .3, wt(5, "daniel") + 1.2, .25)], lambda: [(L(11), wt(11, "police"), .45)],
              lambda: [(wt(13, "inside") - .5, wt(13, "inside") + .05, .15)], lambda: [(L(17) - .2, wt(17, "turn") + .1, .1)],
              lambda: [(wt(99, "sarah") - .5, wt(99, "sarah") + .05, .15)]):
        dips += opt(g)
    wh = opt(lambda: [(L(10), LE(10))]) + opt(lambda: [(L(100), LE(100))])
    json.dump({"end": END, "sfx": sorted(E), "music_dips": dips, "whispers": wh}, open(f"{WORK}/events.json", "w"))

def chunk(k, n_chunks=4):
    n = int(END * FPS); a, b = n * k // n_chunks, n * (k + 1) // n_chunks; out = f"{WORK}/part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "medium", out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b): p.stdin.write(frame(s, f / FPS).tobytes())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "events": write_events(); sys.exit()
    if len(sys.argv) > 2 and sys.argv[2] == "preview":
        from PIL import Image
        if sys.argv[3] == "all":
            ts = []
            for i, (st, _) in enumerate(SHOTS):
                en = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else END
                ts += [round(st + .15, 2), round((st + en) / 2, 2), round(en - .15, 2)]
            print(ts)
        else: ts = [float(x) for x in sys.argv[3].split(",")]
        ims = []
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        for t in ts:
            a = frame(s, t); ims.append(Image.frombuffer("RGBA", (W, H), a.tobytes(), "raw", "BGRA", 0, 1).convert("RGB").resize((270, 480)))
        cols = 8; sh = Image.new("RGB", (270 * min(cols, len(ims)), 480 * ((len(ims) + cols - 1) // cols)))
        for j, im in enumerate(ims): sh.paste(im, ((j % cols) * 270, (j // cols) * 480))
        sh.save(sys.argv[4]); sys.exit()
    from multiprocessing import Pool
    NP = os.cpu_count() or 4
    parts = Pool(NP).starmap(chunk, [(k, NP) for k in range(NP)])
    open(f"{WORK}/parts.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{WORK}/parts.txt", "-c", "copy", f"{WORK}/video_silent.mp4"], check=True)
    write_events()
    print("video done", END)
