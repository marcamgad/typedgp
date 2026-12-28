import csv,collections,math,random
R=list(csv.DictReader(open('judge2.csv',encoding='utf-8')))
print(len(R)); FR=lambda r:r['frozen'] not in('','different')
print('timeouts',collections.Counter((r['system'],r['budget']) for r in R if 'timed' in r['why']))
print('errors',collections.Counter((r['system'],r['why'][:60]) for r in R if r['why'].startswith('error')))
print('undefined',collections.Counter(r['system'] for r in R if 'undefined' in r['why']))
S=[r for r in R if r['setting']=='tuned']
for v in('clean','noisy'):
  for b in('5','30','300'):
    for s in('typedgp','pysr','gplearn'):
      g=[r for r in S if (r['budget'],r['system'],r['variant'])==(b,s,v)]
      pc=lambda f:round(100*sum(map(f,g))/len(g))
      print(v,b,s,len(g),'frozen',pc(FR),'A',pc(lambda r:r['A']=='1'),'N',pc(lambda r:r['N']=='1'),'E',pc(lambda r:r['E']=='1'))
for v in('clean','noisy','all'):
 for b in('30','300'):
  for key in('A','N','E'):
    d=collections.defaultdict(float)
    for r in S:
      if r['budget']==b and (v=='all' or r['variant']==v) and r['system'] in('typedgp','pysr'): d[r['problem']]+= (1 if r['system']=='typedgp' else -1)*(r[key]=='1')
    x=[k/(2 if v=='all' else 1) for k in d.values()]
    up=sum(k>0 for k in x);dn=sum(k<0 for k in x);n=up+dn;p=min(1,2*sum(math.comb(n,i) for i in range(min(up,dn)+1))/2**n)
    g=random.Random(1);bo=sorted(sum(g.choices(x,k=len(x)))/len(x) for _ in range(10000))
    print(v,b,key,f'diff {100*sum(x)/len(x):+.0f} [{100*bo[250]:+.0f},{100*bo[9750]:+.0f}] up {up} down {dn} p {p:.3f}')
c=collections.Counter((r['system'],FR(r),r['A']) for r in S if r['variant']=='clean'); print(c)
for r in S:
  if r['variant']=='clean' and r['budget']=='300' and r['system']!='gplearn' and FR(r)!=(r['A']=='1'): print(r['system'],r['problem'],r['frozen'],'A',r['A'],'N',r['N'],r['why'])
