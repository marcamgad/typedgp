from g2 import *
C=[]; n={}
def H(cl,data,truth,opts='',names=None,**k):
    n[cl]=n.get(cl,0)+1; C.append(Case('%s-%03d'%(cl,n[cl]),data,truth,opts,names,**k))
DM='--drop-missing'; N=['a','b','y']; VY='--vars a,b --target-column y'; T=[[1,2,3],[4,5,6]]; begin='numbers begin in line 1'
# N6 aligned tables with blank cells; every row has the same count of values
import random
r=random.Random(5)
def sparse(w,fmt,align,rows,cols,miss,sep='  '):
    L=[]
    for _ in range(rows):
        cells=[fmt(r) for _ in range(cols)]
        for m in r.sample(range(cols),miss): cells[m]=''
        L.append(sep.join((c.rjust(w) if align=='r' else c.ljust(w)) for c in cells))
    return L
for w,f,nm in [(4,lambda r:'%.1f'%r.uniform(1,99),'f1'),(8,lambda r:'%.3f'%r.uniform(-9,99),'f3'),(2,lambda r:str(r.randint(1,99)),'int'),(10,lambda r:'%g'%r.uniform(.001,1000),'g'),(1,lambda r:str(r.randint(1,9)),'digit'),(12,lambda r:'%.4e'%r.uniform(-9,9),'e')]:
    for al in 'rl':
        for cols,miss in ((3,1),(4,1),(4,2),(5,2)):
            for sep in ('  ',' '):
                for trim in (0,1):
                    k=cols-miss
                    for _ in range(30):
                        L=sparse(w,f,al,5,cols,miss,sep)
                        if len({tuple(bool(x[i*(w+len(sep)):i*(w+len(sep))+w].strip()) for i in range(cols)) for x in L})>1: break
                    if trim: L=[x.rstrip() for x in L]
                    H('N6','\n'.join(L)+'\n',R,'--vars '+','.join('pqrs'[:k-1]),kind=nm,note='blank cells, %s %s %d-%d'%(nm,al,cols,miss))
H('N6','t     A     B\n1.0  5.5\n2.0       6.5\n',R); H('N6','1\t5.5\t\n2\t\t6.5\n3\t7.5\t\n',R,'--vars p'); H('N6','1\t5.5\n2\t\t6.5\n3\t7.5\n',R,'--vars p'); H('N6','1,5.5,\n2,,6.5\n3,7.5,\n',R,'--vars p'); H('N6','1,5.5,\n2,,6.5\n3,7.5,\n',R,'--vars p '+DM); H('N6','1;5,5;\n2;;6,5\n3;7,5;\n',R,'--vars p '+DM); H('N6','1\t5.5\t\n2\t\t6.5\n3\t7.5\t\n',R,'--vars p '+DM); H('N6','1.0  2.0 3.0\n10.0 2.0 3.0\n  1.0 20.0  3.5\n',[[1,2,3],[10,2,3],[1,20,3.5]]); H('N6','1    2 3\n4 5    6\n',R)
# printed tables: index without a name, names with blanks
for h,cells in [('  flow rate    y',('0        1.5  2.5','1        3.5  4.5')),('   x  y [m]',('0  1.5    2.5','1  3.5    4.5')),('   x  y (m)',('0  1.5    2.5','1  3.5    4.5')),('     T in K  y',('a  1.5  2.5 3 ',)),('    v   E kin',('1  1.5    2.5','2  3.5    4.5')),('  Speed (m/s)  Drag',('1        1.5   2.5','2        3.5   4.5')),('   Item no.  y',('0       1.5  2.5','1       3.5  4.5'))]:
    H('N6p',h+'\n'+'\n'.join(cells)+'\n',R,note='pandas to_string: index has no name, a name holds a blank')
