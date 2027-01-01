import sys,re,gen4,real; from g4 import *
k={}; k2=sys.argv[1]
C=gen4.make(2200,31) if k2=='gen' else real.make(1500,31)
for c,rc,o,e,(j,w) in run_all(C,exe('new.exe'),'why'+k2,3):
    if j=='FAIL': print('FAIL',c.id,c.data[:200],c.opts,w[:250],c.note)
    if j=='refused': k.setdefault((c.kind.split('/')[0].split()[0],re.sub(r'"[^"]*"','".."',re.sub(r'-?\d[\d.,]*(e[+-]?\d+)?','N',w))[:130]),[]).append(c)
for m,l in sorted(k.items(),key=lambda x:-len(x[1]))[:45]: print(len(l),*m,'|',l[0].data[:80],l[0].opts,l[0].kind)
