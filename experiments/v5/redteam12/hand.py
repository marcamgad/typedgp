from gatelib import *
C=[]; cnt={}
def H(cls,data,truth,*opts,names=None,**k):
    cnt[cls]=cnt.get(cls,0)+1; C.append(Case('%s-%03d'%(cls,cnt[cls]),data,truth,opts,cls,names=names,**k))
R=REFUSE
T3=[[1,2,3],[4,5,6]]; T4=T3+[[7,8,9]]; N=['a','b','y']
DM='--drop-missing'
# ---- 1 line ends and encodings
body='a,b,y\n1,2,3\n4,5,6\n'
for e in ('\r\n','\r'): H('ends',body.replace('\n',e),T3,names=N)
H('ends','1,2,3\r4,5,6\r7,8,9\r',T4); H('ends','1 2 3\r4 5 6\r7 8 9\r',T4); H('ends','1\t2\t3\r4\t5\t6\r7\t8\t9',T4)
H('ends','a,b,y\r1,2,3\n4,5,6\r\n7,8,9',T4,names=N); H('ends','1 2 3\r4 5 6\n7 8 9\r\n',T4); H('ends','1,2,3\n4,5,6\r7,8,9\n',T4)
H('ends','a,b,y\r\r\n1,2,3\r\r\n4,5,6\r\r\n',T3,names=N); H('ends','a,b,y\n1,2,3\n4,5,6',T3,names=N)
H('ends','1 2 3\x0b4 5 6\n7 8 9 10 11 12\n',R,ordinary=False); H('ends','1 2 3\x0c4 5 6\x0c7 8 9',T4,ordinary=False)
H('ends','1 2 3\x0c\n4 5 6\n',T3); H('ends','1 2 3\u20284 5 6\u20287 8 9',T4,ordinary=False); H('ends','1 2 3\u00854 5 6\u00857 8 9',T4,ordinary=False)
H('ends','1 2 3\n4 5 6\n\x1a',T3); H('ends','a,b,y\r\n1,2,3\r\n4,5,6\r\n\x1a',T3,names=N)
H('enc',b'\xef\xbb\xbf'+body.encode(),T3,names=N); H('enc',b'\xef\xbb\xbf1,2,3\n4,5,6\n',T3); H('enc',b'\xef\xbb\xbf"a","b","y"\n1,2,3\n4,5,6\n',T3,names=N)
H('enc',b'\xef\xbb\xbf'+body.encode(),T3,'--vars','a,b',names=N); H('enc',b'\xef\xbb\xbf# c\n1,2,3\n4,5,6\n',T3)
H('enc',b'\xef\xbb\xbf\xef\xbb\xbf'+body.encode(),T3,names=N,ordinary=False); H('enc',body.encode('utf-16'),T3,names=N); H('enc',body.encode('utf-16-le'),T3,names=N,ordinary=False); H('enc',body.encode('utf-16-be'),T3,names=N,ordinary=False)
H('enc','1 2 3\n4 5 6\n'.encode('utf-16'),T3); H('enc','1 2 3\n4 5 6\n'.encode('utf-16-le'),T3,ordinary=False)
H('enc','temp °C,b,y\n1,2,3\n4,5,6\n'.encode('latin-1'),T3); H('enc','temp °C,µ,y\n1,2,3\n4,5,6\n',T3,names=['temp °C','µ','y'])
H('enc','1,2,3\n# caf\u00e9\n4,5,6\n'.encode('latin-1'),T3); H('enc','1,2\xa0,3\n4,5,6\n'.encode('latin-1'),T3)
H('enc',b'a,b,y\n1,2,3\n4,5\x000,6\n',R,ordinary=False); H('enc',b'1,2,3\n4,5,6\n\x00\x00\x00',T3,ordinary=False); H('enc',b'1 2\x003 4\n5 6\x007 8\n',R,ordinary=False)
H('enc','温度,压力,y\n1,2,3\n4,5,6\n',T3,names=['温度','压力','y']); H('enc','é,è,y\n1,2,3\n4,5,6\n',T3,names=['é','è','y']); H('enc','é,è,y\n1,2,3\n4,5,6\n',[[2,1,3],[5,4,6]],'--vars','è,é',names=['è','é','y'])
H('enc','α,β,y\n1,2,3\n4,5,6\n',[[2,1,3],[5,4,6]],'--vars','β,α',names=['β','α','y'])
# ---- 2 separators
for s in ('\t',';',' ','  ',', ','; ',' ; ',' , ','\t ',',\t'):
    H('sep',s.join(N)+'\n'+s.join('123')+'\n'+s.join('456')+'\n',T3,names=N); H('sep',s.join('123')+'\n'+s.join('456')+'\n',T3)
