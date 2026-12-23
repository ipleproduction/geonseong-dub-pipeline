"""Every clip of an Audacity 3/4 project as its own WAV, without Audacity. Usage: cut_takes.py <recording.aup3|aup4> <project folder>

Writes takes/<track>_<clip>.wav, takes/hidden/<...>L.wav and R.wav (audio hidden by trimming: lost lines are often
there) and takes.json with the position of each clip on the timeline. Reads a copy; the recording is never opened for writing.
"""
import sys,os,re,json,shutil,sqlite3,tempfile,numpy as np,soundfile as sf,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from decode_aup import decode
tmp=os.path.join(tempfile.mkdtemp(),'copy.aup'); shutil.copy2(sys.argv[1],tmp)
if os.path.exists(sys.argv[1]+'-wal'): shutil.copy2(sys.argv[1]+'-wal',tmp+'-wal')
db=sqlite3.connect(tmp); os.chdir(sys.argv[2]); os.makedirs('takes/hidden',exist_ok=True)
x=decode(*db.execute('select dict,doc from project').fetchone())
x=re.sub(r'<!DOCTYPE[^>]*>','',x).replace(' xmlns="http://audacity.sourceforge.net/xml/"',''); x=re.sub(r'(<wavetrack[^>]*?gain="[^"]*")([^>]*?) gain=',r'\1\2 gain2=',x); out=[]
def clean(s): return re.sub(r'[^\w-]+','_',s).strip('_') or 'track'
for ti,t in enumerate(ET.fromstring(x).findall('wavetrack')):
    sr=round(float(t.attrib['rate'])); cl=[]
    for c in t.findall('waveclip'):
        q=c.find('sequence'); n=int(q.attrib['numsamples']); b=np.zeros(n,np.float32)
        for w in q.findall('waveblock'):
            f,r=db.execute('select sampleformat,samples from sampleblocks where blockid=?',(int(w.attrib['blockid']),)).fetchone(); assert f==262159,'only 32-bit float recordings are supported'
            d=np.frombuffer(r,'<f4'); s=int(w.attrib['start']); b[s:s+len(d)]=d
        l,r=(round(float(c.attrib[k])*sr) for k in('trimLeft','trimRight')); cl.append((float(c.attrib['offset'])+l/sr,b,l,n-r,c.attrib))
        if float(c.attrib.get('clipStretchRatio',1))!=1 or c.attrib.get('centShift','0')!='0': print('warning: stretched or pitch-shifted clip, exported unprocessed:',c.attrib.get('name'))
    for k,(s,b,i,j,a) in enumerate(sorted(cl,key=lambda z:z[0])):
        name=f"{ti}_{clean(t.attrib['name'])}_{k:02d}"; y=b[i:j]
        if not len(y): continue
        sf.write(f'takes/{name}.wav',y,sr,subtype='FLOAT')
        for tag,h in(('L',b[:i]),('R',b[j:])):
            if len(h)>sr and abs(h).max()>.02: sf.write(f'takes/hidden/{name}{tag}.wav',h,sr,subtype='FLOAT')
        out.append(dict(take=name,track=t.attrib['name'],start=round(s,3),dur=round(len(y)/sr,3),clipped=int((abs(y)>=.999).sum()))); print(out[-1])
json.dump(out,open('takes.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
