import sys; from g4 import *
import hand8,hand7
ids=set(open('now.ids').read().split()); C=[c for m in (hand8,hand7) for c in m.C if c.id in ids]
run4=exe(os.path.abspath('../w32gate4/new.exe')); run5=exe('new.exe'); os.makedirs('files/again',exist_ok=True); k={}
for i,c in enumerate(C):
    p=os.path.join(HERE,'files','again','%d.dat'%i); open(p,'wb').write(c.data)
    a=run4(p,c.opts); b=run5(p,c.opts); s='same' if a[:2]==b[:2] else ('round four refused' if a[0] else 'other rows'); k[s]=k.get(s,0)+1
    if s!='same': print(s,c.id,c.data[:70],c.opts)
print(len(C),k)
