"""4 fps contact sheets labelled with the time, the dub speaker and whether the original voice is active. Usage: contact_sheets.py <project folder>"""
import json,os,sys,subprocess,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
from concurrent.futures import ThreadPoolExecutor
os.chdir(sys.argv[1]); os.makedirs('sheets',exist_ok=True); E=json.load(open('events.json')); fps=4; W,H=240,136
v=(sf.read('audio/original.wav',dtype='float32')[0]-sf.read('audio/background.wav',dtype='float32')[0]).mean(1); n=SR=48000
raw=subprocess.run(['ffmpeg','-v','error','-i','video/original.mp4','-vf',f'fps={fps}:start_time=0:round=down,scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
F=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3); print(len(F)); ft=ImageFont.load_default(17)
def sheet(k):
    im=Image.new('RGB',(W*10,(H+22)*9),'black'); d=ImageDraw.Draw(im)
    for q in range(90):
        i=k*90+q
        if i>=len(F): break
        t=i/fps; x,y=q%10*W,q//10*(H+22); im.paste(Image.fromarray(F[i]),(x,y)); s=v[int(t*n):int((t+.25)*n)]; o=len(s) and 20*np.log10(np.sqrt((s**2).mean())+1e-9)>-45
        who=[e['ch'] for e in E if e['t']<t+.125 and e['end']>t]; d.text((x+3,y+H+1),f"{t:.2f}",font=ft,fill='white'); d.text((x+68,y+H+1),'ORIG' if o else '-',font=ft,fill='orange'); d.text((x+120,y+H+1),'+'.join(sorted(set(who))),font=ft,fill='#5f5')
    im.save(f'sheets/{k:02d}_{k*90//fps}-{(k+1)*90//fps}s.jpg',quality=80)
with ThreadPoolExecutor(4) as ex: list(ex.map(sheet,range(-(-len(F)//90))))
