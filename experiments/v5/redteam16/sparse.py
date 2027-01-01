# real pandas: two or three columns, one filled per row, one blank between, decimal commas, no header line
import io,random,numpy as np,pandas as pd; from g4 import *
def make(n,seed):
    r=random.Random('sparse %d'%seed); out=[]
    for i in range(n):
        w=r.choice([2,2,2,3]); h=r.randint(2,7); a=np.full((h,w),np.nan); m=r.choice(['one filled','one empty','some'])
        for j in range(h):
            k=r.randrange(w)
            for c in range(w):
                if (c==k)==(m=='one filled') or (m=='some' and r.random()<.7): a[j,c]=round(r.uniform(-9,99),r.choice([1,2,3]))
        s=r.choice([' ',' ','\t',';']); d=r.choice([',',',','.']); b=io.StringIO(); pd.DataFrame(a).to_csv(b,sep=s,decimal=d,index=False,header=False,lineterminator='\n')
        rows=[list(map(float,x)) for x in a if not np.isnan(x).any()]; dr=h-len(rows)
        for o in([],['--decimal','comma' if d==',' else 'point'],['--separator',{' ':'blank','\t':'tab',';':'semicolon'}[s],'--decimal','comma' if d==',' else 'point']):
            for v in(['--vars',','.join('pqr'[:w-1])],['--names',','.join('pqr'[:w])]): out.append(Case('sp%d-%d'%(seed,i),b.getvalue(),rows or R,o+v+['--drop-missing'],None,dr if rows else 0,None,[],'%d columns sep=%r dec=%s opts=%d tail'%(w,s,d,len(o))))
    return out
