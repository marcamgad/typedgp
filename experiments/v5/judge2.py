import csv,sys,math,random,collections,multiprocessing as mp,time
import numpy as np
T=r"D:\tmp\typedgp-work\p8\test\\"[:-1]
L="""I.50.26|x1 w t a|x1*(cos(w*t)+a*cos(w*t)**2)
II.2.42|k t1 t2 a d|k*(t2-t1)*a/d
II.3.24|p r|p/(4*pi*r**2)
II.4.23|q eps r|q/(4*pi*eps*r)
II.6.11|eps pd t r|pd*cos(t)/(4*pi*eps*r**2)
II.6.15a|eps pd r x y z|3*pd*z*sqrt(x**2+y**2)/(4*pi*eps*r**5)
II.6.15b|eps pd t r|3*pd*cos(t)*sin(t)/(4*pi*eps*r**3)
II.8.7|q eps d|3*q**2/(20*pi*eps*d)
II.8.31|eps ef|eps*ef**2/2
II.10.9|s eps chi|s/(eps*(1+chi))
II.11.3|q ef m w0 w|q*ef/(m*((w0+5)**2-w**2))
II.11.17|n0 k tm t pd ef|n0*(1+pd*ef*cos(t)/(k*tm))
II.11.20|n pd ef k t|n*pd**2*ef/(3*k*t)
II.11.27|n a eps ef|n*a*eps*ef/(1-n*a/3)
II.11.28|n a|1+n*a/(1-n*a/3)
II.13.17|eps c i r|i/(2*pi*eps*c**2*r)
II.13.23|p v c|p/sqrt(1-v**2/(36*c**2))
II.13.34|p v c|p*v/6/sqrt(1-v**2/(36*c**2))
II.15.4|m b t|-(m*b*cos(t))
II.15.5|pd ef t|-(pd*ef*cos(t))
II.21.32|q eps r v c|q/(4*pi*eps*r*(1-v/(6*c)))
II.24.17|w c d|sqrt(4*w**2/c**2-pi**2/d**2)
II.27.16|eps c ef|eps*c*ef**2
II.27.18|eps ef|eps*ef**2
II.34.2a|q v r|q*v/(2*pi*r)
II.34.2|q v r|q*v*r/2
II.34.11|g q b m|g*q*b/(2*m)
II.34.29a|q h m|q*h/(4*pi*m)
II.34.29b|g mu b jz h|g*mu*b*jz/h
II.35.18|n0 k t m b|n0/(exp(m*b/(k*t))+exp(-m*b/(k*t)))
II.35.21|n mu b k t|n*mu*tanh(mu*b/(k*t))
II.36.38|mu b k t a eps c m|mu*b/(k*t)+mu*a*m/(eps*c**2*k*t)
II.37.1|mu chi b|mu*(1+chi)*b
II.38.3|y a x d|y*a*x/d
II.38.14|y s|y/(2*(1+s))
III.4.32|h w k t|1/(exp(h*w/(k*t))-1)
III.4.33|h w k t|h*w/(exp(h*w/(k*t))-1)
III.7.38|mu b h|2*mu*b/h
III.8.54|e t h|sin(e*t/h)**2
III.9.52|pd ef t h w w0|pd*ef*t/h*sin((w-w0)*t/2)**2/((w-w0)*t/2)**2
III.10.19|mu bx by bz|mu*sqrt(bx**2+by**2+bz**2)
III.12.43|n h|n*h
III.13.18|e d k h|2*e*d**2*k/h
III.14.14|i0 q v k t|i0*(exp(q*v/(k*t))-1)
III.15.12|u k d|2*u*(1-cos(k*d))
III.15.14|h e d|h**2/(2*e*d**2)
III.15.27|a n d|2*pi*a/(n*d)
III.17.37|b a t|b*(1+a*cos(t))
III.19.51|m q h n eps|-(m*q**4/(2*(4*pi*eps)**2*h**2*n**2))
III.21.20|p q a m|-(p*q*a/m)"""
LAWS={l.split('|')[0]:l.split('|')[1:] for l in L.splitlines()}
def table(p,v,s): return np.loadtxt(f"{T}feynman-{p}.{v}.{s}.txt",comments='#',ndmin=2)
def job(args):
    import sympy as S
    from sympy.parsing.sympy_parser import parse_expr
    i,p,v,s,f=args
    names,law=LAWS[p][0].split(),LAWS[p][1]; D=table(p,v,s); X=D[:,:len(names)]
    sy={n:S.Symbol(n,positive=True) if (X[:,j]>0).all() else S.Symbol(n,real=True) for j,n in enumerate(names)}
    loc={**sy,'abs':S.Abs,'pi':S.Float(3.1415926535)}
    def rnd(e):
        return e.xreplace({a:(S.Integer(0) if abs(a)<1e-4 else S.Float(round(float(a),3),6)) for a in e.atoms(S.Float)})
    P=lambda t:parse_expr(t.replace('^','**'),local_dict=loc,evaluate=True)
    num=lambda e:np.broadcast_to(np.array(S.lambdify([sy[n] for n in names],e,'numpy')(*X.T),dtype=complex),(len(X),))
    r=dict(A=0,N=0,E=0,note='')
    try:
        raw=P(f); g=rnd(raw); L0=P(law); Lr=rnd(L0)
        with np.errstate(all='ignore'):
            y=num(L0).real; yh=num(raw); 
            if not np.isfinite(yh).all() or abs(yh.imag).max()>1e-9*(1+abs(yh.real).max()): r['note']='undefined on a row'; return i,r
            r2=1-((D[:,-1]-yh.real)**2).sum()/((D[:,-1]-D[:,-1].mean())**2).sum()
            if r2<=0.5: r['note']='R2'; return i,r
            a,b=num(Lr).real,num(g).real; d=a-b; q=a/b
        if not g.free_symbols: return i,r
        cd=np.std(d)<=1e-3*np.std(a); cr=np.isfinite(q).all() and abs(q.mean())>0 and np.std(q)<=1e-3*abs(q.mean())
        r['N']=int(cd or cr); r['E']=int((cd or cr) and abs(d.mean())<=.005*np.std(a) and abs(np.median(q)-1)<=.005)
        # not even nearly constant: simplify cannot make it so (the check allows 5% for rounding)
        if np.std(d)>.05*np.std(a) and not(np.isfinite(q).all() and np.std(q)<=.05*abs(q.mean())): r['note']='numerically apart'; return i,r
        dif=rnd(S.simplify(rnd(L0-0*S.Integer(1)-raw.xreplace({x:x for x in ()})) if False else rnd(Lr-g)))
        rat=rnd(S.simplify(rnd(Lr/g)))
        r['A']=int(not dif.free_symbols or (not rat.free_symbols and rat!=0))
    except Exception as e: r['note']='error '+repr(e)[:80]
    return i,r
