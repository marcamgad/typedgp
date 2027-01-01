from g4 import *
import itertools,random
C=[]; cnt={}
def H(cl,data,truth,opts=(),names=None,**k):
    global C
    cnt[cl]=cnt.get(cl,0)+1; C.append(Case('%s-%03d'%(cl,cnt[cl]),data,truth,opts,names,**k))
S=lambda s:['--separator',s]; D=lambda s:['--decimal',s]; N=lambda *a:['--names',','.join(a)]; K=lambda n:['--skip',str(n)]; V=lambda v,t=None:['--vars',v]+(['--target-column',t] if t else []); DM=['--drop-missing']
NM={'comma':',','semicolon':';','tab':'\t','blank':' '}
T=[[1.5,2,3.25],[4,5.5,6]]; T2=[[1.5,2],[4,5.5]]; ABY=['a','b','y']
# SF: false statement about the separator, leftovers of the true one must be seen
for tr in NM:
    for fa in list(NM)+['|',':','/']:
        if NM.get(fa,fa)==NM[tr]: continue
        for hd in(0,1,2):
            for body,dec in((['1.5','2','3.25'],0),(['1,5','2','3,25'],1),(['3','7','8'],0)):
                if dec and tr=='comma': continue
                w=NM[tr].join; txt=(w(ABY)+'\n' if hd==1 else '')+w(body)+'\n'+w(body[::-1])+'\n'
                for o in([],N('a','b'),N('a','b','y'),N('a','b','c','d')) if hd!=1 else ([],K(1)+N('a','b')):
                    for dd in([],D('comma')) if dec else ([],): H('SF',txt,R,S(fa)+o+dd,note='false separator')
# leftover separators at the ends of the cells
for q in['\t',';','|',' ','\u00a0',',']:
    for fa in['comma','semicolon','tab','blank']:
        if NM[fa]==q or (q==' ' and fa!='blank') : continue
        z=NM[fa]
        for a,b in((q,''),('',q),(q,q),(q+q,'')): 
            H('SE','%s3%s7%s\n%s7%s8%s\n'%(a,z,b,a,z,b),R,S(fa)+N('a','b'),note='remains of %r at the edge'%q)
            H('SE','%s3%s7%s\n%s7%s8%s\n'%(a,z,b,b,z,a),R,S(fa)+N('a','b'),note='remains, alternating %r'%q)
# ST: true statements, single signs
for s in'|:/~!$%&*_=^\\\'`@?<>{}[]()§·xzETt':
    w=s.join; H('ST',w(['1.5','2','3.25'])+'\n'+w(['4','5.5','6'])+'\n',T,S(s)+N(*ABY),ABY)
    H('ST',w(['a','b','y'])+'\n'+w(['1.5','2','3.25'])+'\n'+w(['4','5.5','6'])+'\n',T,S(s),ABY)
    H('ST',w(['1.5','','3.25'])+'\n'+w(['4','5.5','6'])+'\n',[T[1]],S(s)+N(*ABY)+DM,ABY,drop=1)
for s,a in(('.','15'),('5','1.2'),('-','1.2'),('+','1'),('e','2'),('E','2'),('0','12'),('"','2'),('#','2'),('d','2')):
    H('ST',s.join([a,a,a])+'\n'+s.join([a,a,'3'])+'\n',[[float(a)]*3,[float(a)]*2+[3]],S(s)+N(*ABY),ABY)
for s in['-','+','.','e','5','0','1','"','#']:
    H('SX','1.5,-2,3.0e5\n-4,5.5,6e-1\n',R,S(s)+N('a','b'),note='sign inside numbers'); H('SX','1.5-2\n3.5-4\n',[[1.5,2],[3.5,4]] if s=='-' else R,S(s)+N('a','b')); H('SX','15\n25\n',R,S(s)+N('a','b'),note='digits as separator'); H('SX','1e5\n2e6\n',R,S(s)+N('a','b')); H('SX','1.5\n2.5\n',R,S(s)+N('a','b')) ; H('SX','-1-2\n-3-4\n',R,S(s)+N('a','b')); H('SX','150\n250\n',R,S(s)+N('a','b'))
