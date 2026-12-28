import csv,collections,math,random
R=list(csv.DictReader(open('judge2.csv',encoding='utf-8')))
for i,r in enumerate(R): r['row']=i+2
S=[r for r in R if r['setting']=='tuned']
fr=lambda r:r['frozen'] not in('','different')
for v in('clean','noisy'):
 for b in('5','30','300'):
  c={}
  for s in('typedgp','pysr'):
    g=[r for r in S if (r['budget'],r['system'],r['variant'])==(b,s,v)]
    c[s]=(len(g),sum(map(fr,g)),sum(r['A']=='1' for r in g),sum(r['N']=='1' for r in g),sum(r['E']=='1' for r in g),g[0]['row'],g[-1]['row'],sorted({r['seed'] for r in g}))
  print(v,b,c)
  for key,f in(('frozen',fr),('A',lambda r:r['A']=='1'),('N',lambda r:r['N']=='1'),('E',lambda r:r['E']=='1')):
    d=collections.defaultdict(float); k=collections.Counter()
    for r in S:
      if r['budget']==b and r['variant']==v and r['system'] in c:
        d[r['problem']]+=(1 if r['system']=='typedgp' else -1)*f(r); k[r['problem'],r['system']]+=1
    n0=c['typedgp'][0]//len(d); x=[z/n0 for z in d.values()]
    up=sum(z>0 for z in x);dn=sum(z<0 for z in x);n=up+dn;p=min(1,2*sum(math.comb(n,i) for i in range(min(up,dn)+1))/2**n)
    g=random.Random(1);bo=sorted(sum(g.choices(x,k=len(x)))/len(x) for _ in range(10000))
    print('   ',key,f'{100*sum(x)/len(x):+.0f} [{100*bo[250]:+.0f},{100*bo[9750]:+.0f}] up {up} dn {dn} p {p:.4f}')
