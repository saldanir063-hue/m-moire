"""Tiny toon-shaded 3D set renderer on cairo: perspective camera, boxes/prisms/quads with flat
3-tone shading, painter's sort, near-plane clipping, and 2D 'card' billboards for cutout puppets."""
import math, cairo
W, H = 1080, 1920
INK = (.10, .08, .12)

def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def mul(a, k): return (a[0]*k, a[1]*k, a[2]*k)
def dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a):
    l = math.sqrt(dot(a, a)) or 1; return (a[0]/l, a[1]/l, a[2]/l)
def lerp3(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

class Cam:
    def __init__(self, pos, target, fov=58, roll=0.0, shift=(0, 0)):
        self.pos, self.f = pos, norm(sub(target, pos))
        r = norm(cross(self.f, (0, 1, 0))); u = cross(r, self.f)
        c, s = math.cos(roll), math.sin(roll)
        self.r = add(mul(r, c), mul(u, s)); self.u = add(mul(u, c), mul(r, -s))
        self.focal = (H / 2) / math.tan(math.radians(fov) / 2)
        self.shift = shift
    def to_cam(self, p):
        d = sub(p, self.pos); return (dot(d, self.r), dot(d, self.u), dot(d, self.f))
    def proj_cam(self, q):
        s = self.focal / q[2]; return (W / 2 + q[0] * s + self.shift[0], H / 2 - q[1] * s + self.shift[1])
    def project(self, p):
        q = self.to_cam(p)
        if q[2] < .05: return None
        return self.proj_cam(q) + (q[2],)

def clip_near(qs, zn=.08):
    out = []
    for i, a in enumerate(qs):
        b = qs[(i + 1) % len(qs)]
        ain, bin_ = a[2] >= zn, b[2] >= zn
        if ain: out.append(a)
        if ain != bin_:
            k = (zn - a[2]) / (b[2] - a[2]); out.append(lerp3(a, b, k))
    return out

class Light:
    def __init__(self, d=(-.4, .8, .5), tint=(1, 1, 1), amount=1.0):
        self.d, self.tint, self.amount = norm(d), tint, amount

def shade(col, n, light):
    k = dot(n, light.d)
    lv = 1.0 if k > .45 else (.86 if k > -.05 else .74)
    return tuple(min(1, c * lv * t * light.amount) for c, t in zip(col, light.tint))

class Face:
    __slots__ = ("pts", "col", "n", "layer", "outline", "two_sided", "draw")
    def __init__(self, pts, col, n=None, layer=1, outline=True, two_sided=False, draw=None):
        self.pts, self.col, self.layer, self.outline, self.two_sided, self.draw = pts, col, layer, outline, two_sided, draw
        self.n = n or norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))

def box(x0, x1, y0, y1, z0, z1, col, layer=1, outline=True, top=None):
    v = lambda x, y, z: (x, y, z)
    F = [([v(x0,y0,z1), v(x1,y0,z1), v(x1,y1,z1), v(x0,y1,z1)], (0,0,1)),
         ([v(x1,y0,z0), v(x0,y0,z0), v(x0,y1,z0), v(x1,y1,z0)], (0,0,-1)),
         ([v(x0,y0,z0), v(x0,y0,z1), v(x0,y1,z1), v(x0,y1,z0)], (-1,0,0)),
         ([v(x1,y0,z1), v(x1,y0,z0), v(x1,y1,z0), v(x1,y1,z1)], (1,0,0)),
         ([v(x0,y1,z1), v(x1,y1,z1), v(x1,y1,z0), v(x0,y1,z0)], (0,1,0)),
         ([v(x0,y0,z0), v(x1,y0,z0), v(x1,y0,z1), v(x0,y0,z1)], (0,-1,0))]
    return [Face(p, (top if (top and n == (0,1,0)) else col), n, layer, outline) for p, n in F]

def prism(cx, cz, r, y0, y1, col, sides=10, layer=1, top=None):
    fs = []
    for i in range(sides):
        a0, a1 = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        p0, p1 = (cx + r * math.cos(a0), cz + r * math.sin(a0)), (cx + r * math.cos(a1), cz + r * math.sin(a1))
        am = (a0 + a1) / 2
        fs.append(Face([(p1[0], y0, p1[1]), (p0[0], y0, p0[1]), (p0[0], y1, p0[1]), (p1[0], y1, p1[1])], col, (math.cos(am), 0, math.sin(am)), layer, False))
    fs.append(Face([(cx + r * math.cos(2 * math.pi * i / sides), y1, cz + r * math.sin(2 * math.pi * i / sides)) for i in range(sides)][::-1], top or col, (0, 1, 0), layer, False))
    return fs

