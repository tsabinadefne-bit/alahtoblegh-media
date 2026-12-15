"""Klip ayunan bergerak: gambar siluet + ayunan (tali + papan) yang benar-benar berayun.
Koordinat anchor/plank dalam proporsi gambar asli (0-1)."""
import numpy as np, cv2, subprocess, math

W, H, FPS = 1080, 1920, 30


def _inpaint(im, box):
    h, w = im.shape[:2]
    x0, y0, x1, y1 = [int(v) for v in (box[0] * w, box[1] * h, box[2] * w, box[3] * h)]
    m = np.zeros((h, w), np.uint8)
    reg = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    m[y0:y1, x0:x1] = (reg < 110).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    return cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA)


def render(path, dur, out, a1, a2, plank_y, amp=0.35, period=2.6, mode='steady', seed=0,
           erase=None, zoom=(1.0, 1.12), focus=None, mirror=False, color=(8, 6, 5)):
    rng = np.random.default_rng(seed)
    im = cv2.imread(path)
    if mirror: im = im[:, ::-1].copy(); a1, a2 = (1 - a2[0], a2[1]), (1 - a1[0], a1[1])
    if erase: im = _inpaint(im, erase)
    s = max(W / im.shape[1], H / im.shape[0]) * 1.08
    im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    P1 = np.array([a1[0] * w, a1[1] * h]); P2 = np.array([a2[0] * w, a2[1] * h])
    L = (plank_y - (a1[1] + a2[1]) / 2) * h
    thick = max(4, int(w * 0.006)); pl = max(10, int(w * 0.015))
    fx, fy = focus if focus else ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2 + (plank_y - a1[1]) / 2)
    n = max(1, int(round(dur * FPS)))
    parts = rng.random((70, 4))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS; q = f / max(1, n - 1)
        if mode == 'grow': A = amp * (0.15 + 0.85 * q)
        elif mode == 'stop':
            A = amp * (1.0 if q < 0.55 else max(0.0, 1 - (q - 0.55) / 0.12))
        elif mode == 'still': A = amp * 0.08
        else: A = amp
        th = A * math.sin(2 * math.pi * t / period)
        if mode == 'stop' and q >= 0.67: th = 0.0
        fr = im.copy()
        off = np.array([math.sin(th), math.cos(th)]) * L
        # papan sedikit memendek saat berayun (kesan 3D)
        Q1 = P1 + off; Q2 = P2 + off
        cv2.line(fr, tuple(P1.astype(int)), tuple(Q1.astype(int)), color, thick, cv2.LINE_AA)
        cv2.line(fr, tuple(P2.astype(int)), tuple(Q2.astype(int)), color, thick, cv2.LINE_AA)
        e = (Q2 - Q1) * 0.08
        cv2.line(fr, tuple((Q1 - e).astype(int)), tuple((Q2 + e).astype(int)), color, pl, cv2.LINE_AA)
        # kamera: dorong pelan + handheld
        z = zoom[0] + (zoom[1] - zoom[0]) * (q * q * (3 - 2 * q))
        cw, ch = W / z, H / z
        cx = fx * w + 6 * math.sin(t * 1.3 + seed) ; cy = fy * h + 5 * math.sin(t * 1.1)
        x0 = min(max(cx - cw / 2, 0), w - cw); y0 = min(max(cy - ch / 2, 0), h - ch)
        M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
        o = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # debu melayang
        ov = np.zeros_like(o)
        for (px, py, sp, sz) in parts:
            x = int((px * W + 20 * math.sin(t * 0.7 + py * 9)) % W); y = int((py * H - t * (12 + sp * 25)) % H)
            cv2.circle(ov, (x, y), 1 + int(sz * 2.5), (150, 170, 190), -1, cv2.LINE_AA)
        ov = cv2.GaussianBlur(ov, (0, 0), 1.2)
        o = cv2.add(o, (ov * 0.45).astype(np.uint8))
        p.stdin.write(o.tobytes())
    p.stdin.close(); p.wait()
