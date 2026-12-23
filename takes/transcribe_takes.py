"""Speech segments of every take with the words in them (GPU). Usage: transcribe_takes.py <project folder> <language> [context prompt]

Prints a table to build placement.py from. Whisper drops or merges retakes when it gets context, hence the settings.
"""
import sys,os,glob,json,subprocess,numpy as np
from faster_whisper import WhisperModel
os.chdir(sys.argv[1]); m=WhisperModel('large-v3',device='cuda',compute_type='float16'); out={}
for f in sorted(glob.glob('takes/*.wav')+glob.glob('takes/hidden/*.wav')):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af','highpass=f=80','-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
    S,_=m.transcribe(x,language=sys.argv[2],word_timestamps=True,condition_on_previous_text=False,vad_filter=True,vad_parameters=dict(min_silence_duration_ms=250,speech_pad_ms=150,threshold=.35),initial_prompt=sys.argv[3] if len(sys.argv)>3 else None)
    W=[(w.start,w.end,w.word) for s in S for w in s.words]; r=20*np.log10(np.sqrt((x[:len(x)//160*160].reshape(-1,160)**2).mean(1))+1e-9); G=[]
    for i in np.flatnonzero(r>-50):
        if G and i-G[-1][1]<=22: G[-1][1]=i
        else: G.append([i,i])
    k=os.path.basename(f)[:-4]; out[k]=[]; print('#',k)
    for a,b in G:
        if b-a<6: continue
        a,b=a/100,(b+1)/100; t=''.join(w[2] for w in W if a-.15<=(w[0]+w[1])/2<b+.15); out[k].append([a,b,t]); print(f'  {a:.2f}-{b:.2f} {r[int(a*100):int(b*100)].max():.0f} dB {t}')
json.dump(out,open('segments.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
