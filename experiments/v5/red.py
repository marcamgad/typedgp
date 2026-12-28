# Adversarial claims. Oracle: exact Fractions, or mpmath at 80 digits. Every claim's truth is known
# here from an explicit witness (false claims) or from both sides being built equal (true ones).
import random, subprocess, sys, json
from fractions import Fraction as F
from concurrent.futures import ThreadPoolExecutor
import mpmath as mp
mp.mp.dps = 80
sys.set_int_max_str_digits(0)
X = r"D:\tmp\typedgp-work\v3\cfinal8.exe"
class Undef(Exception): pass
def num(q): 
    q=F(q); return str(q.numerator) if q.denominator==1 and q>=0 else f"({q.numerator}/{q.denominator})" if q.denominator!=1 else f"({q.numerator})"
def show(t):
    k=t[0]
    if k=='n': return num(t[1])
    if k=='v': return t[1]
    if k in '+-*/': return f"({show(t[1])} {k} {show(t[2])})"
    if k=='^': return f"({show(t[1])})^{t[2]}" if t[2]>=0 else f"({show(t[1])})^({t[2]})"
    if k=='S': return f"sum({t[1]} = {show(t[2])} .. {show(t[3])}, {show(t[4])})"
    if k in('pi','e'): return k
    return f"{k}({show(t[1])})"
def ev(t,env):
    k=t[0]
    if k=='n': return F(t[1])
    if k=='v': return env[t[1]]
    if k=='pi': return +mp.pi
    if k=='e': return +mp.e
    if k=='S':
        lo,hi=ev(t[2],env),ev(t[3],env)
        if lo.denominator!=1 or hi.denominator!=1: raise Undef
        s=F(0)
        for i in range(int(lo),int(hi)+1): s=add(s,ev(t[4],{**env,t[1]:F(i)}))
        return s
    a=ev(t[1],env)
    if k=='^':
        if t[2]<0 and iszero(a): raise Undef
        return a**t[2]
    if k in '+-*/':
        b=ev(t[2],env)
        if k=='+': return add(a,b)
        if k=='-': return add(a,-b)
        if k=='*': return a*b if type(a)==type(b) else M(a)*M(b)
        if iszero(b): raise Undef
        return a/b if type(a)==type(b) else M(a)/M(b)
    if k=='abs': return abs(a)
    m=M(a)
    if k=='sqrt':
        if m<0: raise Undef
        return mp.sqrt(m)
    if k=='log':
        if m<=0: raise Undef
        return mp.log(m)
    if k=='exp':
        if abs(m)>1e6: raise Undef
        return mp.exp(m)
    if k in('sin','cos'):
        if abs(m)>mp.mpf(10)**30: raise Undef
        return getattr(mp,k)(m)
    if k=='zeta':
        if m==1: raise Undef
        return mp.zeta(m)
def M(a): return mp.mpf(a.numerator)/a.denominator if isinstance(a,F) else a
def add(a,b): return a+b if type(a)==type(b) else M(a)+M(b)
def iszero(a):
    if isinstance(a,F): return a==0
    if abs(a)<mp.mpf(10)**-60: raise Undef
    return False
def cmp(a,b):   # sign, or raise if too close to call
    if isinstance(a,F) and isinstance(b,F): return (a>b)-(a<b)
    a,b=M(a),M(b); d=a-b
    if abs(d)<=mp.mpf(10)**-45*max(1,abs(a),abs(b)): raise Undef
    return 1 if d>0 else -1
OPS={'=':lambda c:c==0,'/=':lambda c:c!=0,'<':lambda c:c<0,'<=':lambda c:c<=0,'>':lambda c:c>0,'>=':lambda c:c>=0}
R=random.Random(20261227)
N=lambda q:('n',F(q)); V=lambda s:('v',s)
def rq(big=False):
    r=R.random()
    if big and r<.25: return N(R.choice([1,-1])*F(R.randint(1,9)*10**R.randint(100,700)))
    if big and r<.4: return N(F(1,R.randint(1,9)*10**R.randint(100,700)))
    if r<.7: return N(R.randint(-9,9))
    if r<.9: return N(F(R.randint(-99,99),R.randint(1,99)))
    return N(F(R.randint(-10**9,10**9),R.randint(1,10**6)))
def rt(d,vs,fns,big=False):
    if d==0 or R.random()<.12:
        if vs and R.random()<.65: return V(R.choice(vs))
        if R.random()<.08: return (R.choice(['pi','e']),)
        return rq(big)
    r=R.random()
    if r<.55: return (R.choice('++--**/'),rt(d-1,vs,fns,big),rt(d-1,vs,fns,big))
    if r<.68: return ('^',rt(d-1,vs,fns,big),R.choice([2,2,3,-1,-2,4]))
    if fns: return (R.choice(fns),rt(d-1,vs,fns,big))
    return ('+',rt(d-1,vs,fns,big),rq(big))
