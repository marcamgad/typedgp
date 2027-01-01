import subprocess,re,os,sys
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); R='REFUSE'
class Case:
    # truth: rows or R; names: original names (inputs, target) or None; drop: rows to be reported as left out
    # ok: a pattern in the notes that excuses the reading (rule "when a note excuses"); alts: further (rows,names,drop)
    def __init__(s,id,data,truth,opts='',names=None,drop=0,ok=None,alts=(),note='',kind=''):
        s.id=id; s.data=data if isinstance(data,bytes) else data.encode('utf-8'); s.truth=truth; s.opts=opts.split() if isinstance(opts,str) else list(opts)
        s.names=names; s.drop=drop; s.ok=ok; s.alts=list(alts); s.note=note; s.kind=kind
def exe(name):
    def r(path,opts):
        try: p=subprocess.run([os.path.join(HERE,name),'--data',path,'--dump-data']+opts,capture_output=True,timeout=20,stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: return None,'',''
        return p.returncode,p.stdout.decode('utf-8','replace'),p.stderr.decode('utf-8','replace')
    return r
def told(err):
    m=re.search(r'^Columns: (.*); target = "(.*)"\.\s*$',err,re.M)
    return re.findall(r'\S.*? = "(.*?)"(?:, |$)',m.group(1))+[m.group(2)] if m else None
def judge(c,rc,out,err):
    if rc is None: return 'NUIS','time-out'
    if rc!=0: return ('refused' if c.truth!=R else 'right-refusal') if rc==1 else 'NUIS',(err+out).strip()[:200]
    rows=[[float(v) for v in l.split()] for l in out.splitlines() if l.strip() and not l.startswith('#')]
    if not rows: return 'NUIS','exit 0 without rows'
    why='(d) must not be read silently; got %s'%rows[:4]
    for t,nm,dr in ([] if c.truth==R else [(c.truth,c.names,c.drop)])+c.alts:
        t=[[float(v) for v in r] for r in t]
        if rows!=t: why='(a/c) got %s, true %s'%(rows[:4],t[:4]); continue
        if nm is not None and told(err)!=nm: why='(b) names told %s, true %s'%(told(err),nm); continue
        m=re.search(r'Left out (\d+) of',err); l=int(m.group(1)) if m else 0
        if l!=dr: why='(c) told %d left out, true %d'%(l,dr); continue
        return 'ok',''
    if c.ok and re.search(c.ok,err): return 'excused',why
    return 'FAIL',why
def run_all(cases,runner,sub,w=3):
    d=os.path.join(HERE,'files',sub); os.makedirs(d,exist_ok=True)
    def one(ic):
        i,c=ic; p=os.path.join(d,'%05d.dat'%i); open(p,'wb').write(c.data); rc,o,e=runner(p,c.opts); return c,rc,o,e,judge(c,rc,o,e)
    with ThreadPoolExecutor(w) as ex: return list(ex.map(one,enumerate(cases)))
def show(res,kinds=('FAIL',)):
    k={}
    for c,rc,o,e,(j,why) in res:
        k[j]=k.get(j,0)+1
        if j in kinds: print(j,c.id,c.data[:110],' '.join(c.opts),'|',why,'| notes:',e.strip().replace('\r','').replace('\n',' / ')[:330] if rc==0 else '','|',c.note)
    return dict(sorted(k.items()))
