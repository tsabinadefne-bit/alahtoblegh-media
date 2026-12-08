
import cv2,numpy as np,json,os,glob
from PIL import Image,ImageDraw,ImageFont
W,H=1080,1920;FPS=24
cuts=[0,7.38,15.4,21.65,29.2,34.5,39.8,46.5,51.2,56.0]
FP='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
LBF=ImageFont.truetype(FP,40);BIG=ImageFont.truetype(FP,92);MID=ImageFont.truetype(FP,60)
LABS={}
for f in sorted(glob.glob('/home/claude/proj/s35/labs_*.json'),key=os.path.getmtime): LABS.update({int(k):v for k,v in json.load(open(f)).items()})
_vy,_vx=np.mgrid[0:H,0:W].astype(np.float32)
VIG=np.clip(1-0.30*(((_vx-W/2)/(W*0.75))**2+((_vy-H/2)/(H*0.72))**2),0,1)[:,:,None]
def load(fi):
    im=cv2.imread(f'/home/claude/proj/s35/fr/{fi:05d}.jpg')
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4);bl=cv2.GaussianBlur(im,(0,0),1.6);im=cv2.addWeighted(im,1.3,bl,-0.3,0)
    f=im.astype(np.float32);f=(f-128)*1.18+142;g=f.mean(2,keepdims=True);f=g+(f-g)*1.45
    return np.clip(f*VIG,0,255).astype(np.uint8)
def comp(img,ov):
    o=np.array(ov);al=o[:,:,3:4].astype(np.float32)/255;return (img*(1-al)+o[:,:,2::-1]*al).astype(np.uint8)
def pill(d,txt,x,y,col,a,font=LBF):
    tw=d.textlength(txt,font=font);pw=tw+50;ph=font.size+36;x=min(max(x,pw/2+20),W-pw/2-20)
    d.rounded_rectangle((x-pw/2,y-ph/2,x+pw/2,y+ph/2),radius=ph/2,fill=tuple(col)+(int(235*a),),outline=(255,255,255,int(255*a)),width=4);d.text((x,y),txt,font=font,fill=(255,255,255,int(255*a)),anchor='mm')
def star(d,cx,cy,r,col):
    import math
    P=[(cx+(r if k%2==0 else r*0.42)*math.sin(k*math.pi/5),cy-(r if k%2==0 else r*0.42)*math.cos(k*math.pi/5)) for k in range(10)]
    d.polygon(P,fill=col,outline=(60,40,10,col[3]))
def fade(t,a,b,o=0.25): return max(0,min(1,(t-a)/o))*max(0,min(1,(b-t)/o))
def stars(d,t,t0,t1,n,y=560):
    a=fade(t,t0,t1)
    if a<=0.02: return
    d.rounded_rectangle((W/2-330,y-92,W/2+330,y+92),radius=46,fill=(20,24,40,int(215*a)))
    for k in range(5):
        on=k<n and t>t0+0.15+0.18*k*(n>1);star(d,W/2-240+k*120,y,48,(255,200,30,int(255*a)) if on else (110,114,128,int(255*a)))
import math as _m
def star(d,cx,cy,r,fill):
    pts=[]
    for k in range(10):
        a=-_m.pi/2+k*_m.pi/5;rr=r if k%2==0 else r*0.45;pts.append((cx+rr*_m.cos(a),cy+rr*_m.sin(a)))
    d.polygon(pts,fill=fill,outline=(40,40,50,fill[3]))
def card(d,y,name,n,a):
    A=int(255*a);d.rounded_rectangle((120,y-58,W-120,y+58),radius=40,fill=(255,255,255,int(245*a)),outline=(30,34,44,A),width=5)
    d.text((170,y),name,font=MID,fill=(30,34,44,A),anchor='lm')
    for k in range(5): star(d,W-470+k*74,y,32,(255,196,40,A) if k<n else (190,192,200,A))
def frame(i,t):
    lo=int(round(cuts[i]*FPS));hi=int(round(cuts[i+1]*FPS))-1
    fi=min(max(int(round(t*FPS)),lo),min(hi,1343));img=load(fi)
    dk=fade(t,34.6,39.75)
    if dk>0.02: img=(img*(1-0.28*dk)+np.array((70,40,30),np.float32)*0.28*dk).astype(np.uint8)
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    for txt,x,y,col,a in LABS.get(fi,[]):
        pill(d,txt,min(max(x*W,200),W-200),min(max(y*H,300),1300),col,a)
    for t0,t1,tx,col,y in ((4.4,5.85,'Gaji: tidak ada',(214,62,40),330),(9.9,12.1,'"Bisa berdiri seharian?"',(60,60,90),330),(12.5,15.3,'"Latihan di antrean kasir."',(20,96,214),330),(15.5,16.7,'DITERIMA!',(30,140,90),330),(27.3,28.9,'Hinggap di kepalamu',(214,120,30),330),(36.8,38.3,'Tidak boleh berteduh',(60,60,90),330)):
        a=fade(t,t0,t1)
        if a>0.02: pill(d,tx,W/2,y,col,a,MID)
    a=fade(t,47.4,51.15)
    if a>0.02: card(d,330,'Pak tani',1,a)
    a=fade(t,49.6,51.15)
    if a>0.02: card(d,470,'Burung',5,a)
    b=max(0,min(1,(t-52.4)/0.3))
    if b>0.02:
        for k,(tx,col) in enumerate((('PEKERJAAN PALING',(255,255,255)),('SANTAI ITU APA?',(255,214,10)))): d.text((W//2,330+k*112),tx,font=BIG,fill=col+(int(255*b),),anchor='mm',stroke_width=11,stroke_fill=(20,20,30,int(255*b)))
    c=max(0,min(1,(t-53.8)/0.3))
    if c>0.02: pill(d,'Tulis di komentar',W/2,1250,(214,62,40),c)
    return comp(img,ov)