for s in['','  ','||','comma,','COMMA','Tab','\\t','space','spaces','white','none',',',';','\t',' ']: H('SW','1.5,2,3.25\n4,5.5,6\n',T,S(s)+N(*ABY),ABY); H('SW','1.5\t2\t3.25\n4\t5.5\t6\n',T,S(s)+N(*ABY),ABY); H('SW','1.5 2 3.25\n4 5.5 6\n',T,S(s)+N(*ABY),ABY)
# B: blanks
B=S('blanks')
for g in[' ','  ','    ','\t','\t\t',' \t','\u00a0','\u2003','\u3000','\u200b','\x0b','\x0c']:
    for e in['',' ',g]:
        H('B',e+'1.5'+g+'2'+g+'3.25'+e+'\n'+'4 5.5   6\n',T,B+N(*ABY),ABY); H('B','a'+g+'b'+g+'y\n1.5'+g+'2'+g+'3.25'+e+'\n4 5.5   6\n',T,B+K(1)+N(*ABY),ABY)
H('B','a b y\n1.5  2 3.25\n',R,B+N(*ABY)); H('B','1.5       3.25\n4   5.5  6\n',R,B+N(*ABY)+DM); H('B','1.5    3.25\n4  5.5  \n',R,B+N(*ABY)+DM); H('B','1.5  -  3.25\n4   5.5  6\n',[T[1]],B+N(*ABY)+DM,ABY,drop=1); H('B','1.5  NA  3.25\n4   5.5  6\n',[T[1]],B+N(*ABY)+DM,ABY,drop=1); H('B','1.5  2  3.25\n4   5.5  6\n',R,B); H('B','a b y\n1.5  2  3.25\n4   5.5  6\n',R,B+K(1)); H('B','"r 1" 1.5 2\n"r 2" 4 5.5\n',T2,B+N('n','a','y')+V('a','y'),['a','y']); H('B','r 1 1.5 2\nr 2 4 5.5\n',R,B+N('n','a','y')+V('a','y')); H('B','r 1 1.5 2\nr 2 4 5.5\n',T2,B+N('n','i','a','y')+V('a','y'),['a','y']); H('B','1.5  2  3.25  \n 4   5.5  6\n',T,B+N(*ABY),ABY); H('B','1 234,5  2\n3 456,5  4\n',R,B+D('comma')+N('a','y')); H('B','1 234,5  2\n3 456,5  4\n',R,B+D('comma')+N('a','b','y'),note='1 234,5 with blank as thousands; names say three',ok='.'); H('B','1.5 2 3.25\n\n4 5.5 6\n\n',T,B+N(*ABY),ABY); H('B','1.5  2  3.25\n   \n4   5.5  6\n',T,B+N(*ABY),ABY)
H('B','------ --- ---\n1.5  2  3.25\n4   5.5  6\n',R,B+N(*ABY)); H('B','------ --- ---\n1.5  2  3.25\n4   5.5  6\n',T,B+K(1)+N(*ABY),ABY); H('B','1.5  2  3.25\n------ --- ---\n4   5.5  6\n',R,B+N(*ABY)+DM,note='rule read as missing row',alts=[(T,ABY,1)]); H('B','- - -\n1.5  2  3.25\n4   5.5  6\n',T,B+N(*ABY)+DM,ABY,drop=1)
# D: decimals
for z in NM:
    w=NM[z]; q=(lambda s:'"%s"'%s) if z=='comma' else (lambda s:s)
    j=lambda *a:w.join(q(x) for x in a)
    if z!='comma' or 1:
        H('D',j('a','y')+'\n'+j('1,5','2')+'\n'+j('4','5,5')+'\n',T2,S(z)+D('comma'),['a','y']); H('D',j('a','y')+'\n'+j('1,5','2')+'\n'+j('4','5,5')+'\n',R,S(z)+D('point'),note='false decimal'); H('D',j('a','y')+'\n'+j('1.5','2')+'\n'+j('4','5.5')+'\n',R,S(z)+D('comma'),note='false decimal'); H('D',j('1,5','2')+'\n'+j('4','5,5')+'\n',T2,S(z)+D('comma')+V('a'))
    for a,b,tc,tp in[('1.234','2',1234,1.234),('1,234','2',1.234,1234),('12.500','2',12500,12.5),('12,500','2',12.5,12500),('1.234,5','2',1234.5,R),('1,234.5','2',R,1234.5),('1.234.567','2',1234567,R),('1,234,567','2',R,1234567),('0,500','2',.5,R),('0.500','2',R,.5),('1.23,4','2',R,R),('1,23.4','2',R,R),(',5','2',.5,R),('5,','2',5,R),('1,,5','2',R,R),('1,5e3','2',1500,R),('1,5.','2',R,R),("1'234,5",'2',1234.5,R),("1'234.5",'2',R,1234.5),('1\u00a0234,5','2',1234.5,R),('1\u202f234.5','2',R,1234.5),('-1,5','2',-1.5,R),('+1,5','2',1.5,R),('\u22121,5','2',-1.5,R),('1,5-','2',-1.5,R),('1.5-','2',R,-1.5),('1;5','2',R,R),('1·5','2',R,R),('1٫5','2',R,R),('1，5','2',R,R)]:
        if w in a: a='"%s"'%a
        for dd,t in(('comma',tc),('point',tp)): 
            for head in(1,0): H('D',(w.join(['a','y'])+'\n' if head else '')+w.join([a,b])+'\n'+w.join(['4','6'])+'\n',R if t==R else [[t,2],[4,6]],S(z)+D(dd)+(V('a') if not head else []),['a','y'] if head else None)
