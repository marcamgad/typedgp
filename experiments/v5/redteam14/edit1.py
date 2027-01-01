# one edit of known meaning to an ordinary table; the truth is made from the numbers, never from the text
from g3 import *
def make(n,seed):
    r=random.Random('edit %d'%seed); out=[]
    for i in range(n):
        w=r.randint(2,4); h=r.randint(3,7); dec=r.random()<.35
        sep=r.choice([';','\t']) if dec else r.choice([',',';','\t',' ','  '])
        whole=r.random()<.25; F=lambda v:('%d'%v if whole else ('%%.%df'%d%v)); d=r.choice([1,2,3,3,4])
        v=[[float(F(r.uniform(-90,900) if r.random()<.5 else r.uniform(0,9))) for _ in range(w)] for _ in range(h)]
        g=[[F(x).replace('.',',') if dec else F(x) for x in q] for q in v]
        nm=r.sample(['x','T','load','v_1','Mass','p','h2'],w); hd=r.random()<.7; op=[]; names=list(nm) if hd else None; truth=[list(q) for q in v]; drop=0; alts=[]; ok=None
        k=r.choice(['none','edgegap','colgap','lostcell','lostsep','extracell','totalrow','unitrow','footnote','swap','namecomment','blankcomment','repeatheader','emptycol','quoted','trail','indexcol','twotables','thousand','sci','junkcell','shortname'])
        L=lambda q:sep.join(q); H=[L(nm)] if hd else []; B=None
        if not hd: op=['--vars',','.join('abcd'[:w-1])]
        a=r.randrange(h); c=r.randrange(w); bl=sep.isspace() and sep!='\t'
        if k in('edgegap','colgap'):
            for j in range(h): g[j][r.choice([0,w-1]) if k=='edgegap' else (0 if j%2 else w-1)]=''
            truth=R; drop=0
            if r.random()<.5: op.append('--drop-missing')
        elif k=='lostcell': g[a][c]=''; truth=[q for j,q in enumerate(v) if j!=a]; drop=1; op.append('--drop-missing'); 
        elif k=='lostsep':
            if w<3: continue
            B=[L(q) for q in g]; B[a]=B[a].replace(sep,'',1); truth=R
        elif k=='extracell': g[a].append(F(5)); truth=R
        elif k=='totalrow': g.append([r.choice(['Total','Sum','Mean','Summe'])]+[F(sum(q[j] for q in v)).replace('.',',') if dec else F(sum(q[j] for q in v)) for j in range(1,w)]); truth=R
        elif k=='unitrow':
            if not hd: continue
            H.append(L(r.choice([['m']*w,['[m]']*w,['-']*w,['1']*w]))); truth=[list(q) for q in v]
            if '1' in H[1]: truth=R
            if '-' in H[1]: truth=R
        elif k=='footnote': g.append([r.choice(['n = 3','Source: lab 2','* estimated','end'])]); truth=R
        elif k=='swap':
            if not hd: continue
            o=r.sample(range(w),w); op=['--vars',','.join(nm[j] for j in o[:-1]),'--target-column',nm[o[-1]]]; truth=[[q[j] for j in o] for q in v]; names=[nm[j] for j in o]
        elif k=='namecomment': H=['# '+L(nm)]; o=r.sample(range(w),w-1); op=['--vars',','.join(nm[j] for j in o)]; names=None; truth=v if o==list(range(w-1)) else R
        elif k=='blankcomment': 
            bn=[r.choice(['flow rate','T max','wind speed','std err','no of runs'])]+nm[1:]; r.shuffle(bn); H=[r.choice(['#','# ','#  '])+(sep if not bl else ' ').join(bn)]; o=r.sample(range(w),w-1); op=['--vars',','.join(bn[j] for j in o)]; names=None; truth=v if o==list(range(w-1)) else R
        elif k=='repeatheader':
            if not hd: continue
            B=[L(q) for q in g]; B.insert(a+1,H[0]) ; truth=R
        elif k=='emptycol':
            for q in g: q.insert(c,'')
            if hd: nm.insert(c,'e'); H=[L(nm)]
            truth=R
        elif k=='quoted':
            for q in g: q[c]='"%s"'%q[c]
        elif k=='trail': B=[L(q)+sep for q in g]; H=[x+sep for x in H]; alts=[(v,names,0)]; truth=R
        elif k=='indexcol':
            ix=r.sample(range(3,90),h); g=[[str(ix[j])]+q for j,q in enumerate(g)]
            if hd: truth=R; alts=[(v,names,0)]
            else: truth=[[float(ix[j])]+q for j,q in enumerate(v)]; op=['--vars',','.join('abcde'[:w])]
        elif k=='twotables': B=[L(q) for q in g]+['',L(['y9']*w)]+[L(q) for q in g[:2]]; truth=R
        elif k=='thousand':
            if dec: g[a][c]='1.234,5'; truth[a][c]=1234.5
            else: g[a][c]='"1,234.5"' ; truth[a][c]=1234.5
        elif k=='sci': g[a][c]=('1,5e3' if dec else '1.5e3'); truth[a][c]=1500.
        elif k=='junkcell': g[a][c]=r.choice(['<0.1','12*','~5','3-5','1/2','5 kg','0x1F','1_000','1.2.3','--5','5%','1h','O.5','l.5','1..5','1,,5']); truth=R
        elif k=='shortname':
            if not hd: continue
            H=[L(nm[1:])]; truth=R
        s='\n'.join(H+(B or [L(q) for q in g]))+'\n'
        out.append(Case('edit%d-%d'%(seed,i),s,truth,op,names if truth!=R else None,drop if truth!=R else 0,ok,alts,k+' sep=%r dec=%d head=%d'%(sep,dec,hd),kind=k))
    return out
