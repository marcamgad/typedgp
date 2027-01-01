import hand8,hand7,re; from g4 import *
C=[c for c in hand8.C if c.ok and c.id.split('-')[0] not in('L','LH')]
seen={}
for c,rc,o,e,(j,w) in run_all(C,exe('new.exe'),'exc',3):
    if j=='excused' : seen.setdefault(c.id.split('-')[0],[]).append((c.data[:70],' '.join(c.opts),e.replace('\r','').replace('\n',' / ')[:330]))
for k,l in seen.items():
    print('##',k,len(l))
    for x in l[::1 if k not in('T','TM') else 9][:14 if k!='KD' else 30]: print('  ',*x)
