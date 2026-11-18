# Render a transparent 1080x1920 overlay: big label (top third) + optional small sub line.
import sys
from PIL import Image, ImageDraw, ImageFont
out, big, small = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
W, H = 1080, 1920
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def fit(text, max_w, start):
    size = start
    while size > 30:
        f = ImageFont.truetype(BOLD, size)
        lines = wrap(text, f, max_w)
        if all(d.textlength(l, font=f) <= max_w for l in lines) and len(lines) <= 3:
            return f, lines
        size -= 4
    f = ImageFont.truetype(BOLD, size)
    return f, wrap(text, f, max_w)

def wrap(text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

# dark gradient behind text for legibility
grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(grad)
for y in range(0, 900):
    a = int(170 * (1 - y / 900))
    gd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
img = Image.alpha_composite(img, grad)
d = ImageDraw.Draw(img)

f, lines = fit(big, 960, 130)
y = 300
for l in lines:
    w = d.textlength(l, font=f)
    d.text(((W - w) / 2, y), l, font=f, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    y += int(f.size * 1.15)
if small:
    fs = ImageFont.truetype(BOLD, 64)
    w = d.textlength(small, font=fs)
    pad = 24
    box = [(W - w) / 2 - pad, y + 30, (W + w) / 2 + pad, y + 30 + 64 + pad * 1.4]
    d.rounded_rectangle(box, radius=18, fill=(200, 16, 30))
    d.text(((W - w) / 2, y + 30 + pad * 0.5), small, font=fs, fill=(255, 255, 255))
img.save(out)
