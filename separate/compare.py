"""Compare dialogue-removal results. Usage: compare.py <original.wav> <lines.json> <result.wav>...

Reports, per result: background lost where nobody speaks (stereo part = music and ambience; lower is better)
and the voice left under the lines, measured against the median voice of all results (needs three or more).
"""
import sys,json,numpy as np,soundfile as sf
SR=48000; x,fs=sf.read(sys.argv[1],dtype='float32',always_2d=True); assert fs==SR; L=json.load(open(sys.argv[2],encoding='utf-8')); n=len(x); sp=np.zeros(n,bool); wide=np.zeros(n,bool)
for l in L: sp[int(l['t']*SR):int(l['e']*SR)]=1; wide[max(0,int((l['t']-.4)*SR)):int((l['e']+.4)*SR)]=1
W=SR//5; K=n//W; q=lambda z:(z[:K*W].reshape(K,W)**2).mean(1)+1e-12; dB=lambda v:10*np.log10(v)
talk=sp[:K*W].reshape(K,W).mean(1)>.8; quiet=wide[:K*W].reshape(K,W).mean(1)==0; S0=q((x[:,0]-x[:,1])/2); Y={}
for f in sys.argv[3:]: y,_=sf.read(f,dtype='float32',always_2d=True); Y[f]=np.pad(y,((0,max(0,n-len(y))),(0,0)))[:n]
ref=np.median(np.stack([(x-y).mean(1) for y in Y.values()]),0)
for f,y in Y.items():
    lost=q((x[:,0]-x[:,1]-y[:,0]+y[:,1])/2)/S0; m=y.mean(1); leak=[]
    for k in np.where(talk)[0]:
        a=slice(k*W,k*W+W); e=(ref[a]**2).sum()
        if e/W>1e-5: leak.append(dB(((m[a]@ref[a])/e)**2+1e-9))
    print('%-40s stereo lost: quiet %.1f dB, under speech %.1f dB | voice left: median %.1f, worst 10%% %.1f dB'%(f[-40:],dB(np.median(lost[quiet])) if quiet.any() else 0,dB(np.median(lost[talk])) if talk.any() else 0,np.median(leak) if leak else 0,np.percentile(leak,90) if leak else 0))