def child(q,out):
    for a in iter(q.get,None): out.put(('start',a[0],time.time())); out.put(('done',)+job(a))
if __name__=='__main__':
    # check the hand-typed laws against the clean tables
    import sympy as S
    for p,(n,l) in LAWS.items():
        D=table(p,'clean',1); n=n.split(); y=S.lambdify(n,S.sympify(l,locals={k:S.Symbol(k) for k in n}),'numpy')(*D[:,:len(n)].T)
        assert np.max(abs(y-D[:,-1]))<=2e-3*np.std(D[:,-1])+1e-3, (p,np.max(abs(y-D[:,-1])))
    print('laws agree with the tables:',len(LAWS))
    rows=list(csv.DictReader(open(r"D:\Stock\typedgp\compare\results\answers.csv",encoding='utf-8')))
    todo=[]
    for i,r in enumerate(rows):
        r['p']=r['problem'].replace('feynman-','')
        if r['formula'] and not r['note'].startswith('late'): todo.append((i,r['p'],r['variant'],r['seed'],r['formula']))
        r.update(A=0,N=0,E=0,why='no answer')
    ctx=mp.get_context('spawn'); W=6
    parts=[todo[k::W] for k in range(W)]; ws=[]
    out=ctx.Queue()
    def launch(k,js):
        q=ctx.Queue(); [q.put(j) for j in js]; q.put(None); pr=ctx.Process(target=child,args=(q,out)); pr.start(); return pr
    left={k:list(js) for k,js in enumerate(parts)}; procs={k:launch(k,left[k]) for k in left}; began={}; own={j[0]:k for k,js in left.items() for j in js}; n=0
    import queue
    while n<len(todo):
        try:
            m=out.get(timeout=1)
            if m[0]=='start': began[own[m[1]]]=(m[1],m[2])
            else:
                i,res=m[1],m[2]
                if any(j[0]==i for j in left[own[i]]):
                    rows[i].update(A=res['A'],N=res['N'],E=res['E'],why=res['note']); left[own[i]]=[j for j in left[own[i]] if j[0]!=i]; n+=1; began.pop(own[i],None)
        except queue.Empty: pass
        for k,(i,t) in list(began.items()):
            if time.time()-t>20:   # keep the numerical verdict out: a timeout is a failure of A only
                procs[k].kill(); procs[k].join(); rows[i].update(why='simplify timed out',N=-1,E=-1); left[k]=[j for j in left[k] if j[0]!=i]; n+=1; began.pop(k); procs[k]=launch(k,left[k])
    for pr in procs.values(): pr.kill()
    with open('judge2.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['budget','setting','system','problem','variant','seed','frozen','A','N','E','why']); [w.writerow([r['budget'],r['setting'],r['system'],r['p'],r['variant'],r['seed'],r['level'],r['A'],r['N'],r['E'],r['why']]) for r in rows]
