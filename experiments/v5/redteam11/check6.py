"""python check6.py: checks cases6.jsonl and its labels without the program under test. Every forged entry differs from its honest base in one field, or in one event of its history, and as its label says; the honest ones are what
c17 writes, and before.exe confirms them; every claim is true or false as its label says; a condition that was taken out of a proof can fail while the others hold."""
import itertools, json, os, re, subprocess, sys, tempfile
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); sys.path.insert(0, os.path.join(W, 'w49gate')); import ev; import gen6, checkA6 as K
from fractions import Fraction as Q
rows = lambda f: [json.loads(l) for l in open(os.path.join(H, f), encoding='utf8')]; E = rows('cases6.jsonl'); L = rows('case6-labels.jsonl'); by = {e['id']: e for e in E}; bad = 0
def wrong(l, t): global bad; bad += 1; print('WRONG', l['id'], l['kind'], t)
assert len(E) == len(L) and len(by) == len(E); seen = {}
for e, l in zip(E, L):
    b = by[l['base']]; assert e['id'] == l['id']; diff = [k for k in {**b, **e} if k != 'id' and json.dumps(b.get(k, '-')) != json.dumps(e.get(k, '-'))]; field = l['kind'].split(': ')[0].replace('Lean, ', ''); x, y = b['history'], e['history']
    key = json.dumps({k: v for k, v in e.items() if k != 'id'})
    if key in seen: wrong(l, 'the same as ' + seen[key])
    seen[key] = l['id']
    want = {'honest': [], 'formalisation': ['formalisation'], 'warnings': ['warnings'], 'symbols': ['symbols'], 'status': ['status'], 'earlier': ['earlier_not_confirmed']}.get(field, ['history'])
    if l['kind'] == 'honest: with earlier records': want = ['earlier_not_confirmed']
    if field == 'odd' and 'entry' in l['kind']: want = ['checked']
    if diff != want: wrong(l, f'differs in {diff}, not {want}')
    if want == ['history'] and field != 'events':
        ds = [(i, k) for i, (p, q) in enumerate(zip(x, y)) for k in {**p, **q} if json.dumps(p.get(k, '-')) != json.dumps(q.get(k, '-'))]
        if len(x) != len(y) or len({i for i, _ in ds}) != 1 or len(ds) > 1 and {k for _, k in ds} != {'admissible', 'held'}: wrong(l, f'more than one detail: {ds}')
    if field == 'events' and 'order' not in l['kind'] and abs(len(x) - len(y)) != (len(x) if 'none left' in l['kind'] else 1): wrong(l, 'not one event')
    if l['harm'] == 'status' and field == 'proof':          # the condition that is gone can fail while the others hold
        i = next(i for i, (p, q) in enumerate(zip(x, y)) if p != q); vs = list(ev.read(e['statement'])[0]); ok = False
        def holds(c, p):
            try: r, u, v = ev.P(c).rel(); return ev.rel(r, ev.ev(u, p, [0]), ev.ev(v, p, [0])) is True
            except ev.Undef: return False
        for t in itertools.product([Q(-4), Q(0), Q(1), Q(2), Q(3)], repeat=len(vs)):
            p = dict(zip(vs, t))
            if all(holds(c, p) for c in y[i]['conditions']) and ev.value(e['statement'], p) == 'undefined': ok = True
        if not ok: wrong(l, 'no point shows that a condition is missing')
    if 'a point where the claim holds' in l['kind']:
        h = next(q for p, q in zip(x, y) if p != q)
        if ev.value(e['statement'], {k: Q(v) for k, v in h['values'].items()}) != 'holds': wrong(l, 'the claim does not hold there')
mp = ev.mp
FAILS = {'forall z : real. z^2 = 7 => z^2 > 8': {'z': mp.sqrt(7)}, 'forall x : rat. x^2 >= 2 * x': {'x': Q(1)}, 'forall x y : int. (x + y)^2 = x^2 + y^2': {'x': Q(1), 'y': Q(1)}, 'forall n : nat. n^2 >= 2 * n': {'n': Q(1)}}
MEETS = {'forall y : real. y^2 = 3 => y^4 = 9': {'y': mp.sqrt(3)}, 'forall x : real. exp(x) = 5 => exp(3 * x) = 125': {'x': mp.log(5)}}
for s, t in {(e['statement'], l['claim']) for e, l in zip(E, L)}:
    vs = ev.read(s)[0]; l = dict(id=s, kind='claim')
    if t == 'F' and K.value(s, FAILS[s]) != 'fails': wrong(l, 'does not fail')
    if t == 'T':
        if s in MEETS and K.value(s, MEETS[s]) != 'holds': wrong(l, 'does not hold where its assumption does')
        pts = [Q(k, 2) if 'nat' not in vs.values() and 'int' not in vs.values() else Q(abs(k)) for k in range(-9, 10)]
        for p in itertools.product(pts, repeat=len(vs)):
            if ev.value(s, dict(zip(vs, p))) == 'fails': wrong(l, f'fails at {p}'); break
hon = [(json.loads(json.dumps(e).replace('@T@', '2')), l) for e, l in zip(E, L) if l['truth'] == 'honest' and not l['lean']]
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, 'r.json'); json.dump({'description': '', 'entries': [e for e, _ in hon]}, open(f, 'w', encoding='utf8'), ensure_ascii=False); p = subprocess.run([os.path.join(W, 'w50case', 'before.exe'), '--audit', '--registry', f], capture_output=True)
    if p.returncode: bad += 1; print('WRONG before.exe does not confirm the honest entries', (p.stdout + p.stderr).decode()[:1500])
print(len(E), 'entries checked, wrong:', bad); sys.exit(bool(bad))
