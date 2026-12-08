import subprocess, json, os, sys, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from concurrent.futures import ThreadPoolExecutor
cfg = json.load(open(sys.argv[1]))
os.makedirs('seg9', exist_ok=True)
SR, W, H, FPS = 44100, 1920, 1080, 30
FD = '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/'
PART = cfg['part']; NEXT = cfg['next']

def load(path, a=None, b=None):
    ss = f'-ss {a}' if a is not None else ''; to = f'-to {b}' if b is not None else ''
    p = subprocess.run(f'ffmpeg -v error {ss} {to} -i {path} -f s16le -ac 1 -ar {SR} -', shell=True, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768
def sl(path, a, b, peak):
    x = load(path, a, b); x *= peak / (abs(x).max() + 1e-9); f = int(SR*0.3); x[-f:] *= np.linspace(1, 0, f); return x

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
fade = np.minimum(1, np.minimum(t/1.5, (T-t)/2.0))
mix = V + S + amb*fade; mix /= max(1, abs(mix).max()/0.95)
with wave.open('mix9.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())

def font(n, s): return ImageFont.truetype(FD+n, s)
hdr_f, txt_f, spk_f = font('CrimsonText-SemiBold.ttf', 30), font('CrimsonText-SemiBold.ttf', 46), font('CrimsonText-Bold.ttf', 30)
sp = lambda s: '  '.join(s)
def grad_layer(y0, y1, a):
    g = Image.new('L', (1, H))
    for y in range(H): g.putpixel((0, y), int(max(0, min(1, (y-y0)/(y1-y0)))*a))
    return g.resize((W, H))
BOT = grad_layer(640, 900, 210)
def overlay(txt, spk, path, end=False):
    im = Image.new('RGBA', (W, H), (0,0,0,0)); im.paste(Image.new('RGBA', (W,H), (8,5,3,255)), (0,0), BOT)
    d = ImageDraw.Draw(im)
    d.text((W/2, 60), sp(cfg.get('series','KENTONGAN')) + '   ·   ' + sp(f'BAGIAN {PART}'), font=hdr_f, fill=(200,180,150,190), anchor='mm')
    if end:
        d.text((W/2, H/2-40), cfg.get('end_title','Bersambung'), font=font('CrimsonText-Regular.ttf', 96), fill=(235,225,205,255), anchor='mm')
        d.text((W/2, H/2+60), sp(NEXT), font=font('CrimsonText-Regular.ttf', 38), fill=(200,180,150,230), anchor='mm')
    else:
        y = 845; col = (240,232,215,255)
        if spk:
            d.text((W/2, y-56-(len(txt.split(chr(10)))-1)*28), sp(spk), font=spk_f, fill=(215,170,110,255), anchor='mm'); col = (240,165,70,255)
        lines = txt.split('\n')
        for i, ln in enumerate(lines):
            d.text((W/2, y + (i-(len(lines)-1)/2)*56), ln, font=txt_f, fill=col, anchor='mm', stroke_width=2, stroke_fill=(0,0,0,160))
    im.save(path)
for i, sc in enumerate(cfg['scenes']): overlay(sc['t'], sc.get('spk'), f'seg9/t{i:02d}.png')
overlay('', None, 'seg9/tend.png', end=True)
# title card
im = Image.new('RGBA', (W,H), (0,0,0,0))
g = Image.new('L', (1,H))
for y in range(H): g.putpixel((0,y), int(160*max(0, 1-abs(y-520)/420)))
im.paste(Image.new('RGBA', (W,H), (8,5,3,255)), (0,0), g.resize((W,H)))
d = ImageDraw.Draw(im); F = ['lnum']
def tracked(text, fnt, y, fill, track, sw):
    ws = [d.textlength(c, font=fnt, features=F) for c in text]; x = (W - sum(ws) - track*(len(text)-1))/2
    for c, w_ in zip(text, ws):
        d.text((x, y), c, font=fnt, fill=fill, anchor='lm', stroke_width=sw, stroke_fill=(0,0,0,200), features=F); x += w_ + track
SER=cfg.get('series','KENTONGAN'); fs=134
while True:
    _f=ImageFont.truetype('/tmp/fnt/CG-700.ttf', fs)
    if sum(d.textlength(c,font=_f,features=F) for c in SER)+12*(len(SER)-1)<=1500: break
    fs-=4
tracked(SER, _f, 470, (241,228,207,255), 12, 3)
d.line([(800,570),(1120,570)], fill=(217,138,61,230), width=3)
tracked(f'BAGIAN {PART}', ImageFont.truetype('/tmp/fnt/CG-600.ttf', 66), 640, (217,160,90,255), 18, 2)
im.save('seg9/title.png')
ti = cfg['title_img']
bg = ImageEnhance.Brightness(Image.open(f'img169/s{ti:02d}.png').convert('RGB').resize((W,H))).enhance(0.75).convert('RGBA')
bg.alpha_composite(im); bg.alpha_composite(Image.open('wm169.png')); bg.convert('RGB').save(f"Sampul {cfg.get('series','KENTONGAN')} Bagian {PART} YouTube.jpg", quality=93)

flicker = set(cfg.get('flicker', [])); shake = set(cfg.get('shake', []))
def job(i):
    out = f'seg9/v{i:02d}.mp4'
    if i == -1:
        cmd = (f'ffmpeg -v error -y -i img169/s{ti:02d}.png -i seg9/title.png -filter_complex "[0]scale=3840:2160,zoompan=z=\'1.10-0.04*on/50\':x=\'(iw-iw/zoom)/2\':y=\'(ih-ih/zoom)/2\':d=50:s=1920x1080:fps=30,eq=brightness=-0.06,vignette=PI/4.5,noise=alls=4:allf=t[b];[b][1]overlay,fade=out:st=1.35:d=0.3,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -t {TT} seg9/vtitle.mp4')
        subprocess.run(cmd, shell=True, check=True); return 'seg9/vtitle.mp4'
    d_ = durs[i]; fo = max(0, d_-0.3)
    if i == len(cfg['scenes']):
        cmd = (f'ffmpeg -v error -y -f lavfi -i color=c=0x080503:s=1920x1080:r={FPS}:d={d_} -i seg9/tend.png -filter_complex "[0][1]overlay,noise=alls=4:allf=t,fade=in:st=0:d=0.6,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -t {d_} {out}')
    else:
        img = cfg['scenes'][i]['img']; n = int(d_*FPS)+2
        z = f"'1+0.07*on/{n}'" if i % 2 == 0 else f"'1.07-0.07*on/{n}'"
        x = ["'(iw-iw/zoom)/2'", f"'(iw-iw/zoom)*0.5*on/{n}'", f"'(iw-iw/zoom)*0.5*(1-on/{n})'"][i % 3]
        extra = ''
        if img in flicker: extra += ",eq=brightness='0.025*sin(t*9)+0.02*sin(t*23)':eval=frame"
        if img in shake: extra += ",crop=1888:1062:'16+8*sin(t*31)':'9+5*sin(t*27)',scale=1920:1080"
        cmd = (f'ffmpeg -v error -y -i img169/s{img:02d}.png -i seg9/t{i:02d}.png -filter_complex "[0]scale=3840:2160,zoompan=z={z}:x={x}:y=\'(ih-ih/zoom)/2\':d={n}:s=1920x1080:fps={FPS}{extra},vignette=PI/4.5,noise=alls=4:allf=t[b];[b][1]overlay,fade=in:st=0:d=0.3,fade=out:st={fo}:d=0.3,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -t {d_} {out}')
    subprocess.run(cmd, shell=True, check=True); return out
with ThreadPoolExecutor(2) as ex:
    outs = list(ex.map(job, [-1] + list(range(len(durs)))))
open('seg9/list.txt', 'w').write(''.join(f"file '{os.path.basename(o)}'\n" for o in outs))
subprocess.run(f'ffmpeg -v error -y -f concat -safe 0 -i seg9/list.txt -i wm169.png -i mix9.wav -filter_complex "[0][1]overlay,format=yuv420p" -c:v libx264 -preset veryfast -crf 26 -c:a aac -b:a 192k -shortest "{cfg.get('series','KENTONGAN')} Bagian {PART} YouTube.mp4"', shell=True, check=True)
print('done', T)
