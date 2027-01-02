"""Checks made AFTER the run, when the result was known. They change nothing in it.
Needs the data and every result file on the author's computer. The output names two rows of NIST tables and is therefore not in the repository."""
import sys,json,math,re,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from tables import build,split
from run import ROOT
import numpy as np
T={t['id']:t for t in build(ROOT)}
J='D:/Stock/realdata/results/jobs/'
load=lambda t,b,p: json.load(open(f'{J}{t}.{b}.{p}.json',encoding='utf-8'))
env=dict(sin=math.sin,cos=math.cos,exp=math.exp,log=math.log,sqrt=math.sqrt,tanh=math.tanh,abs=abs,Abs=abs)
def val(f,names,row,m):
    try:
        v=eval(f.replace('^','**'),{'__builtins__':{}},{**env,**dict(zip(names,row))})
        return v if isinstance(v,(int,float)) and math.isfinite(v) and abs(v)<=1e100 else m
    except (ValueError,ZeroDivisionError,OverflowError,TypeError): return m
def res(t,b,p,a=None):
    a=a or load(t,b,p); d=T[t]; tr,he=split(d,b); m=math.fsum(d['y'][i] for i in tr)/len(tr)
    if a.get('values') is not None: P=[v if v is not None and math.isfinite(v) and abs(v)<=1e100 else m for v in a['values']]
    elif a.get('formula'): P=[val(a['formula'],d['names'],d['X'][i],m) for i in he]
    else: P=[m]*len(he)
    return [(d['X'][i],d['y'][i],q,m) for i,q in zip(he,P)]
def err(t,p,kind='inside',skip=()):
    r=[(y-q)**2 for b,k in enumerate(T[t]['blocks']) if k[0]==kind and b not in skip for _,y,q,_ in res(t,b,p)]
    return math.sqrt(math.fsum(r)/len(r))

# 1. The counts once more, with other code, and the ten worst blocks of each program
G=[t for t in T if T[t]['part']=='G']; N=[t for t in T if T[t]['part']=='N']
E={(t,p):err(t,p) for t in G+N for p in('typedgp','regression','pysr','operon','mean')}
q=sorted((E[t,'regression']/E[t,'typedgp'],t) for t in G)
print('G lost by own count',sum(x<.95 for x,_ in q)); print('around the line',[(t,round(x,4)) for x,t in q[24:40]])
for th in(.90,.92,.94,.95,.96,.98,1): print(th,sum(x<th for x,_ in q),end=' | ')
print()
print('N lost',sum(E[t,'regression']<.95*E[t,'typedgp'] for t in N))
for r in('pysr','operon'):
  w=sum(E[t,'typedgp']<.95*E[t,r] for t in G);l=sum(E[t,r]<.95*E[t,'typedgp'] for t in G);n=w+l;p=min(1,2*sum(math.comb(n,k) for k in range(min(w,l)+1))/2**n);print(r,'G own',w,l,60-w-l,'p',round(p,4),'median',round(float(np.median([E[t,'typedgp']/E[t,r] for t in G])),4))
s=sorted(load(t,b,'regression')['seconds'] for t in G for b in range(5)); print('regression seconds G: median',s[150],'max',s[-1],'over 60:',sum(x>60 for x in s),'over 90',sum(x>90 for x in s))
def e2(t):
  r=[]
  for b,k in enumerate(T[t]['blocks']):
    if k[0]!='inside': continue
    late=load(t,b,'regression')['seconds']>90
    r+=[(y-(m if late else q))**2 for _,y,q,m in res(t,b,'regression')]
  return math.sqrt(math.fsum(r)/len(r))
print('lost if late regression answers (>90 s) counted as none',sum(e2(t)<.95*E[t,'typedgp'] for t in G))
cnt=lambda p,a:sum(load(t,b,p)['seconds']>a for t in G for b in range(5)); print({p:cnt(p,60) for p in('typedgp','pysr','operon')})
print('keys',list(load(G[0],1,'typedgp')), [ (k,str(v)[:300]) for k,v in load(G[0],1,'typedgp').items() if k!='first'])
# ten worst per program, by error over the mean's and by ratio to best other
for p in('typedgp','pysr','operon'):
  o=[x for x in('typedgp','pysr','operon','regression') if x!=p]
  B=[]
  for t in G+N:
    for b,k in enumerate(T[t]['blocks']):
      if k[0]!='inside': continue
      f=lambda z:math.sqrt(np.mean([(y-q)**2 for _,y,q,_ in res(t,b,z)]))
      e={z:f(z) for z in o+[p,'mean']}; B.append((e[p]/e['mean'],t,b,e))
  B.sort(reverse=True); print('\n=====',p,'worst 10 inside blocks, by error / mean error')
  for x,t,b,e in B[:10]:
    a=load(t,b,p); print(f'\n{t}.{b} x{x:.2f}',{k:float(f'{v:.3g}') for k,v in e.items()},'sec',a['seconds'],'silent',a.get('silent')); print('  ',T[t]['names'],a.get('formula'))
    R=sorted(res(t,b,p),key=lambda z:-abs(z[1]-z[2]))[:2]; print('   worst rows',[([float(f'{u:.3g}') for u in X],float(f'{y:.4g}'),float(f'{q:.4g}')) for X,y,q,_ in R],'of',len(res(t,b,p)))
  print('blocks worse than mean',sum(x>1 for x,*_ in B),'of',len(B))

