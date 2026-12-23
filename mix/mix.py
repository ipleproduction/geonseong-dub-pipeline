"""Place every take on the picture, level it and mix it with the dialogue-free track.

Usage: python mix.py <project folder>
Reads  placement.py, lines.json, takes/*.wav, audio/original.wav, audio/background.wav (48 kHz stereo, same length)
Writes stems/<character>.flac, stems/_bg.flac, events.json, mix_raw.wav
Memory: about 4 GB for 7.5 minutes; MIX_THREADS (default 2) trades memory for speed.
"""
import json,os,subprocess,sys,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from placement import load
os.chdir(sys.argv[1]); cfg,T=load(); os.makedirs('stems',exist_ok=True)
SR=48000; N=sf.info('audio/original.wav').frames
db=lambda v:20*np.log10(v+1e-9)
kw=np.vstack([butter(2,90,'hp',fs=SR,output='sos')])
def loud(y):                       # loudness of the active 50 ms frames, high-passed with a presence tilt
    z=sosfilt(kw,y); z=np.r_[z[0],z[1:]-.55*z[:-1]]; f=np.pad(z,(0,-len(z)%2400)).reshape(-1,2400); p=(f**2).mean(1); q=p[p>p.max()/100]; return 10*np.log10(q.mean()+1e-12)
def ff(x,af,ch=1):
    r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac',str(ch),'-i','-','-af',af,'-f','f32le','-ar',str(SR),'-'],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stdout
    y=np.frombuffer(r,'<f4').astype(np.float64); return y.reshape(-1,2) if ch==2 else y
clips={}
def clip(f):
    if f not in clips:
        x,_=sf.read(f'takes/{f}.wav')
        if abs(x).max()>.99: x=ff(x/abs(x).max()*.9,'adeclip=threshold=8')
        for g,t0,t1 in cfg.get('TICKS',[]):            # recording ticks: -20 dB with 1 ms edges
            if g==f: i,j=int(t0*SR),int(t1*SR); w=np.full(j-i,.1); w[:48]=np.linspace(1,.1,48); w[-48:]=np.linspace(.1,1,48); x=x.copy(); x[i:j]*=w
        if f in cfg.get('TAKE_FILTER',{}): x=ff(x,cfg['TAKE_FILTER'][f])
        clips[f]=sosfilt(butter(2,85,'hp',fs=SR,output='sos'),x)
    return clips[f]
PITCH=cfg.get('PITCH',{})
ev=[]
for ch,f,a,b,t,o in T:
    x=clip(f); same=sorted(s[2:4] for s in T if s[1]==f)
    prev=max([q for p,q in same if q<=a+.001],default=0); nxt=min([p for p,q in same if p>=b-.001],default=len(x)/SR)
    pre=min(.07,max(.0,(a-prev)*.6)); post=min(.18,max(.0,(nxt-b)*.6))
    i=max(0,int((a-pre)*SR)); y=x[i:int((b+post)*SR)].copy(); pre=a-i/SR
    fi,fo=int(max(.004,min(.03,pre))*SR),int(max(.01,min(.12,post))*SR)
    y[:fi]*=np.sin(np.linspace(0,np.pi/2,fi))**2; y[-fo:]*=np.cos(np.linspace(0,np.pi/2,fo))**2
    p=PITCH.get((ch,o.get('fx')),PITCH.get(ch,1))      # small pitch change by resampling: keeps the voice free of phase smear
    if p!=1 or o.get('r'): y=ff(np.pad(y,(0,2400)),f"asetrate={round(SR*p)},aresample={SR},atempo={o.get('r',1)/p}")
    ev.append(dict(ch=ch,f=f,t=t,at=t-pre/o.get('r',1),y=y,o=o,L=loud(y),end=t+(b-a)/o.get('r',1),n=bool(o.get('n')),fx=o.get('fx','room')))
