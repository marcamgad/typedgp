from g2 import *
M=[('A1','# y [m]  x [s]  z [J]\n1 2 3.5\n4 5 6\n','--vars x,z'),('A2','# y x z\n# m s J\n1 2 3.5\n4 5 6\n','--vars x,z'),('A2b','# y x z\n# m s J\n1 2 3.5\n4 5 6\n',''),('A3','#Fields: y x z\n1 2 3.5\n4 5 6\n','--vars x,z'),('A4','# col 1 = y\n# col 2 = x\n# col 3 = z\n1 2 3.5\n4 5 6\n','--vars x,z'),('A5','# Y X Z\n1 2 3.5\n4 5 6\n','--vars x,z'),('A6','1 2 3.5\n# y x z\n4 5 6\n','--vars x,z'),
('B1','a;b;y\n1;2;3\n0,51;0,62;0,73\n0,84;0,95;0,16\n',''),('B2','x,x,y\n0,1,0\n0.51,0.62,0.73\n',''),('C1','   x  y [m]\n0  1.5    2.5\n1  3.5    4.5\n',''),('C2','   flow rate    y\n0        1.5  2.5\n1        3.5  4.5\n',''),
('D1','1.0  5.5\n2.0  6.5\n     7.5  0.3\n4.0  8.5\n','--vars p'),('D2','12.1  13.2\n      14.2  15.3\n','--vars p'),('D3','1  2  3\n   5  6  7\n8  9  1\n',''),('D4','     a     y\n0  1.5\n1        2.5\n',''),
('E1','a,b,note\n12.500,2,"1.234,50 EUR"\n','--vars a --target-column b'),('E2','a;y;b\n1,234;5,5;1,234,567\n','--vars a --target-column y'),
('W1','M,V,E\n1,2,3\n','--vars p,q'),('W2','0,1,2\n10,20,30\n',''),('W3','1.0  1.5\n2.0  2.5\n',''),('W4','a,b,y\n1,2,3\n4,-nan,6\n','--drop-missing'),('W5','name;a;y\nfoo;1;2\nTotal;1;2\n','--vars a --target-column y')]
if __name__=='__main__':
    for i,d,o in M:
        open('p/min.dat','wb').write(d.encode()); print('==',i,repr(d),o)
        for x in ('new.exe','old.exe')[:1 if i[0]=='W' else 2]:
            rc,a,b=exe(x)('p/min.dat',o.split()); f=lambda s:' / '.join(s.replace('\r','').strip().split('\n'))[:430]
            print('  ',x[:3],rc,f(a),'| notes:',f(b)) if x[0]=='n' or rc==0 else print('   old',rc,f(a)[:70])
