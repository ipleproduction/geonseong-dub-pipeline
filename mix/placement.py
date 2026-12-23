"""Reads placement.py of a project. T rows: (character, take, source start, source end, film second, options)."""
def load(path='placement.py'):
    T=[]; g={'n':dict(n=1)}
    def P(ch,take,*seg,**o):
        for s in seg: T.append((ch,take,s[0],s[1],s[2],{**o,**(s[3] if len(s)>3 else {})}))
    g['P']=P; exec(compile(open(path,encoding='utf-8').read(),path,'exec'),g); return g,T
