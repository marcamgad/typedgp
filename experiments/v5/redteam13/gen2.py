# documents by producer, then one mutation of known meaning; the truth is what the producer meant
import random
from g2 import *
NAMES=['time','x','y','z','Mass','v','T','p','Druck','load','ph','q1','q2','E_kin','alpha','n']
BL=['flow rate','wind speed','E kin','T max']; UN=['m','s','kg','K','m/s','Pa','-','J']
def num(r):
    k=r.randrange(6)
    return ['%.1f'%r.uniform(-50,99),'%.2f'%r.uniform(0,9999),'%.3f'%r.uniform(-9,999),'%.5g'%r.uniform(-1,1),'%d'%r.randint(-40,4000),'%.4e'%(r.uniform(-1,1)*10**r.randint(-9,9))][k]
def make(n,seed):
    r=random.Random('second gate %d'%seed); out=[]
    P=['xl_de','xl_fr_tab','numpy','instrument','pandas','pandas_print','r_table','fortran','sql','office']
    M=['none','miss','miss','comma3','names_beneath','unit_beneath','numbers_beneath','strike','swapvars','signs','row_twice','trail','tail','blank_edge','numeric_names','unused_text']
    for i in range(n):
        pr=r.choice(P); mu=r.choice(M); w=r.randint(2,5); h=r.randint(3,8); nm=r.sample(NAMES,w)
        fm=[r.randrange(6) for _ in range(w)]
        def one(c):
            k=fm[c]; s=['%.1f'%r.uniform(-50,99),'%.2f'%r.uniform(0,9999),'%.3f'%r.uniform(-9,999),'%.5g'%r.uniform(-1,1),'%d'%r.randint(-40,4000),'%.4e'%(r.uniform(-1,1)*10**r.randint(-9,9))][k]
            return s
        S=[[one(c) for c in range(w)] for _ in range(h)]; V=[[float(x) for x in q] for q in S]; alive=list(range(h)); opts=[]; drop=0; order=list(range(w)); lab=pr+'/'+mu; truth_refuse=False; ok=None
        comma=pr in('xl_de','xl_fr_tab') or pr=='office' and r.random()<.5; sep={'xl_de':';','xl_fr_tab':'\t','numpy':r.choice(' ,'),'instrument':r.choice('\t ,'),'pandas':',','pandas_print':None,'r_table':r.choice(' \t'),'fortran':None,'sql':r.choice(',;'),'office':r.choice(';\t')}[pr]
        if pr in('pandas_print','r_table') and mu!='none' and r.random()<.5 or pr=='pandas_print' and r.random()<.3: nm[r.randrange(w)]=r.choice(BL); lab+='+blankname'
        C=[list(q) for q in S]
        if mu=='comma3':
            for q in C:
                q[0]='%d.%03d'%(r.randint(1,99),r.randint(0,999))   # written by a thousands-pointing or decimal program?
            for k,q in enumerate(C): V[k][0]=float(q[0].replace('.','') if comma and sep==';' else q[0]) # the group mark of the producer, or a point
        if comma:
            for k,q in enumerate(C): C[k]=[x if mu=='comma3' and c==0 else x.replace('.',',') for c,x in enumerate(q)]
        if mu=='miss':
            mk=r.choice(['','NA','NaN','-','#N/A','#NV','n/a','nan','-nan','..','1.#QNAN','...','null'])
            if pr=='fortran': mk=r.choice(['NaN','','-nan','****'])
            if mk=='' and sep==' ' : mk='NA'
            for _ in range(r.randint(1,2)):
                a=r.randrange(h); C[a][r.randrange(w)]=mk
                if a in alive: alive.remove(a)
            drop=h-len(alive); lab+=':'+(mk or 'empty')
            if r.random()<.7: opts.append('--drop-missing')
            else: truth_refuse=True
        if mu=='signs':
            a=r.randrange(h); c=r.randrange(w); x=C[a][c].lstrip('-'); s=r.choice(['--%s','(%s)','%s-','- %s','%s*','<%s','\u2212%s','+%s','"%s"','%s %%','%s a']); C[a][c]=s%x
            if s=='\u2212%s': V[a][c]=-abs(V[a][c])
            elif s in('+%s','"%s"'): V[a][c]=abs(V[a][c])
            else: truth_refuse=True
            lab+=':'+s
        if mu=='blank_edge': 
            for q in range(h): C[q][0 if r.random()<.5 else w-1]=''
            truth_refuse=True
        # rows
        qa=pr=='sql'; txt=mu=='unused_text' and pr in('xl_de','xl_fr_tab','pandas','sql','instrument') and sep!=' '
        head=list(nm); rows=[list(q) for q in C]
        if txt:
            words=['ok','Lot # b','5" pipe','a, b','x;y','1,5 kg','1.234.567','"q"','it\'s','','#7','3.25']
            head.append('remark')
            for q in rows:
                t=r.choice(words); q.append('"'+t.replace('"','""')+'"' if any(ch in t for ch in ',;"#\t') else t)
            opts+=['--vars',','.join(nm[:-1]),'--target-column',nm[-1]]
        idx=pr in('pandas','pandas_print','r_table') and r.random()<.6
        if pr in('pandas_print','fortran'):
            hd=pr=='pandas_print' or r.random()<.5; ix=pr=='pandas_print'
            tab=([([''] if ix else [])+head] if hd else [])+[([str(k)] if ix else [])+q for k,q in enumerate(rows)]
            wd=[max(len(q[c]) for q in tab) for c in range(len(tab[0]))]; g=r.choice(['  ','   '])
            L=[g.join(q[c].rjust(wd[c]) for c in range(len(q))).rstrip() for q in tab]; headed=hd
            hl=L.pop(0) if hd else None
        else:
            f=lambda x:'"'+x+'"' if qa and not x.startswith('"') else x
            headed=pr not in('numpy','instrument'); rr=[[f(x) for x in q] for q in rows]
            if idx: rr=[['"%d"'%(k+1) if pr=='r_table' else str(k)]+q for k,q in enumerate(rr)]
            hh=[f(x) for x in head] if not(pr=='r_table') else ['"%s"'%x for x in head]
            if idx and pr=='pandas': hh=['']+hh
            hl=sep.join(hh); L=[sep.join(q) for q in rr]
        pre=[]; used=None
        if mu=='numeric_names' and headed:
            q='"' if r.random()<.5 else ''; st=r.choice([0,1,2018]); step=r.choice([1,1,10]); xs=[q+str(st+step*c)+q for c in range(w)]; nm=[x.strip('"') for x in xs]
            if pr not in('pandas_print','fortran') and not txt: hl=sep.join(([''] if idx and pr=='pandas' else [])+xs); lab+=':q' if q else ':bare'; ok=None if q and not qa else 'numbers begin in line 1'
            else: mu='none'; nm=head
        if not headed:
            com='# '+(sep if sep!=' ' else r.choice([' ','  '])).join(nm if r.random()<.5 else ['%s [%s]'%(a,r.choice(UN)) for a in nm]) if pr in('numpy','instrument') else None
            if com:
                pre=['# instrument X, run 3'] if pr=='instrument' else []; pre.append(com)
                if mu=='unit_beneath' or pr=='instrument' and r.random()<.3: pre.append('# '+' '.join(r.choice(UN) for _ in nm)); lab+='+units'
                if pr=='instrument' and r.random()<.3: pre.append('#'+'-'*20); lab+='+rule'
            if '--vars' not in opts:
                if com and (mu=='swapvars' or r.random()<.4):
                    order=r.sample(range(w),w); opts+=['--vars',','.join(nm[c] for c in order[:-1])]; lab+='+named'
                else: opts+=['--vars',','.join('abcdefg'[:w-1])]
        elif mu=='swapvars' and not txt and all(' ' not in x for x in nm): order=r.sample(range(w),r.randint(2,w)); opts+=['--vars',','.join(nm[c] for c in order[:-1]),'--target-column',nm[order[-1]]]
        body=[]
        if headed:
            body.append(hl)
            if mu=='unit_beneath' and sep: body.append(sep.join([''] * (idx and pr=='pandas')+[r.choice(UN) for _ in head]))
            if mu=='numbers_beneath' and sep: body.append(sep.join([''] * (idx and pr=='pandas')+[str(c+1) for c in range(len(head))]))
        L2=[]
        for k,l in enumerate(L):
            if mu=='strike' and k==1: l=r.choice(['#','# ','#  '])+l; lab+=':struck'; alive=[a for a in alive if a!=1]
            L2.append(l)
            if mu=='row_twice' and k==1: L2.append(l)
        vals=[k for k in alive for _ in range(2 if mu=='row_twice' and k==1 else 1)]
        body+=L2
        if mu=='trail' and sep and sep!=' ' and pr!='r_table': body=[x+sep for x in body]
        if mu=='tail': body.append(r.choice(['','\x1a','(%d rows)'%h,'Source: X','Total','END','* preliminary']))
        eol=r.choice(['\n','\n','\r\n','\r']); data=eol.join(pre+body)+(eol if r.random()<.8 else ''); 
        if r.random()<.1: data='\ufeff'+data
        named=headed and not('+blankname' in lab)
        t=R if truth_refuse else [[V[k][c] for c in order] for k in vals] or R
        alts=[]
        if t!=R and idx: alts=[] # an index column in use is right only if told by its own name
        out.append(Case('gen%d-%d'%(seed,i),data,t,opts,[nm[c] for c in order] if named else None,drop if t!=R else 0,ok,alts,lab,lab))
    return out
