"""Mesin motion graphic Wayah Sendakala: gambar siluet diam -> klip bergerak.
Lapisan depan (siluet hitam) dan belakang bergerak beda kecepatan (parallax),
kamera zoom/geser terus, kabut, debu, cahaya berkedip, siluet bisa bergoyang."""
import numpy as np, cv2, subprocess, math

W, H, FPS = 1080, 1920, 30
_fog = None

def _fogtex(rng):
    global _fog
    if _fog is None:
        t = cv2.GaussianBlur(rng.random((80, 50)).astype(np.float32), (0, 0), 3)
        t = (t - t.min()) / (t.max() - t.min())
        _fog = cv2.resize(t, (W * 2, H), interpolation=cv2.INTER_CUBIC)
    return _fog

def _layers(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    hard = (g < 40).astype(np.uint8)
    fg = cv2.GaussianBlur(hard.astype(np.float32), (0, 0), 1.5)[..., None]
    small = cv2.resize(im, (im.shape[1] // 3, im.shape[0] // 3))
    sm = cv2.resize(cv2.dilate((g < 90).astype(np.uint8), np.ones((15, 15), np.uint8)), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST) * 255
    bgs = cv2.inpaint(small, sm, 7, cv2.INPAINT_TELEA)
    bg = cv2.resize(bgs, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC)
    bg = cv2.GaussianBlur(bg, (0, 0), 2)
    # bagian bawah gambar tetap gelap (untuk subtitle)
    return bg.astype(np.float32), im.astype(np.float32), fg

def _affine(sx, tx, ty, w, h):
    # skala sx terhadap pusat frame, lalu geser
    return np.float32([[sx, 0, (W - w * sx) / 2 + tx], [0, sx, (H - h * sx) / 2 + ty]])

def render_clip(path, dur, out, seed=0, mirror=False, night=None, sway=None, fog=None, glow=None):
    rng = np.random.default_rng(seed)
    im = cv2.imread(path)
    if mirror: im = im[:, ::-1].copy()
    # isi frame 9:16 penuh, sedikit lebih besar untuk ruang gerak
    s = max(W / im.shape[1], H / im.shape[0]) * 1.12
    im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    bg, full, fgm = _layers(im)
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[: int(h * 0.65)].mean()
    if night is None: night = lum < 70
    if sway is None: sway = rng.random() < 0.35
    if fog is None: fog = 0.10 + 0.12 * rng.random()
    if glow is None and night and rng.random() < 0.6:
        glow = (int(W * (0.25 + 0.5 * rng.random())), int(H * (0.2 + 0.35 * rng.random())))
    zin = rng.random() < 0.6
    z0, z1 = (1.0, 1.07) if zin else (1.07, 1.0)
    ang = rng.random() * 2 * math.pi
    pan = 35 + 30 * rng.random()
    dx, dy = math.cos(ang) * pan, math.sin(ang) * pan * 0.6
    ftex = _fogtex(rng)
    ndust = 90 if night else 60
    dust = rng.random((ndust, 4))
    n = max(1, int(round(dur * FPS)))
    vig = None
    Y, X = np.ogrid[:H, :W]
    vg = (1 - 0.55 * (((X - W / 2) / (W / 2)) ** 2 + ((Y - H * 0.45) / (H * 0.7)) ** 2)).clip(0.35, 1).astype(np.float32)[..., None]
    gl = None
    if glow:
        gl = np.exp(-((X - glow[0]) ** 2 + (Y - glow[1]) ** 2) / (2 * 260.0 ** 2)).astype(np.float32)[..., None]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    yy = np.arange(h, dtype=np.float32)
    for f in range(n):
        t = f / FPS; q = f / max(1, n - 1)
        e = q * q * (3 - 2 * q)  # ease
        z = z0 + (z1 - z0) * e
        # latar bergerak lebih lambat dari siluet depan (parallax)
        Mb = _affine(z * 0.985, dx * e * 0.45, dy * e * 0.45, w, h)
        Mf = _affine(z, dx * e, dy * e, w, h)
        b = cv2.warpAffine(bg, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if sway:
            off = (5.0 * np.sin(t * 1.4 + yy / 160) * (1 - yy / h)).astype(np.float32)
            mx = np.tile(np.arange(w, dtype=np.float32), (h, 1)) + off[:, None]
            my = np.repeat(yy[:, None], w, axis=1)
            F = cv2.remap(full, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            M = cv2.remap(fgm[..., 0], mx, my, cv2.INTER_LINEAR)
        else:
            F, M = full, fgm[..., 0]
        fr = cv2.warpAffine(F, Mf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mk = cv2.warpAffine(M, Mf, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        o = b * (1 - mk) + fr * mk
        if gl is not None:
            fl = 0.8 + 0.2 * math.sin(t * 8.3) * math.sin(t * 3.1 + 1.3)
            o = o * (1 + 0.28 * gl * fl) + np.float32([15, 60, 120]) * gl * (0.45 * fl)
        # kabut melayang
        sh = int(t * 32) % W
        fz = ftex[:, sh:sh + W][..., None]
        o = o * (1 - fog * fz) + np.float32([150, 150, 140]) * (fog * fz)
        o *= vg
        o = np.clip(o, 0, 255).astype(np.uint8)
        for d in dust:
            x = int((d[0] * W + t * 18 * (d[2] - .5)) % W); y = int((d[1] * H * 0.7 - t * 22 * d[3]) % (H * 0.7))
            cv2.circle(o, (x, y), 1 + int(d[2] * 2), (190, 205, 225), -1, cv2.LINE_AA)
        p.stdin.write(o.tobytes())
    p.stdin.close(); p.wait()
    return out


def render_clip2(path, dur, out, seed=0, mirror=False, night=None, sway=None, fog=None, glow=None, tense=False, warm=None):
    """Versi lebih hidup: kamera lebih aktif + handheld, potong ke close-up di tengah adegan,
    parallax kuat, siluet bernapas/bergoyang ala wayang, partikel lebih banyak, kilat di adegan tegang."""
    rng = np.random.default_rng(seed)
    im = cv2.imread(path)
    if mirror: im = im[:, ::-1].copy()
    s = max(W / im.shape[1], H / im.shape[0]) * 1.2
    im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    bg, full, fgm = _layers(im)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    lum = g[: int(h * 0.65)].mean()
    if night is None: night = lum < 70
    if warm is None:
        b_, g_, r_ = [im[: int(h*0.65), :, c].mean() for c in range(3)]
        warm = r_ > b_ * 1.15
    # pusat massa siluet (target close-up), hanya di 65% atas
    m = fgm[: int(h * 0.62), :, 0]
    ys, xs = np.nonzero(m > 0.5)
    if len(xs) > 500:
        cx, cy = float(np.median(xs)), float(np.median(ys))
    else:
        cx, cy = w / 2, h * 0.35
    figure_area = (m > 0.5).mean()
    if sway is None: sway = 0.03 < figure_area < 0.45
    if fog is None: fog = 0.10 + 0.10 * rng.random()
    if glow is None and night:
        glow = (int(W * (0.3 + 0.4 * rng.random())), int(H * (0.18 + 0.3 * rng.random())))
    n = max(1, int(round(dur * FPS)))
    split = n // 2 if dur > 4.2 else None
    ang = rng.random() * 2 * math.pi
    pan = 60 + 50 * rng.random()
    dx, dy = math.cos(ang) * pan, math.sin(ang) * pan * 0.5
    zin = rng.random() < 0.65
    Y, X = np.ogrid[:H, :W]
    vg = (1 - 0.6 * (((X - W / 2) / (W / 2)) ** 2 + ((Y - H * 0.42) / (H * 0.68)) ** 2)).clip(0.3, 1).astype(np.float32)[..., None]
    gl = np.exp(-((X - glow[0]) ** 2 + (Y - glow[1]) ** 2) / (2 * 300.0 ** 2)).astype(np.float32)[..., None] if glow else None
    ftex = _fogtex(rng)
    npart = 140
    P = rng.random((npart, 5))
    col = (60, 140, 255) if warm else (200, 210, 225)
    # flash kilat untuk adegan tegang
    flashes = sorted(rng.uniform(0.3, max(0.4, dur - 0.3), 2)) if tense else []
    yy = np.arange(h, dtype=np.float32)
    gx = np.tile(np.arange(w, dtype=np.float32), (h, 1)); gy = np.repeat(yy[:, None], w, axis=1)
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        if split is None or f < split:
            a, b_ = 0, (split if split else n)
            q = (f - a) / max(1, b_ - a - 1); e = q * q * (3 - 2 * q)
            z = (1.0 + 0.13 * e) if zin else (1.13 - 0.13 * e)
            tx, ty = dx * e, dy * e
        else:
            # close-up: kamera mendekat ke siluet utama, terus pelan maju
            q = (f - split) / max(1, n - split - 1); e = q * q * (3 - 2 * q)
            z = 1.38 + 0.10 * e
            tx = (w / 2 - cx) * z * 0.85 - dx * 0.4 * e
            ty = (h * 0.40 - cy) * z * 0.85
        # handheld halus
        tx += 4 * math.sin(t * 1.7 + seed) + 2 * math.sin(t * 3.9)
        ty += 3 * math.sin(t * 1.3 + 2 * seed) + 2 * math.sin(t * 4.3)
        # batas agar tak keluar gambar
        mxx = max(0, (w * z - W) / 2); myy = max(0, (h * z - H) / 2)
        tx = max(-mxx, min(mxx, tx)); ty = max(-myy, min(myy, ty))
        cu = split is not None and f >= split
        Mb = _affine(z * (0.995 if cu else 0.98), tx * (0.85 if cu else 0.6), ty * (0.85 if cu else 0.6), w, h)
        Mf = _affine(z, tx, ty, w, h)
        b = cv2.warpAffine(bg, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if sway:
            k = (1 - yy / h)
            offx = (7.0 * np.sin(t * 1.6 + yy / 140) * k).astype(np.float32)
            br = 1 + 0.008 * math.sin(t * 2.2)  # napas
            mx = gx + offx[:, None]
            my = (gy - h * 0.62) / br + h * 0.62
            F = cv2.remap(full, mx, my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            M = cv2.remap(fgm[..., 0], mx, my.astype(np.float32), cv2.INTER_LINEAR)
        else:
            F, M = full, fgm[..., 0]
        fr = cv2.warpAffine(F, Mf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mk = cv2.warpAffine(M, Mf, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        o = b * (1 - mk) + fr * mk
        if gl is not None:
            fl = 0.75 + 0.25 * math.sin(t * 9.1) * math.sin(t * 3.3 + 1.1) + 0.08 * math.sin(t * 23)
            o = o * (1 + 0.35 * gl * fl) + np.float32([20, 70, 140]) * gl * (0.5 * fl)
        sh = int(t * 45) % W
        fz = ftex[:, sh:sh + W][..., None]
        o = o * (1 - fog * fz) + np.float32([150, 150, 140]) * (fog * fz)
        for ft in flashes:
            dtf = t - ft
            if 0 <= dtf < 0.35:
                kf = (1 - dtf / 0.35) * (1.0 if dtf < 0.06 or 0.12 < dtf < 0.18 else 0.4)
                o = o + 140 * kf
        o *= vg
        o = np.clip(o, 0, 255).astype(np.uint8)
        for p in P:
            x = int((p[0] * W + t * 25 * (p[2] - .5) + 8 * math.sin(t * 2 + p[4] * 6)) % W)
            y = int((p[1] * H * 0.72 - t * (15 + 35 * p[3])) % (H * 0.72))
            r = 1 + int(p[2] * 2.5)
            a = 0.4 + 0.6 * abs(math.sin(t * 3 + p[4] * 9))
            c = tuple(int(v * a) for v in col)
            cv2.circle(o, (x, y), r, c, -1, cv2.LINE_AA)
        pr.stdin.write(o.tobytes())
    pr.stdin.close(); pr.wait()
    return out