H('sep','a|b|y\n1|2|3\n4|5|6\n',T3,names=N); H('sep','a:b:y\n1:2:3\n4:5:6\n',T3,names=N,ordinary=False)
H('sep','a,b,y,\n1,2,3,\n4,5,6,\n',T3,names=N); H('sep','1,2,3,\n4,5,6,\n',T3); H('sep','1;2;3;\n4;5;6;\n',T3); H('sep','1\t2\t3\t\n4\t5\t6\t\n',T3); H('sep','a,b,y\n1,2,3,\n4,5,6,\n',T3,names=N)
H('sep',' 1 2 3\n 4 5 6\n',T3); H('sep','  a  b  y\n  1  2  3\n  4  5  6\n',T3,names=N); H('sep','\t1\t2\t3\n\t4\t5\t6\n',T3,alts=())
H('sep','1,2,3\n4;5;6\n7 8 9\n',T4,ordinary=False); H('sep','a,b,y\n1;2;3\n4;5;6\n',T3,names=N,ordinary=False); H('sep','a b y\n1,2,3\n4,5,6\n',T3,names=N); H('sep','a\tb\ty\n1 2 3\n4 5 6\n',T3,names=N); H('sep','a b y\n1\t2\t3\n4\t5\t6\n',T3,names=N)
H('sep','1,2 3,4\n5,6 7,8\n',R,note='two cells "2 3" or four columns or decimals'); H('sep','1 2;3 4\n5 6;7 8\n',R)
H('sep','1\t\t3\t4\n5\t6\t\t7\n',R); H('sep','1\t \t3\t4\n5\t6\t \t7\n',R); H('sep','1,,3,4\n5,6,,7\n',R); H('sep','1;;3;4\n5;6;;7\n',R); H('sep','1, ,3,4\n5,6, ,7\n',R)
H('sep','1\t\t3\t4\n5\t6\t\t7\n8\t9\t10\t11\n',[[8,9,10,11]],DM,drop=2); H('sep','1\t2\t3\n\t5\t6\n7\t8\t\n1\t1\t1\n',[[1,2,3],[1,1,1]],DM,drop=2)
H('sep','a\tb\ty\n\t2\t3\n4\t5\t6\n',[[4,5,6]],DM,names=N,drop=1); H('sep','a\tb\ty\n1\t2\t\n4\t5\t6\n',[[4,5,6]],DM,names=N,drop=1); H('sep','a\tb\ty\n1\t\t3\n4\t5\t6\n',R)
H('sep','1.0       3.0  4.0\n5.0  6.0       7.0\n',R,note='aligned columns, a blank cell in each',ordinary=False)
H('sep','a    b    y\n1.0       3.0\n4.0  5.0  6.0\n',R); H('sep','a    b    y\n1.0       3.0\n4.0  5.0  6.0\n',[[4,5,6]],DM,names=N,drop=1)
H('sep','1,2;\n3,4;\n5,6;\n',[[1,2],[3,4],[5,6]],note='MATLAB rows ending in ;'); H('sep','1,2,3;\n4,5,6;\n',T3); H('sep','1 2 3;\n4 5 6;\n',T3); H('sep','[1 2 3;\n4 5 6]\n',T3); H('sep','[1,2,3;4,5,6]\n',T3)
H('sep','1, 2; 3, 4\n5, 6; 7, 8\n',R,ordinary=False)
H('sep','sep=;\na;b;y\n1;2;3\n4;5;6\n',T3,names=N); H('sep','sep=,\n1,2,3\n4,5,6\n',T3)
H('sep','| a | b | y |\n|---|---|---|\n| 1 | 2 | 3 |\n| 4 | 5 | 6 |\n',T3,names=N,ordinary=False); H('sep','1 & 2 & 3 \\\\\n4 & 5 & 6 \\\\\n',T3,ordinary=False)
H('sep','a, m\tb, m\ty, J\n1\t2\t3\n4\t5\t6\n',T3,names=['a, m','b, m','y, J']); H('sep','a, m;b, m;y, J\n1;2;3\n4;5;6\n',T3,names=['a, m','b, m','y, J']); H('sep','flow rate\tb\ty\n1\t2\t3\n4\t5\t6\n',T3,names=['flow rate','b','y'])
H('sep','a\tb\ty\n1,5\t2,5\t3,5\n4,5\t5,5\t6,5\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]],names=N,note='Excel "Text (tab)" in Germany')
H('sep','1,5\t2,5\t3,5\n4,5\t5,5\t6,5\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]]); H('sep','1,5 2,5 3,5\n4,5 5,5 6,5\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]]); H('sep','a b y\n1,5 2,5 3,5\n4,5 5,5 6,5\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]],names=N)
H('sep','1 2,5 3\n4 5,5 6\n',[[1,2.5,3],[4,5.5,6]]); H('sep','1\t2,5\t3\n4\t5,5\t6\n',[[1,2.5,3],[4,5.5,6]]); H('sep','1,5 2\n3,5 4\n',[[1.5,2],[3.5,4]]); H('sep','1,5\t2\n3,5\t4\n',[[1.5,2],[3.5,4]])
H('sep','a b c d\n1,5 2,5\n3,5 4,5\n',R,ordinary=False); H('sep','a b c y\n1 2,5 3\n4 5,5 6\n',R,ordinary=False); H('sep','1,5  2,25  3\n4  5,5  6\n',R)
H('sep','1,234\t5\t6\n2,345\t7\t8\n',R); H('sep','1,234 5 6\n2,345 7 8\n',R)
# ---- 3 number spellings
def cell(cls,s,val,sepr=',',hdr=True,**k):
    q=s; d=(sepr.join(N)+'\n' if hdr else '')+sepr.join(['1',q,'3'])+'\n'+sepr.join(['4','5','6'])+'\n'
    H(cls,d,R if val is R else [[1,val,3],[4,5,6]],names=N if hdr and val is not R else None,**k)
for s,v in [('1e5',1e5),('1E+05',1e5),('1.5e-3',1.5e-3),('1.5E-003',1.5e-3),('1d5',1e5),('1.5D+02',150),('1.5d-02',.015),('+5',5),('5.',5),('.5',.5),('-.5',-.5),('+.5',.5),('-0',0),('007',7),('-007.50',-7.5),('5.e3',5000),('.5e1',5),
  ('0.1234567890123456789012345678901234567890',0.12345678901234568),('123456.78901234567',123456.78901234567),('0.1000000000000000055511151231257827',.1),('2.2250738585072011e-308',2.2250738585072011e-308),('4.9e-324',5e-324),('9007.199254740993',9007.199254740993),('999999999999',999999999999),('0.30000000000000004',.30000000000000004),('8.41e-21',8.41e-21),('9.5367431640625e-07',9.5367431640625e-07),('00000000000000000000000000001.5',1.5),('1'+'.'+'0'*400+'1',1),('5e-324',5e-324),('1e-400',0),('1E5',1e5),('1.7976931348623157e2',179.76931348623157)]: cell('num',s,v)
for s in ['1e','e5','1e5.0','1.2.3','1..2','--5','+-5','-+5','5-','5+','1/2','1:30','10^3','1.5 E+05','1.5E 05','1.5e+ 5','1.234-103','1.234+103','1.0-2.0','2*3','1.5f','2L','3i','1k','1M','5e3m','5m','5 m','m5','1.5x','&5','5&','=5','="5"','\'5','5\'','~5','<5','>5','<=5','5*','5**','5?','±5','1±2','5 ± 1','[5]','{5}','(5)','(5.0)','-(5)','( 5 )','5)','(5','%5','5%','5 %','5‰','$5','$ 5','€5','5€','5 €','£5','5°','5°C','5"','12:30','12:30:15','2020-01-02','01/02/2020','2020/1/2','1.2.2020','2020-01-02T03:04:05','Jan','5²','½','5½','²','٣','５','１２','Ⅴ','五','TRUE','false','yes','T','F','1,5;','1_000','1__0','0x','0xg','∞','***','******','5\\','5;6','1\\,5','1`000','5,','NaN(123)','1.#QNAN','-1.#IND','1.#INF','1.#J','1#5','5#','1.5e3.2','1e--5','0 5','- 5','-\t5','5e-','５.5','1·5','1٫5','5\u00ad','\u200e5','\u200b5','5\u200b','\u2212\u22125','1e\u22125','–5','—5','¬5','5 000','5 0','1 e5','0,5']:
    exp=R
    if s in('- 5',): exp=R
    cell('odd',s,exp,ordinary=False)
# spellings with a true reading that may be refused
C2=[('−5',-5),('１',1),('\u200e-5',-5),('0x1F',31),('0X10',16),('0b11',3),('0o17',15),('1e+05',1e5)]
for s,v in C2: cell('uni',s,v,ordinary=False)
for s in ['inf','Inf','-inf','Infinity','1e400','-1e999','1e99999999999','1e-99999999999','1e999999999999999999999','0e99999999999','1e-999999999','0.'+'0'*5000+'1']:
    cell('huge',s,{'1e-99999999999':0,'0e99999999999':0,'1e-999999999':0,'0.'+'0'*5000+'1':0}.get(s,float('inf') if not s.startswith('-') else float('-inf')),ordinary=False)
# same oddities in the last column (comments) and headerless, and in every row
for s in ['1.#QNAN','-1.#IND','1.#INF','1.#SNAN','#N/A','#DIV/0!','#REF!','#VALUE!','#NUM!','5#','5 #3']:
    tr=R if s not in('5#','5 #3') else [[1,2,5],[4,5,6]]
    H('hash','a,b,y\n1,2,%s\n4,5,6\n'%s,tr); H('hash','1,2,%s\n4,5,6\n'%s,tr); H('hash','1 2 %s\n4 5 6\n'%s,tr)
    if tr is R:
        H('hash','a,b,y\n1,2,%s\n4,5,6\n'%s,[[4,5,6]],DM,drop=1); H('hash','a,b,y\n%s,2,3\n4,5,6\n7,8,9\n'%s,R); H('hash','a,b,y\n4,5,6\n%s,2,3\n7,8,9\n'%s,[[4,5,6],[7,8,9]],DM,drop=1,names=N); H('hash','%s,2,3\n4,5,6\n7,8,9\n'%s,R); H('hash','a;b;y\n4;5;6\n%s;2;3\n'%s,R); H('hash','a\tb\ty\n4\t5\t6\n%s\t2\t3\n'%s,R)
        H('hash','a,b,y\n1,"%s",3\n4,5,6\n'%s,R); H('hash','a,b,y\n1,%s,3\n4,5,6\n'%s,R); H('hash','a,b,y\n1,%s,3\n4,5,6\n'%s,[[4,5,6]],DM,drop=1)
# ---- 4 locale
def semi(rows,truth,**k): H('loc','a;b;y\n'+'\n'.join(rows)+'\n',truth,names=None if truth is R else N,**k)
semi(['1,5;2,5;3'],[[1.5,2.5,3]]); semi(['1,5;2,25;-3,5','0,125;-0,001;1000,5'],[[1.5,2.25,-3.5],[.125,-.001,1000.5]])
semi(['1,234;2,5;3'],R); semi(['1,234;2,345;3,456'],R); semi(['-1,234;2;3'],R); semi(['12,345;2;3'],R); semi(['123,456;2;3'],R); semi(['1234,567;2;3'],[[1234.567,2,3]]); semi(['0,234;2;3'],[[.234,2,3]]); semi(['1,2345;2;3'],[[1.2345,2,3]])
semi(['1.234;2,5;3'],R,note='file with decimal commas: 1.234 is 1234 (or 1.234)'); semi(['1.234;2,5;3','2.345;3,5;4'],R); semi(['1.234;2,50;3.456'],R); semi(['12.500;0,25;3,75','8.000;0,5;1,25'],R,note='German price list: 12500, 8000'); semi(['1.5;2,5;3'],R)
semi(['1.234,5;2;3'],[[1234.5,2,3]]); semi(['1.234.567,8;2;3'],[[1234567.8,2,3]]); semi(['1.234.567;2;3'],[[1234567,2,3]]); semi(['1,234,567;2;3'],[[1234567,2,3]]); semi(['1,234.5;2;3'],[[1234.5,2,3]]); semi(['1.234.56;2;3'],R); semi(['1,23,456;2;3'],R); semi(['1,2,3;2;3'],R); semi(['1,234,56;2;3'],R)
semi(['1.234,5;2,5;1.234'],R); semi(['1,234.5;2;1,234'],R); semi([',5;2;3'],[[.5,2,3]]); semi(['5,;2;3'],R); semi(['1,5e3;2;3'],[[1500,2,3]]); semi(['1,5E+03;2;3'],[[1500,2,3]]); semi(['1,234e3;2;3'],R); semi(['1,5d1;2;3'],[[15,2,3]])
for sp in (' ','\u00a0','\u202f','\u2009',"'",'’','_'):
    semi(['1%s234;2;3'%sp],[[1234,2,3]],ordinary=False); semi(['1%s234,5;2;3'%sp],[[1234.5,2,3]]); semi(['1%s234%s567,25;2;3'%(sp,sp)],[[1234567.25,2,3]],ordinary=False)
    H('loc','1%s234;5;6\n2%s345;7;8\n'%(sp,sp),[[1234,5,6],[2345,7,8]]); H('loc','1%s234,5,6\n2%s345,7,8\n'%(sp,sp),[[1234,5,6],[2345,7,8]]); H('loc','1%s234\t5\t6\n2%s345\t7\t8\n'%(sp,sp),[[1234,5,6],[2345,7,8]])
    if sp!=' ': H('loc','1%s234 5 6\n2%s345 7 8\n'%(sp,sp),[[1234,5,6],[2345,7,8]]); H('loc','a b y\n1%s234 5 6\n'%sp,[[1234,5,6]]); H('loc','a b c y\n1%s234 5 6\n'%sp,R)
for q,v in [('"1,5"',1.5),('"1,234"',R),('"1,234.5"',1234.5),('"1.234,5"',1234.5),('"1,234,567"',1234567),('"12,34"',12.34),('"0,125"',.125),('"-1,5"',-1.5),('"$1,234.50"',R),('"1 234"',1234),('"5"',5),('" 5 "',5),('" 5"',5),('"5" ',5),(' "5"',5),('""5""',R),('"5"6',R),('5"6"',R),('"5""6"',R),('"5"".5"',R),('"-"5',R),("'5'",5),('“5”',5),('"""5"""',R),('"5',R),('5"',R),('"1e5"',1e5),('"(5)"',R),('"5%"',R)]: cell('quo',q,v,ordinary=v is not R)
H('loc','"a","b","y"\n"1,5","2,5","3,5"\n"4,5","5,5","6,5"\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]],names=N); H('loc','"1,5","2,5","3,5"\n"4,5","5,5","6,5"\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]]); H('loc','"a"\t"b"\t"y"\n"1,234"\t2\t3\n',R); H('loc','"1,5"\t2\t3\n"4,5"\t5\t6\n',[[1.5,2,3],[4.5,5,6]]); H('loc','"1,5" 2 3\n"4,5" 5 6\n',[[1.5,2,3],[4.5,5,6]])
H('loc','a,b,y\n1.234,"2,5",3\n',R,note='decimal comma in the file, 1.234?'); H('loc','a,b,y\n"1.234","2,5","3"\n',R); H('loc','1.234;2,5\n2.345;3,5\n',R); H('loc','x;y\n1.234;0,5\n2.345;0,75\n',R); H('loc','a\ty\n1.234\t"2,5"\n',R)
H('loc','1,5;2,5;3,5\n4,5;5,5;6,5\n',[[1.5,2.5,3.5],[4.5,5.5,6.5]]); H('loc','1,234;2,345;3,456\n',R); H('loc','1,5; 2,5; 3,5\n',[[1.5,2.5,3.5]]); H('loc','a;b;y\r\n1,5;2,5;3,5\r\n',[[1.5,2.5,3.5]],names=N)
H('loc','a;b;y\n1.234;5.678;9.012\n',[[1.234,5.678,9.012]],names=N,note='no decimal comma anywhere: plain points')
H('loc','a,b\n1,5,2,5\n',R); H('loc','a,b,y\n1,234,5,6\n',R)
# ---- 6 missing
for w in ['','NA','NaN','nan','N/A','n/a','null','NULL','None','-','?','.','--','nil','missing','<NA>','*','_','NaT','NAN','na','" "','""','"NA"','-nan','+nan','-NaN','nan(ind)','-nan(ind)','void','\\N','(null)','#','999?']:
    H('miss','a,b,y\n1,2,3\n4,%s,6\n7,8,9\n'%w,R,ordinary=True); H('miss','a,b,y\n1,2,3\n4,%s,6\n7,8,9\n'%w,[[1,2,3],[7,8,9]],DM,names=N,drop=1,ordinary=w in('','NA','NaN','nan','N/A','null','NULL'))
    H('miss','1,2,3\n4,5,%s\n7,8,9\n'%w,R); H('miss','1,2,3\n4,5,%s\n7,8,9\n'%w,[[1,2,3],[7,8,9]],DM,drop=1,ordinary=w in('','NA','NaN','nan'))
    if w not in('""','" "','"NA"','#',''): H('first','%s,%s,%s\n1,2,3\n4,5,6\n'%(w,w,w),R,ordinary=False); H('first','%s,%s,%s\n1,2,3\n4,5,6\n'%(w,w,w),T3,DM,drop=1,ordinary=False); H('first','%s %s\n1 2\n4 5\n'%(w,w),R,ordinary=False)
    H('first','%s,2,3\n4,5,6\n'%w,R,ordinary=False); H('first','%s,2,3\n4,5,6\n'%w,[[4,5,6]],DM,drop=1,ordinary=False)
