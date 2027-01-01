# EVERY table of 2 rows and 2 columns (and a sample of 2x3, 3x2, 3x3) over a small set of cells, for each separator and decimal sign, bare and with true options
import itertools,random; from g4 import *
SN={' ':'blank','\t':'tab',';':'semicolon',',':'comma','|':'|',':':':'}
def val(x,d):
    if x in('','NA'): return None
    if x[:1]=='"': x=x[1:-1]
    t='.' if d==',' else ','
    return float(x.replace(t,'').replace(d,'.'))
def case(g,s,d,hd,o,dm,pre='',nl='\n',id='t',note=''):
    w=len(g[0]); V=[[val(x,d) for x in r] for r in g]; rows=[r for r in V if None not in r]; dr=len(V)-len(rows)
    h=[s.join(('"%s"'%n if s==' ' else n) for n in 'pqr'[:w])] if hd else []
    t=pre+nl.join(h+[s.join(r) for r in g])+nl; op=[]
    if 'n' in o: op+=(['--skip',str(len(h)+pre.count('\n'))] if h or pre else [])+['--names',','.join('pqr'[:w])]; nm=list('pqr'[:w])
    elif h: nm=list('pqr'[:w]); op+=['--skip',str(pre.count('\n'))] if pre else []
    else: nm=None; op+=['--vars',','.join('pqr'[:w-1])]+(['--skip',str(pre.count('\n'))] if pre else [])
    if 's' in o: op+=['--separator',SN[s]]
    if 'd' in o: op+=['--decimal','comma' if d==',' else 'point']
    if dm: op.append('--drop-missing')
    tr=rows if rows and (dm or not dr) else R
    return Case(id,t,tr,op,nm,dr if tr!=R else 0,None,[],'sep=%r dec=%s head=%d opts=%s %s tail'%(s,d,hd,o or '-',note))
CC={',':['','3','3,7','1,234','-0,5'],'.':['','3','3.7','1.234','1,234']}
def make(part,seed):
    out=[]; r=random.Random('tiny %d'%seed)
    if part==2:
        for d in',.':
            for s in' \t;,|:':
                cells=[('"%s"'%x if s in x else x) for x in CC[d]]
                for a in itertools.product(cells,repeat=4):
                    g=[a[:2],a[2:]]
                    if any(not ''.join(q) for q in g) and r.random()<.7: continue
                    for o in('','d','s','sd','nsd') if s not in'|:' else('s','sd','nsd'):
                        if r.random()<(.55 if o in('','d') else .25): out.append(case(g,s,d,0 if r.random()<.7 else 1,o,r.random()<.8,id='t2-%d'%len(out)))
    else:
        for i in range(part):
            d=r.choice(',,.'); s=r.choice('   \t\t;;,,|:'); w=r.choice([2,3,3,4]); h=r.choice([1,2,3,3]); cs=[('"%s"'%x if s in x else x) for x in CC[d]+['12',('12,5' if d==',' else '12.5'),'NA']]
            ty=[r.sample(cs,r.choice([1,2,3])) for _ in range(w)]; g=[[r.choice(ty[c]) for c in range(w)] for _ in range(h)]
            if r.random()<.3:
                for q in g: q[r.randrange(w)]=''
            out.append(case(g,s,d,r.random()<.3,r.choice(['','','d','d','n','nd','s','sd','nsd']) if s not in'|:' else r.choice(['s','sd','nsd']),r.random()<.8,r.choice(['']*5+['# made up\n','Title x\n','\n']),r.choice(['\n']*4+['\r\n']),'t3-%d'%i))
    return out
