# small tables with 2 to 6 oddities at once; one meaning; every other reading is flagged
import random; from g4 import *
SN={' ':'blank','\t':'tab',';':'semicolon',',':'comma','|':'|',':':':','/':'/'}
def make(n,seed):
    r=random.Random('traps %d'%seed); out=[]; i=0
    while len(out)<n:
        i+=1; p=lambda q:r.random()<q
        w=r.choice([2,2,3,3,4]); h=r.choice([1,2,2,3,4,5]); d=r.choice(',.'); s=r.choice('  \t\t;;,,|/'); F=[]
        dg=r.choice([0,1,2,3,3]); col=[r.choice([0,dg,dg]) for _ in range(w)]
        num=lambda c:r.choice([1,1,-1])*(r.randint(0,20) if p(.4) else r.randint(0,2500)) if col[c]==0 else round(r.choice([1,1,-1])*r.uniform(0,r.choice([1,9,99,1999])),col[c])
        V=[[float(num(c)) for c in range(w)] for _ in range(h)]
        if p(.15): V=[[float(a*w+c) for c in range(w)] for a in range(h)]; col=[0]*w
        G=[[('%.*f'%(col[c],V[a][c])) for c in range(w)] for a in range(h)]
        if p(.12): # thousands marks
            tm={',':r.choice(['.',' ',"'"]),'.':r.choice([',',' ',"'"])}[d]; F.append('thousands '+repr(tm)); G=[[('{:,.%df}'%col[c]).format(V[a][c]).replace(',','_').replace('.','D').replace('_',tm).replace('D','.') for c in range(w)] for a in range(h)]
            G=[[re.sub(r'\.(\d*)$',r'.\1',x) for x in q] for q in G]; raw=True
            G=[[(('{:,.%df}'%col[c]).format(V[a][c])).replace(',','\0').replace('.',d).replace('\0',tm) for c in range(w)] for a in range(h)]
        else: G=[[x.replace('.',d) for x in q] for q in G]
        if p(.1): G=[[x[1:] if x[:2] in('0,','0.') else x for x in q] for q in G]; F.append('no leading zero')
        if p(.1): G=[['+'+x if x[:1]!='-' else x for x in q] for q in G]; F.append('plus')
        if p(.06): G=[[x.replace('-','\u2212') for x in q] for q in G]; F.append('true minus')
        z=r.random(); nan=set()
        if z<.25: nan={(a,r.randrange(w)) for a in range(h)}; F.append('a gap in every row')
        elif z<.35: c=r.choice([0,w-1]); nan={(a,c) for a in range(h)}; F.append('empty column %d'%c)
        elif z<.45: a=r.choice([0,h-1]); nan={(a,c) for c in range(w)}; F.append('empty row %d of %d'%(a,h))
        mk=r.choice(['','','','NA','-','NaN','#N/A','.','null'])
        for a,c in nan: G[a][c]=mk; V[a][c]=None
        names=r.sample(['a','b','x','y','T','flow rate','v (m/s)','E-kin','p/hPa','a,b','t;s','1st','x y z','No. 2','#n','T [°C]'],w) if p(.5) else list('abcd'[:w]); cols=list(range(w)); txt=None
        if p(.15): # a column of text or of row numbers
            k=r.choice(['text','index','words with the separator']); F.append(k); c=r.choice([0,w])
            t=[{'text':'r%d'%a,'index':str(a+r.choice([0,0,0])),'words with the separator':'"u%s%d"'%(s,a)}[k] for a in range(h)]
            for a in range(h): G[a].insert(c,t[a]); V[a].insert(c,None if k!='index' else float(a))
            names.insert(c,'' if k=='index' and p(.5) else 'note'); cols=[j for j in range(w+1) if j!=c]; w+=1; txt=c
        hd=r.choice(['none','none','names','names','comment','names+units','numbers'])
        if p(.15) and hd in('none','names'): G=[['"%s"'%x for x in q] for q in G]; F.append('quoted')
        q=lambda x:x if x[:1]=='"' else '"%s"'%x if s in x or (s==' ' and p(.9)) else x
        B=[[x if not(s in x and x[:1]!='"') else '"%s"'%x for x in g] for g in G]
        pad=''
        if s!=' ' and p(.2): 
            pad=r.choice(['after','before','both','random','width']); F.append('blanks '+pad)
            if pad=='width': wd=[max(len(g[c]) for g in B) for c in range(w)]; B=[[x.rjust(wd[c]) for c,x in enumerate(g)] for g in B]
            else: B=[[(' ' if c and (pad in('after','both') or pad=='random' and p(.5)) else '')+x+(' ' if c<w-1 and (pad in('before','both') or pad=='random' and p(.5)) else '') for c,x in enumerate(g)] for g in B]
        L=[s.join(g) for g in B]
        if p(.1) and s!=' ': L=[l+s for l in L]; F.append('separator at the end')
        if p(.07) and s!='\t': k=r.choice(['\t','  ']); L=[l+k if p(.6) else k+l for l in L]; F.append('remains at the edge %r'%k)
        H=[]
        if hd in('names','names+units'): H=[s.join(q(x) for x in names)+(s if 'separator at the end' in F else '')]
        if hd=='names+units': H.append(s.join(r.choice(['m','s','-','1','[K]']) for _ in names))
        if hd=='numbers': H=[s.join(str(c) for c in range(w))] if p(.6) else [s.join('0%d'%(c+1) for c in range(w))]
        if hd=='comment': H=[r.choice(['# ','#'])+r.choice([s,' ',', '] if s!=' ' else [' ',', ']).join(names)]
        T=[]
        if p(.15): T=r.sample(['Title','3 7','made on 1,5','x = 3; y = 4','','\t',' '],r.randint(1,2)); F.append('title')
        foot=[]
        if p(.07): foot=[r.choice(['end','3 rows','Total'+s+'3','# end','',' '])]; F.append('foot '+repr(foot[0]))
        e=r.choice(['\n']*5+['\r\n','\r']); t=e.join(T+H+L+foot)+(e if p(.8) else '')
        enc=r.choice(['utf-8']*6+['utf-16','utf-8-sig'])
        for o in r.sample(['','','d','s','sd','nsd','n','nd','ns','k'],3):
            op=[]; usen='n' in o; sk=len(T)+(len(H) if usen else 0)
            if sk and o: op+=['--skip',str(sk)]
            if usen: 
                if '' in names: continue
                op+=['--names',','.join('"%s"'%x if ',' in x else x for x in names)]
            if 's' in o: op+=['--separator',SN[s]]
            if 'd' in o: op+=['--decimal','comma' if d==',' else 'point']
            cc=list(cols); nm=None
            if usen or hd in('names','names+units'):
                if p(.4) or txt is not None: cc=r.sample(cols,r.randint(2,len(cols))); op+=['--vars',','.join(('%s'%names[c]) for c in cc[:-1]),'--target-column',names[cc[-1]]]
                if any(',' in names[c] for c in cc[:-1]) and '--vars' in op: continue
                nm=[names[c] for c in cc]
            elif hd=='comment':
                if p(.5): cc=r.sample(cols,len(cols)) ; 
                if any(',' in names[c] for c in cc): continue
                op+=['--vars',','.join(names[c] for c in cc[:-1])]
            else: op+=['--vars',','.join('pqrstu'[:w-1])]; cc=list(range(w))
            dm=p(.75); op+=['--drop-missing'] if dm else []
            rows=[[v[c] for c in cc] for v in V]; ok=[x for x in rows if None not in x]; dr=len(rows)-len(ok)
            tr=ok if ok and (dm or not dr) else R
            al=[]
            if hd=='numbers' and not usen:
                cells=[x.strip().strip('"') for g in G for x in g]; nu=[x for x in cells if re.search(r'\d',x) and not re.search('[A-Za-z]',x)]; dc=[x for x in nu if d in x]
                bycol=any(all(d in g[c] for g in G if g[c].strip().strip('"') not in('',mk)) and any(V[a][c] is not None for a in range(h)) for c in range(w))
                must=len(dc)*2>=max(1,len(nu)) or bycol
                if not must: al=[([[float(x) for x in H[0].split(s)]]+ok if dm or not dr else R,None,dr)]; al=[x for x in al if x[0]!=R]
            if hd=='names+units' and not usen:
                u=[{'-':None,'1':1.}.get(H[1].split(s)[c],'x') for c in cc]
                if 'x' not in u:
                    if None in u: al=[(ok,nm,dr+1)] if dm and ok else []
                    elif dm or not dr: al=[([u]+ok,nm,dr)]
            out.append(Case('tr%d-%d'%(seed,i),t.encode(enc),tr,op,nm,dr if tr!=R else 0,None,al,'sep=%r dec=%s head=%s true options=%s %s tail'%(s,d,hd,o or '-','; '.join(F))))
    return out[:n]
