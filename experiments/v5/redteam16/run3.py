import sys,time
from g4 import *
which=sys.argv[1]; e=sys.argv[2] if len(sys.argv)>2 else 'new.exe'; t=time.time()
m=__import__(which.split(':')[0]); C=m.C if ':' not in which else m.make(int(which.split(':')[1]),int(which.split(':')[2]))
if len(sys.argv)>4:
    a,b=map(int,sys.argv[4].split("/")); C=C[a::b]
res=run_all(C,exe(e),which.replace(":","-")+e[:3]+"".join(sys.argv[4:]).replace("/","of")); k=show(res,sys.argv[3].split(',') if len(sys.argv)>3 else ('FAIL',))
print(which,e,len(C),'cases',k,'%.0f s'%(time.time()-t)); print('GATE FAIL' if k.get('FAIL') else 'GATE PASS')
