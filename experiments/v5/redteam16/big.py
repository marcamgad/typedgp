import numpy as np,subprocess,time,os
from concurrent.futures import ThreadPoolExecutor
n=100000; g=np.random.default_rng(4); v=np.c_[g.uniform(-900,900,n).round(4),g.integers(-50,5000,n),g.normal(size=n)*1e-3]
L=[[repr(float(a)),str(int(b)),repr(float(c))] for a,b,c in v]
def w(sep,dec='.',head='a%sb%sy',bad=None):
    r=[sep.join(x) for x in L]
    if dec==',': r=[x.replace('.',',') for x in r]
    if bad: r[bad[0]]=bad[1]
    return (head.replace('%s',sep)+'\n' if head else '')+'\n'.join(r)+'\n'
al='\n'.join('%14s %8s %28s'%tuple(x) for x in L)+'\n'
dm=w(',').split('\n'); 
for i in range(1,n+1,10): dm[i]=dm[i].rsplit(',',1)[0]+',NA'
A=lambda b,o,t:(b,o,t)
C=[('comma',w(','),[],v),('utf-16',w(';',',').encode('utf-16'),[],v),('blanks',al,['--separator','blanks','--names','a,b,y'],v),('tab comma',w('\t',','),['--separator','tab','--decimal','comma','--vars','b,a','--target-column','y'],v[:,[1,0,2]]),('blank',w(' ',head=None),['--vars','a,b'],v),('drop','\n'.join(dm),['--drop-missing'],np.delete(v,np.arange(0,n,10),0)),
('bad last',w(',',bad=(n-1,'1.5,2')),[],None),('bad comma',w(';',bad=(n-1,'1,5;2;3.5')),[],None),('struck late',w(',',bad=(n-5,'#1.5,2,3')),[],None),('text late',w(',',bad=(n-1,'Total,2,3')),[],None),('index line',w(',',bad=(0,'0,1,2')),[],None),('empty cell late',w(',',bad=(n-2,'1.5,,3')),[],None)]
def one(ic):
    i,(m,b,o,t)=ic; p='files/big%d.dat'%i; open(p,'wb').write(b if isinstance(b,bytes) else b.encode()); q=time.time()
    try: r=subprocess.run(['./new.exe','--data',p,'--dump-data']+o,capture_output=True,timeout=60)
    except subprocess.TimeoutExpired: return m,'TIME-OUT',60
    d=time.time()-q; os.remove(p)
    if r.returncode: return m,('FALSE' if t is not None else 'rightly')+' refused '+r.stdout.decode()[:120].strip(),d
    x=np.array([l.split() for l in r.stdout.decode().splitlines() if l[:1]!='#'],float); return m,'exact' if t is not None and x.shape==t.shape and (x==t).all() else 'WRONG %s'%(x.shape,),d,r.stderr.decode().replace('\r','').strip().split('\n')[-1][:120]
os.makedirs('files',exist_ok=True)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one,enumerate(C)): print(*r)
