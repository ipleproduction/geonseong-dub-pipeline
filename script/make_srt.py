"""Subtitles from lines.json. Usage: make_srt.py <project folder> <field: ko or src> <out.srt>"""
import sys,json,os
L=json.load(open(os.path.join(sys.argv[1],'lines.json'),encoding='utf-8')); D=json.load(open(os.path.join(sys.argv[1],'project.json'),encoding='utf-8'))['duration_s']
def ts(t): t=round(t*1000); return f"{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}"
with open(sys.argv[3],'w',encoding='utf-8-sig',newline='\r\n') as f:
    for i,l in enumerate(L):
        e=min(max(l['e']+.3,l['t']+1),(L[i+1]['t'] if i+1<len(L) else D)-.02); f.write(f"{i+1}\n{ts(l['t'])} --> {ts(e)}\n{l[sys.argv[2]]}\n\n")
