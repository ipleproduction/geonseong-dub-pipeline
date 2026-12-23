"""Script line against dubbed timing, as Markdown. Usage: timing_table.py <project folder>"""
import json,os,sys
os.chdir(sys.argv[1])
E=sorted(json.load(open('events.json')),key=lambda e:e['t']); L=json.load(open('lines.json',encoding='utf-8'))
used=set()
print('| line | orig start~end | script | dub start~end | d.start | d.end | who |')
for l in L:
    H=[(i,e) for i,e in enumerate(E) if e['t']<l['e']-.05 and e['end']>l['t']+.05 and min(e['end'],l['e'])-max(e['t'],l['t'])>.25*min(e['end']-e['t'],l['e']-l['t'])]
    used|={i for i,_ in H}
    if not H: print(f"| {l['no']} | {l['t']}~{l['e']} | {l['ko']} | NONE | | | |"); continue
    a,b=min(e['t'] for _,e in H),max(e['end'] for _,e in H)
    print(f"| {l['no']} | {l['t']}~{l['e']} | {l['ko']} | {a:.2f}~{b:.2f} | {a-l['t']:+.2f} | {b-l['e']:+.2f} | {'+'.join(sorted({e['ch'] for _,e in H}))} |")
print('events outside script lines:'); [print(e['ch'],e['f'],e['t'],e['end']) for i,e in enumerate(E) if i not in used]