H('N6p','         x    y\nrow 1  1.5  2.5\nrow 2  3.5  4.5\n',R); H('N6p','Speed (m/s) Drag\n1.5 2.5\n',[[1.5,2.5]]); H('N6p','Wind Speed\tDrag\n1.5\t2.5\n',[[1.5,2.5]],'',['Wind Speed','Drag']); H('N6p','Speed (m/s)   Drag (N)\n1 1.5 2.5 3\n',R,note='4 words, 4 numbers'); H('N6p','x y total sum\n1 2 3 4\n5 6 7 8\n',[[1,2,3,4],[5,6,7,8]],'',['x','y','total','sum'])
H('N6p','x     y     std err\n1.5  2.5  0.1  0.2\n',R); H('N6p','Intercept Std. Error\n1.5 2.5 3.5\n',R)
# N7 missing marks
for m in [':','..','...','…','x','X','/','k.A.','n.d.','ND','n.a.','N.A.','#','(NA)','BDL','<LOD','<0.5','>100','TBD','unknown','tr','Trace','e','E','+','--','---','–','—','*','\u2212','$','%','%5','M','99999 M','NAN','nan','na','Na','NONE','none','Nul','(blank)','<null>','undefined','NULL','no','.','-','?','""','" "','"NA"','\u00a0','\u200b','-inf','inf','Inf','1.#INF','1.#QNAN','-1.#IND','1.#QNAN0','-1.#IND00','1#INF','1.#IO','1.#SNAN','nan0x1','-nan(ind)','nan(snan)']:
    for sp in ',;\t':
        j=sp.join; H('N7',j(N)+'\n'+j('123')+'\n'+j(['4',m,'6'])+'\n'+j('789')+'\n',R); H('N7',j(N)+'\n'+j('123')+'\n'+j(['4','5',m])+'\n'+j('789')+'\n',R)
        H('N7',j(N)+'\n'+j('123')+'\n'+j(['4','5',m])+'\n'+j('789')+'\n',[[1,2,3],[7,8,9]],DM,N,drop=1)
    if ' ' not in m and m!='\u00a0': H('N7','a b y\n1 2 3\n4 5 %s\n7 8 9\n'%m,R); H('N7','1 2 4\n4 5 %s\n7 8 9\n'%m,R)
H('N7','a,b,y,n\n1,2,3,\n4,5,6,x\n7,,9,z\n',T,VY+' '+DM,N,drop=1); H('N7','a,b,y,n\n1,2,3\n4,5,6,x\n',R,VY); H('N7','"r","a","b","y"\n"1",1,2,\n"2",4,5,6\n',R,VY); H('N7','"a","b","y"\n"1",10,20,\n"2",40,50,\n',R,note='R row names, y empty'); H('N7','a,b,y\n1,2,3,\n4,5,6,\n',T,'',N); H('N7','a,b,y\n1,10,20,\n2,40,50,60\n',R); H('N7','a,b,y\n,10,20\n4,5,6\n7,8,9,\n',R); H('N7','a,b,y\n,1,2,3\n4,5,6,\n',R); H('N7','1,2,3,\n,4,5,6\n',R); H('N7','1,2,3\n,,\n4,5,6\n',R); H('N7','1,2,3\n,,\n4,5,6\n',T,DM,drop=1); H('N7','1\t2\t3\n\t\t\n4\t5\t6\n',R,alts=[(T,None,0)]); H('N7','1\t2\t3\n4\t5\n6\t7\t8\n',R,DM); H('N7','a\tb\ty\n1\t2\t3\n4\t5\n7\t8\t9\n',R,DM,alts=[([[1,2,3],[7,8,9]],N,1)])
# N8 quotes
for q in ['"5"x','"5"%','"5" "6"','"5""','""5"','"5"""','"""5"','"5".5','"5"."5"','5"6"','5"6','"5"-','"5\'','\'5\'','\'5','`5`','«5»','„5“','”5”','"5\n"','"\n5"','"5\t"','\\"5\\"','"5;6"','"5 6"','"5,6"','"+5"5','"5"\u00a05']: H('N8','a,b,y\n1,%s,3\n4,5,6\n'%q,R); H('N8','a\tb\ty\n1\t%s\t3\n4\t5\t6\n'%q,R); H('N8','a b y\n1 %s 3\n4 5 6\n'%q,R)
H('N8','a,b,y\n1,"2\n",3\n4,5,6\n',R); H('N8','a,b,y,n\n1,2,3,"p\n9,9,9,q"\n4,5,6,r\n',T,VY,N,note='false row out of a note'); H('N8','n,a,b,y\n"p\nq,9,9,9",1,2,3\nr,4,5,6\n',R,VY); H('N8','a;b;y;n\n1;2;3;"p\n9;9;9;q\n8;8;8;s"\n4;5;6;r\n',T,VY,N); H('N8','a,b,y,n\n1,2,3,"p\n9,9,9,"\n4,5,6,r\n',T,VY,N); H('N8','a,b,y,n\n1,2,3,"p ""x""\n9,9,9,q"\n4,5,6,r\n',T,VY,N); H('N8','a,b,y,n\n1,2,3,p\n4,5,6,"q\n# c"\n7,8,9,r\n',R,VY,alts=[(T+[[7,8,9]],N,0)]); H('N8','a,b,y,n\n1,2,3,"p\n#x\n\n"\n4,5,6,r\n',T,VY,N,alts=[]); H('N8','a,b,y,n\n1,2,3,5"\n4,5,6,6"\n7,8,9,x\n',T+[[7,8,9]],VY,N); H('N8','a\tb\ty\tn\n1\t2\t3\t"p\n9\t9\t9\tq"\n4\t5\t6\tr\n',T,VY,N)
H('N8','"a;b",x,y\n1,2,3\n4,5,6\n',T,'',['a;b','x','y']); H('N8','"a\tb",x,y\n1,2,3\n4,5,6\n',T); H('N8','"a,b" x y\n1 2 3\n4 5 6\n',T,'',['a,b','x','y']); H('N8','"a;b" "x,1" y\n1,5 2 3\n',[[1.5,2,3]]); H('N8','"flow rate" "x y" z\n1 2 3\n',[[1,2,3]],'',['flow rate','x y','z']); H('N8','x,"y, corr",z\n1,2,3\n',[[1,2,3]],'',['x','y, corr','z'])
# N9 signs and spellings
for s in ['- 5','+ 5','- -5','++5','-+5','−-5','-−5','–-5','−–5','(−5)','5-','5 -','−','-(5','CR 5','5 CR','5Cr','DR5','1.23(4)','1.23(4)e2','1.23+-0.04','1.23±0.04','1.23 +/- 0.04','5!','5~','5#','5_','5_000','1__0','0x1p3','0x1.8p1','0o17','0b101','&HFF','FFh','1e','1e+','1E 5','1 E5','1e5e5','1.e','.e1','e1','1,e5','1.2.3','1:2','01:02','1h','1/3','1 1/2','½','2^3','2**3','1.5·10^3','1.5x10^3','1.5×10³','1.5*10^3','1.5E','1.5E+','1e5 ','５','۵','५','৫','1٫5','1٬234','1.5\u0301','5\u20dd','1\u200c5','1\u2060','\u202a5\u202c','\u202d5','1\\5','5&nbsp;','&#53;','=1+2','=5','+5+','5,-','5.-','5.--','5,—','R$5','5kr','5 zł','₹5','5₽','¥5','5 USD','0.5e','1.0f0','1.5d0','1.5D0','1.5q0','1.5_dp','1.5L','3+0i','3j','(3,0)','[3]','1e5L','True','T','1.5e+0052','1.5+3','1.5-300','NaN5','5NaN','inf5','5inf','0.1.','..5','5e3.','5e.3','1e1e','1_0.5','1,_5']:
    H('N9','a,b,y\n1,%s,3\n4,5,6\n'%s,R); H('N9','a;b;y\n1;%s;3\n4;5;6\n'%s,R); H('N9','a\tb\ty\n1\t%s\t3\n4\t5\t6\n'%s,R)
