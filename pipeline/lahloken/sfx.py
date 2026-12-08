import numpy as np, scipy.io.wavfile as wf, scipy.signal as sg, subprocess
SR=44100
class S:
    def __init__(s,D,seed=13): s.D=D;s.n=int(D*SR);s.t=np.arange(s.n)/SR;s.r=np.random.default_rng(seed);s.x=np.zeros(s.n)
    def _m(s,t0,d): m=(s.t>=t0)&(s.t<t0+d);return m,s.t[m]-t0
    def ding(s,t0,f=1320,vol=0.3): m,tt=s._m(t0,0.8);s.x[m]+=(np.sin(2*np.pi*f*tt)+0.5*np.sin(2*np.pi*f*2*tt))*np.exp(-tt*6)*vol
    def thud(s,t0,vol=0.5,f=90): m,tt=s._m(t0,0.4);s.x[m]+=np.sin(2*np.pi*(f-35*tt)*tt)*np.exp(-tt*10)*vol
    def chirp(s,t0,vol=0.14,f=3200):
        for k in range(3):
            m,tt=s._m(t0+k*0.11,0.08);s.x[m]+=np.sin(2*np.pi*(f+2500*tt+300*k)*tt)*np.minimum(tt/0.01,1)*np.minimum((0.08-tt)/0.03,1)*vol
    def step(s,t0,vol=0.1):
        m,tt=s._m(t0,0.06);s.x[m]+=s.r.standard_normal(m.sum())*np.exp(-tt*70)*vol
    def steps(s,t0,t1,dt=0.35,vol=0.1):
        k=t0
        while k<t1: s.step(k,vol);k+=dt
    def noise(s,t0,t1,lo=1500,hi=8000,vol=0.16):
        m,tt=s._m(t0,t1-t0);b,a=sg.butter(2,[lo/(SR/2),hi/(SR/2)],'band');d=t1-t0;s.x[m]+=sg.lfilter(b,a,s.r.standard_normal(m.sum()))*np.minimum(tt/min(0.5,d/3),1)*np.minimum((d-tt)/min(0.5,d/3),1)*vol
    def slide(s,t0,d=0.6,up=True,vol=0.2,f0=300,f1=1000):
        m,tt=s._m(t0,d);f=(f0+(f1-f0)*tt/d) if up else (f1-(f1-f0)*tt/d);s.x[m]+=np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*tt/d)*vol
    def buzz(s,t0,vol=0.2,d=0.3,f=110): m,tt=s._m(t0,d);s.x[m]+=np.sign(np.sin(2*np.pi*f*tt))*np.minimum(tt/0.01,1)*np.minimum((d-tt)/0.05,1)*vol
    def hum(s,t0,t1,f=600,vol=0.05,wob=30):
        m,tt=s._m(t0,t1-t0);d=t1-t0;s.x[m]+=np.sin(2*np.pi*(f*tt+wob/8*np.sin(2*np.pi*8*tt)))*np.minimum(tt/0.1,1)*np.minimum((d-tt)/0.1,1)*vol
    def out(s):
        x=s.x/max(1e-6,np.abs(s.x).max())*0.6;bsr,bed=wf.read('bed.wav');bed=bed.astype(np.float32)/32767;m=min(len(bed),s.n)
        if bed.ndim==1: bed=np.stack([bed,bed],1)
        o=bed[:m]*0.75+np.stack([x[:m],x[:m]],1)*0.9;o/=max(1,np.abs(o).max());wf.write('bed2.wav',SR,(o*32767*0.8).astype(np.int16))
        subprocess.run(f'ffmpeg -y -loglevel error -i voice.mp3 -i bed2.wav -filter_complex "[0:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=whole_dur={s.D},asplit[v1][v2];[1:a]volume=0.6[b];[b][v2]sidechaincompress=threshold=0.05:ratio=5:attack=20:release=350[bd];[v1][bd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[o]" -map "[o]" -t {s.D} -c:a aac -b:a 192k mix.m4a',shell=True,check=True)
