#!/usr/bin/env python3
"""Expressive motion paper-cut renderer.
usage: papercut.py spec.json narasi.mp3 out.mp4
spec: city, subtitle, duration, palette{bg1,bg2,card,ink,accent,sub}, facts[{n,scene,start,end,text,label?}]
"""
import json, sys, math, random, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

spec_path, audio, out = sys.argv[1:4]
spec = json.load(open(spec_path))
W, H, FPS = 540, 960, 30
CW, CH = 660, 1120                      # scene canvas (bigger than frame, for camera moves)
DUR = float(spec["duration"]); N = int(round(DUR * FPS))
pal = spec["palette"]

def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
BG1, BG2, CARD, INK, ACC, SUB = [hx(pal[k]) for k in ("bg1", "bg2", "card", "ink", "accent", "sub")]
WHITE = (250, 246, 236)
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FD = "/home/claude/fonts/"
TFONTS = {"anton": ANTON, "luckiest": FD+"luckiest-guy-latin-400-normal.woff", "titan": FD+"titan-one-latin-400-normal.woff",
          "lilita": FD+"lilita-one-latin-400-normal.woff", "bangers": FD+"bangers-latin-400-normal.woff", "bungee": FD+"bungee-latin-400-normal.woff",
          "archivo": "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"}
BFONTS = {"poppins": POP, "fredoka": FD+"fredoka-latin-600-normal.woff", "baloo": FD+"baloo-2-latin-700-normal.woff",
          "patrick": FD+"patrick-hand-latin-400-normal.woff", "marker": FD+"permanent-marker-latin-400-normal.woff"}
ST = spec.get("style", {})
SKY = ST.get("sky", "day"); CAPS = ST.get("cap", "strip"); TSTY = ST.get("title", "bounce")
TF = TFONTS.get(ST.get("tfont", "anton"), ANTON); BF = BFONTS.get(ST.get("bfont", "poppins"), POP)
TRANS = ST.get("trans", ["tear"]); NUMSTY = ST.get("num", "big")
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eo(t): t = clamp(t); return 1 - (1 - t) ** 3
def eio(t): t = clamp(t); return t * t * (3 - 2 * t)
def back(t):
    t = clamp(t); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def mix(a, b, t): return tuple(int(lerp(x, y, t)) for x, y in zip(a, b))
def lt(c, t): return mix(c, WHITE, t)
def dk(c, t): return mix(c, (20, 16, 24), t)

NRNG = np.random.default_rng(11)
def paper(w, h, color, s=9):
    n = NRNG.normal(0, 1, (h, w)).astype(np.float32)
    fib = np.array(Image.fromarray(((n + 4) * 30).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 30 - 4
    arr = np.array(color, np.float32)[None, None, :] + (n * 0.5 + fib * 0.9)[:, :, None] * s
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")

def torn(points, amp=2.6, step=7, seed=0):
    r = random.Random(seed); out = []
    for i in range(len(points)):
        x0, y0 = points[i]; x1, y1 = points[(i + 1) % len(points)]
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / step))
        nx, ny = -(y1 - y0) / (L + 1e-6), (x1 - x0) / (L + 1e-6)
        for k in range(n):
            t = k / n; j = r.uniform(-amp, amp)
            out.append((x0 + (x1 - x0) * t + nx * j, y0 + (y1 - y0) * t + ny * j))
    return out