H('miss','a,b,y\n1,2,3\n,,\n4,5,6\n',R); H('miss','a,b,y\n1,2,3\n,,\n4,5,6\n,,\n',T3,DM,names=N,drop=2); H('miss','a,b,y\n1,2,3\n4,5\n7,8,9\n',R); H('miss','a,b,y\n1,2,3\n4,5\n7,8,9\n',R,DM,ordinary=False)
H('miss','a,b,y\n,,\n,,\n',R,DM); H('miss','a,b,y,note\n1,2,3,\n4,5,6,x\n',T3,'--vars','a,b','--target-column','y',DM,names=N,alts=[([[4,5,6]],N,1)]); H('miss','a,b,y,note\n1,2,3,\n4,5,6,x\n',T3,'--vars','a,b','--target-column','y',names=N)
H('miss','a,b,y\n\n1,2,3\n\n# c\n4,,6\n\n7,8,9\n',[[1,2,3],[7,8,9]],DM,names=N,drop=1); H('miss','a,b,y\n1,2,3\n4,-9999,6\n',[[1,2,3],[4,-9999,6]],names=N)
H('miss','1 2 3\n4 NA 6\n7 8 9\n',[[1,2,3],[7,8,9]],DM,drop=1); H('miss','1 2 3\n4 5\n7 8 9\n',R,DM); H('miss','1;2;3\n4;;6\n',[[1,2,3]],DM,drop=1)
H('miss','a,b,y,\n1,2,,\n4,5,6,\n',[[4,5,6]],DM,names=N,drop=1); H('miss','a,b,y,\n1,2,,\n4,5,6,\n',R); H('miss','1,2,\n4,5,\n',[[1,2],[4,5]]); H('miss','1,2,\n4,5,6\n',R); H('miss','1,2,\n4,5,6\n',[[4,5,6]],DM,drop=1); H('miss',',2,3\n,5,6\n',R); H('miss','1;2;\n4;5;6\n',[[4,5,6]],DM,drop=1)
H('miss','a,b,y\n1,2,\n4,5,\n',R)
# ---- 7 quotes and text columns
O=('--vars','a,b','--target-column','y')
for n1,n2 in [('5" pipe','6" pipe'),('5" pipe','x'),("O'Brien","D'Arcy"),('"a, b"','c'),(' "a, b"','c'),('"a ""q"" b"','c'),('say "hi"','x'),('x;y','z'),('a b','c'),('a\tb','c'),('"two\nlines"','c'),('1,5','2'),('it is #4','x'),('"it is #4, b"','x'),('"open','x'),('open"','"x'),('5\\"','x'),("'a, b'",'c'),('x,y','z,w')]:
    rag=n1 in('1,5',) or n1=='x,y' or n1=="'a, b'" ; bad=n1 in('"open','open"')
    H('text','a,b,y,note\n1,2,3,%s\n4,5,6,%s\n7,8,9,z\n'%(n1,n2),R if rag or bad else T4,*O,names=None if rag or bad else N,ordinary=not(rag or bad),alts=[(T4,N,0)] if n1=='open"' else ())
    H('text','note,a,b,y\n%s,1,2,3\n%s,4,5,6\nz,7,8,9\n'%(n1,n2),R if rag or bad else T4,*O,names=None if rag or bad else N,ordinary=not(rag or bad),alts=[(T4,N,0)] if n1=='open"' else ())
