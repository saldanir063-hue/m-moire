"""Option 2 demo: livelier code-drawn cartoon. python3 -I cartoon_demo.py <voice_dir> out.mp4"""
import cairo, json, math, os, random, subprocess, sys
W, H, FPS = 1080, 1920, 30
V, OUT = sys.argv[1], sys.argv[2]
TIM = json.load(open(f"{V}/timings.json")); WORDS = json.load(open(f"{V}/words.json"))
END = TIM[-1]["end"] + 1.2
INK = (.05, .06, .09); SKIN = (.93, .76, .62); CYAN = (.3, .9, 1); RED = (1, .15, .2)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def line_at(t):
    for i in range(len(TIM) - 1, -1, -1):
        if t >= TIM[i]["start"]: return i
    return 0
# speaker talks on the quoted words of lines 3 and 6
TALK = [(w["s"], w["e"]) for w in WORDS if w["w"].strip(',."').lower() in ("goodnight", "sarah", "daniel")
        and any(TIM[i]["start"] - .1 <= w["s"] <= TIM[i]["end"] + .1 for i in (3, 6))]
def talking(t): return any(s <= t <= e + .1 for s, e in TALK)
LIGHTS_OFF = next(w["e"] for w in WORDS if w["w"].lower().startswith("lights"))
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def fs(c, rgb, lw=7):
    c.set_source_rgb(*rgb); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()
def shade(rgb, k): return tuple(v * k for v in rgb)

def room(c, t, light):
    k = .35 + .65 * light  # overall brightness
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *shade((.42, .36, .5), k) if light > .5 else (.08, .1, .2)); g.add_color_stop_rgb(1, .04, .05, .1)
    c.set_source(g); c.paint()
    # window + moon + curtain sway
    rr(c, 90, 260, 330, 420, 14); fs(c, (.08, .12, .26)); c.set_source_rgba(.95, .97, 1, .95); c.arc(330, 360, 40, 0, 7); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(9); c.move_to(255, 260); c.line_to(255, 680); c.move_to(90, 470); c.line_to(420, 470); c.stroke()
    sway = math.sin(t * 1.6) * 14
    c.move_to(60, 240); c.curve_to(110 + sway, 400, 60 - sway, 560, 120 + sway, 720); c.line_to(40, 720); c.line_to(40, 240); c.close_path(); fs(c, shade((.55, .2, .25), k), 6)
    # moonlight beam
    c.set_source_rgba(.7, .8, 1, .09 + .1 * (1 - light)); c.move_to(90, 680); c.line_to(420, 680); c.line_to(760, 1400); c.line_to(150, 1400); c.close_path(); c.fill()
    # floor
    c.set_source_rgb(*shade((.18, .12, .1), k)); c.rectangle(0, 1160, W, H); c.fill()
    # lamp (warm glow when on)
    rr(c, 70, 980, 190, 180, 10); fs(c, shade((.35, .22, .16), k))
    c.move_to(130, 980); c.line_to(200, 980); c.line_to(190, 900); c.line_to(140, 900); c.close_path(); fs(c, shade((.6, .55, .45), k), 5)
    c.move_to(105, 900); c.line_to(225, 900); c.line_to(195, 820); c.line_to(135, 820); c.close_path(); fs(c, (1, .85, .5) if light > .5 else (.3, .28, .25), 5)
    if light > .05:
        g = cairo.RadialGradient(165, 860, 10, 165, 860, 520); g.add_color_stop_rgba(0, 1, .8, .45, .45 * light); g.add_color_stop_rgba(1, 1, .8, .45, 0)
        c.set_source(g); c.paint()

