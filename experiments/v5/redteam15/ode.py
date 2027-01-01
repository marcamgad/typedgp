import math,subprocess,os,re
HERE=os.path.dirname(os.path.abspath(__file__))
ts=[i*.1 for i in range(60)]; o=dict(t=ts,p=[math.cos(2*a) for a in ts],q=[math.sin(2*a) for a in ts])   # dp/dt=-2q, dq/dt=2p
def tab(c,sep=',',f='%.10f',h=1): 
    return (sep.join(c)+'\n' if h else '')+'\n'.join(sep.join(f%o[k][i] for k in c) for i in range(60))+'\n'
G=[(round(.1*i,3),round(.1*j,3)) for i in range(40) for j in range(40)]
u=lambda a,b:math.exp(-a)*math.sin(b)+.5*math.exp(-4*a)*math.sin(2*b)
def grid(c,sep=',',h=1,rows=None):
    d=lambda a,b:{'t':'%.3f'%a,'x':'%.3f'%b,'u':'%.10f'%u(a,b)}
    return (sep.join(c)+'\n' if h else '')+'\n'.join(sep.join(d(a,b)[k] for k in c) for a,b in (rows or G))+'\n'
de=tab('tpq',';').replace('.',',')
K=[('ode by name','--ode --vars t,p,q',tab('qpt')),('ode default',"--ode",tab('tpq')),('ode headerless','--ode --vars t,p,q',tab('tpq',h=0)),('ode comment order wrong','--ode --vars t,p,q','# q p t\n'+tab('qpt',' ',h=0)),('ode comment right','--ode --vars t,p,q','# t p q\n'+tab('tpq',' ',h=0)),('ode q first, headerless','--ode --vars t,p,q',tab('qpt',h=0)),
('ode states swapped, other comment','--ode --vars t,p,q','# time [s] q [m] p [m]\n'+tab('tqp',' ',h=0)),('ode names absent','--ode --vars t,a,b',tab('tpq')),('ode missing','--ode --vars t,p,q',tab('tpq').replace(tab('tpq').split('\n')[20],'1.9,,0.5')),('ode missing drop','--ode --drop-missing --vars t,p,q',tab('tpq').replace(tab('tpq').split('\n')[20],'1.9,,0.5')),('ode german','--ode --vars t,p,q',de),('ode numbers beneath','--ode --vars t,p,q',tab('tpq').replace('t,p,q\n','t,p,q\n1,2,3\n')),('ode extra column','--ode --vars t,p,q','i,'+tab('tpq').replace('\n','\nk,')[:-2]),('ode extra column in between','--ode --vars t,p,q','\n'.join(','.join([a.split(',')[0],'z' if i==0 else '7']+a.split(',')[1:]) for i,a in enumerate(tab('tpq').strip().split('\n')))+'\n'),('ode three of four columns','--ode --vars t,p',tab('tpq')),('ode target-column','--ode --vars t,q --target-column p',tab('tpq')),
('pde default','--pde',grid('txu')),('pde by name','--pde --vars t,x',grid('uxt')),('pde x first, headed','--pde',grid('xtu')),('pde x first, by name','--pde --vars t,x --target-column u',grid('xtu')),('pde headerless','--pde --vars t,x',grid('txu',h=0)),('pde comment wrong','--pde --vars t,x','# x t u\n'+grid('xtu',' ',h=0)),('pde no comment, x first','--pde --vars t,x',grid('xtu',h=0)),('pde hole','--pde',grid('txu',rows=G[:40]+G[41:])),('pde doubled row','--pde',grid('txu',rows=G[:41]+G[40:])),('pde missing drop','--pde --drop-missing',grid('txu').replace(grid('txu').split('\n')[60],'0.2,1.1,NA'))]

al=lambda t,h=1:'\n'.join('   '.join(x.rjust(14) for x in l.split(',')) for l in t.strip().split('\n'))+'\n'
half=lambda: 't;p;q\n'+'\n'.join('%.3f;%s;%s'%(ts[i],'%.10f'%o['p'][i] if i%2 else '','' if i%2 else '%.10f'%o['q'][i]) for i in range(60))+'\n'
K+=[('ode aligned, true options','--ode --separator blanks --skip 1 --names q,p,t --vars t,p,q',al(tab('qpt'))),('ode aligned, no options','--ode --vars t,p,q',al(tab('qpt'))),('ode tab decimal comma','--ode --separator tab --decimal comma',tab('tpq','\t').replace('.',',')),('ode tab decimal comma, bare','--ode',tab('tpq','\t').replace('.',',')),('ode names default order','--ode --names t,p,q',tab('tpq',h=0)),('ode names, file order q p t, no vars','--ode --names q,p,t',tab('qpt',h=0)),('ode bar','--ode --separator | --names q,t,p --vars t,p,q',tab('qtp','|',h=0)),('ode every row lacks a cell','--ode --drop-missing',half()),('ode skip one too many','--ode --skip 2 --names t,p,q',tab('tpq')),('ode skip missing','--ode --names t,p,q',tab('tpq')),
('pde aligned','--pde --separator blanks --skip 1 --names u,x,t --vars t,x --target-column u',al(grid('uxt'))),('pde aligned no vars','--pde --separator blanks --skip 1 --names u,x,t',al(grid('uxt'))),('pde tab decimal comma','--pde --separator tab --decimal comma',grid('txu','\t').replace('.',',')),('pde names, x first','--pde --names x,t,u --vars t,x',grid('xtu',h=0)),('pde names x first no vars','--pde --names x,t,u',grid('xtu',h=0)),('pde decimal comma, blank, headerless','--pde --decimal comma --separator blank --vars t,x',grid('txu',' ',h=0).replace('.',',')),('pde false sep','--pde --separator tab',grid('txu')),('pde y names','--pde --names a,b,c',grid('txu',h=0))]
from concurrent.futures import ThreadPoolExecutor
def one(ik):
    i,(n,op,d)=ik; p=os.path.join(HERE,'files','ode%d.csv'%i); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',newline='').write(d)
    try: r=subprocess.run([HERE+'/new.exe','--data',p,'--pop','60','--gens','2']+op.split(),capture_output=True,timeout=50,stdin=subprocess.DEVNULL); return n,op,d,r.returncode,r.stdout.decode('utf8','replace'),r.stderr.decode('utf8','replace')
    except subprocess.TimeoutExpired: return n,op,d,None,'','TIMEOUT'
with ThreadPoolExecutor(3) as ex:
    for n,op,d,rc,o_,e in ex.map(one,enumerate(K)):
        eq=' ; '.join(x.strip() for x in o_.split('\n') if re.match(r'\s*(d\w+/dt|error|du)',x)); print('==',n,'|',op,'|',repr(d[:30]),'| rc',rc,'|',eq[:230],'| notes:',e.strip().replace('\r','').replace('\n',' / ')[:330])