PAD = 18
def cutout(mask, color, sh=(5, 7), blur=5, salpha=120, tex=9, seed=0):
    """mask: L image. returns RGBA sprite (padded by PAD) with paper texture, light edge and drop shadow"""
    w, h = mask.size
    S = (w + PAD * 2, h + PAD * 2)
    m = Image.new("L", S, 0); m.paste(mask, (PAD, PAD))
    shadow = Image.new("L", S, 0); shadow.paste(m.point(lambda p: p * salpha // 255), sh)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", S, (10, 6, 14, 0)); out.putalpha(shadow)
    fill = paper(S[0], S[1], color, tex).convert("RGBA"); fill.putalpha(m)
    out = Image.alpha_composite(out, fill)
    edge = ImageChopsDiff(m, m.filter(ImageFilter.MinFilter(3)))
    hl = Image.new("RGBA", S, lt(color, 0.45) + (0,)); hl.putalpha(edge.point(lambda p: p * 150 // 255))
    return Image.alpha_composite(out, hl)

def ImageChopsDiff(a, b):
    return Image.fromarray(np.clip(np.array(a, np.int16) - np.array(b, np.int16), 0, 255).astype(np.uint8))

def poly_sprite(pts, color, seed=0, amp=2.6, **kw):
    pts = torn(pts, amp=amp, seed=seed)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = int(min(xs)) - 2, int(min(ys)) - 2
    w, h = int(max(xs)) - x0 + 4, int(max(ys)) - y0 + 4
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in pts], fill=255)
    return cutout(m, color, seed=seed, **kw), (x0 - PAD, y0 - PAD)

def circle_pts(cx, cy, r, n=40):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

def blob_sprite(circles, color, seed=0, **kw):
    xs = [c[0] - c[2] for c in circles] + [c[0] + c[2] for c in circles]
    ys = [c[1] - c[2] for c in circles] + [c[1] + c[2] for c in circles]
    x0, y0 = int(min(xs)) - 4, int(min(ys)) - 4
    w, h = int(max(xs)) - x0 + 8, int(max(ys)) - y0 + 8
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    for (cx, cy, r) in circles:
        d.polygon([(x - x0, y - y0) for x, y in torn(circle_pts(cx, cy, r), amp=1.8, seed=seed + int(cx))], fill=255)
    return cutout(m, color, seed=seed, **kw), (x0 - PAD, y0 - PAD)

class Sp:
    def __init__(self, img, pos, depth=0.5, appear=0.0, kind="rise", anim=None):
        self.img, self.pos, self.depth, self.appear, self.kind, self.anim = img, pos, depth, appear, kind, anim

def sky_bg(top, bottom):
    g = np.linspace(0, 1, CH)[:, None, None]
    arr = np.array(top, np.float32) * (1 - g) + np.array(bottom, np.float32) * g
    base = Image.fromarray(np.repeat(arr, CW, axis=1).clip(0, 255).astype(np.uint8))
    tex = np.array(paper(CW, CH, (128, 128, 128), 7), np.float32) - 128
    return Image.fromarray((np.array(base, np.float32) + tex).clip(0, 255).astype(np.uint8))

# ---------------- scene element factories ----------------
def mountains(seed, y, h, color, peaks=4, snow=False):
    r = random.Random(seed); pts = [(-40, y + h + 300)]
    xs = np.linspace(-40, CW + 40, peaks * 2 + 1)
    for i, x in enumerate(xs):
        yy = y + (r.uniform(0, h * 0.35) if i % 2 == 0 else -r.uniform(h * 0.55, h)) + h
        pts.append((x, yy))
    pts.append((CW + 40, y + h + 300))
    return poly_sprite(pts, color, seed=seed, amp=3.2)

def cloud(seed, cx, cy, s=1.0):
    r = random.Random(seed)
    cs = [(cx + dx * s, cy + dy * s, rr * s) for dx, dy, rr in [(-40, 6, 26), (-10, -10, 34), (26, -2, 30), (52, 10, 20), (8, 14, 26)]]
    return blob_sprite(cs, lt(BG2, 0.82), seed=seed, salpha=70)

def sun(cx, cy, r):
    return blob_sprite([(cx, cy, r)], ACC, seed=5)

def rays(r):
    S = int(r * 3.2); m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m); c = S / 2
    for k in range(12):
        a = 2 * math.pi * k / 12; b = a + 0.12
        d.polygon([(c + r * 1.15 * math.cos(a), c + r * 1.15 * math.sin(a)), (c + r * 1.55 * math.cos(a + 0.06), c + r * 1.55 * math.sin(a + 0.06)),
                   (c + r * 1.15 * math.cos(b), c + r * 1.15 * math.sin(b))], fill=255)
    return cutout(m, lt(ACC, 0.25), salpha=60)

def wave_band(seed, y, color, amp=12, period=110, depth=600):
    pts = [(-120, y + depth)]
    for x in range(-120, CW + 121, 10):
        pts.append((x, y + amp * math.sin(x / period * 2 * math.pi + seed)))
    pts.append((CW + 120, y + depth))
    return poly_sprite(pts, color, seed=seed, amp=1.6)

def tree(seed, x, ybase, s=1.0, color=None):
    color = color or dk(BG1, 0.1)
    pts = [(x, ybase - 120 * s), (x + 34 * s, ybase - 52 * s), (x + 18 * s, ybase - 52 * s), (x + 44 * s, ybase), (x - 44 * s, ybase), (x - 18 * s, ybase - 52 * s), (x - 34 * s, ybase - 52 * s)]
    return poly_sprite(pts, color, seed=seed, amp=1.8)

def palm(seed, x, ybase, s=1.0):
    S = int(240 * s); m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m); cx = S // 2
    d.polygon([(cx - 6 * s, S), (cx + 6 * s, S), (cx + 14 * s, S * 0.32), (cx + 4 * s, S * 0.32)], fill=255)
    for k in range(6):
        a = math.pi * (0.05 + k * 0.18) + math.pi
        ex, ey = cx + 9 * s + 95 * s * math.cos(a), S * 0.32 + 60 * s * math.sin(a) + 30 * s
        mx, my = cx + 9 * s + 50 * s * math.cos(a), S * 0.32 + 40 * s * math.sin(a) - 10 * s
        d.polygon([(cx + 9 * s, S * 0.32), (mx, my - 12 * s), (ex, ey), (mx, my + 10 * s)], fill=255)
    m = m.transpose(Image.FLIP_TOP_BOTTOM).transpose(Image.FLIP_TOP_BOTTOM)
    img = cutout(m, dk(BG1, 0.05), seed=seed)
    return img, (x - S // 2 - PAD, ybase - S - PAD)

def boat(seed, x, y, s=1.0, sail=True):
    S = int(200 * s); m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    d.polygon([(10 * s, 140 * s), (190 * s, 140 * s), (160 * s, 175 * s), (38 * s, 175 * s)], fill=255)
    if sail:
        d.polygon([(100 * s, 20 * s), (100 * s, 132 * s), (170 * s, 132 * s)], fill=255)
        d.polygon([(94 * s, 40 * s), (94 * s, 132 * s), (40 * s, 132 * s)], fill=255)
    hull = cutout(m, lt(ACC, 0.1) if seed % 2 else WHITE, seed=seed)
    return hull, (x - PAD, y - PAD)

def house(seed, x, ybase, w, h, color, roof):
    r = random.Random(seed)
    body = Image.new("L", (int(w), int(h + w * 0.6)), 0); d = ImageDraw.Draw(body)
    rh = w * 0.6
    d.polygon(torn([(0, rh), (w, rh), (w, rh + h), (0, rh + h)], amp=1.5, seed=seed), fill=255)
    img = cutout(body, color, seed=seed)
    dd = ImageDraw.Draw(img)
    for wy in range(int(rh + 16), int(rh + h - 22), 34):
        for wx in range(10, int(w) - 18, 26):
            if r.random() < 0.8:
                dd.rectangle([wx + PAD, wy + PAD, wx + PAD + 13, wy + PAD + 16], fill=lt(ACC, 0.35) if r.random() < 0.6 else dk(color, 0.35))
    rm = Image.new("L", (int(w + 24), int(rh + 6)), 0)
    ImageDraw.Draw(rm).polygon(torn([(0, rh), (w / 2 + 12, 0), (w + 24, rh)], amp=1.5, seed=seed + 1), fill=255)
    rimg = cutout(rm, roof, seed=seed + 1)
    canvas = Image.new("RGBA", (img.width + 30, img.height + 10), (0, 0, 0, 0))
    canvas.alpha_composite(img, (12, 6)); canvas.alpha_composite(rimg, (0, 0))
    return canvas, (x - 12 - PAD, ybase - (rh + h) - 6 - PAD)

def rumah_adat(x, ybase, s=1.0):
    S = (int(320 * s), int(330 * s)); m = Image.new("L", S, 0); d = ImageDraw.Draw(m)
    for lx in (50, 110, 170, 230):
        d.rectangle([lx * s, 230 * s, (lx + 14) * s, 330 * s], fill=255)
    d.rectangle([40 * s, 160 * s, 260 * s, 240 * s], fill=255)
    legs = cutout(m, dk(BG1, 0.25))
    rm = Image.new("L", S, 0); d2 = ImageDraw.Draw(rm)
    pts = [(x * s, (10 + 70 * math.sin(math.pi * x / 320)) * s) for x in range(0, 321, 16)] + \
          [(x * s, (150 + 25 * math.sin(math.pi * x / 320)) * s) for x in range(290, 29, -20)]
    d2.polygon(torn(pts, amp=2, seed=9), fill=255)
    roof = cutout(rm, ACC, seed=9)
    c = Image.new("RGBA", legs.size, (0, 0, 0, 0)); c.alpha_composite(legs); c.alpha_composite(roof)
    dd = ImageDraw.Draw(c)
    for k in range(5):
        dd.rectangle([PAD + (62 + k * 40) * s, PAD + 182 * s, PAD + (78 + k * 40) * s, PAD + 214 * s], fill=lt(ACC, 0.3))
    return c, (x - PAD, ybase - S[1] - PAD)

def pin(x, y):
    S = 90; m = Image.new("L", (S, int(S * 1.4)), 0); d = ImageDraw.Draw(m)
    d.ellipse([5, 5, S - 5, S - 5], fill=255); d.polygon([(14, S * 0.65), (S - 14, S * 0.65), (S / 2, S * 1.38)], fill=255)
    d.ellipse([S / 2 - 15, S / 2 - 18, S / 2 + 15, S / 2 + 12], fill=0)
    return cutout(m, (226, 62, 62)), (x - S // 2 - PAD, y - int(S * 1.4) - PAD)

def bubble(seed, x, y, w, h, color, tail_left=True):
    m = Image.new("L", (int(w), int(h + 30)), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w, h], radius=h * 0.4, fill=255)
    tx = w * 0.25 if tail_left else w * 0.75
    d.polygon([(tx - 14, h - 4), (tx + 14, h - 4), (tx - 20 if tail_left else tx + 20, h + 28)], fill=255)
    img = cutout(m, color, seed=seed)
    dd = ImageDraw.Draw(img)
    for k in range(3):
        cx = PAD + w / 2 + (k - 1) * 26
        dd.ellipse([cx - 8, PAD + h / 2 - 8, cx + 8, PAD + h / 2 + 8], fill=dk(color, 0.45))
    return img, (x - PAD, y - PAD)

def heart(seed, x, y, s=1.0):
    S = int(60 * s); m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    d.ellipse([0, 0, S * 0.56, S * 0.56], fill=255); d.ellipse([S * 0.44, 0, S, S * 0.56], fill=255)
    d.polygon([(S * 0.04, S * 0.36), (S * 0.96, S * 0.36), (S * 0.5, S * 0.98)], fill=255)
    return cutout(m, (234, 70, 96), seed=seed), (x - PAD, y - PAD)

# ---------------- scenes ----------------
HZ = 660   # horizon on canvas

def base_sky(var=0):
    if SKY == "night": return sky_bg(dk(BG1, 0.55), mix(dk(BG2, 0.35), (60, 50, 110), 0.4))
    if SKY == "sunset": return sky_bg(mix((236, 96, 110), BG1, 0.25), lt(ACC, 0.35))
    if SKY == "dawn": return sky_bg(mix(lt(BG2, 0.7), (230, 200, 240), 0.5), lt((255, 196, 160), 0.3))
    return sky_bg(lt(BG2, 0.55 + 0.1 * var), lt(ACC, 0.55))

def common_sky(sps, seed, sunx=480, suny=250):
    if SKY == "night":
        for k in range(2):
            ci, cp = cloud(seed + k, 160 + k * 300, 200 + k * 80, 0.9)
            sps.append(Sp(ci, cp, 0.12, 0, "drift", 10 + 6 * k))
        return
    if SKY == "sunset": suny = 470
    ri = rays(64); sps.append(Sp(ri, (sunx - ri.width // 2, suny - ri.height // 2), 0.08, 0, "spin"))
    si, spp = sun(sunx, suny, 64); sps.append(Sp(si, spp, 0.08, 0.0, "pulse"))
    for k in range(3):
        ci, cp = cloud(seed + k, 120 + k * 210, 170 + (k % 2) * 90, 1.0 - 0.2 * (k % 2))
        sps.append(Sp(ci, cp, 0.12, 0, "drift", 14 + 8 * k))

def scene_mountain(seed):
    sps = []; common_sky(sps, seed)
    for i, (y, h, c, d) in enumerate([(380, 260, lt(BG1, 0.5), 0.2), (470, 230, lt(BG1, 0.28), 0.45), (560, 200, BG1, 0.75)]):
        im, p = mountains(seed + i * 7, y, h, c, peaks=3 + i); sps.append(Sp(im, p, d, 0.05 + 0.12 * i, "rise"))
    for k in range(7):
        im, p = tree(seed + 40 + k, 40 + k * 95, 900 + (k % 2) * 30, 0.8 + 0.3 * (k % 3) / 2, dk(BG1, 0.2 + 0.1 * (k % 2)))
        sps.append(Sp(im, p, 1.0, 0.35 + 0.06 * k, "pop"))
    return base_sky(), sps, "birds"

def scene_sea(seed, boats=2):
    sps = []; common_sky(sps, seed, 140, 240)
    cols = [lt(BG1, 0.55), lt(BG1, 0.35), lt(BG1, 0.15), BG1]
    for i, c in enumerate(cols):
        y = 600 + i * 95
        im, p = wave_band(seed + i, y, c, amp=10 + 3 * i, period=90 + 25 * i)
        sps.append(Sp(im, p, 0.3 + 0.2 * i, 0.04 * i, "wave", (i % 2) * 2 - 1))
        if i == 1:
            for b in range(boats):
                bi, bp = boat(seed + b, 120 + b * 260, y - 140 - b * 10, 0.9 - 0.25 * b)
                sps.append(Sp(bi, bp, 0.4 + 0.2 * i, 0.25 + 0.2 * b, "bob", b))
    return base_sky(1), sps, "gulls"

def scene_beach(seed):
    sky, sps, fx = scene_sea(seed, boats=1)
    sand = [(-40, 1120), (-40, 880)] + [(x, 860 + 26 * math.sin(x / 140)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(sand, lt(ACC, 0.45), seed=seed + 3); sps.append(Sp(im, p, 1.0, 0.1, "rise"))
    for k, (x, s) in enumerate([(90, 1.25), (560, 1.0)]):
        im, p = palm(seed + k, x, 930, s); sps.append(Sp(im, p, 1.05, 0.3 + 0.15 * k, "sway", k))
    return sky, sps, fx

def scene_island(seed):
    sky, sps, fx = scene_sea(seed, boats=1)
    for k, (cx, w, h) in enumerate([(200, 300, 110), (520, 200, 80)]):
        pts = [(cx - w / 2, 690), (cx - w * 0.3, 690 - h * 0.7), (cx, 690 - h), (cx + w * 0.3, 690 - h * 0.6), (cx + w / 2, 690)]
        im, p = poly_sprite(pts, (88, 150, 84) if k == 0 else (110, 168, 96), seed=seed + 20 + k)
        sps.insert(len(sps) - 6, Sp(im, p, 0.35, 0.15 + 0.1 * k, "rise"))
        pi, pp = palm(seed + 30 + k, cx - 10, 690 - h + 20, 0.6)
        sps.insert(len(sps) - 6, Sp(pi, pp, 0.35, 0.35 + 0.1 * k, "sway", k))
    return sky, sps, fx

def scene_lake(seed):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 430, 220, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    im, p = poly_sprite([(330 + 300 * math.cos(a), 840 + 95 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)], lt(BG2, 0.35), seed=seed + 4); sps.append(Sp(im, p, 0.6, 0.15, "rise"))
    for k in range(14):
        row = k // 7; x = 30 + (k % 7) * 100 + row * 45; yb = 700 + row * 260
        im, p = tree(seed + 60 + k, x, yb, 0.75 + 0.2 * ((k * 7) % 3) / 2, dk(BG1, 0.1 + 0.08 * (k % 3)))
        sps.append(Sp(im, p, 0.7 + 0.3 * row, 0.25 + 0.05 * k, "pop"))
    return base_sky(), sps, "shimmer"

def scene_city(seed):
    sps = []; common_sky(sps, seed, 120, 230)
    im, p = mountains(seed, 480, 180, lt(BG1, 0.45), 3); sps.append(Sp(im, p, 0.2, 0.05, "rise"))
    r = random.Random(seed); x = -20; k = 0
    cols = [lt(BG2, 0.15), CARD, lt(BG1, 0.25), lt(ACC, 0.2), WHITE]
    while x < CW:
        w = r.randint(80, 120); h = r.randint(140, 320)
        im, p = house(seed + k, x, 930, w, h, cols[k % len(cols)], dk(BG1, 0.1) if k % 2 else (214, 84, 64))
        sps.append(Sp(im, p, 0.8, 0.15 + 0.07 * k, "pop")); x += w + 6; k += 1
    road = [(-40, 1120), (-40, 925), (CW + 40, 925), (CW + 40, 1120)]
    im, p = poly_sprite(road, dk(BG1, 0.3), seed=seed + 77); sps.append(Sp(im, p, 1.0, 0.0, "rise"))
    pi, pp = pin(CW // 2, 520); sps.append(Sp(pi, pp, 0.85, 0.7, "drop"))
    return base_sky(), sps, "birds"

def scene_palace(seed):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 470, 200, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    hill = [(-40, 1120), (-40, 860)] + [(x, 840 + 30 * math.sin(x / 160 + 1)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(hill, (96, 150, 80), seed=seed + 2); sps.append(Sp(im, p, 0.8, 0.1, "rise"))
    im, p = rumah_adat(170, 900, 1.0); sps.append(Sp(im, p, 0.85, 0.3, "pop"))
    for k in range(2):
        ti, tp = tree(seed + 90 + k, 70 + k * 520, 950, 1.1); sps.append(Sp(ti, tp, 1.0, 0.5 + 0.1 * k, "pop"))
    return base_sky(), sps, "flags"

def scene_chat(seed):
    sps = []
    bg = sky_bg(lt(BG2, 0.2), lt(BG1, 0.1))
    r = random.Random(seed)
    for k in range(6):
        w = r.randint(150, 230); x = 40 + (k % 2) * 240 + r.randint(-20, 20); y = 160 + k * 135
        im, p = bubble(seed + k, x, y, w, 84, [WHITE, lt(ACC, 0.2), lt(BG2, 0.45)][k % 3], k % 2 == 0)
        sps.append(Sp(im, p, 0.5 + 0.1 * k, 0.1 + 0.18 * k, "popfloat", k))
    for k in range(5):
        im, p = heart(seed + k, 60 + k * 120, 980 + (k % 2) * 40, 0.8 + 0.2 * (k % 2))
        sps.append(Sp(im, p, 1.0, 0.4 + 0.15 * k, "rise_float", k))
    return bg, sps, None

def scene_title(seed):
    kinds = ["sea", "mountain", "city", "palace", "lake", "beach", "island", "wind"]
    k = spec.get("title_scene") or kinds[sum(ord(c) for c in spec["city"]) % len(kinds)]
    sky, sps, fx = SCENES[k](seed + 50)
    for s_ in sps:
        s_.appear = -5
        if s_.depth > 0.15: s_.pos = (s_.pos[0], s_.pos[1] + 140)
    if k == "sea":
        pts = [(160, 930), (230, 860), (330, 830), (440, 855), (510, 930)]
        im, p = poly_sprite(pts, (96, 158, 88), seed=seed + 8); sps.append(Sp(im, p, 0.9, -5, "static"))
    if k != "city":
        pi, pp = pin(335, 880); sps.append(Sp(pi, pp, 0.9, 0.45, "drop"))
    else:
        for s_ in sps:
            if s_.kind == "drop": s_.appear = 0.45
    return sky, sps, fx


def windmill(seed, x, ybase, s=1.0):
    h = int(300 * s)
    tower = poly_sprite([(x - 7 * s, ybase), (x + 7 * s, ybase), (x + 3 * s, ybase - h), (x - 3 * s, ybase - h)], WHITE, seed=seed, amp=0.8)
    R = int(130 * s); S = R * 2 + 10; m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m); c = S / 2
    for k in range(3):
        a = 2 * math.pi * k / 3
        tip = (c + R * math.cos(a), c + R * math.sin(a))
        nrm = (-math.sin(a) * 9 * s, math.cos(a) * 9 * s)
        d.polygon([(c + nrm[0], c + nrm[1]), (c + R * 0.3 * math.cos(a) + nrm[0] * 1.6, c + R * 0.3 * math.sin(a) + nrm[1] * 1.6), tip, (c - nrm[0] * 0.4, c - nrm[1] * 0.4)], fill=255)
    d.ellipse([c - 10 * s, c - 10 * s, c + 10 * s, c + 10 * s], fill=255)
    rotor = cutout(m, WHITE, salpha=80)
    return tower, (rotor, (x - rotor.width // 2, ybase - h - rotor.height // 2))

def scene_wind(seed):
    sps = []; common_sky(sps, seed)
    for i, (y, c, d) in enumerate([(720, lt(BG1, 0.45), 0.3), (860, lt(BG1, 0.2), 0.6)]):
        hill = [(-40, 1120), (-40, y)] + [(xx, y - 60 * math.sin(xx / 170 + i * 2)) for xx in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
        im, p = poly_sprite(hill, c, seed=seed + i); sps.append(Sp(im, p, d, 0.05 + 0.1 * i, "rise"))
        for k in range(3 if i == 0 else 2):
            x = 90 + k * 220 + i * 110; sc = 0.5 if i == 0 else 0.72
            yb = y - 60 * math.sin(x / 170 + i * 2) + 10
            (ti, tp), (ri, rp) = windmill(seed + 10 * i + k, x, yb, sc)
            sps.append(Sp(ti, tp, d, 0.2 + 0.1 * k + 0.2 * i, "rise"))
            sps.append(Sp(ri, rp, d, 0.2 + 0.1 * k + 0.2 * i, "rotor", k))
    im, p = poly_sprite([(-40, 1120), (-40, 960), (CW + 40, 940), (CW + 40, 1120)], BG1, seed=seed + 9); sps.append(Sp(im, p, 1.0, 0.0, "rise"))
    return base_sky(), sps, "birds"

def scene_bats(seed):
    sky, sps, fx = scene_lake(seed)
    return sky, sps, "bats"


# ======== extra scenes (v2) ========
def simple_sprite(size, draw_fn, color, seed=0, **kw):
    m = Image.new("L", size, 0); draw_fn(ImageDraw.Draw(m)); return cutout(m, color, seed=seed, **kw)

def scene_sawah(seed):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 400, 220, lt(BG1, 0.45), 3); sps.append(Sp(im, p, 0.2, 0.05, "rise"))
    greens = [(150, 196, 90), (118, 176, 74), (98, 158, 66), (132, 188, 84), (84, 140, 58), (110, 170, 70)]
    for i in range(6):
        y = 620 + i * 85
        pts = [(-60, y + 400)] + [(x, y + 22 * math.sin(x / 120 + i * 1.3) + (x / CW) * 30 * (1 if i % 2 else -1)) for x in range(-60, CW + 61, 20)] + [(CW + 60, y + 400)]
        im, p = poly_sprite(pts, greens[i], seed=seed + i, amp=2); sps.append(Sp(im, p, 0.35 + 0.12 * i, 0.05 + 0.07 * i, "rise"))
    for k in range(3):
        x, yb = 140 + k * 190, 780 + k * 90
        hat = poly_sprite([(x - 30, yb), (x, yb - 22), (x + 30, yb)], (226, 196, 120), seed=seed + 40 + k, amp=1)
        sps.append(Sp(hat[0], hat[1], 0.7 + 0.1 * k, 0.5 + 0.12 * k, "bob", k))
    hut = poly_sprite([(470, 700), (540, 650), (610, 700), (595, 700), (595, 750), (485, 750), (485, 700)], (170, 110, 70), seed=seed + 9)
    sps.append(Sp(hut[0], hut[1], 0.5, 0.35, "pop"))
    return base_sky(), sps, "birds"

def fish(seed, s=1.0, color=None):
    color = color or [(255, 140, 60), (255, 210, 70), (90, 200, 220), (240, 90, 120)][seed % 4]
    S = (int(90 * s), int(50 * s))
    def dr(d):
        d.ellipse([10 * s, 6 * s, 66 * s, 44 * s], fill=255); d.polygon([(60 * s, 25 * s), (88 * s, 6 * s), (88 * s, 44 * s)], fill=255)
    im = simple_sprite(S, dr, color, seed=seed, salpha=70)
    ImageDraw.Draw(im).ellipse([PAD + 20 * s, PAD + 18 * s, PAD + 28 * s, PAD + 26 * s], fill=(20, 20, 30))
    return im

def scene_reef(seed):
    sps = []
    bg = sky_bg(mix((40, 170, 210), BG2, 0.3), mix((10, 60, 110), BG1, 0.3))
    for k in range(5):
        x = 60 + k * 140
        ray = poly_sprite([(x, -20), (x + 60, -20), (x + 160, 900), (x + 40, 900)], (150, 230, 240), seed=seed + k, amp=1, salpha=0)
        sps.append(Sp(ray[0], ray[1], 0.1, -5, "static"))
    sand = [(-40, 1120), (-40, 960)] + [(x, 950 + 20 * math.sin(x / 90)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(sand, (236, 210, 150), seed=seed + 3); sps.append(Sp(im, p, 1.0, 0.0, "rise"))
    r = random.Random(seed)
    cols = [(240, 100, 110), (255, 160, 80), (180, 90, 200), (250, 120, 160), (90, 200, 160)]
    for k in range(7):
        x = 30 + k * 95 + r.randint(-15, 15); h = r.randint(120, 260)
        circles = [(x + r.randint(-25, 25), 960 - j * h / 5, r.randint(16, 30)) for j in range(6)]
        im, p = blob_sprite(circles, cols[k % len(cols)], seed=seed + 10 + k); sps.append(Sp(im, p, 0.85 + 0.03 * k, 0.2 + 0.08 * k, "sway", k))
    for k in range(6):
        sps.append(Sp(fish(seed + k, 0.8 + 0.4 * (k % 2)), (0, 300 + k * 90), 0.6 + 0.08 * k, 0.1 * k, "swim", k))
    return bg, sps, "bubbles"

def scene_waterfall(seed):
    sps = []; common_sky(sps, seed)
    for side in (0, 1):
        pts = [(-40, 1120), (-40, 380), (120, 340), (200, 420), (230, 1120)] if side == 0 else [(CW + 40, 1120), (CW + 40, 360), (530, 330), (440, 420), (420, 1120)]
        im, p = poly_sprite(pts, dk(BG1, 0.15 + 0.1 * side), seed=seed + side, amp=4); sps.append(Sp(im, p, 0.7, 0.05 + 0.1 * side, "rise"))
    pool = poly_sprite([(330 + 260 * math.cos(a), 950 + 70 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50, endpoint=False)], lt(BG2, 0.3), seed=seed + 5)
    sps.append(Sp(pool[0], pool[1], 0.9, 0.15, "rise"))
    for k in range(6):
        im, p = tree(seed + 30 + k, [40, 130, 520, 610, 70, 590][k], [380, 400, 380, 360, 900, 920][k], 0.8, dk(BG1, 0.3))
        sps.append(Sp(im, p, 0.7 if k < 4 else 1.0, 0.3 + 0.05 * k, "pop"))
    return base_sky(), sps, "falls"

def scene_volcano(seed):
    sps = []; common_sky(sps, seed, 120, 230)
    cone = [(-20, 1120), (150, 640), (280, 480), (380, 480), (510, 640), (680, 1120)]
    im, p = poly_sprite(cone, lt(mix(BG1, (140, 100, 86), 0.5), 0.2), seed=seed, amp=4); sps.append(Sp(im, p, 0.5, 0.05, "rise"))
    lava = poly_sprite([(280, 482), (380, 482), (362, 550), (336, 520), (312, 580), (292, 530)], (240, 110, 50), seed=seed + 2, amp=2)
    sps.append(Sp(lava[0], lava[1], 0.5, 0.3, "pulse"))
    for k in range(4):
        im, p = blob_sprite([(0, 0, 40 + 8 * k), (40, -10, 34), (-35, 8, 30)], (230, 226, 220) if SKY != "night" else (160, 160, 180), seed=seed + 20 + k, salpha=50)
        sps.append(Sp(im, (330 - im.width // 2, 410 - im.height // 2), 0.45, k * 0.9, "smoke", k))
    hill = [(-40, 1120), (-40, 900)] + [(x, 900 + 30 * math.sin(x / 130)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(hill, dk(BG1, 0.1), seed=seed + 7); sps.append(Sp(im, p, 1.0, 0.1, "rise"))
    for k in range(5):
        im, p = tree(seed + 50 + k, 50 + k * 140, 960, 0.9); sps.append(Sp(im, p, 1.05, 0.35 + 0.06 * k, "pop"))
    return base_sky(), sps, "birds"

def hand(seed, s=1.0, color=(196, 70, 50)):
    S = (int(110 * s), int(140 * s))
    def dr(d):
        d.ellipse([18 * s, 60 * s, 92 * s, 134 * s], fill=255)
        for k, (fx_, ln) in enumerate([(14, 50), (34, 70), (55, 76), (76, 66)]):
            d.rounded_rectangle([fx_ * s, (66 - ln) * s, (fx_ + 17) * s, 96 * s], radius=8 * s, fill=255)
        d.polygon([(90 * s, 90 * s), (108 * s, 58 * s), (100 * s, 110 * s)], fill=255)
    return simple_sprite(S, dr, color, seed=seed, salpha=40, tex=14)

def scene_cave(seed):
    sps = []
    bg = sky_bg((128, 94, 74), (84, 60, 50))
    mouth = [(330 + 190 * math.cos(a), 1000 - 330 * math.sin(a)) for a in np.linspace(0, math.pi, 30)]
    op = poly_sprite(mouth, (252, 226, 168), seed=seed, amp=4, salpha=0)
    sps.append(Sp(op[0], op[1], 0.4, -5, "static"))
    hl = poly_sprite([(150, 1000), (250, 900), (330, 930), (430, 870), (520, 1000)], (150, 180, 120), seed=seed + 3, amp=2, salpha=0)
    sps.append(Sp(hl[0], hl[1], 0.4, -5, "static"))
    r = random.Random(seed)
    for k in range(9):
        x = 20 + k * 75; L = r.randint(60, 150)
        st_ = poly_sprite([(x - 26, -20), (x + 26, -20), (x + r.randint(-6, 6), L)], (96, 68, 56), seed=seed + 20 + k, amp=2)
        sps.append(Sp(st_[0], st_[1], 0.3, -5, "static"))
    floor = poly_sprite([(-40, 1120), (-40, 990)] + [(x, 985 + 14 * math.sin(x / 60)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)], (70, 50, 42), seed=seed + 5)
    sps.append(Sp(floor[0], floor[1], 0.9, -5, "static"))
    spots = [(50, 330), (230, 240), (440, 300), (560, 430), (40, 560), (570, 640)]
    for k, (x, y) in enumerate(spots):
        h_ = hand(seed + k, 0.75 + 0.3 * r.random(), [(196, 70, 50), (170, 60, 40), (210, 100, 60)][k % 3])
        h_ = h_.rotate(r.randint(-30, 30), expand=True, resample=Image.BILINEAR)
        sps.append(Sp(h_, (x, y), 0.6, 0.15 + 0.15 * k, "pop"))
    return bg, sps, "torch"

def horse(seed, s=1.0, color=(110, 70, 40)):
    S = (int(170 * s), int(130 * s))
    def dr(d):
        d.ellipse([30 * s, 40 * s, 130 * s, 84 * s], fill=255)
        d.polygon([(112 * s, 52 * s), (140 * s, 10 * s), (164 * s, 22 * s), (130 * s, 66 * s)], fill=255)
        for lx in (40, 58, 104, 120):
            d.rectangle([lx * s, 74 * s, (lx + 9) * s, 128 * s], fill=255)
        d.polygon([(34 * s, 50 * s), (8 * s, 80 * s), (16 * s, 84 * s), (38 * s, 62 * s)], fill=255)
    return simple_sprite(S, dr, color, seed=seed)

def scene_savanna(seed):
    sps = []; common_sky(sps, seed)
    for i, (y, c, d) in enumerate([(620, mix(ACC, BG1, 0.4), 0.3), (760, lt(ACC, 0.2), 0.6), (900, mix(ACC, (200, 150, 60), 0.5), 0.9)]):
        hill = [(-40, 1120), (-40, y)] + [(xx, y - 50 * math.sin(xx / 150 + i * 2)) for xx in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
        im, p = poly_sprite(hill, c, seed=seed + i); sps.append(Sp(im, p, d, 0.05 + 0.1 * i, "rise"))
    for k in range(4):
        sps.append(Sp(horse(seed + k, 0.8 + 0.25 * (k % 2), [(110, 70, 40), (60, 40, 30), (180, 120, 70), (240, 230, 220)][k]), (0, 720 + (k % 2) * 110), 0.7 + 0.1 * k, 0.2 * k, "gallop", k))
    return base_sky(), sps, "birds"

def pinisi(seed, x, y, s=1.0):
    S = (int(380 * s), int(330 * s))
    def dr(d):
        d.polygon([(10 * s, 250 * s), (370 * s, 250 * s), (330 * s, 315 * s), (60 * s, 315 * s)], fill=255)
        for mx, top in ((140, 20), (250, 40)):
            d.polygon([(mx * s, top * s), (mx * s, 240 * s), ((mx + 90) * s, 240 * s)], fill=255)
            d.polygon([((mx - 6) * s, (top + 20) * s), ((mx - 6) * s, 240 * s), ((mx - 80) * s, 240 * s)], fill=255)
        d.polygon([(330 * s, 130 * s), (375 * s, 245 * s), (300 * s, 245 * s)], fill=255)
    im = simple_sprite(S, dr, WHITE, seed=seed)
    hull = simple_sprite(S, lambda d: d.polygon([(10 * s, 250 * s), (370 * s, 250 * s), (330 * s, 315 * s), (60 * s, 315 * s)], fill=255), (130, 74, 44), seed=seed + 1)
    im.alpha_composite(hull)
    return im, (x - PAD, y - PAD)

def scene_harbor(seed):
    sky, sps, fx = scene_sea(seed, boats=0)
    pi, pp = pinisi(seed, 130, 440, 1.0)
    sps.insert(len(sps) - 2, Sp(pi, pp, 0.6, 0.25, "bob", 0))
    pier = poly_sprite([(-40, 900), (300, 900), (300, 930), (-40, 930)], (140, 96, 60), seed=seed + 5)
    sps.append(Sp(pier[0], pier[1], 1.0, 0.1, "rise"))
    for k in range(4):
        post = poly_sprite([(20 + k * 80, 930), (34 + k * 80, 930), (34 + k * 80, 1060), (20 + k * 80, 1060)], (110, 70, 44), seed=seed + 10 + k, amp=1)
        sps.append(Sp(post[0], post[1], 1.0, 0.1, "rise"))
    return sky, sps, "gulls"

def scene_mosque(seed):
    sps = []; common_sky(sps, seed)
    hill = [(-40, 1120), (-40, 900)] + [(x, 890 + 20 * math.sin(x / 150)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(hill, (110, 160, 90), seed=seed); sps.append(Sp(im, p, 0.9, 0.05, "rise"))
    body = poly_sprite([(170, 900), (490, 900), (490, 700), (170, 700)], WHITE, seed=seed + 1)
    sps.append(Sp(body[0], body[1], 0.8, 0.2, "rise"))
    dome = poly_sprite([(330 + 120 * math.cos(a), 700 - 140 * math.sin(a) ** 0.8) for a in np.linspace(0, math.pi, 30)], (60, 160, 130) if SKY != "sunset" else ACC, seed=seed + 2)
    sps.append(Sp(dome[0], dome[1], 0.8, 0.35, "pop"))
    for mx in (110, 520):
        mi = poly_sprite([(mx, 900), (mx + 30, 900), (mx + 26, 470), (mx + 4, 470)], WHITE, seed=seed + mx, amp=1)
        sps.append(Sp(mi[0], mi[1], 0.8, 0.3, "rise"))
        cap = poly_sprite([(mx - 4, 472), (mx + 15, 420), (mx + 34, 472)], (60, 160, 130), seed=seed + mx + 1, amp=1)
        sps.append(Sp(cap[0], cap[1], 0.8, 0.45, "pop"))
    door = poly_sprite([(300, 900), (360, 900), (360, 800), (330, 770), (300, 800)], dk(BG1, 0.3), seed=seed + 3, amp=1)
    sps.append(Sp(door[0], door[1], 0.8, 0.4, "pop"))
    return base_sky(), sps, "birds"

def scene_bridge(seed):
    sky, sps, fx = scene_sea(seed, boats=1)
    deck = poly_sprite([(-40, 640), (CW + 40, 640), (CW + 40, 668), (-40, 668)], (90, 96, 110), seed=seed + 2, amp=1)
    for tx in (190, 470):
        tw = poly_sprite([(tx - 14, 760), (tx + 14, 760), (tx + 8, 360), (tx - 8, 360)], (230, 230, 236), seed=seed + tx, amp=1)
        sps.append(Sp(tw[0], tw[1], 0.55, 0.15, "rise"))
    sps.append(Sp(deck[0], deck[1], 0.55, 0.25, "rise"))
    for k in range(3):
        car = poly_sprite([(0, 30), (16, 10), (50, 10), (64, 30)], [(230, 70, 60), (250, 200, 60), (70, 140, 230)][k], seed=seed + 40 + k, amp=1)
        sps.append(Sp(car[0], (0, 600), 0.55, 0.5 + 0.2 * k, "drive", k))
    return sky, sps, "cables"

def scene_mine(seed):
    sps = []; common_sky(sps, seed)
    cols = [(196, 120, 80), (170, 96, 66), (140, 80, 56), (110, 66, 50)]
    for i, c in enumerate(cols):
        y = 600 + i * 120
        pts = [(-40, y + 500)] + [(x, y + 18 * math.sin(x / 100 + i)) for x in range(-40, CW + 41, 20)] + [(CW + 40, y + 500)]
        im, p = poly_sprite(pts, c, seed=seed + i, amp=3); sps.append(Sp(im, p, 0.4 + 0.15 * i, 0.05 + 0.08 * i, "rise"))
    r = random.Random(seed)
    for k in range(10):
        g = blob_sprite([(0, 0, r.randint(10, 18))], [(120, 200, 140), ACC, (220, 220, 230)][k % 3], seed=seed + 20 + k, salpha=60)
        sps.append(Sp(g[0], (r.randint(30, 600), r.randint(700, 1060)), 0.8, 0.3 + 0.08 * k, "pop"))
    truck = poly_sprite([(0, 70), (0, 30), (90, 30), (110, 0), (150, 0), (160, 70)], (250, 196, 50), seed=seed + 9, amp=1)
    td = ImageDraw.Draw(truck[0])
    for wx in (30, 125): td.ellipse([PAD + wx - 16, PAD + 56, PAD + wx + 16, PAD + 88], fill=(40, 36, 40))
    sps.append(Sp(truck[0], (0, 560), 0.5, 0.3, "drive", 0))
    return base_sky(), sps, "dust"

def bowl(seed):
    S = (300, 200)
    def dr(d):
        d.pieslice([0, -120, 300, 200], 0, 180, fill=255); d.rectangle([110, 190, 190, 200], fill=255)
    return simple_sprite(S, dr, lt(ACC, 0.2), seed=seed)

def scene_food(seed):
    sps = []
    bg = sky_bg(lt(BG2, 0.35), lt(ACC, 0.5))
    table = poly_sprite([(-40, 1120), (-40, 760), (CW + 40, 720), (CW + 40, 1120)], (170, 110, 70), seed=seed)
    sps.append(Sp(table[0], table[1], 0.9, -5, "static"))
    cloth = poly_sprite([(60, 1000), (120, 740), (560, 720), (620, 980)], WHITE, seed=seed + 1)
    sps.append(Sp(cloth[0], cloth[1], 0.9, 0.05, "rise"))
    soup = poly_sprite([(330 + 150 * math.cos(a), 772 + 34 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], (150, 80, 50), seed=seed + 4, amp=1.5)
    sps.append(Sp(soup[0], soup[1], 0.9, 0.2, "pop"))
    b = bowl(seed + 2); sps.insert(len(sps) - 1, Sp(b, (330 - 150 - PAD, 760 - PAD), 0.9, 0.2, "pop"))
    for k in range(3):
        st_ = blob_sprite([(0, 0, 24), (10, -26, 20), (-6, -50, 16)], WHITE, seed=seed + 10 + k, salpha=30)
        sps.append(Sp(st_[0], (270 + k * 50, 560), 0.9, 0.4 + 0.5 * k, "smoke", k))
    for k in range(2):
        cup = poly_sprite([(0, 0), (70, 0), (60, 90), (10, 90)], [ACC, lt(BG1, 0.3)][k], seed=seed + 30 + k, amp=1)
        sps.append(Sp(cup[0], (60 + k * 470, 800), 1.0, 0.4 + 0.1 * k, "pop"))
    return bg, sps, None

def scene_map(seed):
    sps = []
    bg = sky_bg(lt(BG1, 0.3), dk(BG1, 0.1))
    paper_ = poly_sprite([(50, 170), (610, 140), (630, 980), (40, 1000)], (240, 226, 190), seed=seed, amp=4)
    sps.append(Sp(paper_[0], paper_[1], 0.5, -5, "static"))
    r = random.Random(seed)
    land = [(330 + (170 + r.randint(-40, 40)) * math.cos(a), 560 + (260 + r.randint(-40, 40)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    im, p = poly_sprite(land, (150, 196, 120), seed=seed + 2, amp=5); sps.append(Sp(im, p, 0.5, 0.1, "pop"))
    for k in range(5):
        dot = blob_sprite([(0, 0, 9)], dk(BG1, 0.2), seed=seed + 10 + k, salpha=40)
        sps.append(Sp(dot[0], (200 + k * 55, 420 + (k % 2) * 120 + k * 40), 0.5, 0.3 + 0.12 * k, "pop"))
    pi_, pp = pin(400, 640); sps.append(Sp(pi_, pp, 0.55, 0.6, "drop"))
    return bg, sps, "route"

def scene_fort(seed):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 470, 200, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    pts = [(-40, 1120), (-40, 700)]
    for k in range(12):
        x = -40 + k * 62
        pts += [(x, 700), (x, 660), (x + 32, 660), (x + 32, 700)]
    pts += [(CW + 40, 700), (CW + 40, 1120)]
    im, p = poly_sprite(pts, (196, 180, 150), seed=seed + 3, amp=2); sps.append(Sp(im, p, 0.8, 0.15, "rise"))
    gate = poly_sprite([(270, 1000), (390, 1000), (390, 820), (330, 770), (270, 820)], dk(BG1, 0.35), seed=seed + 4, amp=1)
    sps.append(Sp(gate[0], gate[1], 0.8, 0.35, "pop"))
    return base_sky(), sps, "flags"


# ======== fact-specific scenes (v3) ========
def label_sp(text, size=46, fg=None, bg=None, seed=0, font=None):
    while size > 26 and F(font or TF, size).getlength(text) > CW - 190: size -= 3
    return tape_sprite(text, F(font or TF, size), fg or WHITE, bg or INK, seed=seed)

def hills_base(sps, seed, y=900, col=None):
    hill = [(-40, 1120), (-40, y)] + [(x, y - 10 + 24 * math.sin(x / 140 + seed)) for x in range(-40, CW + 41, 20)] + [(CW + 40, 1120)]
    im, p = poly_sprite(hill, col or (110, 166, 92), seed=seed + 1); sps.append(Sp(im, p, 0.95, 0.05, "rise"))

def person(seed, s=1.0, cloth=None, hat="songkok", skin=(196, 140, 100)):
    cloth = cloth or [(200, 50, 60), (40, 110, 170), (230, 170, 40), (60, 150, 100), (150, 60, 140)][seed % 5]
    S = (int(90 * s), int(220 * s))
    body = simple_sprite(S, lambda d: (d.polygon([(45 * s, 70 * s), (82 * s, 150 * s), (70 * s, 215 * s), (20 * s, 215 * s), (8 * s, 150 * s)], fill=255)), cloth, seed=seed)
    head = simple_sprite(S, lambda d: d.ellipse([27 * s, 26 * s, 63 * s, 66 * s], fill=255), skin, seed=seed + 1, salpha=0)
    body.alpha_composite(head)
    hd = ImageDraw.Draw(body)
    if hat == "songkok": hd.rectangle([PAD + 28 * s, PAD + 16 * s, PAD + 62 * s, PAD + 34 * s], fill=(30, 26, 30))
    elif hat == "crown":
        hd.polygon([(PAD + 26 * s, PAD + 32 * s), (PAD + 30 * s, PAD + 8 * s), (PAD + 38 * s, PAD + 22 * s), (PAD + 45 * s, PAD + 2 * s), (PAD + 52 * s, PAD + 22 * s), (PAD + 60 * s, PAD + 8 * s), (PAD + 64 * s, PAD + 32 * s)], fill=(250, 200, 50))
    elif hat == "hair": hd.pieslice([PAD + 25 * s, PAD + 22 * s, PAD + 65 * s, PAD + 60 * s], 180, 360, fill=(40, 30, 30))
    hd.rectangle([PAD + 16 * s, PAD + 150 * s, PAD + 74 * s, PAD + 165 * s], fill=lt(cloth, 0.5))
    return body

def scene_people(seed, n=5, hat="songkok", text=None):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 880)
    for k in range(n):
        x = 30 + k * (600 // n); s = 1.1 + 0.15 * ((k + 1) % 2)
        sps.append(Sp(person(seed + k, s, hat=hat if k != n // 2 or hat != "songkok" else "songkok"), (x, 980 - int(220 * s)), 1.0, 0.2 + 0.1 * k, "hop", k))
    if text: sps.append(Sp(label_sp(text, 48, seed=seed), (CW // 2 - 150, 560), 0.6, 0.3, "pop"))
    return base_sky(), sps, "birds"

def scene_figure(seed, text=None, rooster=True):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 900, (150, 120, 80))
    p_ = person(seed, 1.9, cloth=(150, 30, 40), hat="songkok")
    sps.append(Sp(p_, (CW // 2 - p_.width // 2, 1000 - p_.height + PAD), 0.9, 0.15, "rise"))
    if rooster:
        S = (200, 200)
        def dr(d):
            d.ellipse([40, 70, 150, 160], fill=255); d.ellipse([120, 30, 170, 90], fill=255)
            d.polygon([(40, 110), (0, 30), (30, 60), (10, 10), (55, 70)], fill=255)
            d.rectangle([80, 150, 90, 195], fill=255); d.rectangle([105, 150, 115, 195], fill=255)
        r_ = simple_sprite(S, dr, (200, 90, 40), seed=seed + 3)
        dd = ImageDraw.Draw(r_); dd.polygon([(PAD + 140, PAD + 30), (PAD + 150, PAD + 10), (PAD + 160, PAD + 30)], fill=(230, 40, 40)); dd.polygon([(PAD + 168, PAD + 55), (PAD + 190, PAD + 62), (PAD + 168, PAD + 68)], fill=(250, 190, 40))
        sps.append(Sp(r_, (440, 760), 1.0, 0.5, "hop", 1))
    if text:
        lb = label_sp(text, 44, seed=seed); sps.append(Sp(lb, (CW // 2 - lb.width // 2, 520), 0.6, 0.4, "pop"))
    return base_sky(), sps, "flags"

def scene_ship(seed, flag="voc"):
    sky, sps, fx = scene_sea(seed, boats=0)
    S = (420, 380)
    def dr(d):
        d.polygon([(10, 280), (410, 280), (360, 360), (60, 360)], fill=255)
        for mx in (120, 230, 330):
            d.rectangle([mx - 4, 40, mx + 4, 280], fill=255)
            for k in range(3): d.rectangle([mx - 50 + k * 6, 60 + k * 70, mx + 50 - k * 6, 115 + k * 70], fill=255)
    sh = simple_sprite(S, dr, (246, 236, 214), seed=seed)
    hull = simple_sprite(S, lambda d: d.polygon([(10, 280), (410, 280), (360, 360), (60, 360)], fill=255), (110, 66, 40), seed=seed + 1)
    sh.alpha_composite(hull); dd = ImageDraw.Draw(sh)
    if flag == "voc":
        for k, c in enumerate([(200, 40, 40), (246, 246, 246), (30, 70, 160)]): dd.rectangle([PAD + 234, PAD + 20 + k * 10, PAD + 284, PAD + 30 + k * 10], fill=c)
    for k in range(4): dd.ellipse([PAD + 90 + k * 70, PAD + 300, PAD + 106 + k * 70, PAD + 316], fill=(30, 20, 20))
    sps.insert(len(sps) - 2, Sp(sh, (110 - PAD, 500 - PAD), 0.6, 0.2, "bob", 0))
    for k in range(3):
        im, p = blob_sprite([(0, 0, 30), (26, -8, 24)], (236, 236, 236), seed=seed + 20 + k, salpha=40)
        sps.append(Sp(im, (170 + k * 70, 790), 0.6, 0.6 + k * 1.1, "smoke", k))
    return sky, sps, "gulls"

def scene_calendar(seed, day="17", month="NOV", year=None):
    sps = []; bg = sky_bg(lt(BG2, 0.4), lt(ACC, 0.45))
    page = poly_sprite([(130, 560), (530, 550), (540, 1040), (120, 1050)], WHITE, seed=seed, amp=2)
    sps.append(Sp(page[0], page[1], 0.5, 0.05, "rise"))
    head = poly_sprite([(130, 560), (530, 550), (532, 660), (128, 668)], (220, 60, 60), seed=seed + 1, amp=1.5)
    sps.append(Sp(head[0], head[1], 0.5, 0.05, "rise"))
    for k in range(4):
        ring = blob_sprite([(0, 0, 14)], (60, 60, 70), seed=seed + 5 + k, salpha=30); sps.append(Sp(ring[0], (170 + k * 95, 535), 0.5, 0.1, "rise"))
    mon = label_sp(month, 58, WHITE, (220, 60, 60), seed=seed + 2); sps.append(Sp(mon, (330 - mon.width // 2, 572), 0.5, 0.25, "pop"))
    f = F(TF, 260); m = Image.new("L", (int(f.getlength(day)) + 40, 300), 0); ImageDraw.Draw(m).text((20, 0), day, font=f, fill=255)
    dsp = cutout(m, INK, seed=seed + 3, salpha=60); sps.append(Sp(dsp, (330 - dsp.width // 2, 680), 0.5, 0.35, "pop"))
    if year: y_ = label_sp(year, 50, INK, ACC, seed=seed + 4); sps.append(Sp(y_, (330 - y_.width // 2, 980), 0.5, 0.5, "pop"))
    return bg, sps, "confetti"

def land_sprite(seed, cx=330, cy=640, rx=220, ry=300, col=(150, 196, 120)):
    r = random.Random(seed)
    pts = [(cx + (rx + r.randint(-50, 40)) * math.cos(a), cy + (ry + r.randint(-60, 50)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    return poly_sprite(pts, col, seed=seed, amp=5)

def scene_districts(seed, num="12", label="KECAMATAN"):
    sps = []; bg = sky_bg(lt(BG1, 0.35), dk(BG1, 0.05))
    pp_ = poly_sprite([(40, 330), (620, 310), (630, 1000), (30, 1020)], (240, 226, 190), seed=seed, amp=4); sps.append(Sp(pp_[0], pp_[1], 0.5, -5, "static"))
    im, p = land_sprite(seed + 1, 330, 680, 230, 260); sps.append(Sp(im, p, 0.5, 0.05, "pop"))
    try: n = int(re.sub(r"\D", "", num) or 8)
    except Exception: n = 8
    n = max(3, min(n, 24)); r = random.Random(seed)
    for k in range(n):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0.15, 0.85)
        x = 330 + 190 * rr * math.cos(a); y = 680 + 220 * rr * math.sin(a)
        pi_, pp = pin(int(x), int(y)); pi_ = pi_.resize((pi_.width // 2, pi_.height // 2)); sps.append(Sp(pi_, (x - pi_.width // 2, y - pi_.height + 6), 0.5, 0.3 + k * 1.6 / n, "drop"))
    b = label_sp(f"{num} {label}", 56, WHITE, (220, 60, 60), seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 520), 0.55, 0.4, "pop"))
    return bg, sps, None

def signpost(text, seed, w=None):
    lab = label_sp(text, 50, WHITE, (120, 76, 44), seed=seed, font=TF)
    S = (lab.width, lab.height + 230)
    post = simple_sprite((40, 260), lambda d: d.rectangle([12, 0, 28, 260], fill=255), (100, 64, 40), seed=seed + 1)
    c = Image.new("RGBA", (max(lab.width, 60), lab.height + 240), (0, 0, 0, 0))
    c.alpha_composite(post, (c.width // 2 - post.width // 2, lab.height - 30)); c.alpha_composite(lab, (0, 0))
    return c

def scene_capital(seed, name="IBU KOTA"):
    sky, sps, fx = scene_city(seed)
    sg = signpost(name, seed + 7); sps.append(Sp(sg, (CW // 2 - sg.width // 2, 720 - sg.height // 2 - 60), 0.95, 0.5, "drop"))
    return sky, sps, fx

def scene_sign(seed, text="", sub=None):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 470, 220, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    hills_base(sps, seed, 860)
    words = text.split(); lines = [text] if len(text) <= 14 else [" ".join(words[:len(words) // 2]), " ".join(words[len(words) // 2:])]
    y = 600 - 40 * (len(lines) - 1)
    for i, ln in enumerate(lines):
        b = label_sp(ln, 64 if len(ln) < 12 else 50, WHITE, [(220, 60, 60), INK][i % 2], seed=seed + i)
        sps.append(Sp(b, (CW // 2 - b.width // 2, y + i * 95), 0.7, 0.3 + 0.2 * i, "pop"))
    for x in (CW // 2 - 160, CW // 2 + 140):
        st_ = simple_sprite((30, 360), lambda d: d.rectangle([8, 0, 22, 360], fill=255), (100, 64, 40), seed=seed + x)
        sps.insert(len(sps) - len(lines), Sp(st_, (x, y + 40), 0.7, 0.2, "rise"))
    if sub: s_ = label_sp(sub, 34, INK, lt(ACC, 0.2), seed=seed + 9, font=BF); sps.append(Sp(s_, (CW // 2 - s_.width // 2, y + 95 * len(lines) + 20), 0.7, 0.7, "pop"))
    return base_sky(), sps, "birds"

def scene_law(seed, text="UU"):
    sps = []; bg = sky_bg(lt(BG1, 0.25), dk(BG1, 0.1))
    desk = poly_sprite([(-40, 1120), (-40, 880), (CW + 40, 860), (CW + 40, 1120)], (130, 84, 52), seed=seed); sps.append(Sp(desk[0], desk[1], 0.9, -5, "static"))
    doc = poly_sprite([(140, 470), (520, 460), (530, 1060), (130, 1070)], (250, 246, 232), seed=seed + 1, amp=2); sps.append(Sp(doc[0], doc[1], 0.6, 0.05, "rise"))
    t1 = label_sp("UNDANG-UNDANG", 40, INK, (250, 246, 232), seed=seed + 2); sps.append(Sp(t1, (330 - t1.width // 2, 500), 0.6, 0.2, "pop"))
    t2 = label_sp(text, 54, WHITE, INK, seed=seed + 3); sps.append(Sp(t2, (330 - t2.width // 2, 580), 0.6, 0.35, "pop"))
    for k in range(7):
        ln = poly_sprite([(180, 700 + k * 42), (480 - (k % 3) * 40, 696 + k * 42), (480 - (k % 3) * 40, 706 + k * 42), (180, 710 + k * 42)], (200, 196, 186), seed=seed + 10 + k, amp=0.6, salpha=0)
        sps.append(Sp(ln[0], ln[1], 0.6, 0.4 + 0.05 * k, "pop"))
    S = (190, 190)
    def dr(d): d.ellipse([0, 0, 190, 190], fill=255)
    st_ = simple_sprite(S, dr, (210, 40, 50), seed=seed + 4, salpha=60)
    dd = ImageDraw.Draw(st_); dd.ellipse([PAD + 18, PAD + 18, PAD + 172, PAD + 172], outline=(250, 200, 200), width=6)
    dd.text((PAD + 32, PAD + 70), "SAH", font=F(TF, 56), fill=(250, 220, 220))
    sps.append(Sp(st_.rotate(-15, expand=True, resample=Image.BILINEAR), (380, 800), 0.65, 1.0, "stamp"))
    return bg, sps, None

def scene_area(seed, text="1.000 km²"):
    sps = []; bg = sky_bg(lt(BG2, 0.3), lt(BG1, 0.2))
    pp_ = poly_sprite([(40, 330), (620, 310), (630, 1000), (30, 1020)], (240, 226, 190), seed=seed, amp=4); sps.append(Sp(pp_[0], pp_[1], 0.5, -5, "static"))
    im, p = land_sprite(seed + 1, 330, 660, 240, 250, (240, 180, 90)); sps.append(Sp(im, p, 0.5, 0.05, "pop"))
    ruler = poly_sprite([(70, 960), (590, 930), (594, 975), (74, 1005)], (250, 210, 70), seed=seed + 2, amp=1); sps.append(Sp(ruler[0], ruler[1], 0.55, 0.3, "rise"))
    b = label_sp(text, 62, WHITE, (220, 60, 60), seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 600), 0.55, 0.5, "pop"))
    return bg, sps, None

def scene_islands(seed, num=None):
    sky, sps, fx = scene_sea(seed, boats=1)
    r = random.Random(seed)
    for k in range(9):
        cx = r.randint(40, 620); cy = r.randint(640, 860); w = r.randint(60, 150); h = w * 0.4
        im, p = poly_sprite([(cx - w / 2, cy), (cx - w * 0.2, cy - h), (cx + w * 0.25, cy - h * 0.8), (cx + w / 2, cy)], [(96, 158, 88), (120, 176, 96), (232, 210, 150)][k % 3], seed=seed + 30 + k)
        sps.append(Sp(im, p, 0.5 + 0.03 * k, 0.15 + 0.12 * k, "pop"))
    if num: b = label_sp(num, 60, WHITE, (220, 60, 60), seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 590), 0.6, 0.5, "pop"))
    return sky, sps, fx

def scene_award(seed, text="UNESCO"):
    sps = []; bg = sky_bg(lt(ACC, 0.4), lt(BG2, 0.2))
    for k in range(10):
        a = k / 10 * 2 * math.pi
        ray = poly_sprite([(330, 620), (330 + 700 * math.cos(a), 620 + 700 * math.sin(a)), (330 + 700 * math.cos(a + 0.25), 620 + 700 * math.sin(a + 0.25))], lt(ACC, 0.25), seed=seed + k, amp=1, salpha=0)
        sps.append(Sp(ray[0], ray[1], 0.2, -5, "static"))
    for sx in (-1, 1):
        rib = poly_sprite([(330 + sx * 20, 780), (330 + sx * 90, 780), (330 + sx * 120, 1040), (330 + sx * 80, 1000), (330 + sx * 50, 1050)], (220, 60, 60), seed=seed + 20 + sx, amp=1)
        sps.append(Sp(rib[0], rib[1], 0.5, 0.2, "rise"))
    med = blob_sprite([(330, 720, 150)], (246, 196, 60), seed=seed + 30); sps.append(Sp(med[0], med[1], 0.5, 0.3, "pop"))
    star = poly_sprite([(330 + (90 if k % 2 == 0 else 40) * math.cos(-math.pi / 2 + k * math.pi / 5), 720 + (90 if k % 2 == 0 else 40) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)], (255, 236, 150), seed=seed + 31, amp=1)
    sps.append(Sp(star[0], star[1], 0.5, 0.5, "pop"))
    b = label_sp(text, 52, WHITE, INK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 900), 0.6, 0.6, "pop"))
    return bg, sps, "confetti"

def scene_karst(seed):
    sps = []; common_sky(sps, seed)
    r = random.Random(seed)
    for k in range(7):
        cx = 30 + k * 100 + r.randint(-20, 20); h = r.randint(260, 480); w = r.randint(90, 140)
        pts = [(cx - w / 2, 860), (cx - w / 2 + 8, 860 - h * 0.8), (cx - w * 0.25, 860 - h), (cx + w * 0.25, 860 - h), (cx + w / 2 - 8, 860 - h * 0.8), (cx + w / 2, 860)]
        im, p = poly_sprite(pts, mix((90, 100, 96), BG1, 0.3 + 0.1 * (k % 3)), seed=seed + k, amp=3); sps.append(Sp(im, p, 0.3 + 0.08 * k, 0.05 + 0.08 * k, "rise"))
        g = blob_sprite([(cx, 860 - h, w * 0.32), (cx - w * 0.2, 860 - h + 20, w * 0.22)], (90, 150, 80), seed=seed + 20 + k, salpha=40)
        sps.append(Sp(g[0], g[1], 0.3 + 0.08 * k, 0.2 + 0.08 * k, "pop"))
    riv = wave_band(seed, 880, lt(BG2, 0.3), amp=8); sps.append(Sp(riv[0], riv[1], 0.95, 0.0, "rise"))
    bi, bp = boat(seed + 1, 230, 790, 0.7, sail=False); sps.append(Sp(bi, bp, 0.95, 0.4, "bob", 1))
    return base_sky(), sps, "birds"

def scene_battree(seed):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 940)
    trunk = poly_sprite([(300, 960), (360, 960), (350, 600), (310, 600)], (110, 70, 44), seed=seed, amp=2); sps.append(Sp(trunk[0], trunk[1], 0.8, 0.05, "rise"))
    crown = blob_sprite([(330, 470, 170), (190, 540, 120), (470, 540, 120), (330, 600, 130)], (80, 140, 70), seed=seed + 1); sps.append(Sp(crown[0], crown[1], 0.8, 0.15, "pop"))
    S = (40, 60)
    for k in range(16):
        b = simple_sprite(S, lambda d: (d.ellipse([10, 10, 30, 56], fill=255), d.line([(20, 0), (20, 12)], fill=255, width=3)), (40, 32, 40), seed=seed + 10 + k, salpha=60)
        sps.append(Sp(b, (160 + (k * 53) % 330, 560 + (k * 37) % 140), 0.8, 0.4 + 0.05 * k, "swing", k))
    return base_sky(), sps, "bats"

def scene_silk(seed):
    sps = []; bg = sky_bg(lt(BG2, 0.35), lt(ACC, 0.4))
    frame = poly_sprite([(100, 340), (560, 340), (560, 380), (100, 380)], (130, 84, 52), seed=seed, amp=1); sps.append(Sp(frame[0], frame[1], 0.6, -5, "static"))
    cols = [(220, 50, 70), (250, 170, 40), (60, 140, 200), (120, 60, 160), (60, 170, 120), (240, 110, 150)]
    for k in range(12):
        x = 115 + k * 37
        th = poly_sprite([(x, 380), (x + 22, 380), (x + 22, 980), (x, 980)], cols[k % 6], seed=seed + k, amp=0.8); sps.append(Sp(th[0], th[1], 0.6, 0.05 * k, "drop"))
    for k in range(5):
        y = 520 + k * 80
        band = poly_sprite([(100, y), (560, y - 6), (560, y + 30), (100, y + 36)], cols[(k + 3) % 6], seed=seed + 30 + k, amp=1.5); sps.append(Sp(band[0], band[1], 0.65, 0.8 + 0.15 * k, "slide"))
    return bg, sps, None

def scene_festival(seed):
    sky, sps, fx = scene_sea(seed, boats=3)
    for k in range(8):
        fl = poly_sprite([(0, 0), (40, 12), (0, 26)], [(220, 50, 50), (250, 200, 40), (60, 140, 220)][k % 3], seed=seed + 50 + k, amp=0.8)
        sps.append(Sp(fl[0], (40 + k * 80, 330 + (k % 2) * 16), 0.3, 0.3 + 0.05 * k, "swing", k))
    return sky, sps, "confetti"

def scene_mangrove(seed):
    sky, sps, fx = scene_sea(seed, boats=0)
    for k in range(6):
        x = 20 + k * 115
        for j in range(4):
            rt = poly_sprite([(x + j * 14, 760), (x - 30 + j * 26, 900), (x - 22 + j * 26, 900), (x + 6 + j * 14, 760)], (100, 70, 50), seed=seed + k * 10 + j, amp=0.8)
            sps.append(Sp(rt[0], rt[1], 0.8, 0.2 + 0.05 * k, "rise"))
        cr = blob_sprite([(x + 20, 690, 70), (x - 20, 720, 50), (x + 60, 720, 50)], (60, 130, 70), seed=seed + 70 + k); sps.append(Sp(cr[0], cr[1], 0.8, 0.3 + 0.05 * k, "pop"))
    return sky, sps, "birds"

def scene_megalith(seed):
    sps = []; common_sky(sps, seed)
    hill = poly_sprite([(-40, 1120), (-40, 860), (200, 640), (460, 640), (CW + 40, 860), (CW + 40, 1120)], (110, 150, 90), seed=seed, amp=4); sps.append(Sp(hill[0], hill[1], 0.7, 0.05, "rise"))
    for k, (x, y, w, h) in enumerate([(250, 640, 160, 70), (275, 570, 110, 70), (295, 510, 70, 60)]):
        st_ = poly_sprite([(x, y), (x + w * 0.1, y - h), (x + w * 0.9, y - h), (x + w, y)], (150, 146, 136), seed=seed + k, amp=3); sps.append(Sp(st_[0], st_[1], 0.7, 0.3 + 0.2 * k, "drop"))
    return base_sky(), sps, "birds"

def scene_love(seed):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 900)
    bench = poly_sprite([(200, 880), (460, 880), (460, 900), (200, 900)], (120, 76, 44), seed=seed, amp=1); sps.append(Sp(bench[0], bench[1], 0.9, 0.1, "rise"))
    p1 = person(seed + 1, 1.2, cloth=(40, 80, 150), hat="songkok"); p2 = person(seed + 2, 1.15, cloth=(220, 90, 120), hat="hair")
    sps.append(Sp(p1, (220, 900 - p1.height + 40), 0.9, 0.3, "rise")); sps.append(Sp(p2, (330, 900 - p2.height + 40), 0.9, 0.35, "rise"))
    for k in range(4):
        h_, hp = heart(seed + k, 300 + k * 30, 560, 1.2 - 0.15 * k); sps.append(Sp(h_, hp, 0.9, 0.6 + 0.4 * k, "rise_float", k))
    return base_sky(), sps, None

def scene_plane(seed, text=None):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 940)
    S = (380, 160)
    def dr(d):
        d.ellipse([20, 60, 360, 110], fill=255); d.polygon([(150, 80), (230, 80), (180, 0), (150, 0)], fill=255)
        d.polygon([(150, 90), (230, 90), (180, 160), (150, 160)], fill=255); d.polygon([(330, 85), (378, 20), (378, 90)], fill=255)
    pl = simple_sprite(S, dr, WHITE, seed=seed)
    dd = ImageDraw.Draw(pl)
    for k in range(7): dd.ellipse([PAD + 80 + k * 30, PAD + 74, PAD + 92 + k * 30, PAD + 86], fill=(60, 120, 200))
    dd.rectangle([PAD + 20, PAD + 90, PAD + 360, PAD + 96], fill=(220, 50, 50))
    sps.append(Sp(pl.transpose(Image.FLIP_LEFT_RIGHT), (0, 520), 0.5, 0.0, "fly", 0))
    strip_ = poly_sprite([(-40, 1000), (CW + 40, 980), (CW + 40, 1030), (-40, 1050)], (80, 80, 90), seed=seed + 1, amp=1); sps.append(Sp(strip_[0], strip_[1], 1.0, 0.0, "rise"))
    if text: b = label_sp(text, 46, WHITE, INK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 800), 0.9, 0.5, "pop"))
    return base_sky(), sps, "birds"

def scene_tongkonan(seed, buffalo=True):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 450, 240, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    hills_base(sps, seed, 900, (110, 160, 80))
    S = (380, 420)
    def roof(d):
        pts = [(0, 60)] + [(x, 160 - 120 * math.sin(math.pi * x / 380) ** 0.6) for x in range(0, 381, 20)] + [(380, 60), (330, 190), (50, 190)]
        d.polygon(pts, fill=255)
    rf = simple_sprite(S, roof, (60, 50, 50), seed=seed)
    body = simple_sprite(S, lambda d: (d.rectangle([90, 185, 290, 300], fill=255), [d.rectangle([x, 300, x + 18, 420], fill=255) for x in (100, 170, 240)]), (150, 40, 36), seed=seed + 1)
    body.alpha_composite(rf); dd = ImageDraw.Draw(body)
    for k in range(5):
        for j in range(2): dd.polygon([(PAD + 100 + k * 40, PAD + 200 + j * 50), (PAD + 120 + k * 40, PAD + 220 + j * 50), (PAD + 100 + k * 40, PAD + 240 + j * 50), (PAD + 80 + k * 40, PAD + 220 + j * 50)], fill=(240, 200, 60))
    sps.append(Sp(body, (140 - PAD, 920 - 420 - PAD), 0.85, 0.2, "rise"))
    if buffalo:
        S2 = (220, 150)
        def bf(d):
            d.ellipse([30, 40, 170, 110], fill=255); d.ellipse([150, 30, 200, 80], fill=255)
            for lx in (45, 70, 125, 150): d.rectangle([lx, 95, lx + 12, 148], fill=255)
            d.arc([140, 0, 215, 50], 180, 360, fill=255, width=8)
        sps.append(Sp(simple_sprite(S2, bf, (50, 46, 50), seed=seed + 4), (430, 820), 1.0, 0.5, "hop", 0))
    return base_sky(), sps, "birds"

def scene_gold(seed):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 450, 220, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    riv = wave_band(seed, 820, lt(BG2, 0.25), amp=10); sps.append(Sp(riv[0], riv[1], 0.8, 0.05, "rise"))
    p_ = person(seed, 1.3, cloth=(60, 120, 180), hat="songkok"); sps.append(Sp(p_, (180, 860 - p_.height + 60), 0.85, 0.2, "rise"))
    pan = poly_sprite([(300, 800), (420, 800), (400, 830), (320, 830)], (90, 80, 70), seed=seed + 2, amp=1); sps.append(Sp(pan[0], pan[1], 0.85, 0.3, "bob", 2))
    r = random.Random(seed)
    for k in range(12):
        g = blob_sprite([(0, 0, r.randint(6, 12))], (250, 200, 50), seed=seed + 20 + k, salpha=30)
        sps.append(Sp(g[0], (r.randint(290, 430), r.randint(700, 800)), 0.85, 0.5 + 0.1 * k, "twinkle", k))
    return base_sky(), sps, "dust"

def scene_kalosara(seed):
    sps = []; bg = sky_bg(lt(BG2, 0.3), lt(ACC, 0.45))
    cloth = poly_sprite([(80, 980), (140, 700), (520, 690), (580, 970)], WHITE, seed=seed); sps.append(Sp(cloth[0], cloth[1], 0.7, 0.05, "rise"))
    S = (360, 230)
    def ring(d):
        d.ellipse([0, 0, 360, 230], fill=255); d.ellipse([60, 40, 300, 190], fill=0)
    rg = simple_sprite(S, ring, (190, 150, 80), seed=seed + 1)
    dd = ImageDraw.Draw(rg)
    for k in range(24):
        a = k / 24 * 2 * math.pi; dd.line([(PAD + 180 + 150 * math.cos(a), PAD + 115 + 95 * math.sin(a)), (PAD + 180 + 170 * math.cos(a + 0.2), PAD + 115 + 108 * math.sin(a + 0.2))], fill=(140, 100, 50), width=4)
    sps.append(Sp(rg, (330 - rg.width // 2, 720), 0.7, 0.3, "pop"))
    b = label_sp("KALOSARA", 52, WHITE, INK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 520), 0.6, 0.5, "pop"))
    return bg, sps, None

def scene_cacao(seed):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 940, (90, 140, 70))
    for k, x in enumerate((160, 480)):
        tr = poly_sprite([(x - 20, 960), (x + 20, 960), (x + 14, 520), (x - 14, 520)], (100, 66, 44), seed=seed + k, amp=2); sps.append(Sp(tr[0], tr[1], 0.8, 0.05, "rise"))
        cr = blob_sprite([(x, 440, 140), (x - 90, 500, 90), (x + 90, 500, 90)], (70, 130, 60), seed=seed + 10 + k); sps.append(Sp(cr[0], cr[1], 0.8, 0.15, "pop"))
        for j in range(5):
            S = (50, 90)
            pod = simple_sprite(S, lambda d: d.ellipse([4, 4, 46, 86], fill=255), [(230, 150, 40), (200, 90, 40), (240, 190, 60)][j % 3], seed=seed + 20 + j + k * 5)
            sps.append(Sp(pod, (x - 60 + j * 28, 560 + (j % 2) * 70), 0.8, 0.4 + 0.1 * j, "pop"))
    return base_sky(), sps, "birds"

def scene_kite(seed):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 920)
    p_ = person(seed, 1.3, hat="songkok"); sps.append(Sp(p_, (120, 960 - p_.height + 40), 0.9, 0.1, "rise"))
    S = (200, 240)
    kt = simple_sprite(S, lambda d: d.polygon([(100, 0), (200, 100), (100, 240), (0, 100)], fill=255), (190, 160, 90), seed=seed + 1)
    dd = ImageDraw.Draw(kt); dd.line([(PAD + 100, PAD), (PAD + 100, PAD + 240)], fill=(120, 90, 50), width=3); dd.line([(PAD, PAD + 100), (PAD + 200, PAD + 100)], fill=(120, 90, 50), width=3)
    sps.append(Sp(kt, (390, 520), 0.5, 0.2, "kite", 0))
    return base_sky(), sps, "kiteline"

def scene_scroll(seed, text="LA GALIGO"):
    sps = []; bg = sky_bg(lt(BG1, 0.3), lt(ACC, 0.35))
    sc = poly_sprite([(110, 490), (550, 490), (550, 1060), (110, 1060)], (240, 220, 170), seed=seed, amp=2); sps.append(Sp(sc[0], sc[1], 0.6, 0.05, "unroll"))
    for y in (470, 1050):
        rod = poly_sprite([(90, y), (570, y), (570, y + 30), (90, y + 30)], (120, 76, 44), seed=seed + y, amp=1); sps.append(Sp(rod[0], rod[1], 0.6, 0.0, "rise"))
    b = label_sp(text, 56, WHITE, (150, 40, 40), seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 530), 0.6, 0.4, "pop"))
    for k in range(9):
        ln = poly_sprite([(160, 640 + k * 40), (500 - (k % 3) * 50, 636 + k * 40), (500 - (k % 3) * 50, 646 + k * 40), (160, 650 + k * 40)], (150, 120, 80), seed=seed + 10 + k, amp=0.6, salpha=0)
        sps.append(Sp(ln[0], ln[1], 0.6, 0.6 + 0.08 * k, "pop"))
    return bg, sps, None

def scene_peak(seed, text=None):
    sps = []; common_sky(sps, seed, 120, 220)
    for i, (y, h, c, d) in enumerate([(300, 600, lt(BG1, 0.4), 0.3), (500, 420, BG1, 0.7)]):
        im, p = mountains(seed + i, y, h, c, peaks=2 + i); sps.append(Sp(im, p, d, 0.05 + 0.1 * i, "rise"))
    sn = poly_sprite([(250, 360), (330, 300), (410, 360), (370, 380), (330, 350), (290, 385)], WHITE, seed=seed + 5, amp=2); sps.append(Sp(sn[0], sn[1], 0.3, 0.3, "pop"))
    fl = poly_sprite([(330, 300), (334, 300), (334, 200), (330, 200)], (60, 50, 50), seed=seed + 6, amp=0.5); sps.append(Sp(fl[0], fl[1], 0.3, 0.5, "rise"))
    flag = poly_sprite([(334, 200), (400, 215), (334, 232)], (220, 50, 50), seed=seed + 7, amp=0.5); sps.append(Sp(flag[0], flag[1], 0.3, 0.6, "swing", 0))
    if text: b = label_sp(text, 50, WHITE, INK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 620), 0.8, 0.5, "pop"))
    return base_sky(), sps, None

def scene_rain(seed):
    sky, sps, fx = scene_city(seed)
    for k in range(3):
        ci, cp = blob_sprite([(0, 0, 60), (60, -10, 70), (120, 10, 55)], (150, 156, 170), seed=seed + 60 + k, salpha=60)
        sps.append(Sp(ci, (40 + k * 200, 160 + (k % 2) * 40), 0.15, 0, "drift", 6 + 3 * k))
    return sky, sps, "rain"

def scene_split(seed, a="", b=""):
    sps = []; bg = sky_bg(lt(BG1, 0.35), dk(BG1, 0.05))
    pp_ = poly_sprite([(40, 330), (620, 310), (630, 1000), (30, 1020)], (240, 226, 190), seed=seed, amp=4); sps.append(Sp(pp_[0], pp_[1], 0.5, -5, "static"))
    l1 = poly_sprite([(90, 420), (300, 400), (280, 920), (80, 900)], (150, 196, 120), seed=seed + 1, amp=5); sps.append(Sp(l1[0], l1[1], 0.5, 0.1, "pop"))
    l2 = poly_sprite([(380, 410), (580, 430), (570, 910), (360, 930)], (150, 196, 120), seed=seed + 2, amp=5); sps.append(Sp(l2[0], l2[1], 0.5, 0.2, "pop"))
    mid = poly_sprite([(300, 400), (380, 410), (360, 930), (280, 920)], (240, 170, 90), seed=seed + 3, amp=5); sps.append(Sp(mid[0], mid[1], 0.5, 0.5, "drop"))
    if b: t = label_sp(b, 40, WHITE, (220, 60, 60), seed=seed + 5); sps.append(Sp(t.rotate(90, expand=True), (318, 560), 0.55, 0.8, "pop"))
    if a: t = label_sp(a, 48, WHITE, INK, seed=seed + 4); sps.append(Sp(t, (330 - t.width // 2, 520), 0.55, 0.6, "pop"))
    return bg, sps, None

def scene_chat2(seed, text=None):
    bg, sps, fx = scene_chat(seed)
    if text: b = label_sp(text, 60, WHITE, (220, 60, 60), seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 720), 0.8, 0.5, "pop"))
    return bg, sps, fx

def scene_depth(seed, text="590 m"):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 420, 200, lt(BG1, 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    basin = poly_sprite([(-40, 600), (CW + 40, 600), (CW + 40, 1120), (-40, 1120)], (140, 110, 80), seed=seed + 1, amp=3); sps.append(Sp(basin[0], basin[1], 0.6, 0.05, "rise"))
    water = poly_sprite([(40, 610), (620, 610), (500, 1040), (330, 1080), (160, 1040)], (60, 130, 190), seed=seed + 2, amp=3); sps.append(Sp(water[0], water[1], 0.6, 0.15, "rise"))
    arrow = poly_sprite([(322, 620), (338, 620), (338, 1030), (352, 1030), (330, 1066), (308, 1030), (322, 1030)], WHITE, seed=seed + 3, amp=0.5); sps.append(Sp(arrow[0], arrow[1], 0.6, 0.4, "unroll"))
    b = label_sp(text, 60, WHITE, (220, 60, 60), seed=seed + 4); sps.append(Sp(b, (70, 760), 0.65, 0.7, "pop"))
    return base_sky(), sps, "fishjump"

SCENES = {"mountain": scene_mountain, "sea": scene_sea, "beach": scene_beach, "island": scene_island, "lake": scene_lake,
          "city": scene_city, "palace": scene_palace, "chat": scene_chat, "wind": scene_wind, "bats": scene_bats,
          "sawah": scene_sawah, "reef": scene_reef, "waterfall": scene_waterfall, "volcano": scene_volcano, "cave": scene_cave,
          "savanna": scene_savanna, "harbor": scene_harbor, "mosque": scene_mosque, "bridge": scene_bridge, "mine": scene_mine,
          "food": scene_food, "map": scene_map, "fort": scene_fort,
          "people": scene_people, "figure": scene_figure, "ship": scene_ship, "calendar": scene_calendar, "districts": scene_districts,
          "capital": scene_capital, "sign": scene_sign, "law": scene_law, "area": scene_area, "islands": scene_islands, "award": scene_award,
          "karst": scene_karst, "battree": scene_battree, "silk": scene_silk, "festival": scene_festival, "mangrove": scene_mangrove,
          "megalith": scene_megalith, "love": scene_love, "plane": scene_plane, "tongkonan": scene_tongkonan, "gold": scene_gold,
          "kalosara": scene_kalosara, "cacao": scene_cacao, "kite": scene_kite, "scroll": scene_scroll, "peak": scene_peak, "rain": scene_rain,
          "split": scene_split, "chat2": scene_chat2, "depth": scene_depth}

# ---------------- per-frame scene drawing ----------------
def draw_fx(img, fx, lt_, ox, oy):
    d = ImageDraw.Draw(img)
    if fx == "confetti":
        cols = [(230, 60, 60), (250, 200, 40), (60, 140, 220), (90, 190, 120), (240, 120, 180)]
        for k in range(30):
            ph = (lt_ * (0.18 + 0.02 * (k % 5)) + k * 0.093) % 1
            x = (k * 47) % CW + math.sin(lt_ * 3 + k) * 20 + ox * 0.3; y = -40 + ph * 1160 + oy * 0.3
            a_ = lt_ * 4 + k; dx, dy = 9 * math.cos(a_), 5 * math.sin(a_)
            d.polygon([(x - dx, y - dy), (x + dy, y - dx), (x + dx, y + dy), (x - dy, y + dx)], fill=cols[k % 5])
    elif fx == "rain":
        for k in range(60):
            ph = (lt_ * 1.6 + k * 0.071) % 1
            x = (k * 37) % (CW + 100) - 50 + ph * 60 + ox * 0.4; y = ph * 1100 + oy * 0.4
            d.line([(x, y), (x + 10, y + 34)], fill=(200, 220, 240), width=2)
    elif fx == "kiteline":
        kx = 390 + PAD + 100 + math.sin(lt_ * 1.3) * 30 + ox * 0.5; ky = 520 + PAD + 240 + math.cos(lt_ * 1.1) * 20 + oy * 0.5
        d.line([(kx, ky), (230 + ox * 0.9, 780 + oy * 0.9)], fill=(60, 50, 50), width=2)
    elif fx == "bubbles":
        for k in range(16):
            ph = ((lt_ * (0.25 + 0.03 * (k % 5)) + k * 0.137) % 1)
            x = 40 + (k * 97) % 580 + math.sin(lt_ * 2 + k) * 10 + ox * 0.5; y = 1000 - ph * 900 + oy * 0.5; r = 5 + k % 4 * 3
            d.ellipse([x - r, y - r, x + r, y + r], outline=(225, 248, 255), width=2)
    elif fx == "falls":
        x0 = 232 + ox * 0.7
        d.rectangle([x0, 380 + oy * 0.7, x0 + 190, 930 + oy * 0.7], fill=lt(BG2, 0.55))
        for k in range(26):
            x = x0 + 6 + (k * 37) % 180; ph = (lt_ * 1.4 + k * 0.173) % 1
            y = 380 + ph * 560 + oy * 0.7
            d.line([(x, y), (x, y + 60)], fill=WHITE, width=4)
        for k in range(9):
            x = x0 - 20 + k * 28; y = 930 + oy * 0.8 + math.sin(lt_ * 6 + k) * 6
            d.ellipse([x - 18, y - 12, x + 18, y + 12], fill=WHITE)
    elif fx == "torch":
        for k, (tx, ty) in enumerate([(70, 760), (590, 760)]):
            tx += ox * 0.6; ty += oy * 0.6
            d.rectangle([tx - 6, ty, tx + 6, ty + 120], fill=(80, 50, 30))
            f = math.sin(lt_ * 17 + k * 3) * 6 + math.sin(lt_ * 11 + k) * 4
            d.polygon([(tx - 20, ty), (tx + f * 0.5, ty - 60 - f), (tx + 20, ty)], fill=(255, 150, 40))
            d.polygon([(tx - 10, ty), (tx + f * 0.3, ty - 34 - f * 0.6), (tx + 10, ty)], fill=(255, 230, 120))
    elif fx == "cables":
        for tx in (190, 470):
            for k in range(5):
                for sgn in (-1, 1):
                    d.line([(tx + ox * 0.55, 370 + k * 10 + oy * 0.55), (tx + sgn * (40 + k * 45) + ox * 0.55, 642 + oy * 0.55)], fill=(240, 240, 245), width=2)
    elif fx == "dust":
        for k in range(20):
            ph = (lt_ * 0.2 + k * 0.071) % 1
            x = (k * 61 + lt_ * 30) % CW + ox * 0.6; y = 1050 - ph * 500 + oy * 0.6
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(230, 200, 160))
    elif fx == "route":
        pts = [(200 + k * 55, 420 + (k % 2) * 120 + k * 40) for k in range(5)] + [(400, 560)]
        prog = clamp(lt_ / 2.5) * (len(pts) - 1)
        for i in range(len(pts) - 1):
            if prog <= i: break
            (xa, ya), (xb, yb) = pts[i], pts[i + 1]; t2 = min(1, prog - i)
            xb, yb = xa + (xb - xa) * t2, ya + (yb - ya) * t2
            n = int(math.hypot(xb - xa, yb - ya) / 14)
            for j in range(n):
                if j % 2 == 0:
                    u0, u1 = j / max(n, 1), (j + 1) / max(n, 1)
                    d.line([(xa + (xb - xa) * u0 + 18 + ox * 0.5, ya + (yb - ya) * u0 + 18 + oy * 0.5), (xa + (xb - xa) * u1 + 18 + ox * 0.5, ya + (yb - ya) * u1 + 18 + oy * 0.5)], fill=(220, 60, 60), width=5)
    if fx in ("birds", "gulls"):
        for k in range(5):
            bx = (lt_ * (40 + 8 * k) + k * 150) % (CW + 100) - 50 + ox * 0.15
            by = 300 + (k % 3) * 55 + 12 * math.sin(lt_ * 2 + k) + oy * 0.15
            f = math.sin(lt_ * 9 + k) * 9
            d.line([(bx - 14, by - f), (bx, by), (bx + 14, by - f)], fill=dk(BG1, 0.4), width=3)
    elif fx == "bats":
        for k in range(14):
            bx = (lt_ * (60 + 9 * k) + k * 97) % (CW + 100) - 50 + ox * 0.2
            by = 180 + (k % 5) * 70 + 18 * math.sin(lt_ * 2.5 + k) + oy * 0.2
            f = math.sin(lt_ * 14 + k) * 12
            d.polygon([(bx - 22, by - f), (bx - 8, by - 3), (bx, by + 4), (bx + 8, by - 3), (bx + 22, by - f), (bx, by - 2)], fill=(28, 22, 34))
    elif fx == "shimmer":
        for k in range(8):
            x = (k * 83 + lt_ * 30) % 420 + 120 + ox * 0.6
            y = 760 + (k % 4) * 40 + oy * 0.6
            d.line([(x, y), (x + 30 + 10 * math.sin(lt_ * 3 + k), y)], fill=WHITE, width=3)
    elif fx == "flags":
        for k, fxp in enumerate([(150, 560), (470, 560)]):
            x0, y0 = fxp[0] + ox * 0.85, fxp[1] + oy * 0.85
            d.line([(x0, y0), (x0, y0 + 110)], fill=dk(BG1, 0.4), width=4)
            pts = [(x0, y0)] + [(x0 + i * 7, y0 + 6 * math.sin(lt_ * 6 - i * 0.6) + i * 0.4) for i in range(1, 9)] + \
                  [(x0 + 56, y0 + 34 + 6 * math.sin(lt_ * 6 - 4.8))] + [(x0 + (8 - i) * 7, y0 + 34 + 6 * math.sin(lt_ * 6 - (8 - i) * 0.6)) for i in range(1, 9)]
            d.polygon(pts, fill=(222, 50, 50) if k == 0 else WHITE)

STARS = [(random.Random(k).uniform(0, CW), random.Random(k + 99).uniform(0, 560), random.Random(k + 7).uniform(1.2, 3.2)) for k in range(70)]
def draw_night(img, lt_, ox, oy):
    d = ImageDraw.Draw(img)
    for k, (x, y, r) in enumerate(STARS):
        tw = 0.5 + 0.5 * math.sin(lt_ * 3 + k)
        rr = r * (0.6 + 0.6 * tw); c = (255, 250, 220)
        d.ellipse([x - rr + ox * 0.05, y - rr + oy * 0.05, x + rr + ox * 0.05, y + rr + oy * 0.05], fill=c)
    mx, my = 470 + ox * 0.08, 210 + oy * 0.08
    for g in range(4, 0, -1):
        d.ellipse([mx - 60 - g * 14, my - 60 - g * 14, mx + 60 + g * 14, my + 60 + g * 14], fill=mix((40, 40, 90), (250, 240, 200), 0.06 * (5 - g)))
    d.ellipse([mx - 60, my - 60, mx + 60, my + 60], fill=(250, 242, 205))
    d.ellipse([mx - 20, my - 30, mx + 4, my - 6], fill=(232, 222, 182)); d.ellipse([mx + 14, my + 8, mx + 34, my + 28], fill=(232, 222, 182))

_rot_cache = {}
def render_scene(sc, lt_, cam):
    bg, sps, fx = sc[:3]
    indoor = len(sc) > 3 and sc[3] in ("chat", "food", "map", "cave", "reef")
    img = bg.copy()
    ox, oy = cam
    for i, s in enumerate(sps):
        a = lt_ - s.appear
        if a < 0 and s.kind not in ("static", "spin", "pulse", "drift", "wave"): continue
        x, y = s.pos; im = s.img
        x += ox * s.depth; y += oy * s.depth
        k = s.kind
        if k == "rise":
            y += (1 - back(a / 0.7)) * 260
        elif k == "pop":
            sc_ = back(a / 0.45)
            if sc_ < 0.98 or sc_ > 1.02:
                w2, h2 = max(1, int(im.width * sc_)), max(1, int(im.height * sc_))
                im2 = im.resize((w2, h2), Image.BILINEAR)
                x += (im.width - w2) / 2; y += im.height - h2; im = im2
        elif k == "drop":
            p = clamp(a / 0.8)
            y += -700 * (1 - p) ** 2 + (math.sin(p * 9) * 30 * (1 - p) if p < 1 else 0)
            if a < 0: continue
        elif k == "drift":
            x = (x + lt_ * s.anim + 200) % (CW + 300) - 200
        elif k == "wave":
            x += math.sin(lt_ * 1.3 + i) * 26 * s.anim
            y += (1 - eo(max(0, a) / 0.6)) * 200
        elif k == "bob":
            y += math.sin(lt_ * 2.2 + s.anim) * 9 + (1 - eo(a / 0.6)) * 200
            ang = math.sin(lt_ * 2.2 + s.anim + 0.8) * 5
            key = (id(im), round(ang))
            if key not in _rot_cache: _rot_cache[key] = im.rotate(round(ang), resample=Image.BILINEAR, expand=False)
            im = _rot_cache[key]
        elif k == "sway":
            y += (1 - back(a / 0.6)) * 300
            ang = math.sin(lt_ * 1.6 + s.anim) * 4
            key = (id(im), round(ang * 2))
            if key not in _rot_cache: _rot_cache[key] = im.rotate(round(ang * 2) / 2, resample=Image.BILINEAR, center=(im.width / 2, im.height))
            im = _rot_cache[key]
        elif k == "spin":
            ang = (lt_ * 12) % 30
            key = (id(im), int(ang))
            if key not in _rot_cache: _rot_cache[key] = im.rotate(int(ang), resample=Image.BILINEAR)
            im = _rot_cache[key]
        elif k == "pulse":
            pass
        elif k == "rotor":
            y += (1 - back(max(a, 0) / 0.7)) * 260 if a < 0.7 else 0
            if a < 0: continue
            ang = int((lt_ * 140 + s.anim * 40) % 120)
            key = (id(im), ang)
            if key not in _rot_cache: _rot_cache[key] = im.rotate(-ang, resample=Image.BILINEAR)
            im = _rot_cache[key]
        elif k == "popfloat":
            sc_ = back(a / 0.4)
            y += math.sin(lt_ * 1.8 + s.anim) * 10 - a * 6
            if sc_ < 0.98 or sc_ > 1.02:
                w2, h2 = max(1, int(im.width * sc_)), max(1, int(im.height * sc_))
                im2 = im.resize((w2, h2), Image.BILINEAR); x += (im.width - w2) / 2; y += (im.height - h2) / 2; im = im2
        elif k == "swim":
            x = CW + 100 - ((lt_ * (45 + 12 * s.anim) + s.anim * 210) % (CW + 260)); y += math.sin(lt_ * 2 + s.anim) * 12
        elif k == "gallop":
            x = (lt_ * (70 + 14 * s.anim) + s.anim * 190) % (CW + 320) - 220; y -= abs(math.sin(lt_ * 8 + s.anim)) * 14
        elif k == "drive":
            x = (lt_ * (90 + 30 * s.anim) + s.anim * 230) % (CW + 240) - 140
            if a < 0: continue
        elif k == "smoke":
            if a < 0: continue
            ph = ((a) % 3.6) / 3.6
            y -= ph * 280; x += math.sin(ph * 6 + s.anim) * 22
            q = int(ph * 12)
            key = (id(im), "sm", q)
            if key not in _rot_cache:
                sc2 = 0.6 + q / 12 * 0.9
                im2 = im.resize((max(1, int(im.width * sc2)), max(1, int(im.height * sc2))), Image.BILINEAR)
                al = im2.split()[3].point(lambda v, f=1 - q / 12: int(v * f)); im2.putalpha(al); _rot_cache[key] = im2
            im2 = _rot_cache[key]; x += (im.width - im2.width) / 2; y += (im.height - im2.height) / 2; im = im2
        elif k == "hop":
            y += (1 - back(max(a, 0) / 0.6)) * 300 - abs(math.sin(lt_ * 4 + s.anim)) * 12
            if a < 0: continue
        elif k == "stamp":
            if a < 0: continue
            sc_ = lerp(2.2, 1.0, eo(a / 0.2))
            if sc_ > 1.01:
                w2, h2 = int(im.width * sc_), int(im.height * sc_); im2 = im.resize((w2, h2), Image.BILINEAR); x -= (w2 - im.width) / 2; y -= (h2 - im.height) / 2; im = im2
        elif k == "swing":
            if a < 0: continue
            ang = math.sin(lt_ * 3 + s.anim) * 10; key = (id(im), int(ang))
            if key not in _rot_cache: _rot_cache[key] = im.rotate(int(ang), resample=Image.BILINEAR, center=(im.width / 2, 0))
            im = _rot_cache[key]
        elif k == "slide":
            if a < 0: continue
            x -= (1 - eo(a / 0.5)) * (CW + 100)
        elif k == "fly":
            x = (lt_ * 110 + s.anim * 200) % (CW + 600) - 450; y += math.sin(lt_ * 1.5) * 18
        elif k == "twinkle":
            if a < 0: continue
            y += math.sin(lt_ * 5 + s.anim) * 6
        elif k == "kite":
            x += math.sin(lt_ * 1.3) * 30; y += math.cos(lt_ * 1.1) * 20
            ang = int(math.sin(lt_ * 1.7) * 12); key = (id(im), ang)
            if key not in _rot_cache: _rot_cache[key] = im.rotate(ang, resample=Image.BILINEAR)
            im = _rot_cache[key]
        elif k == "unroll":
            if a < 0: continue
            hh = int(im.height * eo(a / 0.9))
            if hh < 2: continue
            im = im.crop((0, 0, im.width, hh))
        elif k == "rise_float":
            y -= a * 70; x += math.sin(lt_ * 2 + s.anim) * 14
        img.paste(im, (int(x), int(y)), im)
    if SKY == "night" and not indoor:
        a = np.asarray(img, np.float32) * np.array([0.74, 0.78, 0.98], np.float32)
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        draw_night(img, lt_, ox, oy)
    elif SKY == "sunset" and not indoor:
        a = np.asarray(img, np.float32) * np.array([1.04, 0.9, 0.86], np.float32) + np.array([8, 0, 6], np.float32)
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    draw_fx(img, fx, lt_, ox, oy)
    return img

VAR = sum(ord(c) for c in spec["city"]) % 4
def camera(lt_, dur, idx):
    """continuous pan + zoom; returns (crop box on canvas) and parallax offset"""
    idx = idx + VAR
    p = clamp(lt_ / max(dur, 0.1))
    z = lerp(1.0, 1.10, eio(p)) if idx % 2 == 0 else lerp(1.10, 1.0, eio(p))
    pan = (math.sin(lt_ * 0.5 + idx) * 22, math.cos(lt_ * 0.4 + idx) * 14)
    par = (lerp(30, -30, eio(p)) * (1 if idx % 2 else -1), lerp(10, -10, eio(p)))
    vw, vh = W / z, H / z
    cx, cy = CW / 2 + pan[0], CH / 2 + pan[1]
    return (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2), par

def frame_scene(sc, lt_, dur, idx):
    box, par = camera(lt_, dur, idx)
    img = render_scene(sc, lt_, par)
    return img.resize((W, H), Image.BILINEAR, box=box)

# ---------------- text layers ----------------
def letter_sprite(ch, size, color, seed):
    f = F(TF, size)
    bb = f.getbbox(ch)
    w, h = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((10 - bb[0], 10 - bb[1]), ch, font=f, fill=255)
    m = m.filter(ImageFilter.MaxFilter(5))           # paper border around letter
    inner = Image.new("L", (w, h), 0); ImageDraw.Draw(inner).text((10 - bb[0], 10 - bb[1]), ch, font=f, fill=255)
    base = cutout(m, WHITE, seed=seed, sh=(6, 9), blur=6, salpha=150)
    fill = paper(w, h, color, 8).convert("RGBA"); fill.putalpha(inner)
    base.alpha_composite(fill, (PAD, PAD))
    return base

def build_title():
    city = spec["city"]; words = city.split(" ")
    lines = [city] if len(city) <= 9 or len(words) == 1 else [" ".join(words[:len(words) // 2 + len(words) % 2]), " ".join(words[len(words) // 2 + len(words) % 2:])]
    cols = [ACC, CARD if CARD != WHITE else lt(BG2, 0.2), lt(BG2, 0.1), (236, 94, 70)]
    out = []; seed = 0
    for li, line in enumerate(lines):
        size = 200
        while size > 70 and F(TF, size).getlength(line) * 1.06 + 22 * len(line) > W - 50: size -= 6
        sprites = []; total = 0
        for ch in line:
            if ch == " ":
                sprites.append(None); total += size * 0.28; continue
            sp = letter_sprite(ch, size, cols[seed % len(cols)], seed); seed += 1
            sprites.append(sp); total += sp.width - PAD * 2 - 8
        x = (W - total) / 2; y = 300 + li * (size * 1.05) - (len(lines) - 1) * size * 0.5
        r = random.Random(li)
        for sp in sprites:
            if sp is None: x += size * 0.28; continue
            out.append((sp, x - PAD, y, r.uniform(-7, 7), len(out)))
            x += sp.width - PAD * 2 - 8
        last_y = y + size * 1.25
    return out, last_y

def tape_sprite(text, font, fg, bg, padx=22, pady=10, seed=0):
    tw = font.getlength(text); bb = font.getbbox(text)
    w, h = int(tw + padx * 2), int(bb[3] - bb[1] + pady * 2)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(torn([(0, 0), (w, 0), (w, h), (0, h)], amp=2.2, step=5, seed=seed), fill=255)
    img = cutout(m, bg, seed=seed, salpha=110)
    ImageDraw.Draw(img).text((PAD + padx, PAD + pady - bb[1]), text, font=font, fill=fg)
    return img

TITLE, TITLE_BOTTOM = build_title()
SUBT = tape_sprite(spec["subtitle"], F(BF if ST.get("bfont") not in ("patrick",) else POP, 30), WHITE, INK, seed=3)
STICK = tape_sprite("5 FAKTA", F(TF, 40), INK, ACC, seed=4)

def draw_title(fr, t, alpha):
    if alpha <= 0: return fr
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if TSTY == "hang" and TITLE:
        ys_ = sorted(set(int(y) for _, _, y, _, _ in TITLE))
        dd = ImageDraw.Draw(layer)
        for yy in ys_:
            dd.line([(10, yy - 30), (W - 10, yy - 22)], fill=(60, 44, 40), width=3)
    for sp, x, y, rot, i in TITLE:
        a = t - i * 0.05
        sc_ = 1 + 0.22 * math.exp(-max(a, 0) * 5) * math.sin(max(a, 0) * 16) if a > 0 else 1.0
        rr = rot + math.sin(t * 2.4 + i) * 2.2
        bob = math.sin(t * 3 + i * 0.7) * 4
        if TSTY == "stamp":
            a2 = t - 0.02 - i * 0.07
            if a2 < 0: continue
            q = eo(a2 / 0.22); sc_ = lerp(2.3, 1.0, q) + (0.06 * math.sin(a2 * 30) * math.exp(-a2 * 8) if q >= 1 else 0)
            rr = rot * 1.4; bob = 0
        elif TSTY == "hang":
            rr = math.sin(t * 2.2 + i * 0.9) * (6 + 14 * math.exp(-t * 1.5)); bob = -(1 - back(max(a, 0) / 0.6)) * 300 if a < 0.6 else 0
            sc_ = 1.0
        im = sp.rotate(rr, resample=Image.BILINEAR, expand=True)
        if abs(sc_ - 1) > 0.01:
            im = im.resize((max(1, int(im.width * sc_)), max(1, int(im.height * sc_))), Image.BILINEAR)
        cx = x + sp.width / 2; cy = y + sp.height / 2 + bob
        if TSTY == "hang":
            ImageDraw.Draw(layer).line([(cx, y - 26), (cx + math.sin(math.radians(-rr)) * 20, cy - sp.height / 2 + 14)], fill=(60, 44, 40), width=2)
        layer.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    p = eo((t - 0.35) / 0.5)
    sx = lerp(-SUBT.width, (W - SUBT.width) / 2, p)
    im = SUBT.rotate(-2, resample=Image.BILINEAR, expand=True)
    layer.alpha_composite(im, (int(sx), int(TITLE_BOTTOM)))
    p2 = back((t - 0.7) / 0.45)
    if p2 > 0.02:
        im = STICK.rotate(10 + math.sin(t * 5) * 4, resample=Image.BILINEAR, expand=True)
        im = im.resize((max(1, int(im.width * p2)), max(1, int(im.height * p2))), Image.BILINEAR)
        layer.alpha_composite(im, (int(W - 60 - im.width / 2 - 70), int(190 - im.height / 2)))
    if alpha < 1:
        layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    fr = fr.convert("RGBA"); fr.alpha_composite(layer)
    return fr.convert("RGB")

def wrap(text, font, maxw):
    words = text.split(); lines = []; cur = []
    for w_ in words:
        test = " ".join(cur + [w_])
        if font.getlength(test) <= maxw or not cur: cur.append(w_)
        else: lines.append(cur); cur = [w_]
    if cur: lines.append(cur)
    return lines

CAP = {}
NOTE_COL = {"sticky": [(255, 236, 140), (255, 200, 210), (190, 236, 200), (190, 220, 255)], "postcard": [WHITE], "bubble": [WHITE], "strip": [WHITE]}
def caption_assets(f):
    key = f["n"]
    if key in CAP: return CAP[key]
    fsz = {"patrick": 38, "marker": 30}.get(ST.get("bfont"), 33)
    font = F(BF, fsz)
    style = CAPS
    padx = 60 if style in ("sticky", "postcard") else 60
    lines = wrap(f["text"], font, W - 70 - padx)
    lh = int(fsz * 1.4); top = 70 if style in ("sticky", "postcard") else 20
    h = len(lines) * lh + top + 34; w = W - 50
    col = NOTE_COL[style][key % len(NOTE_COL[style])]
    m = Image.new("L", (w, h + (40 if style == "bubble" else 0)), 0); d = ImageDraw.Draw(m)
    if style == "strip":
        d.polygon(torn([(0, 4), (w, 0), (w - 3, h), (3, h - 3)], amp=3, step=6, seed=key * 13), fill=255)
    elif style == "sticky":
        d.polygon(torn([(0, 0), (w, 6), (w - 6, h), (4, h - 2)], amp=1.2, step=8, seed=key), fill=255)
    elif style == "postcard":
        d.rectangle([0, 0, w, h], fill=255)
    else:
        d.rounded_rectangle([0, 0, w, h], radius=46, fill=255)
        tx = w * (0.3 if key % 2 else 0.7); d.polygon([(tx - 26, h - 6), (tx + 26, h - 6), (tx + (-40 if key % 2 else 40), h + 38)], fill=255)
    box = cutout(m, col, seed=key, salpha=140, sh=(6, 10), blur=7)
    bd = ImageDraw.Draw(box)
    if style == "strip":
        for tx, ang in ((40, -12), (w - 60, 14)):
            tm = Image.new("L", (70, 26), 0); ImageDraw.Draw(tm).polygon(torn([(0, 0), (70, 0), (70, 26), (0, 26)], amp=2, step=4, seed=tx), fill=200)
            tp = cutout(tm, lt(ACC, 0.35), salpha=40).rotate(ang, expand=True, resample=Image.BILINEAR)
            box.alpha_composite(tp, (tx, 0))
    elif style == "sticky":
        bd.ellipse([PAD + w / 2 - 15, PAD + 8, PAD + w / 2 + 15, PAD + 38], fill=(220, 50, 50)); bd.ellipse([PAD + w / 2 - 6, PAD + 14, PAD + w / 2 + 2, PAD + 22], fill=(255, 160, 160))
        for yy in range(PAD + top + lh - 6, PAD + h - 20, lh):
            bd.line([(PAD + 24, yy), (PAD + w - 24, yy)], fill=dk(col, 0.12), width=2)
    elif style == "postcard":
        for i in range(0, 2 * (w + h), 34):
            c_ = (220, 60, 60) if (i // 34) % 2 == 0 else (40, 90, 190)
            for (x0, y0, x1, y1) in ((PAD + i, PAD, PAD + i + 18, PAD + 10), (PAD + i, PAD + h - 10, PAD + i + 18, PAD + h)):
                if i < w: bd.polygon([(x0, y0), (x1, y0), (x1 - 6, y1), (x0 - 6, y1)], fill=c_)
        sx, sy = PAD + w - 100, PAD + 20
        bd.rectangle([sx, sy, sx + 74, sy + 44], fill=lt(ACC, 0.2), outline=dk(ACC, 0.3), width=3)
        bd.text((sx + 10, sy + 6), "IDN", font=F(TF, 28), fill=dk(ACC, 0.5))
    words = []; y = PAD + top
    for ln in lines:
        x = PAD + (w - font.getlength(" ".join(ln))) / 2
        for w_ in ln:
            words.append((w_, x, y)); x += font.getlength(w_ + " ")
        y += lh
    lab = f.get("label", f"FAKTA {f['n']}")
    label = tape_sprite(lab, F(TF, 42), WHITE, (226, 62, 62) if f["n"] % 2 else INK, seed=key * 7)
    num = None
    if "label" not in f and NUMSTY == "big":
        num = letter_sprite(str(f["n"]), 150, ACC if key % 2 else lt(BG2, 0.1), key + 50)
    CAP[key] = (box, words, font, label, num, h)
    return CAP[key]

def draw_progress(layer, n, lt_, y=112):
    d = ImageDraw.Draw(layer)
    cx0 = 52
    for i in range(5):
        x = cx0 + i * 34
        r = 10 if i + 1 != n else 10 + 4 * abs(math.sin(lt_ * 4))
        d.ellipse([x - r - 2, y - r - 2, x + r + 2, y + r + 2], fill=(30, 24, 30))
        d.ellipse([x - r, y - r, x + r, y + r], fill=ACC if i + 1 <= n else (250, 246, 236))

def draw_caption(fr, f, lt_, dur):
    box, words, font, label, num, bh = caption_assets(f)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ys = 160
    p = back((lt_ - 0.15) / 0.5)
    if p > 0.02:
        bx, by = 25 - PAD, ys - PAD; im = box
        if CAPS == "strip": by -= (1 - p) * 420
        elif CAPS == "sticky":
            by -= (1 - p) * 500; ang = -3 + (1 - p) * 25 + math.sin(lt_ * 1.5) * 0.6
            im = box.rotate(ang, resample=Image.BILINEAR, expand=False)
        elif CAPS == "postcard": bx += (1 - p) * (W + 40)
        else:
            sc_ = max(0.05, p)
            if abs(sc_ - 1) > 0.01:
                im = box.resize((max(1, int(box.width * sc_)), max(1, int(box.height * sc_))), Image.BILINEAR)
                bx += (box.width - im.width) / 2; by += (box.height - im.height) / 2
        layer.alpha_composite(im, (int(bx), int(by)))
        if p > 0.6:
            d = ImageDraw.Draw(layer)
            n = len(words); span = max(0.6, dur * 0.42)
            ox_, oy_ = (25 - PAD + (bx - (25 - PAD)) if CAPS == "postcard" else 25 - PAD), (by if CAPS in ("strip", "sticky") else ys - PAD)
            for i, (w_, x, y) in enumerate(words):
                wt = (lt_ - 0.35) - i * span / n
                if wt < 0: break
                q = back(wt / 0.25); off = (1 - q) * 18
                col = INK if not any(ch.isdigit() for ch in w_) else (210, 50, 50)
                d.text((x + ox_, oy_ + y + off), w_, font=font, fill=col)
    pl = back((lt_ - 0.0) / 0.45)
    if pl > 0.02:
        im = label.rotate(-5 + math.sin(lt_ * 3) * 1.5, expand=True, resample=Image.BILINEAR)
        x = lerp(-im.width, 26, pl)
        layer.alpha_composite(im, (int(x), ys - im.height + 14))
    if num is not None:
        pn = back((lt_ - 0.25) / 0.5)
        if pn > 0.02:
            ang = (1 - pn) * 180 + 10 + math.sin(lt_ * 2.5) * 5
            im = num.rotate(ang, resample=Image.BILINEAR, expand=True)
            im = im.resize((max(1, int(im.width * pn)), max(1, int(im.height * pn))), Image.BILINEAR)
            layer.alpha_composite(im, (int(W - 40 - im.width * 0.75), int(ys + bh - im.height * 0.35)))
    if "label" not in f and lt_ > 0.4: draw_progress(layer, f["n"], lt_, ys + bh + 34)
    fr = fr.convert("RGBA"); fr.alpha_composite(layer)
    return fr.convert("RGB")

exec(open("/home/claude/gorontalo/kal_theme.py").read()); SCENES.update(KAL_SCENES)

def watermark():
    wm = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fw = F(POP, 20); tx = "@alahtoblegh"
    ImageDraw.Draw(wm).text(((W - fw.getlength(tx)) / 2, int(H * 0.90) - 12), tx, font=fw, fill=(255, 255, 255, 128))
    return wm
WM = watermark()

# ---------------- timeline ----------------
facts = spec["facts"]
segs = [("title", 0.0, facts[0]["start"], None)] + [(f["scene"], f["start"], f["end"], f) for f in facts]
segs[-1] = (segs[-1][0], segs[-1][1], DUR, segs[-1][3])
built = {}
def scene_for(i):
    if i not in built:
        kind = segs[i][0]
        args = (segs[i][3] or {}).get("args", {}) if segs[i][3] else {}
        sc_ = scene_title(1) if kind == "title" else SCENES.get(kind, scene_city)(100 + i * 17, **args)
        built[i] = (sc_[0], sc_[1], sc_[2], kind)
    return built[i]

TR = 0.45
def tear_mask(p, seed):
    y = lerp(H + 260, -260, eio(p)); tilt = [0, 180, -180, 120][(VAR + seed) % 4]
    pts = [(0, H + 400)] + [(x, y + tilt * (x / W - 0.5) + 18 * math.sin(x / 47 + seed) + random.Random(int(x) + seed).uniform(-7, 7)) for x in range(0, W + 1, 12)] + [(W, H + 400)]
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    edge = Image.new("L", (W, H), 0)
    ImageDraw.Draw(edge).line(pts[1:-1], fill=255, width=12)
    return m, edge

def transition(prev, nxt, p, idx):
    kind = TRANS[(idx + VAR) % len(TRANS)]
    if kind == "tear":
        m, edge = tear_mask(p, idx); prev.paste(nxt, (0, 0), m); prev.paste(Image.new("RGB", (W, H), WHITE), (0, 0), edge); return prev
    if kind == "iris":
        r = eio(p) * 620; cx, cy = W / 2, H * 0.45
        pts = [(cx + (r + 8 * math.sin(a * 9 + idx)) * math.cos(a), cy + (r + 8 * math.sin(a * 9 + idx)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)]
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
        e = Image.new("L", (W, H), 0); ImageDraw.Draw(e).line(pts + [pts[0]], fill=255, width=12)
        prev.paste(nxt, (0, 0), m); prev.paste(Image.new("RGB", (W, H), WHITE), (0, 0), e); return prev
    if kind == "slide":
        sgn = 1 if idx % 2 else -1; off = int(sgn * W * (1 - eo(p)))
        out = Image.new("RGB", (W, H), WHITE); out.paste(prev, (int(off - sgn * W), 0)); out.paste(nxt, (off, 0))
        ImageDraw.Draw(out).rectangle([off - 6 if sgn > 0 else off + W - 6, 0, (off + 6) if sgn > 0 else off + W + 6, H], fill=WHITE); return out
    if kind == "flip":
        out = Image.new("RGB", (W, H), lt(INK, 0.85))
        src, q = (prev, 1 - 2 * p) if p < 0.5 else (nxt, 2 * p - 1)
        q = max(0.02, eo(q)); w2 = max(2, int(W * q)); out.paste(src.resize((w2, H), Image.BILINEAR), ((W - w2) // 2, 0)); return out
    # zoom punch
    z = 1 + 0.5 * eo(p); w2, h2 = int(W * z), int(H * z)
    pz = prev.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
    return Image.blend(pz, nxt, eio(p))

def frame_at(t):
    idx = max(i for i, s in enumerate(segs) if s[1] <= t)
    kind, st, en, f = segs[idx]
    lt_ = t - st
    fr = frame_scene(scene_for(idx), lt_, en - st, idx)
    if idx > 0 and lt_ < TR:   # paper tear transition from previous scene
        pk, ps, pe, pf = segs[idx - 1]
        prev = frame_scene(scene_for(idx - 1), t - ps, pe - ps, idx - 1)
        fr = transition(prev, fr, lt_ / TR, idx)
    if idx == 0:
        fr = draw_title(fr, t, 1.0)
    elif f is not None:
        fr = draw_caption(fr, f, lt_ - (0.1 if lt_ < TR else 0), en - st)
    fr = kal_overlay(fr, t, idx); fr = draw_cta(fr, t)
    fr = fr.convert("RGBA"); fr.alpha_composite(WM)
    return fr.convert("RGB")

if __name__ == "__main__":
    if len(sys.argv) > 4 and sys.argv[4] == "--frames":
        for ts in sys.argv[5:]:
            frame_at(float(ts)).save(f"/tmp/pc_{ts}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", audio, "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
                           "-af", "apad", "-t", str(DUR), "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(N):
        ff.stdin.write(frame_at(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print("ok", out, N, "frames")