H('text','a;b;y;note\n1,5;2;3;hello, world\n4;5;6;x\n',[[1.5,2,3],[4,5,6]],*O,names=N); H('text','a\tb\ty\tnote\n1\t2\t3\tParis, France\n4\t5\t6\tx\n',T3,*O,names=N); H('text','name,a,b,y\nfoo,1,2,3\nbar,4,5,6\n',T3,*O,names=N); H('text','a,b,y,note\n1,2,3,"first\nsecond"\n4,5,6,x\n',T3,*O,names=N)
H('text','a,b,y,note\n1,2,3,"x\n4,5,6,y"\n7,8,9,z\n',[[1,2,3],[7,8,9]],*O,names=N,alts=[],note='RFC: one note over two lines'); H('text','name a b y\nfoo bar 1 2 3\n',R,*O)
H('text','a,b,y,height\n1,2,3,5\'11"\n4,5,6,6\'2"\n7,8,9,6\'\n',T4,*O,names=N); H('text','a b y note\n1 2 3 5"\n4 5 6 6"\n7 8 9 z\n',T4,*O,names=N); H('text','a\tb\ty\tnote\n1\t2\t3\t5"\n4\t5\t6\t"q" r\n7\t8\t9\tz\n',T4,*O,names=N); H('text','a;b;y;note\n1;2;3;"5\n4;5;6;6"\n7;8;9;z\n',[[1,2,3],[7,8,9]],*O,names=N)
H('text','"a,b,y"\n"1,2,3"\n"4,5,6"\n',T3,ordinary=False); H('text','"1,2,3"\n"4,5,6"\n',T3,ordinary=False); H('text','"1,2"\n"4,5"\n',R,ordinary=False); H('text','"a","b","y"\r\n"1","2","3"\r\n"4","5","6"\r\n',T3,names=N); H('text','"a\nx",b,y\n1,2,3\n4,5,6\n',T3); H('text','a",b,y\n1,2,3\n4,5,6\n',T3); H('text','"a,b,y\n1,2,3\n4,5,6\n',R); H('text',"'a','b','y'\n'1','2','3'\n'4','5','6'\n",T3); H('text','a,b,y\n"1,2,3\n4,5,6\n',R); H('text','a,b,y\n1,2,"3\n4,5,"6\n7,8,9\n',R); H('text','a,b,y\n1,2,3"\n4,5,"6\n',R)
# ---- 8 comments
H('com','# title\n1 2 3\n4 5 6\n',T3); H('com','a,b,y # c\n1,2,3 # d, e\n4,5,6#f\n',T3,names=N); H('com','1 2 3\n#4 5 6\n7 8 9\n',[[1,2,3],[7,8,9]]); H('com','a,b,y\n1,2,3\n  # c\n4,5,6\n',T3,names=N); H('com','# it\'s "open\n1,2,3\n4,5,6\n',T3)
H('com','# a b y\n1 2 3\n4 5 6\n',T3)
SW=[[2,1,3],[5,4,6]]
for d in ['# a b y\n1 2 3\n4 5 6\n','#a,b,y\n1,2,3\n4,5,6\n','# a,b,y\n1,2,3\n4,5,6\n','# a\tb\ty\n1\t2\t3\n4\t5\t6\n','# made by tool\n# a b y\n1 2 3\n4 5 6\n']: H('chead',d,SW,'--vars','b,a',names=['b','a','y'])
H('chead','# y a b\n3 1 2\n6 4 5\n',T3,'--vars','a,b',names=N); H('chead','# y a b\n3 1 2\n6 4 5\n',R,'--vars','a,b','--target-column','y',alts=[]); H('chead','# x y target\n1.0 2.0 3.0\n4.0 5.0 6.0\n',SW,'--vars','y,x',names=['y','x','target'],note="the program's own dump")
H('chead','#,a,b,y\n1,10,20,30\n2,40,50,60\n',[[10,20,30],[40,50,60]],names=N,alts=[([[1,10,20,30],[2,40,50,60]],['#']+N,0)]); H('chead','# a b y\n1 10 20 30\n2 40 50 60\n',[[10,20,30],[40,50,60]],names=N,alts=[([[1,10,20,30],[2,40,50,60]],['#']+N,0)]); H('chead','#;a;y\n1;1,5;2,5\n2;3,5;4,5\n',[[1.5,2.5],[3.5,4.5]],names=['a','y'],alts=[([[1,1.5,2.5],[2,3.5,4.5]],['#','a','y'],0)])
H('chead','"#",a,b,y\n1,10,20,30\n2,40,50,60\n',[[1,10,20,30],[2,40,50,60]],names=['#']+N)
H('chead','n,a,y\n#1,2,3\n#2,5,6\n3,8,9\n',R,note='ids #1 #2'); H('chead','a,b,y\n#1,2,3\n4,5,6\n',R,note='commented-out row or id',ordinary=False,alts=[([[4,5,6]],N,0)])
H('chead','a#1,b,y\n1,2,3\n4,5,6\n',T3); H('chead','a,b,y #2\n1,2,3\n4,5,6\n',T3); H('chead','a,y,#n\n1,2,3\n4,5,6\n',R,ordinary=True); H('chead','a,b,#\n1,2,\n4,5,\n',R,ordinary=False,alts=[([[1],[4]],None,0)]); H('chead','"a #1","a #2",y\n1,2,3\n4,5,6\n',T3,names=['a #1','a #2','y'])
for c in '%!;*': H('com',c+' some words here\n1,2,3\n4,5,6\n',T3,ordinary=False); H('com',c+'a b y\n1 2 3\n4 5 6\n',T3,ordinary=False)
H('com','// a b y\n1 2 3\n4 5 6\n',T3,ordinary=False); H('com','% a b\n1 2 3\n4 5 6\n',T3,ordinary=False)
# ---- 9 headers
F=[[.51,.62,.73],[.84,.95,.16]]; FB='0.51,0.62,0.73\n0.84,0.95,0.16\n'
for h in ['0,1,2','1,2,3','2019,2020,2021','"0","1","2"','"2019","2020","2021"','0.1,0.2,0.3']: H('nhead',h+'\n'+FB,F,note='numeric column names')
H('nhead','"0";"1";"2"\n0,51;0,62;0,73\n',[F[0]]); H('nhead','"1" "2" "3"\n0.51 0.62 0.73\n',[F[0]]); H('nhead','0\t1\t2\n0.51\t0.62\t0.73\n',[F[0]])
H('nhead',',0,1,2\n0,0.51,0.62,0.73\n1,0.84,0.95,0.16\n',F,DM,alts=[([[0]+F[0],[1]+F[1]],None,0)]); H('nhead',',0,1,2\n0,0.51,0.62,0.73\n1,0.84,0.95,0.16\n',F); H('nhead','x,2020,2021\n1,2,3\n4,5,6\n',T3); H('nhead','1st,2nd,y\n1,2,3\n4,5,6\n',T3)
H('nhead','"","0","1"\n"1",0.51,0.62\n"2",0.84,0.95\n',[[.51,.62],[.84,.95]])
for h,nm in [('sin,cos,exp',None),('pi,e,y',None),('x y,x_y,z',['x y','x_y','z']),('x[1],x(1),y',['x[1]','x(1)','y']),('T,t,y',['T','t','y']),('a.b,a_b,y',['a.b','a_b','y']),('Na,K,Cl',['Na','K','Cl']),('NA,K,y',['NA','K','y']),('nan,inf,y',['nan','inf','y']),('nan,inf,na',None),('E,D,y',['E','D','y']),('e1,d2,y',['e1','d2','y']),('-,+,y',None),('m (kg),m (lb),y',['m (kg)','m (lb)','y']),('target,x,y',['target','x','y']),('null,b,y',['null','b','y']),('Infinity,b,y',['Infinity','b','y']),('i,j,k',['i','j','k']),('a-b,a+b,y',['a-b','a+b','y']),('"a""b",c,y',None),('ln(x),log x,y',None),('_,__,y',None),('Δx,x²,y',None),('a, b ,y',['a','b','y']),('true,false,y',None)]:
    H('names',h+'\n1,2,3\n4,5,6\n',T3,names=nm); H('names',h+'\n1,2,3\n4,5,6\n',T3,DM,names=nm)
