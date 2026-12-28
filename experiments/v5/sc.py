import random,subprocess,time,os,ctypes
r=random.Random(1)
def run(n,d,extra=[]):
    p=f'sc_{n}_{d}.txt'
    with open(p,'w') as f:
        for _ in range(n):
            x=[r.uniform(1,5) for _ in range(d)]; y=x[0]*x[1]/(1+x[0]*x[0])**.5*2.718**(-x[1]/3)+x[-1]**.5+r.gauss(0,.02); f.write(' '.join(f'{v:.6g}' for v in x+[y])+'\n')
    t=time.time()
    try: o=subprocess.run([r'..\v3\cfinal8.exe','--data',p,'--vars',','.join(f'x{i}' for i in range(d)),'--quiet','--seed','1','+RTS','-N4','-s'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=150)
    except subprocess.TimeoutExpired: print(n,d,'over 150 s',flush=True); return
    m=[l for l in o.stderr.splitlines() if 'maximum resid' in l or 'total memory in use' in l]; print(n,d,round(time.time()-t,1),'s',[x.strip()[:60] for x in m],flush=True)
for n,d in [(100,2),(1000,2),(10000,2),(100,10),(1000,10)]: run(n,d)
