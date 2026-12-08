#!/usr/bin/env python3
"""kal_audio.py narasi.mp3 out.m4a dur bounds_csv var
Synthesised Kalimantan bed: sape (Dayak lute) pentatonic plucks + low drone, gong hits at fact boundaries,
soft rainforest ambience (filtered noise + bird chirps). Mixed under the narration."""
import sys, subprocess, wave, numpy as np
narr, out, dur, bounds_csv, var = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], int(sys.argv[5])
SR = 44100; N = int(SR * (dur + 0.5))
rng = np.random.default_rng(100 + var)

def pluck(freq, length, decay=0.996, bright=0.6):
    p = max(2, int(SR / freq)); buf = rng.uniform(-1, 1, p) * bright + rng.uniform(-1, 1, p) * (1 - bright) * 0.3
    n = int(SR * length); outp = np.zeros(n)
    for i in range(n):
        outp[i] = buf[i % p]
        buf[i % p] = decay * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return outp * np.exp(-np.linspace(0, 3.0, n))

def gong(freq=98, length=3.0):
    t = np.arange(int(SR * length)) / SR
    s = sum(a * np.sin(2 * np.pi * freq * m * t + ph) * np.exp(-t * d) for a, m, d, ph in
            [(1, 1, 1.2, 0), (0.5, 2.01, 1.8, 0.3), (0.35, 2.76, 2.4, 1), (0.2, 4.1, 3.5, 2), (0.3, 1.006, 1.3, 0)])
    att = np.minimum(1, t / 0.008)
    return s * att / 2.2

base = [146.83, 164.81, 185.0, 220.0, 246.94]          # D pentatonic-ish (sape tuning feel)
keys = [1.0, 1.122, 0.891, 1.189, 0.944, 1.059]
k = keys[var % len(keys)]
scale = [f * k for f in base] + [f * 2 * k for f in base]
motifs = [[0, 2, 4, 5, 4, 2, 3, 1], [5, 4, 2, 4, 3, 1, 2, 0], [0, 4, 5, 7, 5, 4, 2, 4], [2, 3, 5, 4, 2, 1, 0, 1]]
mot = motifs[var % len(motifs)]
bpm = 96 + (var % 4) * 6; step = 60 / bpm / 2
bed = np.zeros(N)
cache = {}
t = 0.0; i = 0
while t < dur + 0.3:
    idx = mot[i % len(mot)] + (5 if (i // 16) % 2 and mot[i % len(mot)] < 5 else 0)
    f = scale[min(idx, len(scale) - 1)]
    if f not in cache: cache[f] = pluck(f, 1.1)
    s = cache[f]; a = int(t * SR); b = min(N, a + len(s))
    acc = 1.0 if i % 4 == 0 else 0.65
    bed[a:b] += s[:b - a] * acc
    if i % 8 == 0:                                      # drone string
        dfreq = scale[0] / 2
        if ("d", dfreq) not in cache: cache[("d", dfreq)] = pluck(dfreq, 2.4, decay=0.998, bright=0.3)
        ds = cache[("d", dfreq)]; b2 = min(N, a + len(ds)); bed[a:b2] += ds[:b2 - a] * 0.8
    t += step; i += 1
bed /= max(1e-6, np.abs(bed).max())

g = np.zeros(N); G = gong(92 + (var % 3) * 8)
for bt in [0.05] + [float(x) for x in bounds_csv.split(",") if x]:
    a = int(max(0, bt - 0.05) * SR); b = min(N, a + len(G)); g[a:b] += G[:b - a]

noise = rng.normal(0, 1, N); amb = np.convolve(noise, np.ones(80) / 80, mode="same")   # soft rustle
for _ in range(int(dur / 2.5)):                       # bird chirps
    a = int(rng.uniform(0, dur) * SR); L = int(SR * 0.18); tt = np.arange(L) / SR
    f0 = rng.uniform(2200, 3800); ch = np.sin(2 * np.pi * (f0 + 1800 * np.sin(tt * 40)) * tt) * np.hanning(L)
    b = min(N, a + L); amb[a:b] += ch[:b - a] * 0.25
amb /= max(1e-6, np.abs(amb).max())

mix = bed * 0.10 + g * 0.19 + amb * 0.035
fade = np.ones(N); fl = int(SR * 0.8); fade[-fl:] = np.linspace(1, 0, fl); mix *= fade
pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open("/tmp/kal_bed.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", narr, "-i", "/tmp/kal_bed.wav", "-filter_complex",
                "[0:a]aresample=44100,apad[n];[n][1:a]amix=inputs=2:duration=longest:normalize=0[m]", "-map", "[m]",
                "-t", str(dur), "-c:a", "aac", "-b:a", "128k", out], check=True)
print("bed ok", out)