def daniel(c, t, look=(0, 0), scared=0., sit=0., phone=0.):
    breathe = math.sin(t * 2.2) * 6
    hx, hy = 640, 860 - 170 * ease(sit)
    shake = math.sin(t * 55) * 4 * scared
    # body when sitting
    if sit > 0:
        rr(c, hx - 110, hy + 70, 220, 260, 70); fs(c, (.25, .45, .75))
    # head
    c.save(); c.translate(hx + shake, hy)
    c.arc(0, 0, 92, 0, 7); fs(c, SKIN)
    c.set_source_rgb(.22, .14, .09); c.move_to(-95, -5); c.curve_to(-100, -120, 100, -130, 96, -10); c.curve_to(60, -60, -40, -70, -95, -5); c.fill()
    blink = (t % 3.3) < .12 and scared < .5
    eye_r = 20 + 9 * scared
    for dx in (-34, 34):
        if blink:
            c.set_source_rgb(*INK); c.set_line_width(6); c.move_to(dx - 16, 10); c.line_to(dx + 16, 10); c.stroke()
        else:
            c.arc(dx, 8, eye_r, 0, 7); fs(c, (1, 1, 1), 4)
            c.set_source_rgb(*INK); c.arc(dx + look[0] * 9, 8 + look[1] * 9, 8 - 2 * scared, 0, 7); c.fill()
        # eyebrows
        c.set_source_rgb(.22, .14, .09); c.set_line_width(8)
        tilt = 14 * scared
        c.move_to(dx - 20, -28 - 10 * scared + (tilt if dx < 0 else -tilt) * .0); c.line_to(dx + 20, -28 - 10 * scared - (tilt if dx < 0 else -tilt)); c.stroke()
    # mouth
    c.set_source_rgb(*INK); c.set_line_width(6)
    if scared > .5: c.save(); c.translate(0, 55); c.scale(1, 1.4); c.arc(0, 0, 12, 0, 7); c.restore(); c.fill()
    else: c.move_to(-18, 52); c.curve_to(-6, 58, 6, 58, 18, 52); c.stroke()
    if scared > .3:  # sweat drop
        y = 30 + (t * 60 % 60); c.set_source_rgb(.6, .85, 1); c.move_to(100, -40 + y); c.curve_to(90, -10 + y, 120, -10 + y, 108, -40 + y); c.close_path(); c.fill()
    c.restore()
    if phone > 0:  # phone in hands, screen glow on face
        px, py = hx + 10, hy + 170
        g = cairo.RadialGradient(px, py - 60, 10, px, py - 60, 300); g.add_color_stop_rgba(0, .5, .75, 1, .45 * phone); g.add_color_stop_rgba(1, .5, .75, 1, 0)
        c.set_source(g); c.paint()
        c.save(); c.translate(px, py); c.rotate(-.15)
        rr(c, -60, -100, 120, 200, 18); fs(c, (.1, .1, .12), 6); rr(c, -48, -86, 96, 172, 10); c.set_source_rgb(.85, .93, 1); c.fill()
        c.set_source_rgb(.1, .1, .2); c.select_font_face("Inter", 0, 1); c.set_font_size(17); c.move_to(-40, -40); c.show_text("RESETTING")
        p = min(1, phone * 1.2); rr(c, -38, -20, 76, 16, 8); c.set_source_rgb(.75, .8, .9); c.fill(); rr(c, -38, -20, 76 * p, 16, 8); c.set_source_rgb(.2, .5, 1); c.fill()
        c.restore()
        for dx in (-70, 80): c.arc(px + dx * .8, py + 60, 30, 0, 7); fs(c, SKIN, 5)
    return breathe

def bed(c, t, breathe, light, ghost=0.):
    k = .45 + .55 * light
    rr(c, 300, 640, 720, 300, 30); fs(c, shade((.4, .26, .18), k))
    rr(c, 280, 860, 760, 300, 40); fs(c, shade((.9, .9, .95), k))
    rr(c, 330, 790, 230, 110, 50); fs(c, shade((.95, .95, 1), k))
    rr(c, 270, 930 - breathe, 790, 260 + breathe, 50); fs(c, shade((.3, .4, .75), k))
    c.set_source_rgba(1, 1, 1, .12); c.set_line_width(5)
    for x in range(330, 1050, 90): c.move_to(x, 960 - breathe); c.line_to(x - 20, 1180); c.stroke()