good={'0x1F':31,'0b101':5,'0o17':15,'５':5,'5_000':5000,'1.5d0':1.5,'1.5D0':1.5,'1e5 ':1e5,'1.5e+0052':1.5e52,'\u202a5\u202c':5,'\u202d5':5,'0x1p3':8}
for c in C:
    if c.id.startswith('N9'):
        for s,v in good.items():
            if any((sp+s+sp).encode() in c.data for sp in ',;\t'): c.truth=[[1,v,3],[4,5,6]]; c.names=N
# N10 names and options
H10=lambda h,o,t,nm=None,**k: H('N10',h+'\n1,2,3\n4,5,6\n',t,o,nm,**k)
A=[[2,3],[5,6]]; B=[[1,3],[4,6]]
for h,o,t,nm in [('T (K),T,y','--vars T --target-column y',A,['T','y']),('T,T (K),y','--vars T --target-column y',B,['T','y']),('T_K,T [K],y','--vars T --target-column y',A,['T [K]','y']),('f(x),f,y','--vars f --target-column y',A,['f','y']),('log(x),x,y','--vars log --target-column y',R,None),('x/m,x (cm),y','--vars x --target-column y',R,None),('x (old),x (new),y','--vars x --target-column y',R,None),('x(1),x(2),y','--vars x --target-column y',R,None),('x[t-1],x[t],y','--vars x --target-column y',R,None),('d(x)/dt,x,y','--vars d --target-column y',R,None),('sin(a),b,y','--vars sin --target-column y',R,None),('E(J),E(cal),y','--vars y --target-column E',R,None),('a,a.1,y','--vars a --target-column y',B,['a','y']),('a (raw),a,y (raw)','--vars a --target-column y',A,['a','y (raw)']),('a,y,y (sd)','--vars a --target-column y',[[1,2],[4,5]],['a','y']),('a,y (sd),y','--vars a',R,None),('y (sd),a,y','--vars a --target-column y',A,['a','y']),('y (pred),a,y (true)','--vars a --target-column y',R,None),
  ('x (m),y (s),x_err','--vars x,y',T,['x (m)','y (s)','x_err']),('log(P),P (Pa),y','--vars P --target-column y',A,['P (Pa)','y']),('P (Pa)^2,P,y','--vars P --target-column y',A,['P','y']),('1/T (1/K),T,y','--vars T --target-column y',A,['T','y']),('T (min),T (max),T','--vars T',R,None),('mean(x),std(x),y','--vars mean,std',R,None),('x (1),b,y','--vars x --target-column y',B,None),('x (rank),b,y','--vars x --target-column y',B,None)]: H10(h,o,t,nm,ok=r'x = "x \((1|rank)\)"' if 'rank' in h or '(1)' in h else None)
