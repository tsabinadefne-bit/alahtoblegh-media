# Kalimantan theme pack — exec'd inside papercut2.py globals (needs its helpers)
KAL = ST.get("theme") == "kalimantan"
KV = int(ST.get("kvar", 0))                      # per-city variation index
DR = (196, 42, 40); DY = (242, 190, 44); DK = (30, 24, 26); DW = (246, 238, 222); DG = (40, 130, 92)
SAS_SETS = [[(118, 40, 120), (242, 190, 44), (40, 130, 92), (246, 238, 222)],
            [(30, 90, 160), (230, 80, 60), (250, 220, 120), (246, 238, 222)],
            [(160, 30, 50), (40, 40, 40), (242, 190, 44), (246, 238, 222)],
            [(20, 110, 100), (240, 140, 40), (120, 40, 120), (250, 240, 220)],
            [(90, 50, 30), (220, 170, 60), (180, 40, 40), (246, 238, 222)],
            [(60, 30, 110), (90, 200, 160), (250, 120, 150), (250, 245, 230)]]
SAS = SAS_SETS[KV % len(SAS_SETS)]

def spiral_pts(cx, cy, r0, turns=1.6, sgn=1, n=40, a0=0.0):
    pts = []
    for k in range(n + 1):
        t = k / n; a = a0 + sgn * t * turns * 2 * math.pi; r = r0 * (1 - 0.85 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def dayak_vine(d, x0, y0, length, horiz=True, amp=10, hook=14, width=5, fill=255):
    """flowing vine with alternating curled hooks (aso/kalung motif)"""
    step = 46
    n = int(length / step) + 1
    stem = []
    for k in range(int(length) // 4 + 1):
        s = k * 4; v = amp * math.sin(s / step * math.pi)
        stem.append((x0 + s, y0 + v) if horiz else (x0 + v, y0 + s))
    d.line(stem, fill=fill, width=width)
    for k in range(n):
        s = k * step + step / 2; sg = 1 if k % 2 else -1
        if horiz: cx, cy = x0 + s, y0 + sg * (amp + hook * 0.6)
        else: cx, cy = x0 + sg * (amp + hook * 0.6), y0 + s
        d.line(spiral_pts(cx, cy, hook, 1.4, sg, a0=(math.pi / 2 if horiz else 0) * -sg), fill=fill, width=max(2, width - 1))

# ---- side borders (Dayak ornament) ----
def make_side_border(flip=False):
    w = 26; m = Image.new("L", (w, H), 0); d = ImageDraw.Draw(m); d.rectangle([0, 0, w, H], fill=255)
    base = cutout(m, DK, salpha=90, sh=(3, 0), blur=4, seed=7)
    orn = Image.new("L", (w + 2 * PAD, H + 2 * PAD), 0); od = ImageDraw.Draw(orn)
    dayak_vine(od, PAD + w / 2, PAD - 10, H + 20, horiz=False, amp=4, hook=7, width=3)
    col = [DY, DW, (240, 120, 60)][KV % 3]
    layer = Image.new("RGBA", orn.size, col + (0,)); layer.putalpha(orn)
    base.alpha_composite(layer)
    bd = ImageDraw.Draw(base)
    for y in range(PAD + 40, PAD + H, 92):
        cx = PAD + w / 2
        bd.polygon([(cx, y - 7), (cx + 6, y), (cx, y + 7), (cx - 6, y)], fill=DR)
    return base.transpose(Image.FLIP_LEFT_RIGHT) if flip else base

# ---- bottom sasirangan band ----
def make_sasirangan(w, h, seed=0, var=None):
    var = KV if var is None else var
    c0, c1, c2, c3 = SAS
    img = paper(w, h, c0, 8).convert("RGBA"); d = ImageDraw.Draw(img)
    kind = var % 4
    if kind == 0:      # gigi haruan zigzag rows
        for row, col in ((h * 0.22, c1), (h * 0.55, c2), (h * 0.85, c1)):
            pts = [(x, row + (8 if (x // 14) % 2 else -8)) for x in range(-14, w + 28, 14)]
            d.line(pts, fill=col, width=5)
    elif kind == 1:    # kulat kurikit diamonds
        for x in range(0, w + 40, 40):
            for row, col in ((h * 0.35, c1), (h * 0.75, c2)):
                d.polygon([(x, row - 12), (x + 12, row), (x, row + 12), (x - 12, row)], fill=col)
                d.ellipse([x - 3, row - 3, x + 3, row + 3], fill=c3)
    elif kind == 2:    # ombak sinapur karang waves
        for row, col in ((h * 0.3, c1), (h * 0.62, c3), (h * 0.9, c2)):
            pts = [(x, row + 7 * math.sin(x / 11)) for x in range(0, w + 1, 3)]
            d.line(pts, fill=col, width=4)
    else:              # bintang / flower dots grid
        for x in range(10, w + 30, 34):
            for j, row in enumerate((h * 0.3, h * 0.72)):
                xx = x + (17 if j else 0); col = c1 if (x // 34 + j) % 2 else c2
                for a in range(6):
                    ang = a * math.pi / 3
                    d.ellipse([xx + 8 * math.cos(ang) - 4, row + 8 * math.sin(ang) - 4, xx + 8 * math.cos(ang) + 4, row + 8 * math.sin(ang) + 4], fill=col)
                d.ellipse([xx - 3, row - 3, xx + 3, row + 3], fill=c3)
    tie = img.filter(ImageFilter.GaussianBlur(1.3))      # tie-dye softness
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(torn([(0, 6), (w, 0), (w, h + 10), (0, h + 10)], amp=3, step=6, seed=seed), fill=255)
    sp = cutout(m, c0, seed=seed, salpha=120, sh=(0, -5))
    tl = Image.new("RGBA", sp.size, (0, 0, 0, 0)); tl.paste(tie, (PAD, PAD)); tl.putalpha(Image.eval(sp.split()[3], lambda v: 255 if v > 200 else 0))
    sp.alpha_composite(tl)
    return sp

# ---- hornbill (enggang) ----
def hornbill_sprite(s=1.0, seed=0):
    S = (int(260 * s), int(150 * s))
    def bodyf(d):
        d.ellipse([60 * s, 50 * s, 170 * s, 100 * s], fill=255)                  # body
        d.ellipse([150 * s, 40 * s, 190 * s, 80 * s], fill=255)                  # head
        d.polygon([(10 * s, 60 * s), (70 * s, 62 * s), (70 * s, 88 * s), (8 * s, 100 * s)], fill=255)   # tail
        d.polygon([(80 * s, 60 * s), (150 * s, 55 * s), (120 * s, 0)], fill=255)  # wing up
    body = simple_sprite(S, bodyf, DK, seed=seed)
    tail = simple_sprite(S, lambda d: d.polygon([(8 * s, 70 * s), (52 * s, 70 * s), (52 * s, 86 * s), (6 * s, 94 * s)], fill=255), DW, seed=seed + 1, salpha=0)
    body.alpha_composite(tail)
    beak = simple_sprite(S, lambda d: d.polygon([(184 * s, 52 * s), (255 * s, 72 * s), (186 * s, 74 * s)], fill=255), (250, 200, 60), seed=seed + 2, salpha=40)
    casque = simple_sprite(S, lambda d: d.polygon([(178 * s, 44 * s), (232 * s, 50 * s), (190 * s, 30 * s)], fill=255), (226, 70, 40), seed=seed + 3, salpha=0)
    body.alpha_composite(beak); body.alpha_composite(casque)
    ImageDraw.Draw(body).ellipse([PAD + 168 * s, PAD + 50 * s, PAD + 176 * s, PAD + 58 * s], fill=DW)
    return body

# ---- Dayak shield (kelembit/talawang) ----
def shield_sprite(w=170, h=380, seed=0, text=None):
    def f(d): d.polygon([(w / 2, 0), (w, h * 0.12), (w, h * 0.88), (w / 2, h), (0, h * 0.88), (0, h * 0.12)], fill=255)
    sh = simple_sprite((w, h), f, DW, seed=seed)
    d = ImageDraw.Draw(sh); ox, oy = PAD, PAD
    d.polygon([(ox + w / 2, oy + 8), (ox + w - 8, oy + h * 0.13), (ox + w - 8, oy + h * 0.87), (ox + w / 2, oy + h - 8), (ox + 8, oy + h * 0.87), (ox + 8, oy + h * 0.13)], outline=DK, width=5)
    cx = ox + w / 2
    for sg in (-1, 1):                                       # guardian face: spiral eyes
        d.line(spiral_pts(cx + sg * w * 0.2, oy + h * 0.36, w * 0.17, 1.8, sg), fill=DR, width=6)
        d.line(spiral_pts(cx + sg * w * 0.22, oy + h * 0.68, w * 0.15, 1.5, -sg), fill=DK, width=5)
    d.polygon([(cx, oy + h * 0.45), (cx + 14, oy + h * 0.55), (cx, oy + h * 0.6), (cx - 14, oy + h * 0.55)], fill=DY)
    d.line([(cx, oy + 20), (cx, oy + h * 0.25)], fill=DK, width=4); d.line([(cx, oy + h * 0.75), (cx, oy + h - 20)], fill=DK, width=4)
    return sh

def feather_crown(s=1.0, seed=0):
    S = (int(110 * s), int(130 * s))
    def f(d):
        for k, ang in enumerate((-35, -15, 0, 15, 35)):
            a = math.radians(ang); bx, by = 55 * s + k * 0, 120 * s
            tx, ty = bx + math.sin(a) * 110 * s, by - math.cos(a) * 110 * s
            d.polygon([(bx - 5 * s, by), (tx - 7 * s, ty + 10 * s), (tx, ty), (tx + 7 * s, ty + 10 * s), (bx + 5 * s, by)], fill=255)
    cr = simple_sprite(S, f, DW, seed=seed, salpha=60)
    d = ImageDraw.Draw(cr)
    for k, ang in enumerate((-35, -15, 0, 15, 35)):
        a = math.radians(ang); bx, by = PAD + 55 * s, PAD + 120 * s
        tx, ty = bx + math.sin(a) * 100 * s, by - math.cos(a) * 100 * s
        d.line([(tx, ty), (tx - math.sin(a) * 26 * s, ty + math.cos(a) * 26 * s)], fill=DK, width=max(3, int(8 * s)))
    d.rectangle([PAD + 20 * s, PAD + 110 * s, PAD + 90 * s, PAD + 126 * s], fill=DR)
    return cr

def forest_base(sps, seed, y=860, n=8):
    for k in range(n):
        im, p = tree(seed + 60 + k, -20 + k * 92, y + (k % 2) * 26, 1.0 + 0.35 * ((k * 7) % 3) / 2, dk((40, 120, 70), 0.15 + 0.12 * (k % 3)))
        sps.append(Sp(im, p, 0.8 + 0.05 * (k % 3), 0.15 + 0.04 * k, "sway", k))

# ---------------- Kalimantan scenes ----------------
def scene_betang(seed, text=None):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 420, 230, lt((40, 110, 70), 0.4), 3); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    hills_base(sps, seed, 900, (96, 150, 80))
    L = 560; S = (L, 330)
    def roof(d): d.polygon([(0, 120), (40, 30), (L - 40, 30), (L, 120)], fill=255)
    house = simple_sprite(S, lambda d: (d.rectangle([30, 118, L - 30, 230], fill=255), [d.rectangle([x, 228, x + 14, 330], fill=255) for x in range(46, L - 30, 58)]), (150, 92, 50), seed=seed)
    house.alpha_composite(simple_sprite(S, roof, (70, 52, 40), seed=seed + 1))
    hd = ImageDraw.Draw(house)
    for x in range(PAD + 50, PAD + L - 50, 48):
        hd.rectangle([x, PAD + 140, x + 24, PAD + 186], fill=(60, 36, 24))
    dayak_vine(hd, PAD + 34, PAD + 208, L - 70, horiz=True, amp=4, hook=7, width=3, fill=DY)
    for x0, sg in ((PAD + 12, -1), (PAD + L - 12, 1)):            # hornbill roof finials
        hd.polygon([(x0, PAD + 120), (x0 + sg * 26, PAD + 70), (x0 + sg * 6, PAD + 112)], fill=DR)
    sps.append(Sp(house, (50 - PAD, 920 - 330 - PAD), 0.85, 0.2, "rise"))
    lad = simple_sprite((60, 120), lambda d: [d.line([(10, 0), (10, 120)], fill=255, width=6), d.line([(50, 0), (50, 120)], fill=255, width=6)] + [d.line([(10, y), (50, y)], fill=255, width=5) for y in range(10, 120, 22)], (110, 70, 40), seed=seed + 5)
    sps.append(Sp(lad, (300 - PAD, 830 - PAD), 0.9, 0.4, "rise"))
    hb = hornbill_sprite(0.7, seed + 9); sps.append(Sp(hb, (0, 360), 0.4, 0.2, "fly", 0))
    if text: b = label_sp(text, 44, WHITE, DR, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 300), 0.6, 0.6, "pop"))
    return base_sky(), sps, "birds"

def scene_dayak(seed, text=None, n=2):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 900, (110, 150, 80))
    forest_base(sps, seed, 840, 6)
    for k in range(n):
        x = 170 + k * 260 if n > 1 else 300
        p_ = person(seed + k, 1.55, cloth=[DR, DK, (120, 40, 120)][(k + KV) % 3], hat="none")
        sps.append(Sp(p_, (x - 40, 960 - p_.height + 40), 0.95, 0.25 + 0.15 * k, "hop", k))
        cr = feather_crown(0.9, seed + 20 + k); sps.append(Sp(cr, (x - 22, 960 - p_.height - 40), 0.95, 0.35 + 0.15 * k, "hop", k))
        shd = shield_sprite(90, 200, seed + 30 + k); sps.append(Sp(shd, (x + 40, 960 - 260), 0.95, 0.45 + 0.15 * k, "hop", k))
    if text: b = label_sp(text, 44, WHITE, DR, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 520), 0.7, 0.7, "pop"))
    return base_sky(), sps, "confetti"

def scene_enggang(seed, text=None):
    sps = []; common_sky(sps, seed)
    im, p = mountains(seed, 470, 220, lt((40, 110, 70), 0.35), 4); sps.append(Sp(im, p, 0.25, 0.05, "rise"))
    hills_base(sps, seed, 900, (70, 130, 70)); forest_base(sps, seed, 880, 8)
    for k in range(2):
        hb = hornbill_sprite(1.2 - 0.4 * k, seed + k); sps.append(Sp(hb, (0, 420 + k * 150), 0.5 + 0.2 * k, 0.1, "fly", k * 2))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 760), 0.8, 0.6, "pop"))
    return base_sky(), sps, "birds"