# 2. Readings of the warning, rounding, the judge of forms, time used
from report import Block
from judge import form
B=lambda t,b:Block(T[t],b,load(t,b,'typedgp'))
Z=[t for t in T if T[t]['part']=='Z']; N=[t for t in T if T[t]['part']=='N']; G=[t for t in T if T[t]['part']=='G']
bz=[(t,B(t,0) if len(T[t]['blocks'])==1 else None) for t in Z]
print('Z silent strict',sum(b.silent for _,b in bz),'any warning',sum(b.hushed for _,b in bz)); print('not silent:',[(t,b.hushed,b.size,b.given) for t,b in bz if not b.silent])
nb=[(t,b,B(t,b)) for t in N for b in range(5)]
print('N hushed',sum(x.hushed for *_,x in nb),'N by the S2 reading',sum(x.silent for *_,x in nb),[(t,b,x.silent,x.input) for t,b,x in nb if x.hushed])
# rounding: training error as TypedGP reports it against that of the printed formula
r=[]
for t in N+G:
  for b in range(len(T[t]['blocks'])):
    a=load(t,b,'typedgp'); m=re.search(r'^  1\. (.*)\n.*?training error ([\d.e+-]+)',a.get('repeated') or '',re.M)
    if not m or m.group(1).strip()!=a['formula']: r.append((None,t,b)); continue
    tr,_=split(T[t],b); e=math.sqrt(math.fsum((T[t]['y'][i]-val(a['formula'],T[t]['names'],T[t]['X'][i],float('nan')))**2 for i in tr)/len(tr)); r.append((e/float(m.group(2)) if float(m.group(2)) else 1,t,b))
q=sorted(x for x in r if x[0] is not None and x[0]==x[0]); print('rounding: blocks',len(q),'not matched',len(r)-len(q),'lowest',q[:2],'median',q[len(q)//2][0],'above 1.01:',[(round(x,3),t,b) for x,t,b in q if x>1.01])
# the form judge on the true laws, with this data
for t in N:
  d=T[t]
  if len(d['names'])!=1: continue
  x=[r[0] for r in d['X']]; X={d['names'][0]:np.linspace(min(x),max(x),200)}; noise=d['law']['noise']/float(np.std(d['y']))
  s=d['law']['starts'][-1]; L=[re.sub(r'\bb(\d)\b',lambda m:f'({s[int(m.group(1))-1]!r})',f) for f,s in zip(d['law']['forms'],[z[-1] for z in d['law']['starts']])]
  print(t,[form(l,l,d['names'],X,noise) for l in L][:4],end='; ')
print()
for p in('typedgp','pysr','operon'):
  s=[load(t,b,p)['seconds'] for t in G for b in range(5)]; s2=[load(t,b,p)['seconds'] for t in N for b in range(5)]; print(p,'mean seconds G',round(np.mean(s),1),'N',round(np.mean(s2),1))

# 3. The end blocks, and the rule applied to the other programs
G=[t for t in T if T[t]['part']=='G']
big={}
for t in G:
  for b in(0,4):
    for p in('typedgp','pysr','operon','regression'):
      if max(abs(y-q) for _,y,q,_ in res(t,b,p))>1000: big.setdefault(p,[]).append((t,b))
print('end blocks with a miss above 1000 km/s',big)
print([load('G.UGC02916',b,'typedgp')['formula'] for b in(0,4)])
from scipy.stats import binomtest; print('26 v 31 p',binomtest(26,57).pvalue)
E={(t,p):err(t,p) for t in G for p in('typedgp','regression','pysr','operon','mean')}
print('worse than mean',{p:sum(E[t,p]>E[t,'mean'] for t in G) for p in('typedgp','regression','pysr','operon')})
print('stop rule for the others',{p:sum(E[t,'regression']<.95*E[t,p] for t in G) for p in('pysr','operon')})
# losses by size
q=sorted((E[t,'typedgp']/E[t,'regression'],t) for t in G if E[t,'regression']<.95*E[t,'typedgp']); print('losses median factor',round(q[len(q)//2][0],2),'worst',[(t,round(x,2)) for x,t in q[-5:]])
