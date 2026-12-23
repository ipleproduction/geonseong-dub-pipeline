"""A 24-second synthetic project, so that everything after the GPU steps can be tried without real footage.

Usage: make_example.py <new folder>      The "voices" are buzzing tones, the script is invented.
"""
import json,os,subprocess,sys,numpy as np,soundfile as sf
os.makedirs(sys.argv[1]); os.chdir(sys.argv[1]); [os.makedirs(d) for d in('audio','video','takes')]
SR=48000; D=24; rng=np.random.default_rng(1); t=np.arange(D*SR)/SR
def voice(sec,f0,seed):                             # syllables of a filtered pulse train
    r=np.random.default_rng(seed); n=int(sec*SR); u=np.arange(n)/SR; ph=np.cumsum(f0*(1+.05*np.sin(2*np.pi*3*u)))/SR; x=sum(np.sin(2*np.pi*k*ph)/k for k in range(1,18))
    syl=np.interp(u,np.arange(0,sec+.2,.1),r.uniform(.25,1,int(sec/.1)+3)[:len(np.arange(0,sec+.2,.1))]); e=np.minimum(1,np.minimum(u,sec-u)/.03); return (.12*x*syl*e).astype(np.float32)
L=[(1,1.0,3.0,'토끼','저기, 이 당근 네 거야?','Hey, is this carrot yours?'),(2,3.6,5.2,'거북이','아니, 내 건 훨씬 느려.','No, mine is much slower.'),(3,6.0,8.4,'토끼(독백)','당근이 어떻게 느리지?','How can a carrot be slow?'),
(4,12.5,14.3,'아나운서','속보입니다. 당근이 사라졌습니다.','Breaking news. The carrot is gone.'),(5,15.0,15.8,'토끼','뭐라고?!','What?!'),(6,17.0,19.5,'거북이','거봐, 결국 출발했잖아.','See, it finally left.')]
json.dump([dict(no=a,t=b,e=c,spk=d,ko=e,src=f) for a,b,c,d,e,f in L],open('lines.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(dict(title='느린 당근 더빙 대본',subtitle='예제',store_key='slow-carrot-v1',duration_s=D,scenes=[dict(t=0,title='들판'),dict(t=12,title='뉴스')],actors={'배우 1':['토끼'],'배우 2':['거북이','아나운서']},alias={'토끼(독백)':'토끼'},group={},hint=''),open('project.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
music=np.stack([.03*np.sin(2*np.pi*220*t)*(1+np.sin(2*np.pi*.5*t))+.004*rng.standard_normal(len(t)),.03*np.sin(2*np.pi*277*t)*(1+np.cos(2*np.pi*.5*t))+.004*rng.standard_normal(len(t))],1).astype(np.float32); full=music.copy()
for no,a,b,*_ in L: v=voice(b-a,150,no); full[int(a*SR):int(a*SR)+len(v)]+=v[:,None]
sf.write('audio/original.wav',full,SR,subtype='PCM_16'); sf.write('audio/background.wav',music,SR,subtype='PCM_16')
for name,f0,parts in(('rabbit',260,((1,2.1),(4,2.3),(8,.7))),('turtle',120,((1,1.7),(4,2.4))),('anchor',180,((1,1.9),))):
    x=(.0004*rng.standard_normal(int(10*SR))).astype(np.float32)
    for i,(s,d) in enumerate(parts): v=voice(d,f0,i+9); x[int(s*SR):int(s*SR)+len(v)]+=v*.6
    sf.write(f'takes/{name}.wav',x,SR,subtype='FLOAT')
open('placement.py','w',encoding='utf-8').write("""# P(character, take, (source start, source end, film second, options), ..., fx=space)
P('rabbit','rabbit',(1,3.1,1.0,dict(r=1.05)),(4,6.3,6.0),(8,8.7,15.0,dict(db=2)))
P('turtle','turtle',(1,2.7,3.6),(4,6.4,17.0))
P('anchor','anchor',(1,2.9,12.5,dict(r=1.05)),fx='tv')
PITCH={'rabbit':2**(1/12)}                                  # one semitone up
SPACE_FX=dict(tv='highpass=f=200:p=2,lowpass=f=6500:p=2')   # an ffmpeg filter per space
""")
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'testsrc2=s=1280x720:r=24:d={D}','-c:v','libx264','-pix_fmt','yuv420p','video/original.mp4'],check=True); print('example project in',os.getcwd())