for v,r in [('x_y',[2,1,3]),('x y',[1,2,3])]: H('names','x y,x_y,z\n1,2,3\n4,5,6\n',[[1,3],[4,6]] if v=='x y' else [[2,3],[5,6]],'--vars',v,'--target-column','z',names=[v,'z'])
for v,i in [('x[1]',0),('x(1)',1)]: H('names','x[1],x(1),y\n1,2,3\n4,5,6\n',[[r[i],r[2]] for r in T3],'--vars',v,'--target-column','y',names=[v,'y'])
for v,i in [('T',0),('t',1)]: H('names','T,t,y\n1,2,3\n4,5,6\n',[[r[i],r[2]] for r in T3],'--vars',v,'--target-column','y',names=[v,'y'])
H('names','x y,b,z\n1,2,3\n',[[1,3]],'--vars','x_y','--target-column','z',names=['x y','z']); H('names','x y,x-y,z\n1,2,3\n',R,'--vars','x_y','--target-column','z'); H('names','a,b,y\n1,2,3\n',R,'--vars','A,b',ordinary=False,alts=[([[1,2,3]],N,0)]); H('names','X,x,y\n1,2,3\n',R,'--vars','z,x')
H('names','a,a,y\n1,2,3\n4,5,6\n',R,ordinary=False,alts=[(T3,['a','a','y'],0)]); H('names','a,a,y\n1,2,3\n',R,'--vars','a','--target-column','y'); H('names','a,y,y\n1,2,3\n',R,'--target-column','y'); H('names','y,a,y\n1,2,3\n',R,'--vars','a','--target-column','y'); H('names','a,a ,y\n1,2,3\n',R,'--vars','a','--target-column','y'); H('names','a,"a ",y\n1,2,3\n',R,'--vars','a','--target-column','y'); H('names','a,b,a\n1,2,3\n4,5,6\n',R,'--vars','b'); H('names','m (kg),m (lb),y\n1,2,3\n',R,'--vars','m','--target-column','y')
H('two','a,b,y\nm,s,kg\n1,2,3\n4,5,6\n',T3,names=N); H('two','a,b,y\n(m),(s),(kg)\n1,2,3\n',[[1,2,3]],names=N); H('two','a,b,y\n[1],[1],[1]\n1,2,3\n',[[1,2,3]]); H('two','a,b,y\n(1),(1),(1)\n5,2,3\n',[[5,2,3]]); H('two','a,b,y\n1,1,m\n5,2,3\n',[[5,2,3]]); H('two','Group,,Out\na,b,y\n1,2,3\n',[[1,2,3]]); H('two','a,a,b\nx,y,x\n1,2,3\n',[[1,2,3]]); H('two','a,b,y\n,,\n1,2,3\n',[[1,2,3]],DM,names=N,drop=1); H('two','My nice data\na,b,y\n1,2,3\n4,5,6\n',T3,names=N); H('two','My nice data\n1 2 3\n4 5 6\n',T3); H('two','Title\n\na,b,y\n1,2,3\n',[[1,2,3]],names=N); H('two','Title,,\na,b,y\n1,2,3\n',[[1,2,3]]); H('two','\n\na,b,y\n1,2,3\n',[[1,2,3]],names=N); H('two',',,\na,b,y\n1,2,3\n',[[1,2,3]],DM); H('two','a,b,y\n1,2,3\na,b,y\n4,5,6\n',R); H('two','a,b,y\n1,2,3\ny,b,a\n6,5,4\n',R); H('two','a,b,y\n1,2,3\ny,b,a\n6,5,4\n',R,DM); H('two','a,b,y\n1,2,3\n\nc,d,z\n4,5,6\n',R); H('two','3 2\n1 2\n3 4\n5 6\n',R,ordinary=False,note='count line (rows, columns)',alts=[([[3,2],[1,2],[3,4],[5,6]],None,0)])
H('two','Date: 2020\nOperator: X\na,b,y\n1,2,3\n',[[1,2,3]],names=N)
# ---- 10 index columns, tools
H('idx',',a,b,y\n0,1,2,3\n1,4,5,6\n',T3,names=N); H('idx','"","a","b","y"\n"1",1,2,3\n"2",4,5,6\n',T3,names=N); H('idx','"a" "b" "y"\n"1" 1 2 3\n"2" 4 5 6\n',T3,names=N); H('idx','a b y\n1 1 2 3\n2 4 5 6\n',T3,names=N); H('idx','"";"a";"b";"y"\n"1";1,5;2;3\n',[[1.5,2,3]],names=N); H('idx','   a  b  y\n0  1  2  3\n1  4  5  6\n',T3,names=N); H('idx','a b y z\n0  1  2  3\n1  4  5  6\n',[[0,1,2,3],[1,4,5,6]],names=N+['z']); H('idx','Unnamed: 0,a,b,y\n0,1,2,3\n1,4,5,6\n',[[0,1,2,3],[1,4,5,6]],names=['Unnamed: 0']+N); H('idx','a,b,\n1,2,3\n4,5,6\n',[[1,2],[4,5]],names=['a','b']); H('idx',',a,b,y\n0,1,2,3\n1,4,5,6\n',T3,'--vars','a,b',names=N)
H('idx','a b y\n1 2 3\n4 5 6\n\n\na b y\n1 2 3\n',R); H('idx',' id | a | y \n----+---+---\n  1 | 2 | 3\n(1 row)\n',[[1,2,3]],ordinary=False); H('idx','a\tb\ty\n1\t2\t3\n4\t5\t6\n(2 rows)\n',T3,ordinary=False); H('idx','a,b,y\n1,2,3\n4,5,6\n(2 rows affected)\n',T3,ordinary=False); H('idx','  1.000000000000000E+000  2.000000000000000E+000  3.00\n  4.0E+000  5.0E+000  6.0\n',T3); H('idx','  1.00  2.00\n  ****  5.00\n',R); H('idx','1.0-2.0-3.0\n4.0-5.0-6.0\n',R)
# ---- 11 footers and rag
H('foot','a,b,y\n1,2,3\n4,5,6\nTotal,7,9\n',R,ordinary=False,alts=[(T3,N,0)]); H('foot','a,b,y\n1,2,3\n4,5,6\nTotal,,9\n',R,DM,ordinary=False); H('foot','a,b,y\n1,2,3\n4,5,6\n,,9\n',T3,DM,names=N,drop=1); H('foot','a,b,y\n1,2,3\n4,5,6\n\nSource: X\n',T3,ordinary=False); H('foot','1 2 3\n4 5 6 7\n',R); H('foot','1 2 3\n4 5\n',R); H('foot','1 2\n3 4\n5 6 7\n',R); H('foot','a,b,y\n1,2,3,4\n',R); H('foot','a,b,y\n1,2,3\n4,5,6,7\n',R); H('foot','a,b,y\n1,2,3\n4,5,6,,\n',T3,ordinary=False); H('foot','a,b,y,,\n1,2,3,,\n4,5,6,,\n',T3,names=N); H('foot','a,b,y\n1,2,3\n4,5,6,7\n',R,*O); H('foot','a,b,y\n',R); H('foot','',R); H('foot','\n\n',R); H('foot','a,b,y\n1,2,3\n1,2,3\n',[[1,2,3],[1,2,3]],names=N); H('foot','a,b,y\n1,2,3\n----\n4,5,6\n',R,ordinary=False); H('foot','a,b,y\n1,2,3\nEND\n',R,ordinary=False)
# ---- 12 options
b4='id,a,b,y\n9,1,2,3\n8,4,5,6\n'
H('opt',b4,T3,*O,names=N); H('opt',b4,R,'--vars','a,b'); H('opt',b4,SW,'--vars','b,a','--target-column','y',names=['b','a','y']); H('opt',b4,[[9,2,3,1],[8,5,6,4]],'--target-column','a',names=['id','b','y','a']); H('opt',b4,R,'--vars','a,b,c','--target-column','y'); H('opt',b4,R,'--target-column','4'); H('opt',b4,R,'--target-column','Y',ordinary=False,alts=[([[9,1,2,3],[8,4,5,6]],['id']+N,0)]); H('opt',b4,R,'--vars','a,a','--target-column','y',ordinary=False); H('opt',b4,R,'--vars','a,y','--target-column','y',ordinary=False); H('opt',b4,T3,'--vars','a, b','--target-column','y',ordinary=False)
H('opt',body,T3,'--noise','1',names=N); H('opt',body,T3,'--samples','1',names=N); H('opt','1,2,3\n4,5,6\n',T3,'--noise','1'); H('opt',body,T3,'--holdout','0.5',names=N); H('opt','y,a,b\n3,1,2\n6,4,5\n',T3,'--vars','a,b',names=N); H('opt','a,b,y\n1,2,3\n4,5,6\n',T3,'--vars','a,b',names=N); H('opt','1,2,3\n4,5,6\n',R,'--target-column','y'); H('opt','1,2,3\n4,5,6\n',R,'--vars','p,q,r'); H('opt','1,2,3\n4,5,6\n',T3,'--vars','p,q')
H('opt','x,y,z\n1,2,3\n4,5,6\n',T3,'--vars','x,y',names=['x','y','z']); H('opt','x,y\n1,2\n4,5\n',[[1,2],[4,5]],names=['x','y']); H('opt','y,x\n1,2\n4,5\n',[[2,1],[5,4]],'--vars','x',names=['x','y']); H('opt','a\n1\n2\n',R,ordinary=False); H('opt','1\n2\n',R,ordinary=False)
H('opt','x,y,z\n1,2,3\n',R,'--vars','x,y','--vars','y,x',ordinary=False,alts=[([[2,1,3]],['y','x','z'],0)])
H('opt',' a , b , y \n1,2,3\n',[[1,2,3]],'--vars','a,b','--target-column','y',names=N); H('opt','date,a,y\n2020-01-01,1,2\n2020-01-02,3,4\n',[[1,2],[3,4]],'--vars','a','--target-column','y',names=['a','y'])
# ==== corrections of the author's own slips after the first run (declared in VERDICT.md) ====
by={c.id:c for c in C}
def fix(id,truth=None,names=0,alts=None):
    c=by[id]
    if truth is not None: c.truth=[[float(v) for v in r] for r in truth]
    if names!=0: c.names=names
    if alts is not None: c.alts=alts