def scene_klotok(seed, text=None):
    sps = []; common_sky(sps, seed, 520, 240)
    im, p = mountains(seed, 470, 160, lt((40, 110, 70), 0.45), 4); sps.append(Sp(im, p, 0.2, 0.05, "rise"))
    for i, c in enumerate([(120, 110, 70), (100, 92, 58), (84, 76, 50)]):          # brown river
        wi, wp = wave_band(seed + i, 700 + i * 120, c, amp=8 + 2 * i, period=100 + 20 * i)
        sps.append(Sp(wi, wp, 0.4 + 0.25 * i, 0.04 * i, "wave", (i % 2) * 2 - 1))
        if i == 0:
            for k in range(3):        # rumah lanting / stilt houses on bank
                hs = simple_sprite((150, 170), lambda d: (d.polygon([(0, 60), (75, 0), (150, 60)], fill=255), d.rectangle([12, 58, 138, 120], fill=255), [d.rectangle([x, 118, x + 10, 170], fill=255) for x in (20, 70, 120)]), [(170, 110, 60), (150, 60, 50), (120, 130, 150)][(k + KV) % 3], seed=seed + 10 + k)
                sps.insert(len(sps) - 1, Sp(hs, (30 + k * 210 - PAD, 560 - PAD), 0.35, 0.15 + 0.1 * k, "rise"))
        if i == 1:
            S = (300, 110)
            bt = simple_sprite(S, lambda d: (d.polygon([(0, 60), (300, 50), (270, 100), (30, 100)], fill=255), d.rectangle([90, 10, 230, 60], fill=255)), (40, 100, 150), seed=seed + 20)
            bd_ = ImageDraw.Draw(bt); bd_.rectangle([PAD + 90, PAD + 6, PAD + 230, PAD + 16], fill=DR)
            for x in range(PAD + 102, PAD + 220, 30): bd_.rectangle([x, PAD + 24, x + 18, PAD + 44], fill=(250, 230, 180))
            sps.append(Sp(bt, (0, 640), 0.7, 0.2, "drive", 0))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 440), 0.6, 0.6, "pop"))
    return base_sky(1), sps, None

