from g4 import *
C=[]; cnt={}
def H(cl,data,truth,opts='',names=None,**k):
    cnt[cl]=cnt.get(cl,0)+1; C.append(Case('%s-%03d'%(cl,cnt[cl]),data,truth,opts,names,**k))
DM='--drop-missing'; V='--vars p'; A='--separator '; 
# RT rows of nothing but empty cells, by place
for s,n in(('\t','tab'),(' ','blank'),(';','semicolon'),(',','comma'),('|','|')):
    for w in(2,3):
        x=s.join('123'[:w])+'\n'; y=s.join('456'[:w])+'\n'; E0=s*(w-1)+'\n'; v='--vars '+','.join('pqr'[:w-1]); rx=[[float(c) for c in '123'[:w]],[float(c) for c in '456'[:w]]]
        for pre,hd in(('',0),('# c\n',0),(s.join('"%s"'%c for c in 'abc'[:w])+'\n',1),('T\n',2)):
            for nm,b in(('first',E0+x+y),('middle',x+E0+y),('last',x+y+E0),('two first',E0*2+x+y)):
                for sp in('','s') if s!='|' else ('s',):
                    for dm in('',DM):
                        o=(v if hd!=1 else '')+(' --skip 1' if hd==2 else '')+(' '+A+n if sp else '')+' '+dm
                        H('RT',pre+b,rx if dm else R,o,drop=(2 if 'two' in nm else 1) if dm else 0,note='empty row %s, %r, head %d'%(nm,s,hd))
# ND new promises: blanks around commas, decimal comma, leftovers
U=' '
for b in['1,5 ,2\n3,5 ,4\n','1,5, 2\n3,5, 4\n','1 ,5,2\n3 ,5,4\n','1,5 , 2\n3,5 , 4\n','1 , 5,2\n3 , 5,4\n','1, 5, 2\n3, 5,4\n','1, 5, 2\n3,5,4\n','1,5,2\n3, 5, 4\n','1,5,2 \n3,5,4 \n',' 1,5,2\n 3,5,4\n','1,5,2 \n3,5,4\n','1,5,2\n 3,5,4\n','1,5,2\n3,5 ,4\n','1,5\t,2\n3,5\t,4\n','1,5,\t2\n3,5,\t4\n','1,5\u00a0,2\n3,5\u00a0,4\n','"1,5" ,2\n"3,5" ,4\n','1,5,2\n#\n3,5,4\n','1,,2 \n,5,4 \n']:
    for hd in('','# t\n'):
        for o in('--vars p,q','--names p,q,r','--decimal comma --vars p','--decimal comma --vars p,q','--separator comma --vars p,q','--separator comma --decimal comma --vars p,q','--separator comma --decimal comma --names p,q','--vars p,q '+DM,'--decimal point --vars p,q'): H('ND',hd+b,R,o,note='blanks around commas')
for b in['1, 5, 2\n3, 5, 4\n','1 , 5 , 2\n3 , 5 , 4\n','1,  5,  2\n3,  5,  4\n',' 1, 5, 2\n 3, 5, 4\n','1, 5, 2 \n3, 5, 4 \n','1,5,2\n3,5,4\n']:
    for o in('--vars p,q','--names p,q,r','--separator comma --vars p,q','--decimal point --vars p,q'): H('NB',b,[[1,5,2],[3,5,4]],o,note='a blank after all commas')
    for o in('--decimal comma --vars p,q','--decimal comma --separator comma --names p,q,r','--decimal comma'): H('NB',b,R,o,note='decimal comma, every comma would separate')
for b in['a,b,y\n1,5,2\n3,4,6\n','a,b,y\n1,5 ,2\n3,4 ,6\n','a, b, y\n1,5,2\n3,4,6\n','a,b,y\n1,5, 2\n3,4, 6\n']: 
    for o in('','--decimal comma','--separator comma --decimal comma'): H('NH',b,[[1,5,2],[3,4,6]],o)
