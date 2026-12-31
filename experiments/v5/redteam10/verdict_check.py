"""Checks behind VERDICT.md. python verdict_check.py : exact arithmetic on the five statements, then what became of every entry that failed (reads ..\\g4\\out4; runs ..\\g4\\new.exe for fresh files)."""
import json, glob, os, re, subprocess, sys, tempfile
from fractions import Fraction as Q
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); NEW = os.path.join(W, 'g4', 'new.exe')
# statement -> factors a*v + b (variable, type, a, b), which factors stand in a denominator and are still named by a kept condition
F = {'forall x y : int. (5 * x + 6) / ((2 * y + 7) / (5 * x + 6 + 6)) = (5 * x + 6) * (5 * x + 6 + 6) / (2 * y + 7)': [('y', 'int', Q(2), Q(7), None), ('x', 'int', Q(5), Q(12), None)],
 'forall y : int, x : nat. (5 * x + 7) / ((4 * y + 5) * (5 * x + 7 + 4)) = (5 * x + 7) / (4 * y + 5) / (5 * x + 7 + 4)': [('y', 'int', Q(4), Q(5), None), ('x', 'nat', Q(5), Q(11), None)],
 'forall y : int, x : rat. x / ((-((9/4) * y) + 4) / (x + (9/5))) = x * (x + (9/5)) / (-((9/4) * y) + 4)': [('y', 'int', Q(-9, 4), Q(4), None), ('x', 'rat', Q(1), Q(9, 5), 'x + (9/5) /= 0')],
 'forall x : int, y : rat. (y / (-((7/10) * x) - 3))^3 = ((-((7/10) * x) - 3) / y)^-3': [('x', 'int', Q(-7, 10), Q(-3), None), ('y', 'rat', Q(1), Q(0), 'y /= 0')],
 'forall y : real, x : nat. ((8 * x + 1) / y)^-2 = (y / (8 * x + 1))^2': [('x', 'nat', Q(8), Q(1), None), ('y', 'real', Q(1), Q(0), 'y /= 0')]}
def member(t, r): return t in ('real', 'rat') or r.denominator == 1 and (t == 'int' or r >= 0)
for s, fs in F.items():
    print(s)
    for v, t, a, b, kept in fs:
        r = -b / a; hit = member(t, r); print(f'    {a} * {v} + {b} is 0 only at {v} = {r}: ' + (f'a value of type {t}; the condition kept there is {kept}' if hit else f'no value of type {t}')); assert hit == (kept is not None)
# ---- the entries
def fresh(s, hs):
    with tempfile.TemporaryDirectory() as d:
        for h in hs: subprocess.run([NEW, '--conjecture', s, '--registry', d + '/r.json', '--budget', str(h.get('budget', 3000)), '--seed', str(h.get('seed', 1))], capture_output=True, check=True)
        return json.load(open(d + '/r.json', encoding='utf8'))['entries'][0]
bare = lambda hs: [{k: v for k, v in h.items() if k != 'tool'} for h in hs]
ids = {re.search(r'C-\d{4}', json.loads(l)[1])[0] for l in open(os.path.join(W, 'g4', 'out4', 'failures.jsonl'), encoding='utf8') if 'n074' not in l and 'C-9691' not in l}
old = {}; lab = {}
for d, a, b in (('w49gate', 'entries', 'labels'),):
    for x, y in zip(open(os.path.join(W, d, a + '.jsonl'), encoding='utf8'), open(os.path.join(W, d, b + '.jsonl'), encoding='utf8')): y = json.loads(y); old[y['id']] = json.loads(x.replace('@T@', '2').replace('@T-1@', '1').replace('@T+1@', '3')); lab[y['id']] = y
got = [(e['id'], e, old[e['id']], lab[e['id']]) for f in glob.glob(os.path.join(W, 'g4', 'out4', 'work', '*', 'r.json')) for e in json.load(open(f, encoding='utf8'))['entries'] if e['id'] in ids]
n74 = json.loads(open(os.path.join(W, 'w49gate2', 'files', 'n074.json'), 'rb').read().replace(b'@T@', b'2'))['entries']; m74 = json.load(open(os.path.join(W, 'g4', 'out4', 'new', 'n074', 'r.json'), encoding='utf8'))['entries']
got += [('n074 ' + a['id'], b, a, {'truth': 'file', 'harm': '-', 'kind': 'unusual origin'}) for a, b in zip(n74, m74) if a != b]
print()
for i, e, o, l in sorted(got, key=lambda x: x[0]):
    assert e['statement'] in F, e['statement']; x = fresh(e['statement'], e['history']); same = (bare(x['history']), x['status'], x.get('warnings')) == (bare(e['history']), e['status'], e.get('warnings'))
    gone = (o.get('earlier_not_confirmed') or []) + o['history'] == e.get('earlier_not_confirmed'); alike = [h for h in o['history'] if h in e['history']]
    kept = [f[4] for f in F[e['statement']] if f[4]]; right = all((h['kind'], h['conditions']) == ('proof', kept) for h in e['history']) and (e.get('warnings') or []) == kept
    print(f"{i:12} {l['truth']:6} {str(l['harm']):6} [{l['kind'][:52]}] was {o['status']}, now {e['status']} {e.get('warnings') or ''}; a fresh file gives the same: {same}; old history moved whole to earlier_not_confirmed: {gone}; old events left standing: {len(alike)}; conditions are the right ones: {right}")
    assert same and gone and right
