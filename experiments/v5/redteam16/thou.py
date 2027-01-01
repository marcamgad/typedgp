# numbers written with thousands marks as German, American, Swiss, French programs do
import random; from g4 import *
from traps import SN
def make(n,seed):
    r=random.Random('thou %d'%seed); out=[]
    for i in range(n):
        st,tm,d=r.choice([('German','.',','),('German','.',','),('American',',','.'),('Swiss',"'",'.'),('French','\u202f',','),('blank',' ',',')]); s=r.choice('\t\t; ,|/'); w=r.choice([2,2,3]); h=r.choice([1,2,3,5]); dg=r.choice([0,0,0,2,3]); col=[r.choice([0,dg]) for _ in range(w)]; big=[r.random()<.6 for _ in range(w)]
        if d==',' and s==',' and dg: continue
        V=[[round(r.choice([1,1,1,-1])*(r.uniform(1000,99999) if big[c] else r.uniform(0,999)),col[c]) for c in range(w)] for _ in range(h)]
        f=lambda x,c:('{:,.%df}'%col[c]).format(x).replace(',','\0').replace('.',d).replace('\0',tm)
        V=[[float('%.*f'%(col[c],x)) for c,x in enumerate(v)] for v in V]; G=[[f(x,c) for c,x in enumerate(v)] for v in V]
        q=lambda x:'"%s"'%x if s in x else x
        hd=r.random()<.5; nm=list('abc'[:w]) if hd else None
        t=(s.join('"%s"'%x if s==' ' else x for x in nm)+'\n' if hd else '')+'\n'.join(s.join(q(x) for x in g) for g in G)+'\n'
        for o in([],['--separator',SN[s]],['--separator',SN[s],'--decimal','comma' if d==',' else 'point'],['--decimal','comma' if d==',' else 'point']):
            out.append(Case('th%d-%d'%(seed,i),t,V,o+([] if hd else ['--vars',','.join('pqr'[:w-1])]),nm,0,None,[],'%s sep=%r whole=%s opts=%s tail'%(st,s,not any(col),o[::2])))
    return out
