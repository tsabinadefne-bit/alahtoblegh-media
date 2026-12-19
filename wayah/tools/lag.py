"""Bayangan cermin yang telat: siluet orang bergoyang/menoleh, bayangannya di cermin
mengikuti gerakan yang sama tapi terlambat `delay` detik."""
import numpy as np, cv2, subprocess, math

W, H, FPS = 1080, 1920, 30


def _mask_cc(m, seed):
    n, lab = cv2.connectedComponents(m.astype(np.uint8))
    v = lab[seed[1], seed[0]]
    return (lab == v) & (v > 0)


def prep(path, person_box, person_seed, glass_box, glass_seed, foot_y, dark=70, light=110):
    im = cv2.imread(path)
    s = max(W / im.shape[1], H / im.shape[0]) * 1.08
    im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    def box(b):
        return int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h)
    # orang
    x0, y0, x1, y1 = box(person_box)
    m = np.zeros((h, w), bool); m[y0:y1, x0:x1] = g[y0:y1, x0:x1] < dark
    pm = _mask_cc(m, (int(person_seed[0] * w), int(person_seed[1] * h)))
    pm[int(foot_y * h):] = False
    pm8 = pm.astype(np.uint8) * 255
    bg = cv2.inpaint(im, cv2.dilate(pm8, np.ones((27, 27), np.uint8)), 15, cv2.INPAINT_TELEA)
    # kaca cermin
    x0, y0, x1, y1 = box(glass_box)
    m = np.zeros((h, w), bool); m[y0:y1, x0:x1] = g[y0:y1, x0:x1] > light
    gm = _mask_cc(m, (int(glass_seed[0] * w), int(glass_seed[1] * h)))
    gm8 = cv2.morphologyEx(gm.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    ys, xs = np.where(pm)
    pb = (xs.min(), ys.min(), xs.max(), ys.max())
    ys, xs = np.where(gm8 > 0)
    gb = (xs.min(), ys.min(), xs.max(), ys.max())
    return dict(im=im, bg=bg, pm=pm8, gm=gm8, pb=pb, gb=gb, w=w, h=h)


def _pose(t, beats, amp):
    """sudut kepala/badan: tiap beat (waktu mulai) menoleh lalu kembali."""
    a = 0.0
    for b, sgn in beats:
        u = t - b
        if 0 <= u < 2.2:
            if u < 0.35: k = u / 0.35
            elif u < 1.6: k = 1.0
            else: k = 1 - (u - 1.6) / 0.6
            k = k * k * (3 - 2 * k)
            a += sgn * amp * k
    return a


def render(path, dur, out, person_box, person_seed, glass_box, glass_seed, foot_y,
           delay=0.5, amp=6.0, beats=None, person_k=1.0, zoom=(1.0, 1.12), focus=None, smile_end=False, seed=0, **kw):
    P = prep(path, person_box, person_seed, glass_box, glass_seed, foot_y)
    im, bg, pm, gm, (px0, py0, px1, py1), (gx0, gy0, gx1, gy1), w, h = (P[k] for k in ('im', 'bg', 'pm', 'gm', 'pb', 'gb', 'w', 'h'))
    if beats is None:
        beats = [(0.6, 1), (2.9, -1)] + [(b, s) for b, s in ((5.2, 1), (7.5, -1), (9.8, 1)) if b < dur - 1.5]
    pivot = (float((px0 + px1) / 2), float(py1))
    person = im.copy()
    # sprite bayangan: orang dicerminkan, diskalakan ke tinggi kaca
    sc = (gy1 - gy0) * 0.86 / max(1, (py1 - py0))
    pw, ph = px1 - px0, py1 - py0
    crop = pm[py0:py1, px0:px1]
    crop = cv2.resize(crop, (max(1, int(pw * sc)), max(1, int(ph * sc))), interpolation=cv2.INTER_AREA)[:, ::-1]
    rw, rh = crop.shape[1], crop.shape[0]
    rx = int((gx0 + gx1) / 2 - rw / 2); ry = int(gy1 - rh - (gy1 - gy0) * 0.02)
    refl_canvas = np.zeros((h, w), np.uint8)
    refl_canvas[max(0, ry):ry + rh, max(0, rx):rx + rw] = crop[max(0, -ry):, max(0, -rx):][:h - max(0, ry), :w - max(0, rx)]
    rpivot = (float((gx0 + gx1) / 2), float(ry + rh))
    glass = cv2.GaussianBlur(gm, (0, 0), 2).astype(np.float32) / 255
    fx, fy = focus if focus else (((px0 + gx1) / 2) / w, ((py0 + py1) / 2) / h)
    n = max(1, int(round(dur * FPS)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(seed); parts = rng.random((60, 4))
    for f in range(n):
        t = f / FPS; q = f / max(1, n - 1)
        a1 = _pose(t, beats, amp) * person_k; a2 = _pose(t - delay, beats, amp)
        fr = bg.copy()
        # bayangan di kaca (dicerminkan → sudut dibalik)
        M2 = cv2.getRotationMatrix2D(rpivot, a2, 1.0)
        rm = cv2.warpAffine(refl_canvas, M2, (w, h)).astype(np.float32) / 255 * glass * 0.82
        if smile_end and q > 0.6:
            rm *= 1.0
        fr = (fr.astype(np.float32) * (1 - rm[..., None]) + np.array([28, 26, 30], np.float32) * rm[..., None]).astype(np.uint8)
        # orang
        M1 = cv2.getRotationMatrix2D(pivot, -a1, 1.0)
        mm = cv2.warpAffine(pm, M1, (w, h), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        fr = (fr.astype(np.float32) * (1 - mm[..., None]) + np.array([10, 9, 8], np.float32) * mm[..., None]).astype(np.uint8)
        z = zoom[0] + (zoom[1] - zoom[0]) * (q * q * (3 - 2 * q))
        cw, ch = W / z, H / z
        cx = fx * w + 5 * math.sin(t * 1.3 + seed); cy = fy * h + 4 * math.sin(t * 1.1)
        x0 = min(max(cx - cw / 2, 0), w - cw); y0 = min(max(cy - ch / 2, 0), h - ch)
        M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
        o = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ov = np.zeros_like(o)
        for (ppx, ppy, sp, sz) in parts:
            x = int((ppx * W + 20 * math.sin(t * 0.7 + ppy * 9)) % W); y = int((ppy * H - t * (10 + sp * 20)) % H)
            cv2.circle(ov, (x, y), 1 + int(sz * 2.5), (150, 170, 190), -1, cv2.LINE_AA)
        o = cv2.add(o, (cv2.GaussianBlur(ov, (0, 0), 1.2) * 0.4).astype(np.uint8))
        p.stdin.write(o.tobytes())
    p.stdin.close(); p.wait()