for s1,s2,sn in[(',','\t','comma'),(',',';','comma'),(';','\t','semicolon'),(' ','\t','blank'),(' ','\t','blanks'),(' ',';','blanks'),('|','\t','|'),('|',';','|'),('\t',';','tab'),(';',',','semicolon'),('|',',','|'),(' ',',','blanks'),('\t',',','tab'),(':',',',':'),('/',',','/'),(':','\t',':'),(',',' ','comma'),('|',' ','|'),(';',' ','semicolon'),('|',':','|'),(';','|','semicolon'),(',','|','comma'),(' ','|','blanks'),(' ',':','blanks')]:
    for b in['3%s7%s\n%s7%s8\n'%(s1,s2,s2,s1),'3%s7%s\n9%s8%s\n'%(s1,s2,s1,s2),'%s3%s7\n%s7%s8\n'%(s2,s1,s2,s1),'3%s7\n%s7%s8\n'%(s1,s2,s1),'3%s7%s\n7%s8\n'%(s1,s2,s1),'3%s%s7\n7%s%s8\n'%(s1,s2,s1,s2),'3%s%s7\n7%s%s8\n'%(s2,s1,s2,s1),'%s\n3%s7\n'%(s2,s1),'3%s7\n%s\n'%(s1,s2),'3%s7\n%s\n9%s8\n'%(s1,s2,s1),'3%s7%s1\n9%s8%s2\n'%(s1,s2,s1,s2),'3%s7%s1\n9%s%s2\n'%(s1,s2,s1,s2),'3%s7%s%s\n9%s8%s%s\n'%(s1,s2,s2,s1,s2,s2)]:
        for dm in('',DM):
            H('LO',b,R,['--separator',sn,'--names','p,q']+dm.split(),note='%r over after %r'%(s2,sn)); H('LO',b,R,['--separator',sn,'--names','p,q','--decimal','comma']+dm.split(),note='%r over after %r, dec comma'%(s2,sn)); H('LO','p%sq\n'%s1+b,R,['--separator',sn,'--skip','1','--names','p,q','--vars','q','--target-column','p']+dm.split(),note='%r over after %r'%(s2,sn))
    H('LO','a%sb%sc\n1%s2%sx%sy\n3%s4%sz%su\n'%(s1,s1,s1,s1,s2,s1,s1,s2),[[1,2],[3,4]],['--separator',sn,'--skip','1','--names','a,b,c','--vars','a','--target-column','b'],note='leftover in an unused text column')
# EV evidence
for a,b in[('1,234','3,7'),('1,234','3'),('1,234','1,234,567'),('12,500','0,5'),('12,500','0,500'),('1,234','1234'),('1,234','1e3'),('1,234','3,7e1'),('1,234','-,5'),('1,234','NA'),('1,234',''),('1,234','1.5'),('1,234','x 3,7'),('1,234','1,2345'),('1,234','12,34'),('1,234','1,23'),('1,000','2,000'),('1,234','0,001'),('1,234','00,001'),('0,123','1,234'),('1,234','+3,7')]:
    for s in';\t|':
        for dd in('','--decimal comma','--decimal point'):
            for un in(0,1):
                txt='a%sy%sn\n'%(s,s)+s.join([a,'2',b if un else 'k'])+'\n'+s.join([b if not un else '5','6','k'])+'\n'; o='--vars a --target-column y '+dd+(' --separator |' if s=='|' else '')
                f=lambda x:float(x.replace(',','.')) if re.fullmatch(r'[+-]?\d*,?\d+(e\d)?',x) else None
                u=b if not un else '5'; va,vb=f(a),f(u); t=R
                if dd=='--decimal comma' or dd=='' and re.fullmatch(r'-?\d*,\d\d?|[+-]?3,7(e1)?|0,\d+|1,2345|-,5',b): t=[[va,2],[vb,6]] if vb is not None else R
                H('EV',txt,t,o,note='evidence %s %s unused=%d'%(a,b,un))