med={c:np.median([e['L'] for e in ev if e['ch']==c]) for c in {e['ch'] for e in ev}}
REF=-24.
for e in ev:
    d=e['L']-(med[e['ch']] if not e['n'] else med[e['ch']])
    keep=np.clip(.3*d,-2.5,3) if not e['n'] else np.clip(.35*d,-5,3.5)
    e['g']=np.clip(REF+keep-e['L'],-30,30); e['g']+=e['o'].get('db',0); e['y']=e['y']*10**(e['g']/20)
    if e['o'].get('eq'): e['y']=ff(e['y'],e['o']['eq'])
    if e['o'].get('hs'): e['y']=ff(e['y'],f"highshelf=f=4000:t=q:w=0.707:g={e['o']['hs']}")
# --- one dry bus per character and space. No reverb or echo: added tails were heard as a tunnel.
SPACE_FX=cfg.get('SPACE_FX',{}); EQ=cfg.get('EQ',{})
DEF='equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=.9:g=2'
COMP='acompressor=threshold=-26dB:ratio=3:attack=6:release=120:knee=6:makeup=1.6,deesser=i=.25'
TGT=-25.; NV=cfg.get('NONVERBAL_LEVEL',{})
dry={}
from scipy.signal import sosfiltfilt
def deess(c,b):                    # split-band: pull hiss down only while it outweighs the voice
    lo,hi,thr,mx=cfg.get('DEESS',{}).get(c,(5000,12000,-4,5))
    h=sosfiltfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),b); v=sosfiltfilt(butter(2,[200,4200],'bp',fs=SR,output='sos'),b); k=np.hanning(1440)/np.hanning(1440).sum()
    p=fftconvolve(h**2,k,'same').clip(1e-12); q=fftconvolve(v**2,np.ones(14400)/14400,'same').clip(1e-9)   # voice level over 300 ms
    cut=np.clip(10*np.log10(p/q)-thr,0,mx); return b-h*(1-10**(-cut/20))
def bus(c):
    st=np.zeros((N,1),np.float32)      # voices are dry, so one channel is enough
    for sp in sorted({e['fx'] for e in ev}):
        E=[e for e in ev if e['ch']==c and e['fx']==sp]
        if not E: continue
        b=np.zeros(N+SR)
        for e in E: i=int(e['at']*SR); b[i:i+len(e['y'])]+=e['y']
        af=EQ.get(c,DEF)+','+COMP
        if sp in SPACE_FX: af+=','+SPACE_FX[sp]
        b=deess(c,ff(b,af)); b=np.pad(b,(0,max(0,N-len(b))))[:N]
        q=[loud(b[int(e['t']*SR):int(e['end']*SR)]) for e in E if not e['n']]
        if q: b=b*10**((TGT-np.median(q))/20); print('bus',c,sp,'corr %.1f'%(TGT-np.median(q)))
        else: b=b*10**(NV.get(c,5)/20)
        st+=b[:,None]*.7071; 
    return st
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(int(os.environ.get('MIX_THREADS','2'))) as ex: dry=dict(zip(sorted(med),ex.map(bus,sorted(med))))
D=sum(dry.values())
full,_=sf.read('audio/original.wav',dtype='float32'); me,_=sf.read('audio/background.wav',dtype='float32'); full,me=[np.pad(z,((0,max(0,N-len(z))),(0,0)))[:N] for z in(full,me)]; voc=full-me
# match the dialogue/background balance of the original
lines=json.load(open('lines.json',encoding='utf-8'))
ol=np.median([loud(voc[int(l['t']*SR):int(l['e']*SR)].mean(1)) for l in lines if l['e']-l['t']>.6 and l.get('kind','line')=='line'])
kl=np.median([loud(D[int(e['t']*SR):int(e['end']*SR)].mean(1)) for e in ev if not e['n']])
G=float(10**((ol-kl+1.0)/20)); print('orig dialogue',round(ol,1),'dub',round(kl,1))
# RESTORE: bring back what the separation removed where nobody dubbed (crowd screams, music)
orig=np.zeros((N,2),np.float32)
for a,b,gv,kv in cfg.get('RESTORE',[]):
    i,j=int(a*SR),int(b*SR); w=np.ones(j-i); k=int(kv*SR); w[:k]=np.linspace(0,1,k); w[-k:]=np.linspace(1,0,k); orig[i:j]+=voc[i:j]*w[:,None]*10**(gv/20)
