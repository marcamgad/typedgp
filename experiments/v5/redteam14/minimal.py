import subprocess,os
H=os.path.dirname(os.path.abspath(__file__)); p=os.path.join(H,'files','min.dat')
K=[('A1','3,7\t\n\t7,8\n',['--vars','a','--drop-missing']),('A2','-0,1\t\n\t7,8\n',['--vars','a','--drop-missing']),
('B1','# z,flow rate\n1.5,2.5\n',['--vars','flow rate']),('B2','# z T max\n1.5 2.5\n',['--vars','T max']),('B3','# z,E-kin\n1.5,2.5\n',['--vars','E-kin']),('B4','# z,flow_rate\n1.5,2.5\n',['--vars','flow_rate']),
('C1','a,a,b\n0,1,0\n1.5,1.5,1\n2.5,2.5,2\n',[]),('C2','a,a,b\n0,1,0\n1.5,1.5,1.5\n2.5,2.5,2.5\n',[]),
('D1','1.5 5.0 \n 6.0 0.6\n',['--vars','p']),('D2','x A\n1.5 5.0 \n 6.0 0.6\n',[]),
('E1','a,b,y,\n1,2,3,\n0.5,0.6,0.7,\n',[]),('E2','a,b,y\n1,2,3\n0.5,0.6,0.7\n',[]),
('F1','a\ty\tn\n12.500\t2\t3,5 %\n',['--vars','a','--target-column','y']),('F2','a\ty\tn\n12.500\t2\t3,5\n',['--vars','a','--target-column','y']),
('G1','n;a;y\nfoo;1;2\nbar;3;4\nInsgesamt;4;6\n',['--vars','a','--target-column','y']),('G2','n;a;y\nfoo;1;2\nbar;3;4\nTotal;4;6\n',['--vars','a','--target-column','y']),
('U1','flow rate y\n1990 1.5 0.25\n1991 2.5 2.75\n',[]),('U2','flow rate y\n1 1.5 0.25\n2 2.5 2.75\n',[]),('U3','y Mass\n1.5 2.5\n \n3.5 4.5\n',['--drop-missing'])]
N=[('1.500;10.250;1\n2.500;11.250;2\n',['--vars','a,b']),('a;y\n1.500;2.250\n3.125;4.750\n',[]),('a,y\n"1,5","10,25"\n',[]),('a,y\n"1,500.0",2\n',[]),('a y\n1.5  2\n10.25 3\n',[]),('a,y\n12.5,NA\n1,2\n',[])]
for tag,L in(('failures',K),('refusals',[('N%d'%i,a,b) for i,(a,b) in enumerate(N)])):
    print('##',tag)
    for n,d,o in L:
        open(p,'w',newline='',encoding='utf-8').write(d); print(n,repr(d),' '.join(o))
        for e in('new.exe','old.exe'):
            r=subprocess.run([H+'/'+e,'--data',p,'--dump-data']+o,capture_output=True,timeout=20,stdin=subprocess.DEVNULL); print('   ',e,r.returncode,(r.stdout.decode('utf8').replace('\r','').strip().replace('\n',' / ')+(' | '+r.stderr.decode('utf8').replace('\r','').strip().replace('\n',' / ') if e[0]=='n' else ''))[:420])
