#!/usr/bin/env python3
"""make_video.py job.json  -> downloads narration (if url), builds spec-v2.json with auto fact timing, renders papercut mp4.
job: {slug, city, subtitle, script, audio_url?, scenes[6], facts[5 display texts], ending, title_scene, palette_idx}
"""
import json, sys, os, re, subprocess
job = json.load(open(sys.argv[1]))
base = "/home/claude/gorontalo"
d = os.path.join(base, job["slug"]); os.makedirs(d, exist_ok=True)
audio = os.path.join(d, "narasi-v2.mp3")
if job.get("audio_url") and not os.path.exists(audio):
    subprocess.run(["curl", "-sS", "-L", "-o", audio, job["audio_url"]], check=True)
dur_a = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio]).decode())
log = subprocess.run(["ffmpeg", "-hide_banner", "-i", audio, "-af", "silencedetect=noise=-32dB:d=0.2", "-f", "null", "-"], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", log)]
en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
sil = [((a + b) / 2, b - a) for a, b in zip(st, en)]

import align
bmap, _W = align.bounds(audio)
script = re.sub(r"\[[^\]]*\]", "", job["script"])
marks = [m.start() for m in re.finditer(r"Fakta (satu|dua|tiga|empat|lima)|[Yy]ang (pertama|kedua|ketiga|keempat|kelima)", script)]
m_end = script.find("Pernah ke"); marks.append(m_end if m_end > 0 else int(len(script) * 0.85))
L = len(script); bounds = []
for k, mk in enumerate(marks):
    if k in bmap: v = float(bmap[k]) - 0.12
    else:
        exp = mk / L * dur_a
        near = [s_ for s_ in sil if abs(s_[0] - exp) < 2.0]
        v = min(near, key=lambda s_: abs(s_[0] - exp))[0] if near else exp
    if bounds and v < bounds[-1] + 1.2: v = bounds[-1] + 1.2
    bounds.append(round(v, 2))
print("aligned", sorted(int(k) for k in bmap))
DUR = round(dur_a + 1.2, 2)

PALS = [
 {"bg1": "#1F4E3D", "bg2": "#6CB4A5", "card": "#F4E1C1", "ink": "#1D2B2A", "accent": "#F2B544"},
 {"bg1": "#0B4F6C", "bg2": "#3CC9B0", "card": "#FFE8D1", "ink": "#0B2A3A", "accent": "#FF9F1C"},
 {"bg1": "#3D2C5E", "bg2": "#F08A5D", "card": "#FDE2C2", "ink": "#2B1F3A", "accent": "#FFD166"},
 {"bg1": "#2D6A4F", "bg2": "#95D5B2", "card": "#FFF1D6", "ink": "#1B3A2B", "accent": "#F4A261"},
 {"bg1": "#5C1A33", "bg2": "#E9A178", "card": "#FFE9D6", "ink": "#2E0F1C", "accent": "#F2C14E"},
 {"bg1": "#1D3557", "bg2": "#A8DADC", "card": "#F1FAEE", "ink": "#1D3557", "accent": "#E63946"},
 {"bg1": "#6B4226", "bg2": "#E0B97E", "card": "#FFF4E0", "ink": "#3A2414", "accent": "#D9480F"},
 {"bg1": "#264653", "bg2": "#E9C46A", "card": "#FFF6DD", "ink": "#1E3640", "accent": "#E76F51"},
 {"bg1": "#4A1942", "bg2": "#C38D9E", "card": "#FBE7EE", "ink": "#2D0F28", "accent": "#41B3A3"},
 {"bg1": "#14532D", "bg2": "#FCD34D", "card": "#FEF9E7", "ink": "#14281D", "accent": "#EA580C"},
 {"bg1": "#312E81", "bg2": "#93C5FD", "card": "#EEF2FF", "ink": "#1E1B4B", "accent": "#FBBF24"},
 {"bg1": "#7C2D12", "bg2": "#FDBA74", "card": "#FFF7ED", "ink": "#431407", "accent": "#0EA5E9"},
]
pal = dict(job["palette"]) if job.get("palette") else dict(PALS[job.get("palette_idx", 0) % len(PALS)]); pal["sub"] = "#FFFFFF"
facts = []
texts = job["facts"] + [job["ending"]]
for i, tx in enumerate(texts):
    f = {"n": i + 1, "scene": job["scenes"][i], "args": (job.get("scene_args") or [{}] * 6)[i], "start": bounds[i], "end": bounds[i + 1] if i + 1 < len(bounds) else DUR, "text": tx}
    if i == 5: f["label"] = "AYO KOMENTAR"
    facts.append(f)
cta = []
if job.get("cta", True) and (job.get("style") or {}).get("theme") == "kalimantan":
    cta = [[round(bounds[2] + 1.0, 2), round(min(bounds[3] - 0.2, bounds[2] + 3.6), 2)], [round(bounds[5] + 0.8, 2), DUR]]
spec = {"cta_times": cta, "style": job.get("style", {}), "duration": DUR, "city": job["city"], "subtitle": job["subtitle"], "title_card_end": 1.8, "palette": pal,
        "title_scene": job.get("title_scene"), "facts": facts}
json.dump(spec, open(os.path.join(d, "spec-v6.json"), "w"), indent=1)
print("bounds", bounds, "dur", DUR)
outp = os.path.join(d, job["slug"] + "-v6.mp4")
render_audio = audio
if (job.get("style") or {}).get("theme") == "kalimantan":
    render_audio = os.path.join(d, "mix.m4a")
    subprocess.run(["python3", os.path.join(base, "kal_audio.py"), audio, render_audio, str(DUR), ",".join(str(b) for b in bounds[:6]), str(job["style"].get("kvar", 0))], check=True)
subprocess.run(["python3", os.path.join(base, "papercut2.py"), os.path.join(d, "spec-v6.json"), render_audio, outp], check=True)
sz = os.path.getsize(outp)
print("size", sz)
if sz > 3_700_000:
    tmp = outp + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", outp, "-c:v", "libx264", "-crf", "28", "-preset", "veryfast", "-c:a", "copy", tmp], check=True)
    os.replace(tmp, outp); print("recompressed", os.path.getsize(outp))