# light ducking of the background under speech
env=np.sqrt(fftconvolve((D.mean(1)*G)**2,np.ones(4800)/4800,'same').clip(0)); on=np.clip((db(env)-(ol-14))/10,0,1); on=fftconvolve(on,np.hanning(14400)/np.hanning(14400).sum(),'same')
duck=1.5*on
rm=lambda z:db(np.sqrt((z**2).mean()))
for e in ev:
    i,j=int((e['t']-.05)*SR),int((e['end']+.1)*SR); st=dry[e['ch']]; m=rm(st[i:j].mean(1)*G)-rm(me[i:j].mean(1)); need=np.clip((6 if e['n'] else 11)-m,0,9 if not e['n'] else 7)
    if need<.5 or 'post' in e['o']: continue
    k=int(.08*SR); w=np.zeros(j-i+2*k); w[k:-k]=1; w=np.convolve(w,np.ones(1)); w[:k]=np.linspace(0,1,k); w[-k:]=np.linspace(1,0,k); a,b=i-k,i-k+len(w); b2=min(b,N); w=w[:b2-a]
    st[a:b2]*=10**(.35*need*w/20)[:,None]; duck[a:b2]=np.maximum(duck[a:b2],1.5+.65*need*w)
from scipy.ndimage import grey_closing
dd=grey_closing(duck[::480],size=70); duck=np.maximum(duck,np.repeat(dd,480)[:N])   # hold the duck through short pauses
for e in ev:                         # chosen by ear-level review: 'post' trims a line after levelling, 'dk' caps the ducking under it
    i,j=int((e['t']-.05)*SR),int((e['end']+.1)*SR)
    if 'post' in e['o']: k=960; w=np.ones(j-i); w[:k]=np.linspace(0,1,k); w[-k:]=np.linspace(1,0,k); dry[e['ch']][i:j]*=10**(e['o']['post']*w/20)[:len(dry[e['ch']][i:j]),None]
    if 'dk' in e['o']: duck[i:j]=np.minimum(duck[i:j],e['o']['dk'])
for a,b,c in cfg.get('DUCK_CAP',[]): duck[int(a*SR):int(b*SR)]=np.minimum(duck[int(a*SR):int(b*SR)],c)
duck=fftconvolve(duck,np.hanning(9600)/np.hanning(9600).sum(),'same'); D=sum(dry.values())
bg=me*(10**(-duck[:,None]/20)).astype(np.float32); D=D.astype(np.float32)
mix=bg+orig+D*G
json.dump([dict(ch=e['ch'],f=e['f'],t=round(e['t'],2),end=round(e['end'],2),L=round(e['L'],1),g=round(e['g'],1),n=e['n'],fx=e['fx']) for e in ev],open('events.json','w'),indent=0)
for k,v in dry.items(): sf.write(f'stems/{k}.flac',(v*G).astype(np.float32),SR,subtype='PCM_24')
sf.write('stems/_bg.flac',(bg+orig).astype(np.float32),SR,subtype='PCM_24'); sf.write('mix_raw.wav',mix.astype(np.float32),SR,subtype='FLOAT')
print('gain spread per char:'); 
for c in med: print(' ',c,len([1 for e in ev if e['ch']==c]),[round(e['g']) for e in ev if e['ch']==c])
S=sorted(ev,key=lambda e:e['t'])
for a,b in zip(S,S[1:]):
    if a['end']>b['t']+.03: print('overlap %.2f %s(%.2f~%.2f) / %s(%.2f)'%(a['end']-b['t'],a['ch'],a['t'],a['end'],b['ch'],b['t']))
