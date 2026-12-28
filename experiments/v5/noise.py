import random,subprocess,re,os,collections,math
from concurrent.futures import ThreadPoolExecutor
os.makedirs('noise',exist_ok=True)
def mk(kind,s):
    r=random.Random(s); n=100; X=[[r.uniform(-3,3),r.uniform(-3,3)] for _ in range(n)]
    if kind=='white': y=[r.gauss(0,1) for _ in X]
    if kind=='heavy tails': y=[r.gauss(0,1)/max(.05,abs(r.gauss(0,1))) for _ in X]
    if kind=='random walk over time':
        X=[[i/10] for i in range(n)]; y=[0.0]
        for i in range(n-1): y.append(y[-1]+r.gauss(0,1))
    p=f'noise/{kind[:5].strip()}{s}.txt'; open(p,'w').write('\n'.join(' '.join(f'{v:.6g}' for v in x+[t]) for x,t in zip(X,y))); return p,len(X[0])
def run(a):
    k,s=a; p,d=mk(k,s); o=subprocess.run([r'..\v3\cfinal8.exe','--data',p,'--vars',','.join('xz'[:d]),'--quiet','--seed',str(s),'+RTS','-N2'],capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
    f=re.search(r'Best formula : (.*)',o); v=re.search(r'Verdict\s*: (.*)',o); w=[l for l in o.splitlines() if re.search('warn|noise|no law|constant|not support|trust',l,re.I)][:2]
    return k,(f.group(1) if f else o[-200:]),(v.group(1) if v else ''),w
J=[(k,s) for k in('white','heavy tails','random walk over time') for s in range(1,21)]
with ThreadPoolExecutor(3) as ex: R=list(ex.map(run,J))
for k in dict.fromkeys(j[0] for j in J):
    g=[r for r in R if r[0]==k]; print(k,'formulas using an input:',sum(bool(re.search(r'\b[xz]\b',r[1])) for r in g),'of',len(g),collections.Counter(r[2][:60] for r in g)); print('   ',g[0][1][:150],g[0][3],'|',g[1][1][:150])