for a,b in[('1.234','3.7'),('12.500','0.500'),('12.500','1.234.567'),('1.234','1234'),('1.234','7'),('12.500','x 3,5'),('12.500','3,5%'),('12.500','1,5-2,5'),('12.500','1.23'),('12.500','€ 5')]:
    for s in';,\t':
        for dd in('','--decimal point','--decimal comma'):
            q='"%s"'%b if s in b else b
            H('EV','a%sy%sn\n%s%s2%s%s\n%s%s3%sk\n'%(s,s,a,s,s,q,a,s,s),[[float(a),2],[float(a),3]] if dd=='--decimal point' or b in('3.7','0.500','1.23') and not dd else R,'--vars a --target-column y '+dd,alts=[([[float(a),2],[float(a),3]],None,0)] if s==',' and not ',' in b and b!='1.234.567' and dd=='' else [],note='evidence unused %s %s'%(a,b))
# 3x three at once
for d,t,o in[('3,7\n"7,8"\n',R,V),('"3,7"\n"7,8"\n',R,V),('"3,7"\t\n\t"7,8"\n',R,V+' --decimal comma '+DM),('3,7;\n;7,8\n',R,V+' --decimal comma '+DM),('3,7;\n;7,8\n',R,V+' --separator comma '+DM),('3,7|\n|7,8\n',R,V+' '+DM),('3,7|\n|7,8\n',R,V+' --decimal comma '+DM),('3,7:\n:7,8\n',R,V+' '+DM),('3,7/\n/7,8\n',R,V+' '+DM),('3;7,\n,7;8\n',R,V+' '+DM),('3;7,\n,7;8\n',R,V),('3.7,\n,7.8\n',R,V+' '+DM),('3\t7 \n 7\t8\n',R,V,),('3;7 \n 7;8\n',R,V),('3 7;\n;7 8\n',R,V+' '+DM),('3 7,\n,7 8\n',R,V+' '+DM),('3 7\t\n\t7 8\n',R,V+' '+DM),('3 7\t\n\t7 8\n',R,V+' --separator blank '+DM),('1 234;\n;5 678\n',R,V+' --separator blank '+DM),('1 234;\n;5 678\n',R,V+' --separator blanks --names p,q '+DM),("1,5;2,5\n3,5;4,5\n",R,'--separator comma --names p,q,r'),('1,5 \n2,5 \n',R,V+' --names p,q'),('NA 3,7\n7,8 NA\n',R,V+' '+DM),('NA 3,7\n7,8 NA\n',R,V+' --decimal comma '+DM),('- 3,7\n7,8 -\n',R,V+' '+DM),('- 3,7\n7,8 -\n',R,V+' --decimal comma '+DM),('. 3,7\n7,8 .\n',R,V+' '+DM),('"" 3,7\n7,8 ""\n',R,V+' '+DM),('"" 3,7\n7,8 ""\n',R,V+' --decimal comma '+DM),('3,7 ""\n"" 7,8\n',R,V+' --separator comma '+DM),('3,7""\n""7,8\n',R,V+' '+DM),("3,7 '\n' 7,8\n",R,V+' '+DM),('3,7\u2003\n\u20037,8\n',R,V+' '+DM),('3,7\x0b\n\x0b7,8\n',R,V+' '+DM),('3,7\x0c\n\x0c7,8\n',R,V+' '+DM),('3,7\u200b\n\u200b7,8\n',R,V+' '+DM),('3,7\u202f\n\u202f7,8\n',R,V+' '+DM),('3,7\r\r\n 7,8\r\r\n',R,V),('3,7 \r\n 7,8\r\n',R,V),('3,7 \r 7,8\r',R,V),('3,7\n7,8 \n',R,V),('3,7\n7,8\n ',[[3,7],[7,8]],V),('\n3,7 \n\n 7,8\n\n',R,V),
 ('01/02/2020\n03/04/2021\n',R,'--separator / --names d,m,y'),('1:30\n2:45\n',R,'--separator : --names h,m'),('1:30;2\n2:45;3\n',R,'--separator : --names h,m,y'),('5-3\n7-2\n',[[5,3],[7,2]],'--separator - --names a,b'),('1e-3-5\n2-4\n',R,'--separator - --names a,b'),('-5-3\n-7-2\n',R,'--separator - --names a,b,c '+DM),
 ('a;b\n1;2\n\n3;4\n',[[1,2],[3,4]],''),('a;b\n1;2\n\n\nc;d\n3;4\n',R,''),('a;b\n1;2\n\n\n7;8;9\n',R,''),('a;b\n;\n;\n1;2\n',[[1,2]],DM),('0;1\n;\n1.5;2.5\n',R,V+' '+DM),('NA;NA\n0;1\n1.5;2.5\n',R,V+' '+DM),('\n\t\n0\t1\n1.5\t2.5\n',R,V+' '+DM),('0;1;2\n\n1.5;2.5;3.5\n',R,'--vars p,q'),('a;b;c\n\n1;2;3\n1.5;2.5;3.5\n',R,''),('a;b;c\nNA;NA;NA\n1;2;3\n1.5;2.5;3.5\n',R,DM),('a;b;c\n;;\n1;2;3\n1.5;2.5;3.5\n',R,DM),('"a";"b"\n"1";"2"\n"1.5";"2.5"\n',R,''),('a;b;c\n1;2;3;\n1.5;2.5;3.5;\n',R,''),('a;b;c;\n1;2;3;\n1.5;2.5;3.5;\n',R,''),('a\tb\tc\n1\t2\t3\n1,5\t2,5\t3,5\n',R,'--decimal comma'),('a;b;c\n1;2;3\n1,5;2,5;3,5\n',R,''),('T\na;b;c\n1;2;3\n1,5;2,5;3,5\n',R,'--skip 1'),('a|b|c\n1|2|3\n1.5|2.5|3.5\n',R,'--separator |'),('a;b;c;n\n1;2;3;4\n1.5;2.5;3.5;"x;y"\n',R,'--vars a,b --target-column c'),('0;1;2\n1.5;2.5;3.5\n',R,'--vars p,q --separator semicolon --decimal point'),('1;2;3\nNA;2.5;3.5\n1.5;NA;3.5\n1.5;2.5;NA\n',R,'--vars p,q '+DM),('001;002\n1.5;2\n3.5;4\n',R,V),('a;b\n001;002\n1.5;2\n3.5;4\n',R,''),('1;2;3\n1e-5;2e-5;3e-5\n',R,'--vars p,q'),('1;2;3\n,5;,6;,7\n',R,'--vars p,q'),('1;2;3\n+1.5;+2.5;+3.5\n',R,'--vars p,q'),('1;2;3\n"1.5";"2.5";"3.5"\n',R,'--vars p,q'),('1, 2, 3\n1.5, 2.5, 3.5\n',R,'--vars p,q'),('1 2 3\n1.5 2.5 3.5\n',R,'--vars p,q'),
 ('# a b y\n# b a y\n1 2 3\n',R,'--vars a,b'),('# b a y\n1;2;3\n4;5;6\n',R,'--vars a,b --separator semicolon'),('# b a y\n1;2;3\n4;5;6\n',R,'--vars a,b --decimal point'),('T\n# b a y\n1;2;3\n4;5;6\n',R,'--vars a,b --skip 1'),('# b,a,y\n1,5\t2\t3\n4\t5\t6\n',R,'--vars a,b --decimal comma'),('# B/m; A/s; Y\n1;2;3\n',R,'--vars A,B'),('# "flow rate" "T max" y\n1 2 3\n',R,['--vars','T max,flow rate']),('#\tb\ta\ty\n1\t2\t3\n',R,'--vars a,b'),('# b\n# a\n1;2;3\n',R,'--vars a,b'),('\n# b a y\n\n1;2;3\n',R,'--vars a,b'),('# t x\n1;2;3\n',R,'--vars x,t'),('# cols: 1 b, 2 a\n1;2;3\n',R,'--vars a,b'),('#b\n1;2;3\n',R,'--vars a,b')]:
    H('XX',d,t,o,note='combined')
