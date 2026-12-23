"""Does every line sound where placement.py puts it, and at the intended pitch? Usage: check_sync.py <project folder>"""
import os,sys,numpy as np,soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from placement import load
os.chdir(sys.argv[1]); cfg,T=load(); SR=48000
S={};C={};bad=0
def L(d,p,f):
    if p not in d: d[p]=f()
    return d[p]
def f0(x):
    x=x[::3]; o=[]
    for i in range(0,len(x)-800,400):
        w=x[i:i+800]*np.hanning(800); c=np.fft.irfft(np.abs(np.fft.rfft(w,2048))**2); k=c[32:134]; j=k.argmax()
        if c[0]>1e-7 and k[j]>.45*c[0]: o.append(16000/(32+j))
    return np.median(o) if len(o)>3 else np.nan
F={}; P={}
for ch,f,a,b,t,o in T:
    r=o.get('r',1); x=L(C,f,lambda:sf.read(f'takes/{f}.wav',dtype='float32')[0])[int(a*48000):int(b*48000)]; s=L(S,ch,lambda:sf.read(f'stems/{ch}.flac',dtype='float32',always_2d=True)[0].mean(1))[int((t-.2)*48000):int((t+(b-a)/r+.2)*48000)]
    e=lambda z,h:np.sqrt((z[:len(z)//h*h].reshape(-1,h)**2).mean(1)); p=e(x,int(480*r)); q=e(s,480)
    c=[np.corrcoef(p,q[k:k+len(p)])[0,1] if len(q)>=k+len(p) and q[k:k+len(p)].std()>0 else -1 for k in range(0,41)]; d=(int(np.argmax(c))-20)*10
    if abs(d)>30: bad+=1; print('SHIFT',t,ch,f,d,'ms corr %.2f vs %.2f in place'%(max(c),c[20]))
    if b-a>.8: P.setdefault((ch,o.get('fx')),[]).append((f0(x),f0(s)))
print('lines',len(T),'off by >30 ms:',bad)
for k,v in P.items(): v=np.array(v); print(k,'f0 raw/dub Hz',np.round(np.nanmedian(v,0)),'semitones %.2f'%(12*np.log2(np.nanmedian(v[:,1]/v[:,0]))))
