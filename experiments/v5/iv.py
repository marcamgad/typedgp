import random,subprocess,sys
from fractions import Fraction as F
import mpmath as mp
mp.mp.dps=120; R=random.Random(5); L=[];T=[]
fs=['sin','cos','exp','log','sqrt','zeta']
for i in range(36000):
    f=fs[i%6]; 
    if f=='zeta':
        if i%12>5: continue
        x=F(R.randint(-150,400),R.choice([1,3,7,10]))
        if x==1: continue
    else:
        e=R.choice([-300,-20,-3,-1,0,0,1,1,2,2,3,6,9]); x=F(R.randint(-10**17,10**17),10**16)*F(10)**e
        if f in('log','sqrt'): x=abs(x)
        if f=='exp' and abs(x)>700: x=x/F(10)**max(0,e-1); 
        if f=='exp' and abs(x)>700: continue
        if x==0: continue
    n=f"({x.numerator}/{x.denominator})" ; L.append(f"{f}({n})"); m=mp.mpf(x.numerator)/x.denominator
    with mp.workdps(120 if abs(m)>1e-50 else 420): T.append((f,x,getattr(mp,f)(mp.mpf(x.numerator)/x.denominator)))
open('in.txt','w').write('\n'.join(L)+'\n'); out=subprocess.run(['./iv.exe'],capture_output=True,text=True,encoding='utf-8').stdout.splitlines()
print(len(L),len(out)); from collections import Counter; C=Counter(); W={}
def fr(s): a,b=s.replace('(','').replace(')','').split('%'); return mp.mpf(int(a))/int(b)
mp.mp.dps=420
for (f,x,v),o in zip(T,out):
    if '|' not in o: C[f,'parse']+=1; continue
    a,b=o.split('|')
    for k,s in(('double',a),('ball',b)):
        if s=='none': C[f,k,'none']+=1; continue
        p=s.split(';'); lo,hi=fr(p[0]),fr(p[1]); tol=abs(v)*mp.mpf(10)**-110
        ok=lo-tol<=v<=hi+tol; C[f,k,'holds' if ok else 'MISSES']+=1
        if not ok and C[f,k,'MISSES']<3: print(f,k,float(x),lo,hi,v)
        if v!=0: W.setdefault((f,k),[]).append(float((hi-lo)/abs(v)))
for k in sorted(C): print(k,C[k])
for k,w in sorted(W.items()): w.sort(); print(k,'relative width median %.1e worst %.1e'%(w[len(w)//2],w[-1]))
