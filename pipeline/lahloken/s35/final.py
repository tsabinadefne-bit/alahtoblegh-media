import numpy as np, cv2, subprocess, math, sys
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,24
DUR=56.0
import os
os.chdir('/home/claude/proj/s35')
from scfr import frame,cuts
LAB=['Lowongan kerja','Wawancara','Seragam','Hari 1','Hari 2','Hari 3','Hari 7','Rating','Paling santai?']
TR=0.36
def render(t):
    for k in range(1,len(cuts)-1):
        c=cuts[k]
        if c-TR/2<=t<c+TR/2:
            p=(t-(c-TR/2))/TR;e=p*p*(3-2*p)
            A=frame(k-1,t);B=frame(k,t)
            off=int(e*W)
            canvas=np.concatenate([A,B],axis=1)[:,off:off+W]
            ks=int(2+110*math.sin(math.pi*p));ks|=1
            kern=np.zeros((1,ks),np.float32);kern[0,:]=1.0/ks
            return cv2.filter2D(canvas,-1,kern)
    i=max(j for j in range(len(cuts)-1) if cuts[j]<=t)
    return frame(i,t)
words=[]
for l in open('/home/claude/proj/s35/words.txt'):
    s=l.rstrip('\n').rsplit(' ',2);words.append((s[0],float(s[1]),float(s[2])))
KEY={'melamar','orang-orangan','sawah.','gajinya','bagus.','wawancaramu','berdiri','bergerak?','antrean','kasir.','diterima!','bekas,','caping,','direntangkan','selamanya.','menakuti','burung.','burung','menatapmu,','hinggap','kepalamu.','teman-temannya.','sarang','hujan.','berteduh,','bekerja.','menguning.','terima','kasih.','bintang','satu.','lima.','santai','apa?'}
chunks=[];cur=[]
for w in words:
    cur.append(w)
    if w[0][-1] in '.?!:,' or len(cur)>=3:
        chunks.append(cur);cur=[]
if cur: chunks.append(cur)
FP='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
SMALL=ImageFont.truetype(FP,34)
cache={}
def sub_overlay(ci,wi):
    key=(ci,wi)
    if key in cache: return cache[key]
    ch=chunks[ci];texts=[w[0].upper() for w in ch]
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    sp=24;fs=78
    while True:
        F=ImageFont.truetype(FP,fs)
        widths=[d.textlength(t,font=F) for t in texts]
        tot=sum(widths)+sp*(len(texts)-1)
        if tot<=960 or fs<40: break
        fs-=4
    x=(W-tot)/2;y=1380
    for j,t in enumerate(texts):
        col=(255,214,10,255) if ch[j][0].lower() in KEY else (255,255,255,255)
        d.text((x,y+(78-fs)//2),t,font=F,fill=col,stroke_width=9,stroke_fill=(20,20,30,255))
        x+=widths[j]+sp
    cache[key]=np.array(ov);return cache[key]
def draw_static():
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    lg=Image.open('/home/claude/proj/logo_wm.png').convert('RGBA')
    lw=300;lh=int(lg.height*lw/lg.width)
    lg=lg.resize((lw,lh),Image.LANCZOS)
    al=lg.split()[3].point(lambda v:int(v*0.5));lg.putalpha(al)
    from PIL import ImageFilter
    sh=Image.new('RGBA',lg.size,(10,20,40,0));sh.putalpha(lg.split()[3].point(lambda v:min(255,int(v*1.6))))
    sh=sh.filter(ImageFilter.GaussianBlur(3))
    ov.alpha_composite(sh,((W-lw)//2+2,1762));ov.alpha_composite(lg,((W-lw)//2,1760))
    return np.array(ov)
STATIC=draw_static()
LF=ImageFont.truetype(FP,48)
labc={}
def lab_overlay(i,t):
    lt=t-cuts[i];a=min(max(lt/0.4,0),1)
    if a<=0: return None
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    tx=LAB[i];tw=d.textlength(tx,font=LF);pw=tw+70;ph=84;x=(W-pw)/2;y=150-int((1-a)*20)
    d.rounded_rectangle((x,y,x+pw,y+ph),radius=42,fill=(18,40,80,int(225*a)))
    d.text((W/2,y+ph/2),tx,font=LF,fill=(255,255,255,int(255*a)),anchor='mm')
    return np.array(ov)
def blend(frm,ov):
    a=ov[:,:,3:4].astype(np.float32)/255
    rgb=ov[:,:,2::-1].astype(np.float32)
    return (frm*(1-a)+rgb*a).astype(np.uint8)
def sub_at(t):
    for ci,ch in enumerate(chunks):
        start=ch[0][1]-0.05;end=ch[-1][2]+0.25
        nxt=chunks[ci+1][0][1]-0.05 if ci+1<len(chunks) else 99
        if start<=t<min(end,nxt):
            wi=0
            for j,w in enumerate(ch):
                if t>=w[1]-0.02: wi=j
            return sub_overlay(ci,wi)
    return None
TF=ImageFont.truetype(FP,112)
def title(fr,t):
    a=min(1,t/0.25)*min(1,max(0,(2.7-t)/0.35));sc=1+0.25*max(0,1-t/0.3)
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    for k,(tx,col) in enumerate((('TALI LIFT PUTUS.',(255,255,255)),('KAMU JATUH?',(255,214,10)))):
        d.text((W//2,520+k*130),tx,font=TF,fill=col+(int(255*a),),anchor='mm',stroke_width=12,stroke_fill=(20,20,30,int(255*a)))
    if sc>1.01:
        w2,h2=int(W*sc),int(H*sc);ov=ov.resize((w2,h2),Image.BILINEAR).crop(((w2-W)//2,int((h2-H)*0.3),(w2-W)//2+W,int((h2-H)*0.3)+H))
    return blend(fr,np.array(ov))
def main(out,t0=0,t1=None):
    n0=int(t0*FPS);n=int((t1 or DUR)*FPS)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    for f in range(n0,n):
        t=f/FPS;fr=render(t)
        s=sub_at(t)
        if s is not None: fr=blend(fr,s)
        i=max(j for j in range(len(cuts)-1) if cuts[j]<=t)
        lo=lab_overlay(i,t)
        if lo is not None: fr=blend(fr,lo)
        fr=blend(fr,STATIC)

        p.stdin.write(fr.tobytes())
    p.stdin.close();p.wait()
if __name__=='__main__':
    main(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]))