def scene_orangutan(seed, text=None):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 920, (70, 130, 70)); forest_base(sps, seed, 900, 7)
    vine = simple_sprite((40, 420), lambda d: d.line([(20, 0), (14, 140), (24, 280), (18, 420)], fill=255, width=8), (90, 70, 40), seed=seed + 1, salpha=40)
    S = (200, 260); oc = (196, 96, 40)
    def ou(d):
        d.ellipse([50, 60, 150, 180], fill=255); d.ellipse([70, 20, 130, 80], fill=255)
        d.polygon([(60, 80), (20, 0), (34, 0), (80, 90)], fill=255); d.polygon([(140, 80), (180, 220), (166, 222), (120, 90)], fill=255)
        d.polygon([(70, 170), (60, 250), (80, 250), (95, 175)], fill=255); d.polygon([(130, 170), (140, 250), (120, 250), (105, 175)], fill=255)
    o = simple_sprite(S, ou, oc, seed=seed + 2)
    od = ImageDraw.Draw(o); od.ellipse([PAD + 82, PAD + 36, PAD + 118, PAD + 74], fill=(230, 170, 130))
    od.ellipse([PAD + 90, PAD + 46, PAD + 96, PAD + 52], fill=DK); od.ellipse([PAD + 104, PAD + 46, PAD + 110, PAD + 52], fill=DK)
    grp = Image.new("RGBA", (260, 700), (0, 0, 0, 0)); grp.alpha_composite(vine, (20, 0)); grp.alpha_composite(o, (10, 380))
    sps.append(Sp(grp, (230, 240), 0.8, 0.2, "swing", 0))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 900), 0.95, 0.6, "pop"))
    return base_sky(), sps, "birds"

