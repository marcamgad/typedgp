"""details.py EXE: alter every single detail of honest entries; no command may repair, show or build on what --audit does not confirm."""
import sys,json,copy,subprocess,os,collections
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath(sys.argv[1]); T='t-'+os.path.basename(X); os.makedirs(T,exist_ok=True)
C=['forall x : real. x^2 >= x','forall x : real. (x + 1)^2 = x^2 + 2 * x + 1','forall y : real. y / y = 1','forall x : real. sin(x) <= x^2 + 2','forall x : real, y : real. x / y + 1 = (x + y) / y']
def run(f,*a):
    p=subprocess.run([X,*a,'--registry',f],capture_output=True,text=True,encoding='utf-8'); return p.returncode,p.stdout+p.stderr
def load(f): return json.load(open(f,encoding='utf-8'))
def dump(d,f): open(f,'w',encoding='utf-8',newline='\n').write(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def bend(v):
    if isinstance(v,bool): return [not v]
    if isinstance(v,int): return [v+1]
    if isinstance(v,str): return [v+' x', {'conjectured':'symbolically derived','refuted':'conjectured'}.get(v,'refuted')]
    if isinstance(v,list): return [v+['x /= 1'],[]]
    return []
def paths(o,p=()):
    for k,v in (o.items() if isinstance(o,dict) else enumerate(o)):
        yield p+(k,),v
        if isinstance(v,(dict,list)): yield from paths(v,p+(k,))
def put(d,p,v,drop=False):
    d=copy.deepcopy(d); o=d
    for k in p[:-1]: o=o[k]
    if drop: del o[p[-1]]
    else: o[p[-1]]=v
    return d
jobs=[]
for n,c in enumerate(C):
    f=f'{T}/h{n}.json'
    if os.path.exists(f): os.remove(f)
    run(f,'--conjecture',c); h=load(f); jobs.append(('honest',c,h))
    e=h['entries'][0]
    for p,v in paths(e):
        for w in bend(v): jobs.append((f'{p}={w!r}',c,put(h,('entries',0)+p,w)))
        jobs.append((f'{p} removed',c,put(h,('entries',0)+p,None,True)))
    if 'warnings' not in e: jobs.append(('warnings added',c,put(h,('entries',0,'warnings'),['x /= 1'])))
    d=copy.deepcopy(h); d['entries'][0]['history']*=2; jobs.append(('history twice',c,d))
def one(j):
    n,(what,c,d)=j; f=f'{T}/r{n}.json'; dump(d,f); a,t=run(f,'--audit'); out=[]
    st=d['entries'][0].get('statement')
    for cmd in (['--conjecture',st if isinstance(st,str) else c],['--investigate']):
        dump(d,f); b=open(f,'rb').read(); r,u=run(f,*cmd); same=open(f,'rb').read()==b
        if st!=c and cmd[0]=='--conjecture': continue
        refused='error:' in u and 'Saved' not in u
        if a==0: out.append('works' if r==0 or 'left as it was' in u else 'BAD honest refused')
        else: out.append('refused' if refused and same and r==1 else 'not confirmed' if r==1 and same and 'NOT CONFIRMED' in u else f'BAD {cmd[0]} exit {r} same {same}')
    return what,c,out
R=list(ThreadPoolExecutor(6).map(one,enumerate(jobs)))
print(len(R),collections.Counter(o for _,_,x in R for o in x))
for w,c,x in [r for r in R if any(o.startswith('BAD') for o in r[2])][:12]: print(w[:80],'|',c,'|',x)