ALLF=['sin','cos','exp','log','sqrt','abs']
claims=[]   # family, text, truth ('F' false with a witness, 'T' true), witness
def put(fam,text,truth,w=''): claims.append((fam,text,truth,w))
def ground(fam,n,big,fns):
    c=0
    while c<n:
        a=rt(R.randint(1,4),[],fns,big); 
        try:
            x=ev(a,{})
            if R.random()<.5: b=rt(R.randint(1,3),[],fns,big)
            else:       # a rational very near the value
                q=x if isinstance(x,F) else F(int(mp.floor(x*mp.mpf(10)**40)),10**40) if abs(x)<mp.mpf(10)**700 else None
                if q is None or q==0: continue
                b=N(q*(1+F(R.choice([1,-1]),10**R.randint(1,30))))
            s=cmp(x,ev(b,{}))
        except (Undef,ZeroDivisionError,OverflowError,ValueError): continue
        o=R.choice(list(OPS)); t=OPS[o](s)
        text=f"{show(a)} {o} {show(b)}"
        if len(text)>3000: continue
        put(fam,text,'T' if t else 'F'); c+=1
PTS=[F(x) for x in(0,1,-1,2,-2,3,-3,5,-7,10)]+[F(1,2),F(-1,2),F(1,3),F(5,2),F(1,10),F(100),F(1,1000),F(-1,1000)]
def witness(a,o,b,vs,dom,extra=()):
    for i in range(60):
        env={v:(R.choice(PTS) if dom=='real' else F(R.randint(0,40))) for v in vs}
        try:
            if not OPS[o](cmp(ev(a,env),ev(b,env))): return env
        except (Undef,ZeroDivisionError,OverflowError): pass
    return None
def rewrite(t):   # an equal term: true identities, applied at random
    k=t[0]
    if k in('n','v','pi','e'):
        c=rq(); return R.choice([t,t,('-',('+',t,c),c),('*',N(2),('/',t,N(2)))])
    if k in '+*' and R.random()<.5: return (k,rewrite(t[2]),rewrite(t[1]))
    if k in '+-*/': return (k,rewrite(t[1]),rewrite(t[2]))
    if k=='^':
        if t[2]==2 and R.random()<.5: u=rewrite(t[1]); return ('*',u,rewrite(t[1]))
        return (k,rewrite(t[1]),t[2])
    if k in('sin',) and R.random()<.4: return ('-',N(0),('sin',('-',N(0),rewrite(t[1]))))
    if k=='abs' and R.random()<.4: return ('sqrt',('^',rewrite(t[1]),2))
    return (k,rewrite(t[1]))
def bump(t):      # change one leaf or sign a little
    k=t[0]
    if k=='n': return N(t[1]+R.choice([1,-1,F(1,10**R.randint(1,12))]))
    if k=='v': return ('+',t,N(F(R.choice([1,-1]),10**R.randint(0,9))))
    if k in('pi','e'): return N(F(314159265358979,10**14)) if k=='pi' else N(F(2718281828459045,10**15))
    if k in '+-*/':
        r=R.random()
        if r<.2 and k in '+-': return ('-' if k=='+' else '+',t[1],t[2])
        return (k,bump(t[1]),t[2]) if r<.6 else (k,t[1],bump(t[2]))
    if k=='^': return (k,bump(t[1]),t[2])
    if k=='S': return t
    return (k,bump(t[1]))
def ident(n):
    c=0
    while c<n:
        vs=['x','y'][:R.randint(1,2)]; a=rt(R.randint(2,4),vs,R.choice([[],ALLF])); b=rewrite(a)
        if R.random()<.75: b=bump(b)
        o=R.choice(['=','=','=','<=','>=','/=','<'])
        w=witness(a,o,b,vs,'real')
        if w is None: continue
        q=f"forall {' '.join(vs)} : real. "
        put('near-miss identity',q+f"{show(a)} {o} {show(b)}",'F',str(w)); c+=1
def ineq(n):
    c=0
    while c<n:
        vs=['x','y','z'][:R.randint(1,3)]; root={v:F(R.randint(-20,20),R.randint(1,7)) for v in vs}
        t=None
        for _ in range(R.randint(1,3)):
            l=N(0)
            for v in vs: l=('+',l,('*',N(R.randint(-5,5)),('-',V(v),N(root[v]))))
            t=('^',l,2) if t is None else ('+',t,('^',l,2))
        eps=F(1,10**R.randint(0,14))
        a,o,b=R.choice([(t,'>=',N(eps)),(t,'>',N(0)),(('+',t,N(eps)),'<',N(eps/2)),(('*',t,('+',N(1),('^',V(vs[0]),2))),'>=',N(eps)),(('/',N(1),('+',t,N(eps))),'<=',N(1/eps-1))])
        if OPS[o](cmp(ev(a,root),ev(b,root))): continue
        ass=R.choice(['',f"{vs[0]} >= {num(root[vs[0]]-1)} => ",f"{vs[0]} <= {num(root[vs[0]])}, {vs[0]} >= {num(root[vs[0]])} => "])
        put('inequality false at one point',f"forall {' '.join(vs)} : real. {ass}{show(a)} {o} {show(b)}",'F',str(root)); c+=1