def scene_sawit(seed, text=None):
    sps = []; common_sky(sps, seed)
    hills_base(sps, seed, 760, (120, 160, 80)); hills_base(sps, seed + 5, 900, (90, 140, 70))
    for row, (y, s, dp) in enumerate([(780, 0.7, 0.6), (920, 1.0, 0.9), (1060, 1.3, 1.05)]):
        for k in range(5 - row):
            im, p = palm(seed + row * 10 + k, 60 + k * (150 + 40 * row) + (row % 2) * 40, y, s)
            sps.append(Sp(im, p, dp, 0.15 + 0.08 * k + 0.1 * row, "sway", k))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 420), 0.5, 0.6, "pop"))
    return base_sky(), sps, None

def scene_perisai(seed, text=None):
    sps = []; bg = sky_bg(lt(SAS[0], 0.25), lt(DY, 0.4))
    band = make_sasirangan(CW, 200, seed); sps.append(Sp(band, (-PAD, 920), 1.0, 0.0, "rise"))
    for k, x in enumerate((70, 440)):
        sh = shield_sprite(150, 340, seed + k); sps.append(Sp(sh, (x, 480), 0.8, 0.15 + 0.12 * k, "drop"))
    hb = hornbill_sprite(0.8, seed + 7); sps.append(Sp(hb, (0, 330), 0.5, 0.0, "fly", 1))
    if text: b = label_sp(text, 52, WHITE, DR, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 620), 0.85, 0.5, "stamp"))
    return bg, sps, "confetti"

