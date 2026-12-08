import numpy as np, scipy.io.wavfile as wf
SR=44100;D=56.0
n=int(D*SR);t=np.arange(n)/SR
def note(f,t0,dur,vol):
    m=(t>=t0)&(t<t0+dur);tt=t[m]-t0
    env=np.minimum(tt/0.05,1)*np.exp(-tt*2.5)
    y=np.zeros(n);y[m]=np.sin(2*np.pi*f*tt)*env*vol+0.3*np.sin(2*np.pi*2*f*tt)*env*vol;return y
mus=np.zeros(n)
pent=[261.6,293.7,329.6,392.0,440.0,523.3]
rng=np.random.default_rng(5)
b=0.0;i=0
while b<D:
    mus+=note(pent[(i*2+i//3)%6]/2 if i%4==0 else pent[rng.integers(0,6)],b,0.6,0.05)
    b+=0.42;i+=1
cuts=[7.38,15.4,21.65,29.2,34.5,39.8,46.5,51.2]
sfx=np.zeros(n)
for c in cuts:
    L=int(0.4*SR);s=int((c-0.2)*SR)
    x=rng.standard_normal(L)*np.sin(np.linspace(0,np.pi,L))**2
    k=np.cumsum(x);k-=np.convolve(k,np.ones(200)/200,'same');x=k/np.abs(k).max()
    sfx[s:s+L]+=x*0.22
out=np.stack([mus+sfx,mus+sfx],1);out/=np.abs(out).max()
wf.write('bed.wav',SR,(out*32767*0.5).astype(np.int16))
