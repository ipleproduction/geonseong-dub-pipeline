"""Tunnel check: decay after speech and early-reflection comb, raw take against processed voice. Usage: check_reverb.py <project folder>"""
import os,sys,json,numpy as np,soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from placement import load
os.chdir(sys.argv[1]); cfg,T=load(); SR=48000
E=json.load(open('events.json')); S={c:sf.read(f'stems/{c}.flac',always_2d=True)[0].mean(1) for c in {e['ch'] for e in E}}; C={}
db=lambda z:20*np.log10(np.sqrt((z**2).mean())+1e-9)
R={}
def comb(x):   # strongest early-reflection peak (8-45 ms) in the whitened autocorrelation
    n=2**18; X=np.fft.rfft(x*np.hanning(len(x)),n); P=np.abs(X)**2; f=np.fft.rfftfreq(n,1/SR); L=np.log(P+P.mean()*1e-4); L=L*((f>400)&(f<5000)); c=np.fft.irfft(L-L[(f>400)&(f<5000)].mean()*((f>400)&(f<5000)),n); return np.abs(c[int(.012*SR):int(.045*SR)]).max()/np.abs(c[int(.0002*SR):int(.045*SR)]).std()
for (ch,f,a,b,t,o),e in zip(T,E):
    x=C.setdefault(f,sf.read(f'takes/{f}.wav')[0]); r=x[int(a*SR):int(b*SR)]; s=S[ch][int(e['t']*SR):int(e['end']*SR)]
    nxt=min([q['t'] for q in E if q['ch']==ch and q['t']>e['t']],default=999)
    if e['n'] or e['end']-e['t']<.6: continue
    d=[]
    for z,p,k in((x,b,1),(S[ch],e['end'],nxt-e['end']>.55)):
        d.append(db(z[int((p+.15)*SR):int((p+.4)*SR)])-db(z[int((p-.6)*SR):int(p*SR)]) if k else np.nan)
    R.setdefault((ch,e['fx']),[]).append((*d,comb(r),comb(s)))
print('tail 150-400 ms after speech, dB re speech: raw take | stem | comb raw | comb stem')
for k,v in sorted(R.items()): print(k,len(v),np.round(np.nanmedian(np.array(v),0),1))
