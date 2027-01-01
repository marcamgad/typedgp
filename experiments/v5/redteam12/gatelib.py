import subprocess,re,os,math,sys
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
REFUSE='REFUSE'
class Case:
    def __init__(s,id,data,truth,opts=(),cls='',ordinary=True,names=None,drop=0,alts=(),note=''):
        s.id=id; s.data=data if isinstance(data,bytes) else data.encode('utf-8')
        s.truth=truth if truth==REFUSE else [[float(v) for v in r] for r in truth]
        s.opts=list(opts); s.cls=cls; s.ordinary=ordinary; s.names=names; s.drop=drop; s.alts=alts; s.note=note
def run_exe(exe):
    def r(path,opts):
        try: p=subprocess.run([exe,'--data',path,'--dump-data']+opts,capture_output=True,timeout=20,stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: return None,'','TIMEOUT'
        return p.returncode,p.stdout.decode('utf-8','replace'),p.stderr.decode('utf-8','replace')
    return r
def parse(out):
    names=None; rows=[]
    for l in out.splitlines():
        if l.startswith('#'):
            if names is None: names=l[1:].split()
        elif l.strip(): rows.append([float(v) for v in l.split()])
    return names,rows
def notecols(err):
    # original spellings of the columns as told by the notes
    m=re.search(r'^Columns: (.*); target = "(.*)"\.\s*$',err,re.M)
    if not m: return None
    return re.findall(r'\S+ = "(.*?)"(?:, |$)',m.group(1))+[m.group(2)]
def same(a,b): return len(a)==len(b) and all(len(x)==len(y) and all(p==q or (p!=p and q!=q) for p,q in zip(x,y)) for x,y in zip(a,b))
def judge(c,rc,out,err):
    """-> (kind, text); kind in ok, refused-ok, refused, FAIL, NUIS"""
    if rc is None: return 'NUIS','time-out'
    if rc!=0:
        if rc not in (1,2) or 'CallStack' in err or 'exception' in err.lower() or 'invalid' in err.lower() and 'byte' in err: return 'NUIS','crash-like: '+err.strip()[:150]
        return ('refused-ok' if c.truth==REFUSE else 'refused'),(err.strip() or out.strip())[:220]
    try: names,rows=parse(out)
    except Exception as e: return 'NUIS','output not readable '+repr(e)
    if not rows: return 'NUIS','exit 0 without rows'
    if c.truth==REFUSE and not c.alts: return 'FAIL','(d) should not be read silently; got %s %s'%(names,rows[:4])
    for t,nm,dr in ([] if c.truth==REFUSE else [(c.truth,c.names,c.drop)])+[(x[0],x[1],x[2]) for x in c.alts]:
        t=[[float(v) for v in r] for r in t]
        if not same(rows,t):
            why='(a/c) rows differ: got %s, true %s'%(rows[:4],t[:4]) if len(rows)<8 else '(a/c) rows differ (%d vs %d)'%(len(rows),len(t)); continue
        if nm:
            told=notecols(err)
            if told is None: told=names[:-1]+[nm[-1]]
            if [x.strip() for x in told]!=[x.strip() for x in nm]: why='(b) names: told %s, true %s'%(told,nm); continue
        m=re.search(r'Left out (\d+) of (\d+) row',err); left=int(m.group(1)) if m else 0
        if left!=dr: why='(c) says %d left out, true %d'%(left,dr); continue
        return 'ok',''
    return 'FAIL',why
def run_all(cases,runner,sub='cases',workers=4):
    d=os.path.join(HERE,sub); os.makedirs(d,exist_ok=True)
    def one(ic):
        i,c=ic; p=os.path.join(d,'%05d.dat'%i)
        with open(p,'wb') as f: f.write(c.data)
        rc,o,e=runner(p,c.opts); return c,rc,o,e,judge(c,rc,o,e)
    with ThreadPoolExecutor(workers) as ex: return list(ex.map(one,enumerate(cases)))