def speaker(c, t, light, glow):
    x, y = 940, 800
    rr(c, 850, 870, 190, 300, 12); fs(c, shade((.35, .22, .16), .5 + .5 * light))
    rr(c, x - 52, y - 70, 104, 145, 32); fs(c, (.16, .17, .22))
    col = CYAN if glow < 1.5 else RED
    a = min(1, glow)
    pulse = .5 + .5 * math.sin(t * 30) if talking(t) else 0
    g = cairo.RadialGradient(x, y - 66, 0, x, y - 66, 220 + 80 * pulse); g.add_color_stop_rgba(0, *col, (.35 + .4 * pulse) * a); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y - 66, 300, 0, 7); c.fill()
    c.set_source_rgba(*col, .4 + .6 * a); c.set_line_width(11); c.save(); c.translate(x, y - 64); c.scale(1, .3); c.arc(0, 0, 46, 0, 7); c.restore(); c.stroke()
    if pulse:  # sound waves
        for r in (80, 120, 160):
            c.set_source_rgba(*col, .5 * (1 - (r - 80) / 100)); c.set_line_width(6); c.arc(x, y - 66, r + 20 * pulse, math.pi * .9, math.pi * 1.4); c.stroke()

def bubble(c, text, x, y, pop, col=(.1, .45, .8)):
    if pop <= 0: return
    c.select_font_face("Inter", 0, 1); c.set_font_size(52); e = c.text_extents(text); w, h = e.width + 70, 110
    c.save(); c.translate(x, y); s = ease(pop) * (1 + .15 * math.sin(min(1, pop) * math.pi)); c.scale(s, s)
    rr(c, -w / 2, -h / 2, w, h, 45); fs(c, (1, 1, 1), 6)
    c.move_to(w / 2 - 60, h / 2 - 4); c.line_to(w / 2 + 10, h / 2 + 60); c.line_to(w / 2 - 120, h / 2 - 4); c.close_path(); c.set_source_rgb(1, 1, 1); c.fill()
    c.set_source_rgb(*col); c.move_to(-e.width / 2 - e.x_bearing, 18); c.show_text(text); c.restore()

def calendar(c, t, lt):
    c.set_source_rgb(.1, .1, .18); c.paint()
    c.save(); c.translate(540, 760); c.rotate(math.sin(t * 2) * .02)
    rr(c, -300, -330, 600, 640, 30); fs(c, (.95, .95, .92), 9)
    rr(c, -300, -330, 600, 160, 30); c.set_source_rgb(.8, .12, .16); c.fill()
    c.select_font_face("Inter", 0, 1); c.set_source_rgb(1, 1, 1); c.set_font_size(80)
    e = c.text_extents("TUESDAY"); c.move_to(-e.width / 2 - e.x_bearing, -220); c.show_text("TUESDAY")
    c.set_source_rgb(.1, .1, .12); c.set_font_size(300); e = c.text_extents("13"); c.move_to(-e.width / 2 - e.x_bearing, 200); c.show_text("13")
    # pages flipping away
    for k in range(3):
        p = ease((lt - k * .25) / .35)
        if p >= 1: continue
        c.save(); c.translate(0, -170); c.scale(1, 1 - p); c.translate(0, 170)
        rr(c, -300, -170, 600, 480, 0); c.set_source_rgb(.92, .92, .88); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
        c.restore()
    c.restore()
    # clock ticking
    c.save(); c.translate(540, 1260 - 120); c.arc(0, 0, 0, 0, 7); c.restore()