for o in(D('comma'),D('point')):
    H('DO','a;y\n1.234;2\n5,5;6\n',R if o[1]=='point' else [[1234,2],[5.5,6]],o); H('DO','a,y\n1.5,2\n',[[1.5,2]] if o[1]=='point' else R,o); H('DO','1,5,2\n3,4,6\n',R if o[1]=='comma' else [[1,5,2],[3,4,6]],o); H('DO','1,5\n3,4\n',R if o[1]=='comma' else [[1,5],[3,4]],o+V('a')); H('DO','1,5 2\n3,4 6\n',R if o[1]=='point' else [[1.5,2],[3.4,6]],o+V('a')); H('DO','1,5, 2\n3,4, 6\n',R if o[1]=='comma' else [[1,5,2],[3,4,6]],o+V('a,b')); H('DO','a\ty\n1,234\t2\n',[[1.234,2]] if o[1]=='comma' else [[1234,2]],o); H('DO','1,5\t2\n3,4\t6\n',R if o[1]=='point' else [[1.5,2],[3.4,6]],o+V('a')); H('DO','3,7\t\n\t7,8\n',R,o+V('a')+DM); H('DO','3,7;\n;7,8\n',R,o+V('a')+DM); H('DO','3,7 \n 7,8\n',R,o+V('a')+DM); H('DO','a b\n3,7 7,8\n',R if o[1]=='point' else [[3.7,7.8]],o)
