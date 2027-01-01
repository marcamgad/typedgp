# the table is made first; pandas, numpy or a plain join writes it; asked bare, with true options, with one false option
import io,csv,random,numpy as np,pandas as pd
from g4 import *
NM=['x','T','load','v_1','Mass','p','h2','time','E','alpha']; ODD=['flow rate','T [K]','v (m/s)','E-kin','p/hPa','größe','x²','Δt','温度','no. 1','a.b','std err','T max','target','y']
SN={',':'comma',';':'semicolon','\t':'tab',' ':'blank','|':'|',':':':','/':'/','*':'*'}
def make(n,seed):
    r=random.Random('fourth %d'%seed); out=[]; i=0
    while len(out)<n:
        i+=1; w=r.randint(2,5); h=r.randint(2,8); nm=r.sample(NM,w)
        for c in range(w):
            if r.random()<.2: nm[c]=r.choice(ODD)
        if len(set(nm))<w: continue
        whole=[r.random()<.3 for _ in nm]; dg=r.choice([1,2,3,3,4,6]); allw=r.random()<.12
        v=[[float(r.randint(-20,2000)) if whole[c] or allw else round(r.uniform(-9,9) if r.random()<.5 else r.uniform(-900,900),dg) for c in range(w)] for _ in range(h)]
        m=r.random(); nan=set()
        if m<.15: nan={(r.randrange(h),r.randrange(w)) for _ in range(r.randint(1,3))}
        elif m<.33: nan={(a,(0 if a%2 else w-1) if r.random()<.6 else r.randrange(w)) for a in range(h)}
        sep=r.choice([',',',',';',';','\t','\t',' ',' ','|',':','/','*']); dec=',' if r.random()<.4 else '.'; hd=r.random()<.55; wr=r.choice(['join','csv','csv','txt','str','str']); pre=[]; rep=''
        kind=wr
        if wr=='txt' and nan: continue
        if wr=='str': sep='blanks'
        F=lambda a,c:float(v[a][c])
        df=pd.DataFrame({c:[np.nan if (a,c) in nan else F(a,c) for a in range(h)] for c in range(w)})
        for c in range(w):
            if (whole[c] or allw) and not any((a,c) in nan for a in range(h)): df[c]=df[c].astype(int)
        df.columns=nm; tidx=False
        if wr=='csv':
            rep=r.choice(['','','','NA','NaN','-','null']); b=io.StringIO(); q=r.choice([0,0,0,1,2])
            if q!=0 and sep in' ' : q=0
            df.to_csv(b,sep=sep,decimal=dec,index=False,header=hd,na_rep=rep,quoting=q,lineterminator='\n'); s=b.getvalue(); kind+=' q%d'%q
        elif wr=='join':
            g=[['' if (a,c) in nan else ('%d'%v[a][c] if whole[c] or allw else ('%.*f'%(dg,v[a][c]))).replace('.',dec) for c in range(w)] for a in range(h)]
            qt=lambda x:'"%s"'%x if sep in x or (sep==' ') else x
            pad=r.choice(['','','','both']) if sep not in' ' else ''; 
            if pad: g=[[' '*r.randint(0,1)+x+' '*r.randint(0,1) for x in l] for l in g]
            if sep==dec: g=[[qt(x) for x in l] for l in g]
            s='\n'.join(([sep.join(qt(x) for x in nm)] if hd else [])+[sep.join(l) for l in g])+'\n'; kind+=pad
        elif wr=='txt':
            if dec==',' : dec='.'
            fm=r.choice(['%.18e','%g','%.4f','%10.3f']); 
            b=io.StringIO(); cm=r.choice(['# ','#','']) ; np.savetxt(b,np.array(v),fmt=fm,delimiter=sep,header=sep.join(nm) if hd else '',comments=cm); s=b.getvalue(); v=[[float(fm%x) for x in l] for l in v]
            if hd and cm: hd=False; pre=None; kind+=' names in a comment'
            if '10' in fm and sep==' ': sep='blanks'
        else:
            rep=r.choice(['NaN','NaN','-','']); 
            fm=r.choice([None,'{:.3f}','{:.6f}']) ; f=(lambda x:(fm or '{!r}').format(float(x)).replace('.',dec))
            s=df.to_string(index=False,header=hd,na_rep=rep,float_format=f)+'\n'; s=re.sub(r'\n$','\n',s)
            if fm: v=[[x if pd.api.types.is_integer_dtype(df.dtypes.iloc[c]) else float(fm.format(x)) for c,x in enumerate(l)] for l in v]
        ncom=pre is None; skip=0
        title=[]
        if r.random()<.25 and not ncom: title=r.sample(['Measured on Monday','unit m, s','x = 5; T = 3','','Run\t7','-----','"open'],r.randint(1,2)); s='\n'.join(title)+'\n'+s
        if r.random()<.15 and not title and not ncom: s='# '+r.choice(['made up','run 7, 3 volts','see file'])+'\n'+s; title=[1]; 
        odd=set(nm)
        # the query
        for mode in('bare','true','true','false'):
            o=[]; names=None; cols=list(range(w)); hh=hd; skip=len(title); tr=None; dm=bool(nan) and r.random()<.8; lab=mode
            if mode!='bare' or r.random()<.5: 
                if skip: o+=['--skip',str(skip)]
            usen=mode!='bare' and (r.random()<.45 or sep=='blanks')
            if usen:
                if hd or ncom: 
                    k=skip+1; o=['--skip',str(k)]
                o+=['--names',','.join('"%s"'%x if ',' in x else x for x in nm)]; hh=True
            if mode!='bare':
                if r.random()<.8 or sep not in',;\t ' or usen: o+=['--separator',SN.get(sep,'blanks')]
                if r.random()<.7 or dec==',': o+=['--decimal','comma' if dec==',' else 'point']
            tgt=w-1
            if hh:
                names=list(nm)
                if r.random()<.5: cols=r.sample(range(w),r.randint(2,w)); o+=['--vars',','.join(nm[c] for c in cols[:-1]),'--target-column',nm[cols[-1]]]; names=[nm[c] for c in cols]
            elif ncom and r.random()<.7:
                cols=list(range(w)) if r.random()<.5 else r.sample(range(w),w); o+=['--vars',','.join(nm[c] for c in cols[:-1])]
                if cols!=list(range(w)): tr=R if not usen else None
            else: o+=['--vars',','.join(['p1','p2','p3','p4'][:w-1])]
            if dm: o+=['--drop-missing']
            if mode=='false':
                z=r.choice(['sep','sep','dec','names','noskip','fewervars'])
                if z=='sep' : 
                    a=r.choice([x for x in['comma','semicolon','tab','blank','blanks','|',':','/'] if x!=SN.get(sep,'blanks')])
                    if a=='blanks' and '--names' not in o: a='tab' if sep!='\t' else 'comma'
                    if '--separator' in o: o[o.index('--separator')+1]=a
                    else: o+=['--separator',a]
                elif z=='dec':
                    a='point' if dec==',' else 'comma'
                    if '--decimal' in o: o[o.index('--decimal')+1]=a
                    else: o+=['--decimal',a]
                elif z=='names' and '--names' in o: k=o.index('--names')+1; o[k]=r.choice([o[k]+',more',','.join(['q%d'%j for j in range(w-1)])])
                elif z=='noskip' and '--skip' in o: k=o.index('--skip')+1; o[k]=str(int(o[k])-1)
                elif z=='fewervars' and not hh and w>2: o[o.index('--vars')+1]='p1'
                else: continue
                lab+=' '+z
            rows=[]; drop=0
            for a in range(h):
                if any((a,c) in nan for c in cols): drop+=1; continue
                rows.append([v[a][c] for c in cols])
            t=rows if rows and (not drop or dm) else R
            if tr: t=tr
            if len(cols)<2: continue
            d=s if r.random()<.8 else s.replace('\n','\r\n'); enc=r.choice(['utf-8']*5+['utf-8-sig','utf-16','cp1252'])
            try: b=d.encode(enc)
            except UnicodeError: b=d.encode('utf-8')
            if mode!='bare' and enc=='cp1252': b=d.encode('utf-8')
            out.append(Case('g%d-%d'%(seed,i),b,t,o,names if enc!='cp1252' else None,drop if t!=R else 0,None,[],'%s sep=%r dec=%s nan=%d w=%d tail'%(lab,sep,dec,len(nan),w),kind=lab+'/'+kind))
    return out[:n]
