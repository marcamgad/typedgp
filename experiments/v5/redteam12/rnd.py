import random
from gatelib import *
def dec(rng):
    k=rng.randrange(8)
    if k==0: return str(rng.randint(-999,999))
    if k==1: return '%.*f'%(rng.randint(1,6),rng.uniform(-100,100))
    if k==2: return repr(rng.uniform(-1e4,1e4))
    if k==3: return '%.*e'%(rng.randint(0,16),rng.uniform(-1,1)*10**rng.randint(-20,9))
    if k==4: return '%.3f'%rng.uniform(0,2000)
    if k==5: return '%d'%rng.randint(1000,9999999)
    if k==6: return ('%.4f'%rng.uniform(0,1)).lstrip('0')
    return '%.2f'%rng.uniform(1000,999999)
WORDS=['a','b','temp','Mass (kg)','v [m/s]','x','y','t','T','pressure','sin','e','pi','x_1','x 1','m/s','flow-rate','ID','E','d','n','é','target','Größe',"q'",'0']
def make(n,seed=20261231):
    rng=random.Random(seed); out=[]
    for i in range(n):
        w=rng.randint(2,5); h=rng.randint(2,7); feat=set()
        T=[[dec(rng) for _ in range(w)] for _ in range(h)]; val=[[float(x) for x in r] for r in T]
        sep=rng.choice([',',';','\t',' ',', ','; ','  ']); comma=(rng.random()<.6 if ';' in sep else rng.random()<(.06 if sep=='\t' else .02))
        if comma: feat.add('deccomma'+('' if ';' in sep else '-no-semicolon'))
        grp=comma and rng.random()<.12; usgrp=(not comma) and rng.random()<.02; nb=rng.random()<.02
        def fmt(s):
            neg=s.startswith('-'); u=s.lstrip('-')
            if (grp or usgrp or nb) and 'e' not in u:
                ip,_,fp=u.partition('.')
                if len(ip)>3:
                    g=('.' if grp else ',' if usgrp else '\u00a0'); ip='{:,}'.format(int(ip)).replace(',',g); feat.add('group'+g.replace('\u00a0','nbsp'))
                u=ip+('.\x00'+fp if fp else '')
                u=u.replace('.\x00','\x00') ; u=u.replace('\x00',',' if comma else '.')
            elif comma: u=u.replace('.',',')
            if rng.random()<.003: feat.add('uminus'); return ('\u2212' if neg else '')+u
            return ('-' if neg else '+' if rng.random()<.02 else '')+u
        S=[[fmt(x) for x in r] for r in T]
        drop=0; miss=rng.random()<.25; keep=list(range(h)); bad=set()
        if miss:
            word=rng.choice(['','','NA','NaN','nan','N/A','null','NULL','None','-','?','.','#N/A','1.#QNAN','-nan','""'])
            if sep.strip()=='' and '\t' not in sep and word=='': word='NA'
            for _ in range(rng.randint(1,3)):
                r=rng.randrange(h); S[r][rng.randrange(w)]=word; bad.add(r)
            feat.add('miss:'+word)
        qn=rng.random()<.12
        def q(s,force=False): return '"'+s.replace('"','""')+'"' if force or (not s.startswith('"') and s.strip() and any(ch in s for ch in ',;\t "') ) else s
        header=rng.random()<.7; kind=''
        names=rng.sample(WORDS,w)
        if header:
            kind=rng.choices(['plain','hash','numeric','index','rindex'],[20,2,1,2,1])[0]
            if kind=='numeric': names=[str(k) for k in range(w)]
            hd=[q(x,qn) for x in names]
            if kind!='plain': feat.add('header:'+kind)
        lines=[]; idx=kind in('index','rindex')
        if rng.random()<.1: lines.append('# made by a tool, version 1; "x')
        if header:
            hh=(['""'] if kind=='index' else [])+hd
            lines.append(('# ' if kind=='hash' else '')+sep.join(hh))
        for r in range(h):
            row=[q(x,qn) for x in S[r]]
            if idx: row=[str(r)]+row
            l=sep.join(row)
            if rng.random()<.02: l+='  # remark'
            lines.append(l)
            if rng.random()<.03: lines.append(rng.choice(['','   ','# mid']))
        dm=rng.random()<.6 if miss else rng.random()<.1; o=['--drop-missing'] if dm else []
        good=[r for r in range(h) if r not in bad]; order=list(range(w))
        named=header and kind!='numeric'
        if named and rng.random()<.4:
            order=rng.sample(range(w),rng.randint(2,w)); o+=['--vars',','.join(names[k] for k in order[:-1]),'--target-column',names[order[-1]]]
            if any(',' in names[k] for k in order): order=list(range(w)); o=['--drop-missing'] if dm else []
        elif not header or kind in('numeric','hash'): o+=['--vars',','.join(['p','q','r','s'][:w-1])] if not(kind=='hash') else ['--vars',','.join(names[:-1])]
        bad2={r for r in bad if any(S[r][k] in(word,) for k in order)} if miss else set()
        nm=[names[k] for k in order] if named and kind!='hash' else None
        full=[[val[r][k] for k in order] for r in good]; sub=[[val[r][k] for k in order] for r in range(h) if r not in bad2]
        if miss and not dm: tr=[[val[r][k] for k in order] for r in range(h)] if not bad2 else REFUSE; dr=0; al=[]
        elif miss: tr=full; dr=len(bad); al=[(sub,nm,len(bad2))]
        else: tr=full; dr=0; al=[]
        eol=rng.choice(['\n','\n','\r\n']); b=(eol.join(lines)+(eol if rng.random()<.9 else '')).encode('utf-8')
        if rng.random()<.1: b=b'\xef\xbb\xbf'+b
        if not full: tr=REFUSE; al=[]
        out.append(Case('rnd-%d-%d'%(seed,i),b,tr,o,'random',names=nm,drop=dr,alts=al,note=' '.join(sorted(feat))))
    return out