def draw(c, t):
    i = line_at(t); lt = t - TIM[i]["start"]
    # camera: drift + push + snap zoom when the speaker talks + shake on the last line
    snap = max([ease(1 - (t - s) / .35) for s, _ in TALK if 0 <= t - s < .35] + [0])
    z = (1.0 if i == 2 else 1.38) + .03 * math.sin(t * .5) + .06 * min(1, lt / 4) + .10 * snap
    sx = math.sin(t * 1.3) * 8 + (random.Random(int(t * 30)).uniform(-14, 14) if i == 6 and lt > 1.2 else 0)
    sy = math.cos(t * 1.1) * 6
    focus = (540, 760) if i == 2 else ((700, 820) if i in (4, 6) else (650, 840))
    c.save(); c.translate(W / 2 + sx, H * .45 + sy); c.scale(z, z); c.translate(-focus[0], -focus[1])
    if i == 2:
        calendar(c, t, lt)
    else:
        light = 1.0 if t < LIGHTS_OFF else (0 if t > LIGHTS_OFF + .6 else (1 if math.sin((t - LIGHTS_OFF) * 60) > 0 else 0) * .7)
        room(c, t, light)
        sit = ease(lt / .5) if i == 5 else 0
        b = 0
        bed(c, t, math.sin(t * 2.2) * 6, light)
        look = (1, -.3) if talking(t) or i in (1, 3, 6) else ((0, .8) if i == 5 else (0, 0))
        scared = {0: 0, 1: .2, 3: .4 if lt > 1.2 else 0, 4: .6, 5: .2, 6: 1 if lt > 1.2 else .6}.get(i, 0)
        daniel(c, t, look, scared, sit, phone=min(1, lt / 1.5) if i == 5 else 0)
        glow = .3 if i in (0, 2) else (1 if i in (1, 3, 4, 5) else 2)
        speaker(c, t, light, glow if i != 6 or lt > 1.2 else 1)
        if i == 3:
            q = next((s for s, e in TALK if s >= TIM[3]["start"]), TIM[3]["start"])
            bubble(c, "Goodnight, Sarah.", 760, 560, (t - q) * 4)
        if i == 6:
            qs = [s for s, e in TALK if s >= TIM[6]["start"]]
            if qs: bubble(c, "Goodnight, Sarah.", 700, 470, (t - qs[0]) * 4)
            if len(qs) > 2: bubble(c, "Goodnight, DANIEL.", 720, 610, (t - qs[2]) * 4, RED)
        if i == 4:  # name tag
            p = ease(lt * 3); c.save(); c.translate(560, 640); c.scale(p, p); c.rotate(-.08)
            rr(c, -190, -60, 380, 120, 20); fs(c, (1, 1, 1), 6); c.set_source_rgb(.8, .1, .15); c.select_font_face("Inter", 0, 1); c.set_font_size(30)
            c.move_to(-160, -15); c.show_text("HELLO, MY NAME IS"); c.set_source_rgb(*INK); c.set_font_size(52); c.move_to(-120, 42); c.show_text("DANIEL"); c.restore()
    c.restore()
    if i == 6 and lt > 1.2:  # red pulse
        c.set_source_rgba(.8, 0, 0, .18 + .12 * math.sin(t * 12)); c.paint()
    g = cairo.RadialGradient(W / 2, H / 2, 450, W / 2, H / 2, 1250); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .75)
    c.set_source(g); c.paint()

def chunk(k):
    n = int(END * FPS); a, b = n * k // 4, n * (k + 1) // 4; out = f"{OUT}.part{k}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "veryfast", out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(a, b):
        c = cairo.Context(s); draw(c, f / FPS); s.flush(); p.stdin.write(s.get_data())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    if len(sys.argv) > 3:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw(cairo.Context(s), float(sys.argv[3])); s.write_to_png(OUT); sys.exit()
    from multiprocessing import Pool
    parts = Pool(4).map(chunk, range(4))
    open(f"{OUT}.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}.txt", "-i", f"{V}/vo.wav",
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.5:d={END:.2f}",
        "-filter_complex", f"[0:v]ass={V}/captions_low.ass[v];[2:a]lowpass=f=300,volume=0.08[n];[1:a]loudnorm=I=-15[vo];[vo][n]amix=inputs=2:normalize=0[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-t", f"{END:.2f}", OUT], check=True)
    for p in parts: os.remove(p)
    print("done", OUT)
