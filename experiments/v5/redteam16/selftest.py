# a small correct reader of my own must pass on the plain files; ten planted mistakes must each be caught
import csv,re
from g4 import *
import edit1
MISS={'','NA','NaN','nan','-','#N/A','#NV','n/a','-nan','..','...','null','1.#QNAN','****'}
def reader(bug):
    def rd(path,opts):
        t=open(path,'rb').read().decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n'); L=[l for l in t.split('\n') if l.strip()]
        com=[l for l in L if re.match('# +[A-Za-z]',l)]; assert not any(re.match('#[^ -]',l) for l in L if '#N' not in l[:2]) or bug=='strike'; L=[l for l in L if not l.startswith('# ') and not l.startswith('#-')] if bug!='strike' else [l.lstrip('# ') for l in L if not re.match('#.*[A-Za-z-]{2}',l)]
        s=';' if ';' in L[0] else '\t' if '\t' in L[0] else ',' if ',' in L[0] else None
        G=[next(csv.reader([l],delimiter=s)) if s else l.split() for l in L]
        if bug=='collapse': G=[[c for c in g if c] for g in G]
        O=dict(zip(opts[:-1],opts[1:])); comma=s in(';','\t')
        def f(c):
            c=c.strip().replace('\u2212','-')
            if c in MISS: return None
            if comma: c=c.replace('.','').replace(',','.') if bug=='group' else c.replace(',','.')
            if bug=='abs': c=c.lstrip('-')
            if not re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?',c): raise ValueError(c)
            v=float(c); return round(v,2) if bug=='round' else v
        try: [f(c) for c in G[0]]; hd=None
        except ValueError: hd=G.pop(0)
        w=len(G[0]); assert all(len(g)==w for g in G); order=list(range(w))
        if hd:
            if len(hd)==w+1 and hd[-1]=='': hd.pop()
            assert len(hd)==w; keep=[c for c in order if hd[c] or bug=='index']; order=keep
            if '--vars' in O: order=[hd.index(x) for x in O['--vars'].split(',')+([O['--target-column']] if '--target-column' in O else [])]
            if '--vars' in O and '--target-column' not in O: order+= [c for c in keep if c not in order]
            if bug=='place' and '--vars' in O: order=list(range(len(order)))
            if bug=='target' and len(order)>2: order=order[-1:]+order[:-1]
        elif com and bug!='bycomment' and '--vars' in O:
            a=re.findall(r'\w+',re.sub(r'\[.*?\]','',com[-1])); assert not set(a)&set(O['--vars'].split(','))
        out=[]; left=0; raw=L[len(L)-len(G):]; first=None
        for g,l0 in zip(G,raw):
            v=[f(g[c]) for c in order]
            if None in v:
                if bug=='zero': v=[x or 0. for x in v]
                else:
                    left+=1; assert '--drop-missing' in opts or bug=='silent'; continue
            out.append(v)
            lastl=l0
            if first is None: first=t.split('\n').index(l0)+1
        if bug=='twice': out+=out[-1:]
        if bug=='uniq': out=[v for k,v in enumerate(out) if v not in out[:k]]
        note='Columns: '+', '.join('n = "%s"'%hd[c] for c in order[:-1])+'; target = "%s".\n'%hd[order[-1]] if hd else ''
        if left and bug!='silent': note+='Left out %d of %d'%(left,len(G))
        note+='\nFirst row, line %d: '%(first+(99 if bug=='line' else 0))+', '.join('n = %r'%x for x in out[0][:-1])+'; target = %r.\n'%(out[0][-1]+(1 if bug=='said' else 0))
        ll=t.split('\n').index(lastl)+1; note+='Last row, line %d: '%(ll+(1 if bug=='lastline' else 0))+', '.join('n = %r'%x for x in out[-1][:-1])+'; target = %r.\n'%(out[-1][-1]+(1 if bug=='lastsaid' else 0))
        return 0,'# h\n'+'\n'.join(' '.join(map(repr,v)) for v in out),note
    def safe(p,o):
        try: return rd(p,o)
        except Exception as e: return 1,'','error %r'%e
    return safe
if __name__=='__main__':
    keep=('none','quoted','swap','lostcell','lostsep','extracell','footnote','repeatheader','twotables','namecomment','sci','junkcell','totalrow','colgap','edgegap')
    cases=[c for c in edit1.make(2500,9) if c.kind in keep and not c.note.startswith(('quoted','namecomment')) or c.kind=='namecomment']; good=True
    # an empty cell under blanks cannot be told by a small reader that splits at blanks: left out here
    cases=[c for c in cases if not(c.kind in('lostcell','colgap','edgegap') and re.search(r"sep=' +'",c.note))]
    from g4 import Case
    cases+=[Case('ix%d'%i,',a,y\n%d,1.5,%d.25\n%d,2.5,3.5\n'%(i+3,i,i+9),[[1.5,i+.25],[2.5,3.5]],'',['a','y']) for i in range(5)]
    cases+=[Case('dup%d'%i,'a,y\n%d,1.5\n%d,1.5\n2,3\n'%(i,i),[[i,1.5],[i,1.5],[2,3]],'',['a','y']) for i in range(5)]

    for bug in [None,'collapse','group','abs','round','place','target','zero','silent','twice','uniq','index','bycomment','strike','line','said','lastline','lastsaid']:
        res=run_all(cases,reader(bug),'self',2); k={}; q={}
        for x in res:
            k[x[4][0]]=k.get(x[4][0],0)+1
            if x[4][0]=='FAIL': q[x[0].kind]=q.get(x[0].kind,0)+1
        a=bool(k.get('FAIL'))==(bug is not None); good&=a; print('%-10s'%bug,k,'as expected' if a else 'NOT AS EXPECTED',q)
        if bug is None:
            for x in [x for x in res if x[4][0]=='FAIL'][:6]: print('   ',x[0].kind,x[0].data[:120],x[0].opts,x[4][1][:200])
    print('SELFTEST','PASS' if good else 'FAIL')
