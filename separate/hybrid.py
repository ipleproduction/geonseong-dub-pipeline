"""Background from two models. Usage: hybrid.py <vocal-model background.wav> <film-model background.wav> <lines.json> <out.wav> [events.json]

The vocal model removes speech cleanly but also eats effects and music where nobody speaks; the film model does the
opposite. So: vocal model within 0.3 s of a line (or a dubbed sound in events.json), film model elsewhere, 60 ms crossfades.
The film model keeps shouts and gasps as effects: check those moments and list them as lines if they are dubbed.
"""
import sys,json,numpy as np,soundfile as sf
a,fs=sf.read(sys.argv[1],dtype='float32',always_2d=True); b,fb=sf.read(sys.argv[2],dtype='float32',always_2d=True); assert fs==fb; n=min(len(a),len(b)); w=np.zeros(n,np.float32)
S=[(l['t'],l['e']) for l in json.load(open(sys.argv[3],encoding='utf-8'))]
if len(sys.argv)>5: S+=[(e['t'],e['end']) for e in json.load(open(sys.argv[5]))]
for s,e in S: w[max(0,int((s-.3)*fs)):int((e+.3)*fs)]=1
k=int(.06*fs); c=np.cumsum(np.r_[np.zeros(k//2+1),w,np.full(k-k//2,w[-1])],dtype=np.float64); w=((c[k:k+n]-c[:n])/k).clip(0,1).astype(np.float32)[:,None]
sf.write(sys.argv[4],a[:n]*w+b[:n]*(1-w),fs,subtype='PCM_24'); print('film model used for %.0f of %.0f s'%((1-w).sum()/fs,n/fs))
