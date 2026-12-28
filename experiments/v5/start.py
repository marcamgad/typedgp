import time; t=time.time()
import sys; sys.path.insert(0,r'D:\Stock\typedgp\compare')
import run; X=[[1+(i*37%100)/25,1+(i*61%100)/25] for i in range(100)]; y=[a*b+a for a,b in X]
import pysr; print('import',round(time.time()-t,1)); 
for k in range(2):
    s=time.time(); f=run.pysr(['a','b'],X,y,5,True,0); print('fit with a 5 s limit',round(time.time()-s,1),f)
