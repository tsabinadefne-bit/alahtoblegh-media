import re,sys
def setup(n,CUT,PILLS,BIG,tbig,tcom,LAB,KEY,dark=None):
    DUR=CUT[-1];NF=int(round(DUR*24));d=f'/home/claude/proj/s{n}'
    l=open('/home/claude/proj/s35/scfr.py').read();l=l[:l.index("import math as _m")].replace('/proj/s35','/proj/s%d'%n)
    l=re.sub(r"\ncuts=\[.*?\]\n","\ncuts=%r\n"%CUT,l,count=1);assert repr(CUT) in l
    l+=f'''PILLS={PILLS!r}
BIGT={BIG!r}
DARK={dark!r}
def frame(i,t):
    lo=int(round(cuts[i]*FPS));hi=int(round(cuts[i+1]*FPS))-1
    fi=min(max(int(round(t*FPS)),lo),min(hi,{NF-1}));img=load(fi)
    if DARK:
        for a0,a1,col,am in DARK:
            dk=fade(t,a0,a1)
            if dk>0.02: img=(img*(1-am*dk)+np.array(col,np.float32)*am*dk).astype(np.uint8)
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    for txt,x,y,col,a in LABS.get(fi,[]):
        pill(d,txt,min(max(x*W,200),W-200),min(max(y*H,300),1300),col,a)
    for t0,t1,tx,col in PILLS:
        a=fade(t,t0,t1)
        if a>0.02: pill(d,tx,W/2,330,col,a,MID)
    b=max(0,min(1,(t-{tbig})/0.3))
    if b>0.02:
        for k,(tx,col) in enumerate(((BIGT[0],(255,255,255)),(BIGT[1],(255,214,10)))): d.text((W//2,330+k*112),tx,font=BIG,fill=col+(int(255*b),),anchor='mm',stroke_width=11,stroke_fill=(20,20,30,int(255*b)))
    c=max(0,min(1,(t-{tcom})/0.3))
    if c>0.02: pill(d,'Tulis di komentar',W/2,1250,(214,62,40),c)
    return comp(img,ov)
'''
    open(d+'/scfr.py','w').write(l)
    s=open('/home/claude/proj/s35/final.py').read().replace("DUR=56.0","DUR=%r"%DUR).replace('/proj/s35','/proj/s%d'%n)
    s=re.sub(r"LAB=\[.*?\]\n","LAB=%r\n"%LAB,s,count=1,flags=re.S);s=re.sub(r"KEY=\{.*?\}\n","KEY=%r\n"%set(KEY),s,count=1,flags=re.S)
    open(d+'/final.py','w').write(s)
    a=open('/home/claude/proj/s35/aud.py').read().replace("D=56.0","D=%r"%DUR).replace('s35','s%d'%n);a=re.sub(r"cuts=\[7\.38.*?\]","cuts=%r"%CUT[1:-1],a)
    open(d+'/aud.py','w').write(a)
