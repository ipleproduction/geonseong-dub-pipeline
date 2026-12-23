"""Exact start and end of every original line by phoneme-level forced alignment (torchaudio MMS_FA, GPU).

Usage: force_align.py <separated voices.wav> <lines.json>
Every line needs "src" (the original wording, Latin script; romanise other languages first). Writes t and e in place.
Subtitle timings are too loose for dubbing; run this on the voices from the separation step. Lines scoring low
(shouts, overlaps, numbers) are listed: set t and e by hand and mark them "fixed": true, and they are left alone.
"""
import sys,json,re,subprocess,numpy as np,torch,torchaudio
L=json.load(open(sys.argv[2],encoding='utf-8')); B=torchaudio.pipelines.MMS_FA; m=B.get_model(with_star=True).cuda(); D=B.get_dict(star='*')
x=torch.from_numpy(np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()); x=x/x.abs().max(); E=[]
for a in range(0,len(x),16000*20):              # 20 s blocks with 2 s of context
    s=max(0,a-32000); e=min(len(x),a+16000*22)
    with torch.inference_mode(): em,_=m(x[s:e][None].cuda())
    f0=(a-s)//320; E.append(em[0,f0:f0+min(1000,(min(len(x),a+16000*20)-a)//320)].cpu())
E=torch.cat(E); tok=[];own=[]
for i,l in enumerate(L):
    tok.append(D['*']); own.append(None)         # * absorbs noise between lines
    for c in ''.join(re.findall(r"[a-z']+",l['src'].lower())):
        if c in D: tok.append(D[c]); own.append(i)
tok.append(D['*']); own.append(None)
al,sc=torchaudio.functional.forced_align(E[None],torch.tensor([tok]),blank=0); r={}
for s,o in zip(torchaudio.functional.merge_tokens(al[0],sc[0].exp()),own):
    if o is not None: r.setdefault(o,[]).append((s.start*.02,s.end*.02,float(s.score)))
for i,l in enumerate(L):
    if l.get('fixed') or i not in r: continue
    v=r[i]; q=sum(z[2] for z in v)/len(v); l['t'],l['e']=round(max(0,v[0][0]-.04),2),round(v[-1][1],2)
    if q<.5: print(f"check line {l['no']}: score {q:.2f}, {l['t']}-{l['e']} {l['src'][:50]}")
for a,b in zip(L,L[1:]):
    if a['t']>=b['t']: print('order problem at line',b['no'])
    a['e']=min(a['e'],b['t']) if b['t']>a['t'] else a['e']
json.dump(L,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1); print(len(L),'lines written')
