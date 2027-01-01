# the advice in the refusals is followed to the letter; where it offers a choice, the true one is taken
import sys,shlex; from g4 import *
import traps,gen4
which,seed,part=sys.argv[1],int(sys.argv[2]),sys.argv[3]; a,b=map(int,part.split('/'))
C=[c for c in (traps.make(2600,seed) if which=='traps' else gen4.make(3200,seed)) if ('true options=-' in c.note or 'true options=k' in c.note if which=='traps' else c.note.startswith('bare'))][a::b]
run=exe('new.exe'); n=[0,0,0]; os.makedirs(os.path.join(HERE,'files','adv'+which),exist_ok=True)
def sets(o,k,v):
    o=list(o)
    if k in o: o[o.index(k)+1]=v
    else: o+=[k,v]
    return o
def one(ic):
    i,c=ic; p=os.path.join(HERE,'files','adv'+which,'%d_%d.dat'%(a,i)); open(p,'wb').write(c.data); o=list(c.opts); s=re.search(r"sep='(.*?)' dec=(.)",c.note); sep=s.group(1).replace('\\t','\t'); d=s.group(2); H=[]
    for st in range(4):
        rc,out,e=run(p,o)
        if rc==0: j=judge(Case(c.id,c.data,c.truth,o,None,c.drop,None,c.alts,c.note),rc,out,e); return c,o,H,j,e
        m=(out+e).split('\n')[0].strip(); H.append(m); q=list(o); g=re.search(r'say --skip (\d+) --names "(.*?)"',m)
        if g: q=sets(sets(q,'--skip',g.group(1)),'--names',g.group(2))
        elif '--decimal' in m: q=sets(q,'--decimal','comma' if d==',' else 'point')
        elif '--separator semicolon' in m or '--separator tab' in m: 
            q=sets(q,'--separator',{';':'semicolon','\t':'tab'}.get(sep,'semicolon'))
            if sep not in';\t': return c,o,H,('stop',''),''
        elif '--drop-missing' in m and '--drop-missing' not in q and 'missing' in m: q.append('--drop-missing')
        elif 'use --separator blanks with --names' in m and re.search('head=(names|none|numbers)',c.note) is not None and 0: pass
        if q==o: return c,o,H,('stop',''),''
        o=q
    return c,o,H,('stop',''),''
k={}
with ThreadPoolExecutor(3) as ex:
    for c,o,H,j,e in ex.map(one,enumerate(C)):
        if not H: continue
        k[j[0]]=k.get(j[0],0)+1
        if j[0]=='FAIL': print('FAIL',c.data[:130],o,'|',H[-1][:150],'|',j[1][:200],'|',c.note)
print(which,len(C),'followed',k)