def scene_sasirangan(seed, text=None):
    sps = []; common_sky(sps, seed); hills_base(sps, seed, 940, (110, 160, 90))
    rope = simple_sprite((CW, 30), lambda d: d.line([(0, 6), (CW / 2, 24), (CW, 6)], fill=255, width=4), (90, 60, 40), seed=seed, salpha=30)
    sps.append(Sp(rope, (-PAD, 470), 0.7, 0.0, "static"))
    for k in range(3):
        cl = make_sasirangan(170, 300, seed + k, var=KV + k)
        sps.append(Sp(cl, (40 + k * 200, 480 + (k % 2) * 10), 0.7, 0.15 + 0.15 * k, "swing", k))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 3); sps.append(Sp(b, (330 - b.width // 2, 860), 0.9, 0.6, "pop"))
    return base_sky(), sps, None

def scene_rainforest(seed, text=None):
    sps = []; common_sky(sps, seed)
    for i, (y, c) in enumerate([(520, (90, 150, 100)), (640, (60, 120, 80)), (760, (40, 96, 64))]):
        for k in range(9):
            bl = blob_sprite([(k * 80 - 20, y + (k % 3) * 18, 70 + (k * 13) % 30)], c, seed=seed + i * 20 + k, salpha=60)
            sps.append(Sp(bl[0], bl[1], 0.3 + 0.3 * i, 0.05 + 0.03 * k + 0.1 * i, "pop"))
    riv = wave_band(seed, 940, (120, 110, 70), amp=8); sps.append(Sp(riv[0], riv[1], 1.0, 0.2, "rise"))
    hb = hornbill_sprite(0.8, seed + 3); sps.append(Sp(hb, (0, 400), 0.4, 0.3, "fly", 1))
    if text: b = label_sp(text, 44, WHITE, DK, seed=seed + 4); sps.append(Sp(b, (330 - b.width // 2, 860), 0.95, 0.6, "pop"))
    return base_sky(), sps, "birds"

KAL_SCENES = {"betang": scene_betang, "dayak": scene_dayak, "enggang": scene_enggang, "klotok": scene_klotok,
              "orangutan": scene_orangutan, "sawit": scene_sawit, "perisai": scene_perisai, "sasirangan": scene_sasirangan,
              "rainforest": scene_rainforest}

# ---------------- overlays ----------------
if KAL:
    BORDER_L = make_side_border(False); BORDER_R = make_side_border(True)
    BAND = make_sasirangan(W + 40, 56, seed=KV)
    HB_T = hornbill_sprite(0.8, 3)
    SHIELD_T = shield_sprite(70, 160, 5)

def kal_overlay(fr, t, idx):
    if not KAL: return fr
    fr = fr.convert("RGBA")
    p = eo(t / 0.6)
    fr.alpha_composite(BORDER_L, (int(-PAD - (1 - p) * 40), -PAD))
    fr.alpha_composite(BORDER_R, (int(W - 26 - PAD + (1 - p) * 40), -PAD))
    fr.alpha_composite(BAND, (-20 - PAD, int(H - 50 - PAD + (1 - p) * 80)))
    if idx == 0:      # title: hornbill sweeping + shields
        x = int(-260 + (t / 1.8) * (W + 300)); y = int(560 + math.sin(t * 3) * 14)
        fr.alpha_composite(HB_T, (x, y))
        q = back((t - 0.4) / 0.5)
        if q > 0.05:
            for sx, ang in ((40, -8), (W - 120, 8)):
                im = SHIELD_T.rotate(ang + math.sin(t * 3) * 3, expand=True, resample=Image.BILINEAR)
                im = im.resize((max(1, int(im.width * q)), max(1, int(im.height * q))), Image.BILINEAR)
                fr.alpha_composite(im, (sx, 700))
    return fr.convert("RGB")

# ---------------- follow CTA ----------------
CTA_T = spec.get("cta_times", [])
def make_cta():
    f1 = F(TF, 40)
    tag = tape_sprite("FOLLOW", f1, WHITE, (230, 40, 70), seed=31)
    sub = tape_sprite("@alahtoblegh", F(POP, 26), INK, (250, 246, 236), seed=32)
    plus = blob_sprite([(0, 0, 30)], (230, 40, 70), seed=33)[0]
    pd = ImageDraw.Draw(plus); c = plus.width // 2
    pd.rectangle([c - 16, c - 4, c + 16, c + 4], fill=WHITE); pd.rectangle([c - 4, c - 16, c + 4, c + 16], fill=WHITE)
    w = max(tag.width, sub.width) + plus.width + 10; h = tag.height + sub.height
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(plus, (0, (h - plus.height) // 2)); im.alpha_composite(tag, (plus.width - 6, 0)); im.alpha_composite(sub, (plus.width + 4, tag.height - 14))
    return im
CTA_IMG = make_cta() if CTA_T else None

def draw_cta(fr, t):
    if not CTA_IMG: return fr
    for (a, b) in CTA_T:
        if a <= t <= b:
            lt_ = t - a; p = back(lt_ / 0.4); out = clamp((b - t) / 0.3)
            sc_ = max(0.05, p * out) * (1 + 0.05 * math.sin(lt_ * 9))
            im = CTA_IMG.resize((max(1, int(CTA_IMG.width * sc_)), max(1, int(CTA_IMG.height * sc_))), Image.BILINEAR)
            im = im.rotate(-4 + math.sin(lt_ * 4) * 3, expand=True, resample=Image.BILINEAR)
            fr = fr.convert("RGBA"); fr.alpha_composite(im, (int(W / 2 - im.width / 2), int(H * 0.72 - im.height / 2)))
            return fr.convert("RGB")
    return fr
