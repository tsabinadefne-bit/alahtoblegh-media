import sys, subprocess, numpy as np, json
from faster_whisper import WhisperModel
_m=None
def words(path):
    global _m
    if _m is None: _m=WhisperModel('small',device='cpu',compute_type='int8')
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.int16).astype(np.float32)/32768
    segs,_=_m.transcribe(a,language='id',word_timestamps=True)
    return [(w.start,w.end,w.word.strip()) for s in segs for w in s.words]
NUMS=['satu','dua','tiga','empat','lima']
def bounds(path):
    W=words(path); out=[]
    for i,(s,e,w) in enumerate(W):
        lw=w.lower().strip('.,!?:;—-')
        if lw.startswith('fakta') and i+1<len(W):
            nx=W[i+1][2].lower().strip('.,!?:;—-')
            nx=nx.rstrip('.')
            if nx in NUMS: out.append((NUMS.index(nx),s))
            elif nx in ('1','2','3','4','5'): out.append((int(nx)-1,s))
        ORD=['pertama','kedua','ketiga','keempat','kelima']
        if lw=='yang' and i+1<len(W):
            nx2=W[i+1][2].lower().strip('.,!?:;—-')
            if nx2 in ORD: out.append((ORD.index(nx2),s))
        if lw.startswith('pernah') and i+1<len(W) and W[i+1][2].lower().strip('.,!?') == 'ke': out.append((6,s))
    b={}
    for k,s in out:
        if k==6: b[5]=s
        elif k not in b: b[k]=s
    return b,W
if __name__=='__main__':
    b,W=bounds(sys.argv[1]); print(b)
