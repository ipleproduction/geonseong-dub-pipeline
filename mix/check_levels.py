"""Gaps, buried lines, unused speech and cut-off edges. Usage: check_levels.py <project folder>"""
import os,sys,json,numpy as np,soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from placement import load
os.chdir(sys.argv[1]); cfg,T=load(); SR=48000; E=sorted(json.load(open('events.json')),key=lambda e:e['t']); db=lambda z:20*np.log10(np.sqrt((z**2).mean())+1e-9) if len(z) else -180
read=lambda p:sf.read(p,dtype='float32',always_2d=True)[0].mean(1); bg=read('stems/_bg.flac'); S={c:read(f'stems/{c}.flac') for c in {e['ch'] for e in E}}; C={}
print('== gaps under 0.2 s between spoken lines (rushed unless one interrupts the other)'); V=[e for e in E if not e['n']]
for a,b in zip(V,V[1:]):
    if b['t']-a['end']<.2: print(f"{a['t']:.2f}-{a['end']:.2f} {a['ch']} -> {b['t']:.2f} {b['ch']} {b['t']-a['end']:.2f}")
print('== spoken lines less than 8 dB over the background')
for e in V:
    i,j=int(e['t']*SR),int(e['end']*SR); d=db(S[e['ch']][i:j])-db(bg[i:j])
    if d<8: print(f"{e['t']:.2f} {e['ch']} {d:+.1f} dB")
print('== cut edges louder than -25 dB re the line peak (a syllable may be cut off)')
for ch,f,a,b,t,o in T:
    x=C.setdefault(f,read(f'takes/{f}.wav')); y=x[int(a*SR):int(b*SR)]; pk=max(db(y[i:i+1920]) for i in range(0,max(1,len(y)-1920),960)); l,r=db(x[max(0,int((a-.04)*SR)):int(a*SR)])-pk,db(x[int(b*SR):int((b+.04)*SR)])-pk
    if max(l,r)>-25: print(f'{t:.2f} {ch} {f} {a}-{b} before {l:.0f} after {r:.0f}')
print('== speech in the takes that is not used')
for f,x in sorted(C.items()):
    on=np.array([db(x[i:i+480]) for i in range(0,len(x)-480,480)])>-45
    for _,g,a,b,_,_ in T:
        if g==f: on[max(0,int((a-.08)*100)):int((b+.2)*100)]=False
    i=0
    while i<len(on):
        if on[i]:
            j=i
            while j<len(on) and on[j:j+15].any(): j+=1
            if j-i>15: print(f'{f} {i/100:.2f}-{j/100:.2f}')
            i=j
        i+=1