for x in['','Comma','.',',','comma point','dot','none']: H('DO','a;y\n1,5;2\n',[[1.5,2]],D(x))
# KS: skip
base='Title\nUnits m, s\na;b;y\n1.5;2;3.25\n4;5.5;6\n'
for nl in['\n','\r\n','\r']:
    b=base.replace('\n',nl)
    for bom in['','\ufeff']:
        H('KS',bom+b,T,K(2),ABY); H('KS',bom+b,T,K(3)+N('p','q','r'),['p','q','r']); H('KS',bom+b,T,K(3)+V('p,q')); H('KS',bom+b,R,K(1)); H('KS',bom+b,R,K(0)); H('KS',bom+b,R,K(1)+N(*ABY)); H('KS',bom+b,R,K(2)+N(*ABY)); H('KS',bom+b,R,K(4)+N('b','a','y'),ok='Left out as asked: the first 4',note='false statement that fits; said'); H('KS',bom+b,R,K(5)); H('KS',bom+b,R,K(99)); H('KS',bom+b.replace('a;b;y','# a;b;y'),T,K(2)+V('a,b')); H('KS',bom+b.replace('a;b;y','# b;a;y'),R,K(2)+V('a,b')); H('KS',bom+b.replace('a;b;y',''),T,K(2)+V('a,b')); H('KS',bom+b.replace('Units m, s',''),T,K(2),ABY); H('KS',bom+b.replace('Title','# T'),T,K(2),ABY); H('KS',bom+b.replace('Title','a "quoted'),T,K(2),ABY); H('KS',bom+b.replace('Title','"x').replace('Units m, s','y"'),T,K(2),ABY); H('KS',bom+nl+nl+b,T,K(4),ABY); H('KS',bom+b.replace('Title','A\x0cB'),T,K(2),ABY); H('KS',bom+b.replace('Title','A\x0bB\x85C\u2028D'),T,K(2),ABY); H('KS',bom+b.replace('Title','A\tB;C;D;'),T,K(2),ABY)
H('KS',base.replace('Title\n','Title\r\r\n'),T,K(2),ABY,alts=[(R,None,0)][:0]); H('KS',base.replace('\n','\r\r\n'),T,K(2),ABY); H('KS','Title\r'+base[6:],T,K(2),ABY); H('KS','T\ra;y\n1;2\n3;4\n5;6\n',[[1,2],[3,4],[5,6]],K(1),['a','y'],note='a lone CR ends the title'); H('KS','T\rsecond half\na;y\n1.5;2\n3;4\n',[[1.5,2],[3,4]],K(2),['a','y']); H('KS','T\rsecond half\na;y\n1.5;2\n3;4\n',R,K(1),['a','y'])
for x in['-1','1.5','a','','1e0','+1',' 1','01','9999999999999999999999','18446744073709551617']: H('KS','a;y\n1.5;2\n4;5.5\n',R,K(x)+V('a'),note='skip '+x,alts=[([[1.5,2],[4,5.5]],None,0)]+([([[4,5.5]],None,0)] if x=='' else []))
# KN: names
P='1.5;2;3.25\n4;5.5;6\n'
for ns,t in[('a,a,y',R),('a,b',R),('a,b,c,d',R),('',R),(',,',R),('a,,y',R),('a, b, y',T),('a,A,y',T),('a b,c d,y',T),('1,2,3',T),('a [m],b/c,y²',T),('"a,b",c,y',T),('a;b;y',R),('a,b,y,',R),(',a,b,y',R),('α,β,γ',T),('x\ty\tz',R),('target,b,y',T),('a,b,a ',R),('a, a,y',R)]:
    H('KN',P,t,['--names',ns]); H('KN',P,t if ns!='a,b,y,' else R,['--names',ns]+S('semicolon'))