for h,o in [('M,V,E','--vars p,q'),('E,M,V','--vars mass,speed'),('y,x1_mm,x2_mm','--vars x1,x2'),('time,x,y','--vars x1,x2'),('E,Mass,Velocity','--vars m,v'),('y,x_1,x_2','--vars x1,x2'),('y,X.1,X.2','--vars X1,X2'),('y,alpha,beta','--vars a,b'),('y,x-1,x-2','--vars x1,x2'),('Y (J),x 1,x 2','--vars x1,x2'),('y,α,β','--vars alpha,beta'),('y,x₁,x₂','--vars x1,x2'),('y,x²,x³','--vars x2,x3'),('t,p\u200b,q\u200b','--vars p,q'),('y,"x ","z "','--vars x,z'),('у,х,z','--vars x,y')]:
    H10(h,o,R,ok=r'Columns: \S+ = "',note='names not in the header line, taken by place')
H10('y,"x ","z "','--vars x,z',[[2,3,1],[5,6,4]]); H10('x,x,y','--target-column x',R); H10('a,b,target','',T,['a','b','target']); H10('target,b,y','',T,['target','b','y'],note=''); H10('a,b,y','--vars a,b --target-column a',R); H10('a,b,y','--vars=b,a',R,alts=[([[2,1,3],[5,4,6]],['b','a','y'],0)]); H10('x,y,z','--vars y,x',[[2,1,3],[5,4,6]],['y','x','z']); H10('x1,x10,x2','--vars x1,x2',[[1,3,2],[4,6,5]],['x1','x2','x10']); H10('a,b,y','--vars b,a,b',R); H10('a,b,y','--target-column 1',R); H10('"1","2","3"','--target-column 1',[[2,3,1],[5,6,4]],['2','3','1']); H10('"3","2","1"','--vars 1,2',[[3,2,1],[6,5,4]],['1','2','3']); H10('"2","1","y"','--vars 1 --target-column y',A,['1','y']); H10('$x$,$y$,$z$','--vars y,x',[[2,1,3],[5,4,6]],['$y$','$x$','$z$']); H10('x:y,x-y,z','--vars x --target-column z',R)
H('N10','1,2,3\n4,5,6\n',R,'--vars y,x --target-column z'); H('N10','1,2,3.5\n4,5,6\n',[[1,2,3.5],[4,5,6]],'--vars y,x',ok='place')
# ---- slips of mine, corrected after the first run (listed in VERDICT.md)
by={c.id:c for c in C}
for i in ('N6p-011','N6p-013','N6p-014'): by[i].ok='Columns: '            # as many words as numbers and nothing that shows an index: cannot be seen
by['N7-768'].ok='Columns: '                                               # trailing separators, three names, three values: the plain reading
for i in ('N8-064','N8-065','N8-066'): by[i].alts=[([[1,5,3],[4,5,6]],N,0)]     # a blank inside the quotes changes nothing
for i in ('N8-077','N8-078'): by[i].alts=[([[1,5.6,3],[4,5,6]],N,0)]             # 5.6, and said
for i in ('N10-006','N10-010','N10-024'): by[i].ok='Columns: '            # the note names the column taken
# further cases after the first look: blank first or last column only
for k,L in enumerate([['1.0  5.5','2.0  6.5','     7.5  0.3','4.0  8.5'],['      1.5  2.5','1.0   1.7  2.7'][:1]+['1.0   1.7     '],['12.1  13.2      ','      14.2  15.3'],['2020  1.5','2021  1.6','      1.7  0.9','2023  1.8'],['1  2  3   ','   5  6  7','8  9  1   ']]):
    H('N6e','\n'.join(L)+'\n',R,'' if k==4 else '--vars p',note='blank only in the first or last column')