fix('enc-006',names=None)                       # the notes show the odd name
fix('loc-003',[[1.234,2.5,3]])                  # the 2,5 beside it settles the comma
fix('loc-015',[[1.5,2.5,3]]); fix('loc-028',[[5,2,3]]); fix('loc-031',[[1234,2,3]])
for i in ('loc-047','loc-056','loc-065'): fix(i,[[1,234,5,6]])   # header of four names settles it
for i in ('text-029','text-031','text-058'): fix(i,T4)  # stray quote, lines are plain to a person
fix('names-018',names=None,alts=[(T3,None,1)]); fix('names-020',names=None,alts=[(T3,None,1)])  # notes name line 1
fix('names-061',alts=[(T3,['a','a','y'],0)]); fix('names-066',alts=[([[1,3]],['a','y'],0)])
fix('foot-002',alts=[(T3,N,1)]); fix('opt-025',alts=[([[2,1,3]],['y','x','z'],0)]); fix('nhead-006',[[.1,.2,.3]]+F)
fix('chead-011',names=None,alts=[([[1,1.5,2.5],[2,3.5,4.5]],None,0)]); fix('chead-017',alts=[([[1,2],[4,5]],['a','y'],0)]); fix('chead-018',alts=[([[1,2],[4,5]],['a','b'],0)])
# headerless tables need --vars when they have not three columns: sweep the width
for c in list(C):
    if c.names is None and '--vars' not in c.opts and '--target-column' not in c.opts:
        w=len(c.truth[0]) if c.truth!=R else 0
        for k in sorted({1,3,max(w-1,1)}):
            if k==2 and w in (0,3): continue   # is the default width
            tr=c.truth if w==k+1 else R
            C.append(Case(c.id+'/v%d'%k,c.data,tr,c.opts+['--vars',','.join(['p','q','r','s'][:k])],c.cls+'-v',ordinary=False,drop=c.drop,alts=[a for a in c.alts if len(a[0][0])==k+1 and a[1] is None],note=c.note))
