# python gate.py EXE hand|random|all [N] [-n]     one shard after another in 2 processes of 2 threads each
import sys,time,subprocess
from gatelib import *
def cases_of(which,n,seed=20261231):
    import hand,rnd
    return (hand.C if which in('all','hand') else [])+(rnd.make(n,seed) if which in('all','random') else [])
if __name__=='__main__':
    exe,which=sys.argv[1],sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 and sys.argv[3].isdigit() else 3000
    w=int(sys.argv[sys.argv.index('-w')+1]) if '-w' in sys.argv else 4
    seed=int(sys.argv[sys.argv.index('-s')+1]) if '-s' in sys.argv else 20261231
    t=time.time(); cases=cases_of(which,n,seed)
    res=run_all(cases,run_exe(os.path.join(HERE,exe)),'cases-%s-%s-%d'%(exe.split('.')[0],which,seed),w); k={}
    for c,rc,o,e,(kind,why) in res:
        k[kind]=k.get(kind,0)+1
        if kind=='FAIL' or '-n' in sys.argv and (kind=='NUIS' or kind=='refused' and c.ordinary):
            print(kind,c.id,c.data[:90],' '.join(c.opts),'|',why,'| notes:',e.strip()[:160].replace('\n',' / ') if kind=='FAIL' else '','|',c.note)
    print(len(cases),'cases',dict(sorted(k.items())),'%.0f s'%(time.time()-t)); print('GATE FAIL' if k.get('FAIL') else 'GATE PASS')