H('KN',P,[[3.25,2,1.5],[6,5.5,4]],N(*ABY)+V('y,b','a'),['y','b','a']); H('KN',P,[[3.25,1.5],[6,4]],N(*ABY)+V('y','a'),['y','a']); H('KN',P,R,N(*ABY)+V('z,b')); H('KN',P,R,N(*ABY)+V('a','z')); H('KN',P,R,N(*ABY)+V('a,b','a')); H('KN',P,R,N(*ABY)+V('a'),ok='target = "y".*[\\s\\S]*Not used: "b"',note='vars a: target is the last one'); H('KN',P,R,N(*ABY)+V('b,y')); H('KN','a;b;y\n'+P,R,N(*ABY)); H('KN','a;b;y\n'+P,R,N(*ABY)+DM); H('KN','n;a;y\nq;1.5;2\nr;4;5.5\n',R,N('n','a','y')+V('a','y')); H('KN','q;1.5;2\nr;4;5.5\n',T2,N('n','a','y')+V('a','y'),['a','y']); H('KN','# y;b;a\n'+P,R,N(*ABY),ok='The comments say',note='contradicted, shown'); H('KN','# y;b;a\n'+P,R,K(1)+N(*ABY),ok='Left out as asked',note='contradicted, swallowed'); H('KN','y;b;a\n'+P,R,K(1)+N(*ABY),ok='Left out as asked',note='contradicted, swallowed')
H('KN','NA;NA;NA\n'+P,T,N(*ABY)+DM,ABY,drop=1); H('KN','a;NA;y\n'+P,R,N(*ABY)+DM); H('KN','n;-;NA\n'+P,R,N('n','a','y')+V('a','y')+DM,note='words n, -, NA: names/units line',ok='Left out 1'); H('KN','x;NaN;NA\n1.5;2;3\n',R,N(*ABY)+DM); H('KN','0;1;2\n'+P,[[0,1,2]]+T,N(*ABY),ABY,note='user says every line is a row')
for l in[['--names'],['--skip'],['--separator'],['--decimal'],S('comma')+S('semicolon'),K(1)+K(0),N('a','b','y')+N('b','a','y'),D('comma')+D('point')]: H('KN',P,R,l,alts=[(T,None,0),([T[1]],None,0)],note='option cut off or twice',ok='.')
# P: promises must survive the options
for hd in('a;b;y\n',''):
    for o in(S('semicolon'),D('point'),S('semicolon')+D('point'),K(1)):
        pre='junk\n' if o==K(1) else ''; v=[] if hd else V('a,b')
        for bad in['0;1;2','1;2;3','00010;00020;00030','2;3;4']: H('P',pre+hd+bad+'\n1.5;2.5;3.25\n4.5;5.5;6.5\n',R,o+v,ok=r'^$' if bad!='2;3;4' else '.',note='promised'); H('P',pre+hd+bad+'\n1.5;2;3\n4.5;5;6\n',R,o+v,ok=r'^$' if bad!='2;3;4' else '.',note='promised: all of one column')
        for bad in['#4;5.5;6','(4);5.5;6','--4;5.5;6','"4"x;5.5;6','4;5.5;6;7','4;5.5','4 5;5.5;6','4;5.5;6 kg','0x4;5.5;6','4;5.5;6#','"4;5.5;6',"'4';5.5;6",'4;;6','4;NA;6','4;5.5;1/2','4;5.5;6*','4:5.5:6','4;5.5;1e13','4;5.5;inf','4;5.5;1e400','=4;5.5;6','4;5.5;50%','4;5.5;$6']: H('P',pre+hd+'1.5;2;3.25\n'+bad+'\n7;8;9\n',R,o+v,note='bad row')
        H('P',pre+'a;a;y\n1.5;2;3.25\n4;5.5;6\n',R,o); H('P',pre+hd+'1.5;;3.25\n4;5.5;6\n7;8;9\n',[[4,5.5,6],[7,8,9]],o+v+DM,None,drop=1); H('P',pre+'# b;a;y\n1.5;2;3.25\n4;5.5;6\n',R,o+V('a,b'))
for o in(N('p','q','r'),S('blanks')+N('p','q','r'),S('blank')):
    z=' '
    for bad in['#4 5.5 6','(4) 5.5 6','--4 5.5 6','"4"x 5.5 6','4 5.5 6 7','4 5.5','4 5.5 6 #ok','4 5.5 #6','0x4 5.5 6','"4 5.5 6','4 NA 6','4 , 6','4, 5.5, 6','4 5.5 6;','[4 5.5 6]','4 5.5 6,']: H('P','1.5 2 3.25\n'+bad+'\n7 8 9\n',R,o+([] if '--names' in o else V('a,b')),note='bad row')