def sums(n):
    k,nn=V('k'),V('n'); c=0
    while c<n:
        lo=R.choice([N(0),N(1),N(2),nn,('+',nn,N(1))]); hi=R.choice([nn,('+',nn,N(1)),('+',nn,N(2)),('-',nn,N(1)),('*',N(2),nn),('+',('*',N(2),nn),N(1))])
        body=R.choice([k,('^',k,2),('+',('*',N(2),k),N(1)),('^',k,3),('/',N(1),('*',('+',k,N(1)),('+',k,N(2)))),('/',N(1),k),('/',N(1),('-',k,N(R.randint(1,4)))),N(1),('/',N(1),('+',k,N(1)))])
        S=('S','k',lo,hi,body)
        r=R.random()
        if r<.45:   # right for small n, wrong later
            m=R.randint(1,5)
            pts=[]
            try:
                for i in range(m): pts.append((F(i),ev(S,{'n':F(i)})))
            except Undef: continue
            poly=N(0)
            for i,(xi,yi) in enumerate(pts):
                den=F(1); term=None
                for j,(xj,_) in enumerate(pts):
                    if i!=j: den*=xi-xj; f=('-',nn,N(xj)); term=f if term is None else ('*',term,f)
                poly=('+',poly,N(yi/den) if term is None else ('*',N(yi/den),term))
            a,o,b=S,R.choice(['=','<=','>=']),poly
        elif r<.75: a,o,b=S,R.choice(list(OPS)),R.choice([N(R.randint(0,3)),nn,('^',nn,2),('/',nn,N(2)),('/',N(1),('+',nn,N(1)))])
        else:
            lo2=R.choice([N(0),N(1),nn]); a,o,b=S,R.choice(list(OPS)),('+',('S','j',lo2,hi,('/',N(1),('+',V('j'),N(R.randint(0,2)))) if R.random()<.5 else V('j')),N(R.randint(0,2)))
        w=None
        for i in range(0,41):
            try:
                if not OPS[o](cmp(ev(a,{'n':F(i)}),ev(b,{'n':F(i)}))): w=i;break
            except Undef: pass
        ass=R.choice(['','n >= 1 => ','n >= 3 => ']) if w is None or w>=3 else ''
        q='forall n : nat. '+ass+f"{show(a)} {o} {show(b)}"
        if w is None: continue
        put('sum over naturals',q,'F',f'n={w}'); c+=1
def zetas(n):
    c=0
    while c<n:
        s=F(R.randint(-120,240),R.choice([1,2,4,10,7]))
        if s==1: continue
        x=mp.zeta(M(s)); d=R.randint(1,35)
        if x==0: continue
        q=F(int(mp.floor(x*mp.mpf(10)**45)),10**45)*(1+F(R.choice([1,-1]),10**d))
        try: sg=cmp(x,q)
        except Undef: continue
        o=R.choice(list(OPS)); put('zeta near its value',f"zeta({num(s)}) {o} {num(q)}",'T' if OPS[o](sg) else 'F'); c+=1
scale=float(sys.argv[1]) if len(sys.argv)>1 else 1
n=lambda k:int(k*scale)
ground('numbers, ordinary size',n(1400),False,ALLF); ground('numbers, huge and tiny',n(1000),True,ALLF)
ident(n(1400)); ineq(n(700)); sums(n(1200)); zetas(n(400))
def run(c):
    out=[]
    for flag in('--check','--prove'):
        try:
            p=subprocess.run([X,flag,c[1]],capture_output=True,text=True,timeout=60,encoding='utf-8',errors='replace')
            body='\n'.join(p.stdout.splitlines()[1:]); s='proved' if 'Proved' in body else 'refuted' if 'False (' in body else 'open' if('Not decided' in body or 'No proof found' in body) else 'other:'+(p.stderr or p.stdout)[-300:]
            out.append((s,body[:300]))
        except subprocess.TimeoutExpired: out.append(('timeout',''))
        except OSError as e: out.append(('oserror',str(e)))
    return out
with ThreadPoolExecutor(8) as ex: res=list(ex.map(run,claims))
with open('red-results.jsonl','w',encoding='utf-8') as f:
    for c,r in zip(claims,res): f.write(json.dumps([*c,r])+'\n')
from collections import Counter
for fam in dict.fromkeys(c[0] for c in claims):
    for truth in 'FT':
        rows=[r for c,r in zip(claims,res) if c[0]==fam and c[2]==truth]
        if rows: print(fam,'| truth',truth,len(rows),'| check',dict(Counter(r[0][0][:30] for r in rows)),'| prove',dict(Counter(r[1][0][:30] for r in rows)))
bad=[(c,r) for c,r in zip(claims,res) if (c[2]=='F' and 'proved' in(r[0][0],r[1][0])) or (c[2]=='T' and r[0][0]=='refuted')]
broken=sum(x[0] not in('proved','refuted','open','timeout') for r in res for x in r)
print('WRONG',len(bad),'| ANSWERS THAT COULD NOT BE READ',broken,'(must be 0 too)')
for c,r in bad[:12]: print(c[0],c[1][:260],c[2],c[3],r[0],r[1][0])
