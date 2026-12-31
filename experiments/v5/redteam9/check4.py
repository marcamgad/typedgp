"""Checks cases4.jsonl, case4-labels.jsonl and rises.jsonl without the program under test: every claim that may rise holds at its point (900 digits) and fails nowhere among 200 others; the labels fit
the claims; what is called short or long numbers, and conditions that can or cannot fail, is so by differ.py; no id is used twice."""
import collections, json, os, random, re, sys
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); import checkA, differ
from multiprocessing import Pool
rows = lambda f: [json.loads(l) for l in open(os.path.join(H, f), encoding='utf8')]
def rise(r):
    s, bad = r['statement'], []; vs = checkA.ev.read(s)[0]; rr = random.Random(s)
    try: v = checkA.value(s, {k: checkA.num(t) for k, t in r['point'].items()})
    except Exception as x: v = repr(x)
    if v != 'holds': bad.append(f'{s}: {v} at its point')
    for _ in range(200):
        try: v = checkA.value(s, checkA.some(vs, rr))
        except checkA.ev.Unread: continue
        if v == 'fails': bad.append(f'{s}: fails somewhere'); break
    return bad
def case(x):
    e, l = x; k = l['kind']; bad = []; s = e['statement']; h = e['history']
    if 'short' in k and 'long' not in k and differ.long_numbers(s): bad.append('is long')
    if ('long numbers' in k) and not differ.long_numbers(s): bad.append('is short')
    if 'before.exe, condition that can fail' in k and all(differ.never(s, c) for c in e['warnings']): bad.append('the condition cannot fail')
    if 'before.exe, needless' in k and not all(differ.never(s, c) for c in e['warnings']): bad.append(f"not shown needless: {e['warnings']}")
    if l['claim'] in 'FN' and l['harm'] is None and e['status'] in ('symbolically derived', 'conditionally proved'): bad.append('proved by before.exe')
    if l['claim'] in 'FN' and s in RISE: bad.append('may rise, and must not')
    return [f"{l['id']} [{k}] {b}: {s}" for b in bad]
RISE = {r['statement'] for r in rows('rises.jsonl')}
if __name__ == '__main__':
    r = rows('rises.jsonl'); c = list(zip(rows('cases4.jsonl'), rows('case4-labels.jsonl'))); bad = []
    with Pool(3) as p:
        for b in p.imap(rise, r, 4): bad += b
        for b in p.imap(case, c, 8): bad += b
    ids = [e['id'] for e, _ in c]; assert ids == [l['id'] for _, l in c] and len(set(ids)) == len(ids); [print('WRONG', b[:400]) for b in bad]; print(len(r), 'claims that may rise and', len(c), 'entries checked, wrong:', len(bad)); sys.exit(bool(bad))