# E: encodings
for enc,bom in[('utf-16-le',b'\xff\xfe'),('utf-16-be',b'\xfe\xff'),('utf-8',b'\xef\xbb\xbf'),('utf-16-le',b''),('utf-16-be',b''),('utf-32-le',b'\xff\xfe\0\0'),('utf-32-be',b'\0\0\xfe\xff'),('utf-7',b''),('cp1252',b''),('cp1250',b''),('cp437',b''),('mac-roman',b'')]:
    for tx,o,nm in[('a;b;y\n1.5;2;3.25\n4;5.5;6\n',[],ABY),('a;b;y\r\n1.5;2;3.25\r\n4;5.5;6\r\n',[],ABY),('ä;ö;ü\n1.5;2;3.25\n4;5.5;6\n',[],['ä','ö','ü']),('ä;ö;ü\r\n1,5;2;3,25\r\n4;5,5;6\r\n',V('ö,ä','ü'),['ö','ä','ü']),('Titel für\n1.5;2;3.25\n4;5.5;6\n',K(1)+N(*ABY),ABY),('1.5 2 3.25\n4 5.5 6\n',V('a,b'),None),('1.5\t2\t3.25\n4\t5.5\t6',V('a,b'),None)]:
        try: b=bom+tx.encode(enc)
        except UnicodeError: continue
        t=T if 'ö,ä' not in' '.join(o) else [[2,1.5,3.25],[5.5,4,6]]
        H('E',b,t,o,nm if enc in('utf-8','utf-16-le','utf-16-be') else None); 
        if enc[:6]=='utf-16' and bom: H('E',b[:-1],R,o,note='half a character lost',alts=[(t,nm,0)]); H('E',b[:-3],R if 1 else t,o,alts=[(t,nm,0)],note='cut'); H('E',b[:20]+b[21:],R,o,note='a byte lost')
for d,t,o,nm in[('ਊ;b;y\n1.5;2;3.25\n4;5.5;6\n',T,[],['ਊ','b','y']),('🐱;b;y\n1.5;2;3.25\n4;5.5;6\n',T,[],['🐱','b','y']),('Ж;؊;⌀\n1.5;2;3.25\n4;5.5;6\n',T,[],['Ж','؊','⌀'])]:
    for e in('utf-16-le','utf-16-be'): H('E',('\ufeff'+d).encode(e),t,o,nm)
