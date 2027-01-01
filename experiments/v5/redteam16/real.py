# tables written by the real pandas and numpy; the truth is the DataFrame itself
import io,csv,random,math,numpy as np,pandas as pd
from g4 import *
NM=['x','y','z','time','Mass','v','T','load','E_kin','ph','q1','alpha']; BL=['flow rate','wind speed','E kin','T max','std err','Drag N']; UN=['y [m]','v (m/s)','T [K]','Drag (N)','p / Pa']; IN=[0,1,2,3,10,20]
def make(n,seed):
    r=random.Random('third gate %d'%seed); out=[]
    for i in range(n):
        w=r.randint(2,5); h=r.randint(3,9); lab=[]
        nm=r.sample(NM,w)
        z=r.random()
        if z<.18: nm[r.randrange(w)]=r.choice(BL); lab.append('blankname')
        elif z<.3: nm[r.randrange(w)]=r.choice(UN); lab.append('unitname')
        elif z<.36: nm=[str(k) for k in range(w)]; lab.append('numnames')
        cols=[]; isint=[]
        for c in range(w):
            k=r.randrange(5); isint.append(k==0)
            cols.append([float(r.randint(-50,3000)) if k==0 else round(r.uniform(-9,9),r.randint(1,6)) if k==1 else r.uniform(-1000,1000) if k==2 else round(r.uniform(0,99),1) if k==3 else r.uniform(-1,1)*10**r.randint(-6,6) for _ in range(h)])
        nan=set()
        sp=r.random()
        if sp<.2: nan={(r.randrange(h),r.randrange(w)) for _ in range(r.randint(1,3))}; lab.append('nan')
        elif sp<.32:  # one cell of each row is empty: either/or columns
            nan={(a,r.choice([0,w-1]) if r.random()<.6 else r.randrange(w)) for a in range(h)}; lab.append('sparse')
        df=pd.DataFrame({c:[np.nan if (a,c) in nan else cols[c][a] for a in range(h)] for c in range(w)})
        for c in range(w):
            if isint[c] and not any((a,c) in nan for a in range(h)): df[c]=df[c].astype(int)
        df.columns=nm
        ik=r.choice(['range','range','filtered','shuffled','years','named','text','from1','float'])
        ix={'range':list(range(h)),'filtered':sorted(r.sample(range(60),h)),'shuffled':r.sample(range(h),h),'years':list(range(1990,1990+h)),'named':list(range(5,5+h)),'text':['r%d'%a for a in range(h)],'from1':list(range(1,h+1)),'float':[a*.5 for a in range(h)]}[ik]
        df.index=ix
        if ik=='named': df.index.name=r.choice(['id','n','run no'])
        iname=df.index.name
        wr=r.choice(['csv','csv','csv_sp','csv_sp','str','str','str','savetxt']); opts=[]; tol=0; f=lambda v:v
        idx=r.random()<.55; hdr=r.random()<.75; dm=bool(nan) and r.random()<.6; comma=False
        if 'numnames' in lab: hdr=True
        ff=r.choice([None,'%.3f','%.6g','%.2e'])
        if wr in('csv','csv_sp'):
            sep=' ' if wr=='csv_sp' else r.choice([',',';','\t']); comma=sep in';\t' and r.random()<.6
            rep=r.choice(['','','NaN','NA','-'])
            q=r.choice([csv.QUOTE_MINIMAL]*3+[csv.QUOTE_NONNUMERIC,csv.QUOTE_ALL])
            b=io.StringIO(); df.to_csv(b,sep=sep,index=idx,header=hdr,decimal=',' if comma else '.',na_rep=rep,float_format=ff,quoting=q,lineterminator=r.choice(['\n','\r\n'])); s=b.getvalue()
            lab+=[wr+repr(sep),'na=%r'%rep if nan else '','q%d'%q]
            if ff: f=lambda v,g=ff:float(g%v)
        elif wr=='str':
            g=r.choice([None,'{:.4f}','{:.2f}','{:g}']); s=df.to_string(index=idx,header=hdr,na_rep=r.choice(['NaN','','NaN','-']),float_format=g and g.format,justify=r.choice([None,None,'left','right','center']),col_space=r.choice([None,None,8]))+'\n'; ff=g
            if g: f=lambda v,g=g:float(g.format(v))
            else: tol=2e-3
            lab.append('to_string')
        else:
            idx=False; hdr=r.random()<.7; fm=r.choice(['%.18e','%.4f','%10.3f','%g','%12.5e']); d=r.choice([' ',' ',',','\t','  '])
            if 'numnames' in lab: nm=r.sample(NM,w); df.columns=nm; lab.remove('numnames')
            b=io.StringIO(); np.savetxt(b,df.to_numpy(float),fmt=fm,delimiter=d,header=d.join(nm)+r.choice(['','\n'+d.join(['m']*w)]) if hdr else '',comments=r.choice(['# ','# ','#','%',''])); s=b.getvalue(); f=lambda v,g=fm:float(g%v); lab.append('savetxt'); 
        head=hdr and not(wr=='savetxt' and s.startswith(('#','%'))) 
        com=hdr and wr=='savetxt' and s.startswith('#')
        ints=[pd.api.types.is_integer_dtype(df[c]) for c in df.columns] if df.columns.is_unique else [False]*w
        val=[[float(df.iat[a,c]) if (ints[c] and wr!='savetxt') else (f(float(df.iat[a,c])) if (a,c) not in nan else None) for c in range(w)] for a in range(h)]
        if comma: lab.append('deccomma')
        order=list(range(w)); names=list(nm) if head else None
        if head and r.random()<.35 and not any(',' in x for x in nm): order=r.sample(range(w),r.randint(2,w)); opts+=['--vars',','.join(nm[c] for c in order[:-1]),'--target-column',nm[order[-1]]]; names=[nm[c] for c in order]; lab.append('vars')
        elif com and r.random()<.7: order=r.sample(range(w),w); opts+=['--vars',','.join(nm[c] for c in order[:-1])]; lab.append('cvars')
        elif not head: opts+=['--vars',','.join('abcdefg'[:w-1+(1 if idx else 0)])]
        if dm: opts.append('--drop-missing')
        def res(cc,ixx):
            rows=[]; drop=0
            for a in range(h):
                v=[val[a][c] for c in cc]
                if None in v: drop+=1; continue
                rows.append(([float(ix[a])] if ixx else [])+v)
            return rows,drop
        rows,drop=res(order,False); alts=[]; truth=rows
        if drop and not dm or not rows: truth=R
        if truth!=R and drop: pass
        if idx and ik!='text' and order==list(range(w)) and 'vars' not in lab and truth!=R:
            if not head: truth,drop=res(order,True)       # no names at all: the index is a column like the others
            elif iname: alts.append((res(order,True)[0],[iname]+nm,drop)) # it has a name
        ok=None
        if 'numnames' in lab: names=None if head else names; ok=r'numbers begin in line 1'
        if comma or wr!='str': pass
        out.append(Case('real%d-%d'%(seed,i),s,truth,opts,names if 'numnames' not in lab else None,drop if truth!=R else 0,ok,alts,' '.join(x for x in lab if x)+' ix='+(ik if idx else '-')+' h=%d'%hdr,tol=tol,kind=wr))
    return out
