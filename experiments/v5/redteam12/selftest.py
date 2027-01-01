# planted wrong readers: a correct small reader, then one mistake each; the gate must catch each one
import csv,io,sys
from gatelib import *
import rnd
def reader(bug):
    def r(path,opts):
        t=open(path,'rb').read().decode('utf-8-sig').replace('\r\n','\n'); lines=[l.split('  # remark')[0] for l in t.split('\n')]
        lines=[l for l in lines if l.strip() and not l.lstrip().startswith('#')]
        s=';' if ';' in lines[-1] else '\t' if '\t' in lines[-1] else ',' if ',' in lines[-1] else ' '
        rows=[[c.strip() for c in (next(csv.reader([l.strip(' ')],delimiter=s,skipinitialspace=True)))] for l in lines]
        if s==' ': rows=[[c for c in x if c] for x in rows]
        def num(c):
            c=c.replace('\u2212','-')
            if s==';' : c=c.replace(',','' if bug=='comma-dropped' else '.')
            if bug=='minus' and c.startswith('-'): c=c[1:]
            if bug=='float32': import numpy as np; return float(np.float32(float(c)))
            return float(c)
        try: [num(c) for c in rows[0]]; hdr=None
        except ValueError: hdr=rows.pop(0)
        if bug=='cells': rows=[[c for c in x if c] for x in rows]; 
        if any(len(x)!=len(rows[0]) for x in rows) and bug!='cells': return 1,'','ragged'
        O=dict(zip(opts[0::1],opts[1::1])); w=len(rows[0]); order=list(range(w)); nm=['c%d'%i for i in range(w)]
        if hdr:
            if len(hdr)!=w: return 1,'','width'
            nm=hdr
            if '--vars' in O:
                want=O['--vars'].split(',')+[O.get('--target-column','')]
                if any(x not in hdr for x in want): return 1,'','name'
                order=[hdr.index(x) for x in want]
                if bug=='order': order=sorted(order[:-1])+order[-1:]
        out=[];left=0
        for x in rows:
            try: v=[num(x[k]) for k in order if k<len(x)]
            except ValueError:
                left+=1
                if '--drop-missing' in opts or bug=='silent-drop': continue
                return 1,'','missing'
            if any(z!=z for z in v): 
                left+=1
                if '--drop-missing' in opts or bug=='silent-drop': continue
                return 1,'','missing'
            out.append(v)
        if bug=='last': out=out[:-1]
        note=''
        if hdr: note='Columns: '+', '.join('%s = "%s"'%('n',nm[k]) for k in order[:-1])+'; target = "%s".\n'%nm[order[-1]]
        if left and bug!='silent-drop': note+='Left out %d of %d rows'%(left,len(rows))
        return 0,'# '+' '.join('n' for _ in order)+'\n'+'\n'.join(' '.join(map(repr,v)) for v in out)+'\n',note
    def safe(p,o):
        try: return r(p,o)
        except Exception as e: return 1,'','error %r'%e
    return safe
if __name__=='__main__':
    known=('header:index','header:rindex','header:hash','header:numeric','group','miss:#','miss:1.#','no-semicolon')
    cases=[c for c in rnd.make(700,7) if not any(k in c.note for k in known)]; allok=True
    for bug in [None,'cells','comma-dropped','minus','float32','order','silent-drop','last']:
        res=run_all(cases,reader(bug),'cases-self',2); k={}
        for x in res: k[x[4][0]]=k.get(x[4][0],0)+1
        caught=bool(k.get('FAIL')); good=caught==(bug is not None); allok&=good
        print('%-14s'%bug,k,'as expected' if good else 'NOT AS EXPECTED',[x[4][1][:150] for x in res if x[4][0]=='FAIL'][:1])
    print('SELFTEST','PASS' if allok else 'FAIL')