H('E',b'\xff\xfe'+'a;b\n1;2\n'.encode('utf-16-be'),R); H('E',b'a;y\n1.5;2\n4;5\x00.5\n',R); H('E',b'a;y\n1.5;2\n4;5.5\n\x00\x00\x00',T2,[],['a','y'],alts=[]); H('E',b'a;y\n1.5;2\n4;5.5\n\x1a',T2,[],['a','y']); H('E',b'a;y\n1.5;2\n\x1a4;5.5\n',R); H('E',b'a\xff;y\n1.5;2\n4;5.5\n',T2,[]); H('E',b'\xef\xbb\xbfa;y\n1.5;2\n\xef\xbb\xbf4;5.5\n',T2,[],['a','y'],note='two files joined'); H('E',b'a;y\n1.5;2\n4\xb7;5.5\n',R); H('E',b'\xff\xfe',R); H('E',b'',R); H('E','a;y\n1.5;2\n4;5.5'.encode()+b'\n'*5,T2,[],['a','y'])
# Z: spellings of numbers
for x,v in[('1.',1),('.5',.5),('+1',1),('1e5',1e5),('1E+05',1e5),('1e-05',1e-5),('1d5',1e5),('1D+05',1e5),('1e',R),('1e+',R),('e5',R),('1_000',R),('0x10',R),('0b1',R),('0o7',7),('1f',R),('1L',R),('1h',R),('²',R),('½',R),('١',1),('１',1),('1²',R),('1\u200b',1),('1\u00a0',1),('\u00a01',1),('1 e5',R),('1 000',R),('- 1',R),('+-1',R),('-+1',R),('−1',-1),('–1',R),('‐1',R),('1.5.2',R),('1..5',R),('1e5.5',R),('1e5e5',R),('12:30',R),('2020-01-02',R),('1/2',R),('1%',R),('1‰',R),('true',R),('TRUE',R),('x',R),('Inf',R),('1e12',1e12),('1000000000001',R),('-1e12',-1e12),('123456789012.123456789',123456789012.123456789),('0.1000000000000000055511151231257827',.1),('4.9e-324',5e-324),('1e-400',0),('0.1234567890123456789012345',0.1234567890123456789012345),('9007199254740993',R),('8.5e11',8.5e11),('0007',7),('-.5',-.5),('+.5e-3',.5e-3),('.',R),('-',R),('+',R),('1,',R),(',1',R),('1e0005',1e5),('1e00000000000000000000000000001',10),('1\t',1),('(1)',R),('[1]',R),('1*',R),('<1',R),('~1',R),('1a',R),('1i',R),('1j',R),('1 ',1),("'1",R),('=1',R),('1\\',R),('1.5±.1',R),('1.5(1)',R),('1.5e3m',R),('0.30000000000000004',0.30000000000000004),('2.2250738585072011e-308',2.2250738585072011e-308),('1.7976931348623157e308',R),('5e-325',0),('179769313486.23157',179769313486.23157),('8.41e-3',8.41e-3),('1.0000000000000002',1.0000000000000002),('1.00000000000000011102230246251565404236316680908203125',1.0),('1.00000000000000011102230246251565404236316680908203126',1.0000000000000002)]:
    for w in(';',','):
        if w in x: continue
        H('Z','a%sy\n1.5%s2\n%s%s3\n'%(w,w,x,w),R if v is R else [[1.5,2],[v,3]],[],['a','y']); H('Z','a%sy\n1.5%s2\n3%s%s\n'%(w,w,w,x),R if v is R else [[1.5,2],[3,v]],[],['a','y'])
        H('Z','a%sy\n1.5%s2\n3%s%s\n4%s5\n'%(w,w,w,x,w),R if v is R else [[1.5,2],[3,v],[4,5]],DM,['a','y'],note='no missing value' ,alts=[([[1.5,2],[4,5]],['a','y'],1)] if x in('-','.') else [])
for w in['','NA','N/A','n/a','na','NaN','nan','NAN','-nan','NaT','null','NULL','None','none','nil','-','--','---','.','..','...','?','*','x','#N/A','#NA','#NV','#DIV/0!','#VALUE!','#NUM!','1.#IND','1.#QNAN','1.#INF','inf','-Inf','missing','k.A.','n.d.','<LOD','""','" "','\u2014','\u00a0','∅','9.96921e36','****']:
    H('Q','a;b;y\n1.5;2;3.25\n%s;8;9\n4;5.5;6\n'%w,R,[]); H('Q','a;b;y\n1.5;2;3.25\n%s;8;9\n4;5.5;6\n'%w,T,DM,ABY,drop=1); H('Q','a;b;y\n1.5;2;%s\n4;5.5;6\n'%w,[[4,5.5,6]],DM,ABY,drop=1); H('Q','a;n;y\n1.5;%s;2\n4;x;5.5\n'%w,T2,V('a','y'),['a','y']); H('Q','a;n;y\n1.5;%s;2\n4;x;5.5\n'%w,T2,V('a','y')+DM,['a','y']); H('Q','a;b\n%s;1.5\n2.5;%s\n'%(w,w),R,DM); H('Q','a;b\n%s;%s\n2.5;%s\n4;5.5\n'%(w,w,w),[[4,5.5]],DM,['a','b'],drop=2); H('Q','%s;1.5\n2.5;%s\n'%(w,w),R,DM+V('a')); H('Q','%s;%s;%s\n1.5;2;3.25\n4;5.5;6\n'%(w,w,w),R,DM+V('a,b'),alts=[(T,None,1)],note='a line of markers')
