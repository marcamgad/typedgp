import re,random
from math import comb
def load(fs):
    D={}
    for f in fs:
        for l in open(f,encoding='utf-8',errors='replace'):
            m=re.match(r'(feynman-\S+?)\s*(clean|noisy)\s+1\s+(.*)',l)
            if m: D[m[1],m[2]]=[x.rstrip('%*') for x in m[3].split()]
    return D
a=load(['abl0.txt']); b=load(['abl80-clean.txt','abl80-noisy.txt']); print(len(a),len(b)); print(a['feynman-III.15.27','noisy'])
P=sorted({k[0] for k in b}); random.seed(1)
cols={'close fit':0,'finds the law':2,'right structure':4}
for v in('clean','noisy'):
  for n,c in cols.items():
    x=[(float(b[p,v][c])-float(a[p,v][c])) for p in P]
    off=sum(float(a[p,v][c]) for p in P)/len(P); on=sum(float(b[p,v][c]) for p in P)/len(P)
    bs=sorted(sum(random.choices(x,k=len(x)))/len(x) for _ in range(5000)); u=sum(i>0 for i in x); d=sum(i<0 for i in x); m=u+d
    p=min(1,2*sum(comb(m,i) for i in range(min(u,d)+1))/2**m) if m else 1
    print(f'{v:6}{n:16} off {off:5.1f} on {on:5.1f} diff {on-off:+.1f} [{bs[125]:+.0f},{bs[4875]:+.0f}] up {u} down {d} p={p:.3f}')
print('time off',sum(float(v[-2]) for v in a.values()),'on',sum(float(v[-2]) for v in b.values()))
