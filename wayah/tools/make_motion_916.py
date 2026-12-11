import subprocess, json, os, sys, wave, numpy as np
sys.path.insert(0,'/home/claude/aset_build'); import motion
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from concurrent.futures import ThreadPoolExecutor
cfg = json.load(open(sys.argv[1]))
os.makedirs('seg', exist_ok=True)
SR, W, H, FPS = 44100, 1080, 1920, 30
FD = '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/'
PART = cfg['part']; NEXT = cfg['next']

def load(path, a=None, b=None):
    ss = f'-ss {a}' if a is not None else ''; to = f'-to {b}' if b is not None else ''
    p = subprocess.run(f'ffmpeg -v error {ss} {to} -i {path} -f s16le -ac 1 -ar {SR} -', shell=True, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768
def sl(path, a, b, peak):
    x = load(path, a, b); x *= peak / (abs(x).max() + 1e-9); f = int(SR*0.3); x[-f:] *= np.linspace(1, 0, f); return x

flicker = set(cfg.get('flicker', [])); shake = set(cfg.get('shake', []))
voice, sfx, durs = [], [], []
for sc in cfg['scenes']:
    k = sc['kind']
    if k == 'n': v = load('aud/narasi.mp3', *sc['a'])
    elif k == 'd': v = np.concatenate([np.zeros(int(SR*0.3)), load(sc['a'])])
    else: v = np.zeros(int(SR*sc.get('len', 2.5)))
    v = np.concatenate([v, np.zeros(int(SR*sc.get('pad', 0.5 if k != 'd' else 0.6)))])
    s = np.zeros_like(v)
    if 'sfx' in sc:
        p, a, b, peak, at = sc['sfx']
        x = sl(p, a, b, peak); st = int(SR*at)
        need = st + len(x)
        if need > len(v):
            v = np.concatenate([v, np.zeros(need-len(v))]); s = np.concatenate([s, np.zeros(need-len(s))])
        s[st:st+len(x)] += x
    voice.append(v); sfx.append(s); durs.append(len(v)/SR)
END = 3.5
voice.append(np.zeros(int(SR*END))); sfx.append(np.zeros(int(SR*END))); durs.append(END)
# title card audio
TT = 1.666667
tk = sl(cfg.get('title_sfx',['aud/sfxB.mp3',0.0,1.6])[0], cfg.get('title_sfx',['aud/sfxB.mp3',0.0,1.6])[1], cfg.get('title_sfx',['aud/sfxB.mp3',0.0,1.6])[2], 0.6); ta = np.zeros(int(SR*TT)); ta[int(SR*0.1):int(SR*0.1)+len(tk)] += tk[:len(ta)-int(SR*0.1)]
V = np.concatenate([np.zeros(len(ta))] + voice); S = np.concatenate([ta] + sfx)
T = len(V)/SR; t = np.arange(len(V))/SR
rng = np.random.default_rng(1)
b = np.cumsum(rng.standard_normal(len(V))); b -= np.convolve(b, np.ones(4410)/4410, 'same'); b /= abs(b).max()+1e-9
crick = np.sin(2*np.pi*4300*t) * (np.sin(2*np.pi*22*t) > 0.6) * (np.sin(2*np.pi*0.7*t) > 0.1)
drone = (np.sin(2*np.pi*55*t) + 0.6*np.sin(2*np.pi*82.4*t) + 0.3*np.sin(2*np.pi*110.3*t)) * (0.7 + 0.3*np.sin(2*np.pi*0.08*t))
amb = 0.05*b + 0.012*crick + 0.035*drone
# --- musik latar gamelan (looping, turun otomatis saat ada suara) + detak jantung di adegan tegang
bed = load('aud/gamelan.mp3'); xf = int(SR*1.5)
loop = bed.copy()
while len(loop) < len(V):
    r = np.linspace(0, 1, xf); loop[-xf:] = loop[-xf:]*(1-r) + bed[:xf]*r; loop = np.concatenate([loop, bed[xf:]])
loop = loop[:len(V)]; loop /= abs(loop).max()+1e-9
env = np.convolve(np.abs(V), np.ones(int(SR*0.4))/int(SR*0.4), 'same'); env /= env.max()+1e-9
duck = 1 - 0.65*np.clip(env*6, 0, 1)
S = S + 0.16*loop*duck
offs = np.cumsum([len(ta)/SR] + durs[:-1])
hb_t = np.arange(int(SR*0.5))/SR
beat = np.sin(2*np.pi*48*hb_t)*np.exp(-hb_t*18) 
beat = np.concatenate([beat[:int(SR*0.18)], 0.7*beat[:int(SR*0.32)]])
for k, sc in enumerate(cfg['scenes']):
    if sc['img'] in shake:
        t0 = offs[k]; tt = t0
        while tt < t0 + durs[k] - 0.6:
            i0 = int(tt*SR); S[i0:i0+len(beat)] += 0.55*beat[:len(S)-i0]; tt += 0.85
fade = np.minimum(1, np.minimum(t/1.5, (T-t)/2.0))
mix = V + S + amb*fade; mix /= max(1, abs(mix).max()/0.95)
with wave.open('mix.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())

def font(n, s): return ImageFont.truetype(FD+n, s)
hdr_f, txt_f, spk_f = font('CrimsonText-SemiBold.ttf', 34), font('CrimsonText-SemiBold.ttf', 50), font('CrimsonText-Bold.ttf', 32)
sp = lambda s: '  '.join(s)
def grad_layer(y0, y1, a):
    g = Image.new('L', (1, H))
    for y in range(H): g.putpixel((0, y), int(max(0, min(1, (y-y0)/(y1-y0)))*a))
    return g.resize((W, H))
BOT = grad_layer(1150, 1600, 200)
def overlay(txt, spk, path, end=False):
    im = Image.new('RGBA', (W, H), (0,0,0,0)); im.paste(Image.new('RGBA', (W,H), (8,5,3,255)), (0,0), BOT)
    d = ImageDraw.Draw(im)
    d.text((W/2, 110), sp(cfg.get('series','KENTONGAN')) + '   ·   ' + sp(f'BAGIAN {PART}'), font=hdr_f, fill=(200,180,150,190), anchor='mm')
    if end:
        d.text((W/2, H/2-40), cfg.get('end_title','Bersambung'), font=font('CrimsonText-Regular.ttf', 96), fill=(235,225,205,255), anchor='mm')
        d.text((W/2, H/2+60), sp(NEXT), font=font('CrimsonText-Regular.ttf', 38), fill=(200,180,150,230), anchor='mm')
    else:
        y = 1500; col = (240,232,215,255)
        if spk:
            d.text((W/2, y-70), sp(spk), font=spk_f, fill=(215,170,110,255), anchor='mm'); col = (240,165,70,255)
        lines = txt.split('\n')
        for i, ln in enumerate(lines):
            d.text((W/2, y + (i-(len(lines)-1)/2)*64), ln, font=txt_f, fill=col, anchor='mm', stroke_width=2, stroke_fill=(0,0,0,160))
    im.save(path)
for i, sc in enumerate(cfg['scenes']): overlay(sc['t'], sc.get('spk'), f'seg/t{i:02d}.png')
overlay('', None, 'seg/tend.png', end=True)
# title card
im = Image.new('RGBA', (W,H), (0,0,0,0))
g = Image.new('L', (1,H))
for y in range(H): g.putpixel((0,y), int(160*max(0, 1-abs(y-900)/650)))
im.paste(Image.new('RGBA', (W,H), (8,5,3,255)), (0,0), g.resize((W,H)))
d = ImageDraw.Draw(im); F = ['lnum']
def tracked(text, fnt, y, fill, track, sw):
    ws = [d.textlength(c, font=fnt, features=F) for c in text]; x = (W - sum(ws) - track*(len(text)-1))/2
    for c, w_ in zip(text, ws):
        d.text((x, y), c, font=fnt, fill=fill, anchor='lm', stroke_width=sw, stroke_fill=(0,0,0,200), features=F); x += w_ + track
SER=cfg.get('series','KENTONGAN'); fs=134
while True:
    _f=ImageFont.truetype('/tmp/fnt/CG-700.ttf', fs)
    if sum(d.textlength(c,font=_f,features=F) for c in SER)+12*(len(SER)-1)<=940: break
    fs-=4
tracked(SER, _f, 860, (241,228,207,255), 12, 3)
d.line([(380,965),(700,965)], fill=(217,138,61,230), width=3)
tracked(f'BAGIAN {PART}', ImageFont.truetype('/tmp/fnt/CG-600.ttf', 66), 1040, (217,160,90,255), 18, 2)
im.save('seg/title.png')
ti = cfg['title_img']
bg = ImageEnhance.Brightness(Image.open(f'img/s{ti:02d}.webp').convert('RGB').resize((W,H))).enhance(0.75).convert('RGBA')
bg.alpha_composite(im); bg.alpha_composite(Image.open('wm.png')); bg.convert('RGB').save(f"Sampul {cfg.get('series','KENTONGAN')} Bagian {PART}.jpg", quality=93)

def job(i):
    out = f'seg/v{i:02d}.mp4'
    if i == -1:
        cmd = (f'ffmpeg -v error -y -i img/s{ti:02d}.webp -i seg/title.png -filter_complex "[0]scale=2196:3840,zoompan=z=\'1.10-0.04*on/50\':x=\'(iw-iw/zoom)/2\':y=\'(ih-ih/zoom)/2\':d=50:s=1080x1920:fps=30,eq=brightness=-0.06,vignette=PI/4.5,noise=alls=4:allf=t[b];[b][1]overlay,fade=out:st=1.35:d=0.3,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -t {TT} seg/vtitle.mp4')
        subprocess.run(cmd, shell=True, check=True); return 'seg/vtitle.mp4'
    d_ = durs[i]; fo = max(0, d_-0.12)
    if i == len(cfg['scenes']):
        cmd = (f'ffmpeg -v error -y -f lavfi -i color=c=0x080503:s=1080x1920:r={FPS}:d={d_} -i seg/tend.png -filter_complex "[0][1]overlay,noise=alls=4:allf=t,fade=in:st=0:d=0.6,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -t {d_} {out}')
    else:
        img = cfg['scenes'][i]['img']; sc = cfg['scenes'][i]
        extra = ''
        if img in flicker: extra += ",eq=brightness='0.025*sin(t*9)+0.02*sin(t*23)':eval=frame"
        if img in shake: extra += ",crop=1060:1884:'10+6*sin(t*31)':'18+6*sin(t*27)',scale=1080:1920"
        clip = f'seg/m{i:02d}.mp4'
        clip = clip.replace('/m', '/h')
        if not os.path.exists(clip): motion.render_clip2(f'img/s{img:02d}.webp', d_ + 0.1, clip, seed=1000 + i * 7 + img, mirror=sc.get('mirror', False), sway=sc.get('sway'), night=sc.get('night'), tense=img in shake)
        cmd = (f'ffmpeg -v error -y -i {clip} -i seg/t{i:02d}.png -filter_complex "[0]null{extra},noise=alls=4:allf=t[b];[b][1]overlay,fade=in:st=0:d=0.12,fade=out:st={fo}:d=0.12,format=yuv420p" -c:v libx264 -preset veryfast -crf 24 -t {d_} {out}')
    subprocess.run(cmd, shell=True, check=True); return out
with ThreadPoolExecutor(2) as ex:
    outs = list(ex.map(job, [-1] + list(range(len(durs)))))
open('seg/list.txt', 'w').write(''.join(f"file '{os.path.basename(o)}'\n" for o in outs))
subprocess.run(f'ffmpeg -v error -y -f concat -safe 0 -i seg/list.txt -i wm.png -i mix.wav -filter_complex "[0][1]overlay,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -c:a aac -b:a 192k -shortest "{cfg.get('series','KENTONGAN')} Bagian {PART}.mp4"', shell=True, check=True)
print('done', T)