def room(x0, x1, y0, y1, z0, z1, floor, wall, ceil, wall2=None):
    """Interior shell (normals point inwards), drawn first (layer 0)."""
    w2 = wall2 or wall
    v = lambda x, y, z: (x, y, z)
    return [Face([v(x0,y0,z1), v(x0,y0,z0), v(x1,y0,z0), v(x1,y0,z1)], floor, (0,1,0), 0, False),
            Face([v(x0,y1,z0), v(x0,y1,z1), v(x1,y1,z1), v(x1,y1,z0)], ceil, (0,-1,0), 0, False),
            Face([v(x0,y0,z0), v(x0,y1,z0), v(x1,y1,z0), v(x1,y0,z0)], wall, (0,0,1), 0, False),
            Face([v(x0,y0,z1), v(x0,y1,z1), v(x0,y1,z0), v(x0,y0,z0)], w2, (1,0,0), 0, False),
            Face([v(x1,y0,z0), v(x1,y1,z0), v(x1,y1,z1), v(x1,y0,z1)], w2, (-1,0,0), 0, False)]

def quad(p0, p1, p2, p3, col, layer=.5, outline=False, draw=None):
    """Flat decal (window, poster, panel). Optional draw(ctx, pts2d) paints custom content clipped to it."""
    return [Face([p0, p1, p2, p3], col, None, layer, outline, two_sided=True, draw=draw)]

class Card:
    """2D puppet/prop standing at a 3D anchor (feet). draw(ctx) paints it in its own units, `units` per metre."""
    def __init__(self, anchor, draw, units=520.0, layer=1, bias=0.0):
        self.anchor, self.draw, self.units, self.layer, self.bias = anchor, draw, units, layer, bias

def render(ctx, cam, items, light, outline_w=2.2):
    polys = []
    for it in items:
        if isinstance(it, Card):
            q = cam.to_cam(it.anchor)
            if q[2] > .1: polys.append((it.layer, q[2] - it.bias, it, q))
            continue
        qs = [cam.to_cam(p) for p in it.pts]
        if not it.two_sided:
            cen = mul(add(add(it.pts[0], it.pts[1]), add(it.pts[2], it.pts[3 % len(it.pts)])), .25)
            if dot(it.n, sub(cam.pos, cen)) <= 0: continue
        qs = clip_near(qs)
        if len(qs) < 3: continue
        depth = sum(q[2] for q in qs) / len(qs)
        polys.append((it.layer, depth, it, qs))
    polys.sort(key=lambda p: (p[0], -p[1]))
    for layer, depth, it, qs in polys:
        if isinstance(it, Card):
            sx, sy = cam.proj_cam(qs); s = cam.focal / qs[2] / it.units
            ctx.save(); ctx.translate(sx, sy); ctx.scale(s, s); it.draw(ctx); ctx.restore(); continue
        pts = [cam.proj_cam(q) for q in qs]
        ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()
        ctx.set_source_rgb(*shade(it.col, it.n, light))
        if it.draw:
            ctx.save(); ctx.clip()
            full = [cam.to_cam(p) for p in it.pts]
            if all(q[2] > .05 for q in full):
                a, b, _, d = [cam.proj_cam(q) for q in full]
                ctx.transform(cairo.Matrix(b[0] - a[0], b[1] - a[1], d[0] - a[0], d[1] - a[1], a[0], a[1]))
                it.draw(ctx, light)
            ctx.restore(); ctx.new_path()
        elif it.outline:
            ctx.fill_preserve(); ctx.set_source_rgba(*INK, .9); ctx.set_line_width(max(1.5, min(5, outline_w * 900 / cam.focal * 2.2 / max(depth, .4)))); ctx.set_line_join(1); ctx.stroke()
        else:
            ctx.fill_preserve(); ctx.set_source_rgba(0, 0, 0, .18); ctx.set_line_width(1.2); ctx.stroke()

def glow(ctx, x, y, r, col, a):
    if a <= 0 or r <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.4, *col, a * .35); g.add_color_stop_rgba(1, *col, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(g); ctx.arc(x, y, r, 0, 7); ctx.fill(); ctx.restore()