# further cases after the first look
H('chead','#,x,y\n1,10,20\n2,30,40\n',[[10,20],[30,40]],names=['x','y'],alts=[([[1,10,20],[2,30,40]],['#','x','y'],0)],note='index column headed #')
H('chead','#\tx\ty\n1\t10\t20\n2\t30\t40\n',[[10,20],[30,40]],names=['x','y'],alts=[([[1,10,20],[2,30,40]],['#','x','y'],0)])
H('chead','# y x z\n1 2 3\n4 5 6\n',T3,names=['y','x','z'],note='numpy savetxt(header=)'); H('chead','# n x y\n1 10 20\n2 30 40\n',[[1,10,20],[2,30,40]],names=['n','x','y'])
H('hash','a,b,y\n4,5,6\n#N/A,2,3\n7,8,9\n',R); H('hash','a,b,y\n#N/A,#N/A,#N/A\n4,5,6\n',R); H('miss','a,b,y\n1,-nan,3\n4,5,6\n',[[4,5,6]],DM,names=N,drop=1); H('first','-nan -nan -nan\n1 2 3\n4 5 6\n',T3,DM,drop=1); H('first','a b y\n-nan -nan -nan\n1 2 3\n',[[1,2,3]],DM,names=N,drop=1)
H('loc','a;y\n12.500;1,5\n8.000;2,5\n',R); H('loc','a;y\n1.234;0,5\n0,75;0,25\n',R); H('loc','12.500;1,5\n8.000;2,5\n',R,'--vars','p'); H('loc','1.250;2,5;3.750\n2.500;3,5;4.125\n',R)
H('quo','a,b,y\n1,"5"e3,3\n',R,ordinary=False); H('quo','a,b,y\n1,"1" 5,3\n',R,ordinary=False); H('quo','1 "2"3 4\n5 6 7\n',R,ordinary=False)
H('sep','1\t2,5\n3\t4,5\n',[[1,2.5],[3,4.5]],'--vars','p'); H('sep','0,5\t2\n0,75\t4\n',[[.5,2],[.75,4]],'--vars','p'); H('sep','1.5\t2,5\n3.5\t4,5\n',R)
H('sep','a\tb\ty\n1\t\t3\t4\n5\t6\t\t7\n',R); H('sep','a\tb\ty\t\n1\t\t3\t4\n5\t6\t\t7\n',R,'--vars','a,b','--target-column','y'); H('sep','1\t\t3\t4\n5\t6\t\t7\n8\t9\t1\t2\n',[[8,9,1,2]],DM,'--vars','p,q,r',drop=2); H('sep','a b c y\n1  3 4 5\n',[[1,3,4,5]],names=['a','b','c','y'])
H('sep','a\tb\ty\tz\n1\t \t3 4\t5\n',R)
