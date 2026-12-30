import json,re,collections
es={e['id']:e for e in json.load(open('gate2-new/lean/r.json',encoding='utf8'))['entries']}
ids=[re.search(r'C-\d+',l).group() for l in open('gate2-new/failures.jsonl',encoding='utf8')]
c=collections.Counter()
for i in ids:
    e=es[i]; y=json.load(open(f'diag/{i}b.json',encoding='utf8'))['entries'][0]
    b=lambda hs:[{k:v for k,v in h.items() if k!='tool'} for h in hs]
    lean=[h for h in e['history'] if h['kind']=='attempt' and h['method'].startswith('Lean: none of the')]
    rest=[h for h in e['history'] if h not in lean]
    c[(len(lean)>=1, all(h['from']==h['to'] for h in lean), b(rest)==b(y['history']), e['status']==y['status'], e.get('warnings')==y.get('warnings'), e['symbols']==y['symbols'], e['status'] in('refuted','conjectured'))]+=1
    if b(rest)!=b(y['history']): print(i,[ (h['kind'],h.get('budget'),h.get('seed')) for h in e['history']],[(h['kind'],h.get('budget'),h.get('seed')) for h in y['history']])
print('lean note present, moves no status, rest equal, status equal, warnings, symbols, not proved'); print(c)
