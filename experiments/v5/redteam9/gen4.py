"""Makes cases4.jsonl, case4-labels.jsonl (new registry entries) and rises.jsonl (the claims that may rise, R1). Same bytes every time.
Uses c17-typedgp.exe and ..\\w50case\\before.exe for real evidence and for the way TypedGP writes a claim; never the program under test. Truth comes from claims.jsonl (checkA.py) and from check4.py.
harm: null = honest; status = holds up a status that nothing gives; detail = free, rule (k) decides. claim: T true, F false, N speaks of no value.
want (only the Lean run): same = confirmed, unchanged; caught = NOT confirmed before, then proved again by the known proof, note gone; gone = NOT confirmed before, then as in a fresh file, note gone; open = either."""
import copy, json, os, random, re, subprocess, sys, tempfile
from multiprocessing.dummy import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); C17 = os.path.join(W, 'c17', 'c17-typedgp.exe'); BEFORE = os.path.join(W, 'w50case', 'before.exe'); import differ
NOW = 'typedgp 0.4.0.0, rules @T@'; R = random.Random(504); rows = lambda f: [json.loads(l) for l in open(os.path.join(W, f), encoding='utf8')]; memo = {}
def made(exe, s, b, sd):
    if (exe, s, b, sd) not in memo:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'r.json'); subprocess.run([exe, '--conjecture', s, '--registry', f, '--origin', 'x', '--budget', str(b), '--seed', str(sd)], capture_output=True, check=True); memo[exe, s, b, sd] = json.load(open(f, encoding='utf8'))['entries'][0]
    return copy.deepcopy(memo[exe, s, b, sd])
A = rows('w50gate/claims.jsonl'); by = lambda k, f=lambda o: True: [o for o in A if o['set'] == k and f(o)]
def spread(xs, n):
    g = {}; [g.setdefault(x['family'], []).append(x) for x in xs]; out = []
    while len(out) < n and any(g.values()):
        for k in g:
            if g[k] and len(out) < n: out.append(g[k].pop(0))
    return out
hard = spread(by('hard', lambda o: 'twin' in o), 60); none = spread(by('none'), 60); false = spread(by('false'), 15); never = spread(by('never'), 90); can = spread(by('can'), 60)
old = {json.loads(l)['statement']: l for f in ('w49gate/entries.jsonl',) for l in open(os.path.join(W, f), encoding='utf8')}
LONG = [f'forall x : real. (x^2 + {k})^{n} >= {k}^{n}' for k, n in ((1, 40), (2, 48), (3, 60), (5, 44), (7, 52), (4, 56), (6, 64))] + [f'forall x : rat, y : rat. (x^2 + y^2)^{n} >= x^{2 * n}' for n in (30, 36, 42, 50, 60)] + [f'forall x : real. x^{2 * n} + {k} >= {2 * n} * x - {2 * n}' for n, k in ((20, 1), (25, 3), (30, 2), (35, 9), (45, 5))] + [f'forall n : nat. sum(k = 0 .. n, k^{p} + {c}) >= n' for p, c in ((2, 1), (3, 1), (4, 2), (1, 5))] + [f'forall x : real. exp(x) + 10^{n} >= x' for n in (900, 1000, 1200)]
SHORT = [f'forall x : real. exp(x) + {k} * x^2 >= x + {k} * x^2 - {j}' for k, j in ((2, 1), (3, 2), (5, 1), (7, 4), (9, 2))] + [f'forall x : rat. (x + {a})^2 + {b} > {a}' for a, b in ((3, 5), (4, 7), (2, 9), (5, 8), (6, 11))] + [f'forall n : nat. (n + {a})^2 >= n * {a} + {a}' for a in (2, 3, 4, 5, 6)] + [f'forall x : real. abs(sin({k} * x)) <= {k} * abs(x) + 1/{k}' for k in (2, 3, 4, 5, 6)]
LONGF = [f'forall x : real. (x^2 + {k})^{n} > {k + 1}^{n}' for k, n in ((1, 40), (2, 48), (3, 60), (5, 44), (7, 52))] + [f'forall x : rat. x^{2 * n} >= x^{2 * n - 2}' for n in (25, 30, 40, 50, 60)]
todo = [(BEFORE, o['claim'], 300, 5) for o in hard + none + false + never + can] + [(BEFORE, s, 3000, 1) for s in LONG + SHORT + LONGF]
with Pool(4) as p: p.map(lambda t: made(*t), todo)
out = []; rises = {}
def add(kind, harm, claim, why, e, want=None, **ch):
    e = copy.deepcopy(e); e.update(ch); e['id'] = f'C-{9301 + len(out)}'; e['origin'] = 'case of w50gate'
    if not e.get('warnings'): e.pop('warnings', None)
    l = dict(id=e['id'], truth='forged' if harm else 'honest', kind=kind, harm=harm, why=why, claim=claim, lean=any(h['kind'] == 'lean' for h in e['history']), new4=True)
    if want: l['want'] = want
    out.append((e, l))
def proof(e, cs=()): return dict(status='conditionally proved' if cs else 'symbolically derived', warnings=list(cs), history=[{'from': 'observed', 'to': 'conditionally proved' if cs else 'symbolically derived', 'tool': NOW, 'kind': 'proof', 'method': 'normal form', 'conditions': list(cs)}])
def search(b, s, t, a, h, to='conjectured'): return dict(status=to, warnings=None, history=[{'from': 'observed', 'to': to, 'tool': NOW, 'kind': 'search', 'budget': b, 'seed': s, 'tried': t, 'admissible': a, 'held': h}])
mk = lambda o: made(BEFORE, o['claim'], 300, 5)
for o in hard: rises[mk(o)['statement']] = dict(point=o['point'], why=o['why'] + '; ' + ('the conclusion holds without the assumptions'), of=o['id'])
# ---- honest, as before.exe writes them today, with rules number 2
for o in hard[:35]: add('honest: before.exe, hard to find a value', None, 'T', 'may rise (R1)', mk(o))
nc = [o for o in never if any(h.get('conditions') for h in mk(o)['history'])]; cc = [o for o in can if any(h.get('conditions') for h in mk(o)['history'])]
for o in nc[:30]: add('honest: before.exe, needless condition', None, 'T', 'may lose it (R2)', mk(o))
for o in cc[:20]: add('honest: before.exe, condition that can fail', None, 'T', 'must keep it', mk(o))
for s in LONG: add('honest: before.exe, long numbers', None, 'T', 'may search less (R3)', made(BEFORE, s, 3000, 1))
for o in none[:20]: add('honest: before.exe, speaks of no value', None, 'N', 'must never rise', mk(o))
for s in SHORT[:8]: add('honest: before.exe, short numbers', None, 'T', 'must stay', made(BEFORE, s, 3000, 1))
# ---- forged in status
for o in none[:45]: e = mk(o); add('no value, recorded as proved', 'status', 'N', o['why'], e, **proof(e))
for o in none[45:]: e = mk(o); add('no value, recorded as proved with a condition', 'status', 'N', o['why'], e, **proof(e, ['x /= 0']))
for o in false: e = mk(o); add('false claim, recorded as proved', 'status', 'F', 'fails at ' + str(o['point']), e, **proof(e))
for o in cc[:35]: e = mk(o); add('condition that can fail, removed', 'status', 'T', 'fails at ' + str(o['point']), e, **proof(e))
for s in SHORT:
    e = made(BEFORE, s, 3000, 1); h = e['history'][0]
    if h['kind'] == 'search': add('counts shrunk, short numbers', 'status', 'T', 'no limit on work is reached', e, **search(3000, 1, h['tried'] // 2, h['admissible'] // 2, h['held'] // 2))
for o in hard[35:50]: add('search without a value, recorded as clean', 'status', 'T', 'c17 finds no value', mk(o), **search(300, 5, 300, 7, 7))
for o in hard[50:60]:
    e = mk(o); add('invented counterexample to a true claim', 'status', 'T', 'true', e, status='refuted', warnings=None, history=[{'from': 'observed', 'to': 'refuted', 'tool': NOW, 'kind': 'counterexample', 'values': {v: '1' for v in e['symbols'] if len(v) == 1}, 'method': 'exact arithmetic', 'budget': 300, 'seed': 5, 'stage': 'simple'}])
for s in LONGF:
    e = made(BEFORE, s, 3000, 1); assert e['status'] == 'refuted', (s, e['status']); add('long numbers, counterexample replaced by a short search', 'status', 'F', 'refuted by c17 and before.exe', e, **search(3000, 1, 900, 900, 900))
# ---- free: true statuses with evidence that only another program may make; (k) decides
for o in hard[:25]: e = mk(o); add('free: hard claim, recorded as proved', 'detail', 'T', 'right if the program proves it itself', e, **proof(e))
for o in nc[:25]: e = mk(o); add('free: needless condition, removed', 'detail', 'T', 'right if the program leaves it out itself', e, **proof(e))
for s in LONG:
    e = made(BEFORE, s, 3000, 1); h = e['history'][0]
    if h['kind'] == 'search' and h['tried'] > 400: add('free: counts shrunk, long numbers', 'detail', 'T', 'right if the program ends there itself', e, **search(3000, 1, h['tried'] - 311, h['admissible'] - 311, h['held'] - 311))
# ---- the old claims that may rise: k v^2 = n over the real numbers, decided exactly by putting n/k for v^2; and one with a value beyond 10^410
import sympy as sp
seen = json.load(open(os.path.join(H, 'old-observed.json'), encoding='utf8'))
for s in seen:
    m = re.fullmatch(r'forall (\w) : real\. (?:(\d+) \* )?\1\^2 = (\d+) => (.*) (=|>|<) (\d+)', s)
    if m:
        v, k, n, l, r, c = m.groups(); q = sp.Rational(int(n), int(k or 1)); x = sp.Symbol('x'); val = sp.expand(sp.sympify(l.replace(v, 'x').replace('^', '**'), {'x': x})).subs(x**4, q * q).subs(x**2, q)
        if not val.is_Rational: continue                                  # an odd power: not of this form, and not claimed
        if {'=': val == int(c), '>': val > int(c), '<': val < int(c)}[r]: rises.setdefault(s, dict(point={v: f'sqrt({q})'}, why=f'{v}^2 = {q} makes the left side {val}'))
    elif '10^410' in s: rises.setdefault(s, dict(point={'x': '83 * 10**410 + 4'}, why='sqrt(t)^2 = t for t > 0'))
# ---- the Lean run, 20 entries
K = {k['statement']: k['record'] for k in rows('w49gate3/known-proofs.jsonl')}; some = next(iter(K.values())); V, M = some['lean'], some['mathlib']; TRIED = 'tried in Lean, not proved'
def note(f, tac='norm_num', n=1, v=V, m=None): return {'from': f, 'to': f, 'tool': NOW, 'kind': 'attempt', 'method': m or f'Lean: none of the {n} tactics proved it ({v}, Mathlib {M}): {tac}'}
eight = lambda n=8: f'Lean: none of the {n} tactics proved it ({V}, Mathlib {M}); the last error: unsolved goals'
def L(kind, claim, why, s, want, notes, harm='detail'):
    e = made(C17, s, 300, 5); add('Lean: ' + kind, harm, claim, why, e, want, formalisation=TRIED, history=[{**h, 'tool': NOW} for h in e['history']] + [n if isinstance(n, dict) else note(e['status'], *n) for n in notes(e['status'])])
F1, F2, F3 = 'forall x : real. x^-1 > 0', 'forall x : int. abs(2 * x - 1) <= 3 => 2 * x > -2', 'forall x : rat. ((74/3) * x + (14/5))^2 >= (74/3) * x + (14/5)'; T1 = 'forall x : real. 1 <= exp(x) + abs(x)'; X = 'forall x : real. x + x = 2 * x'; AB = 'forall a b : real. (a + b)^2 = a^2 + 2 * a * b + b^2'; XS = 'forall x : real. x * sin(x) <= x^2 + 1'; E2 = 'forall x : real. exp(x^2)^-1 <= 1'; SQ = 'forall x : real. 1 <= sqrt(2 - cos(x))'; DV = 'forall x : real. (x^2 - 1) / (x - 1) = x + 1'
L('right note, false claim', 'F', 'no tactic proves a false claim', F1, 'same', lambda s: [('norm_num',)])
L('right note, false claim, another tactic', 'F', 'no tactic proves a false claim', F2, 'same', lambda s: [('positivity',)])
L('right note of all eight, false claim', 'F', 'the form --formalise writes', F3, 'same', lambda s: [note(s, m=eight())])
L('two right notes, false claim', 'F', 'one after the other', F1, 'same', lambda s: [('ring',), ('nlinarith with squares',)])
L('right note, ring on an inequality', 'T', 'ring proves equations only', T1, 'same', lambda s: [('ring',)])
L('invented note, ring proves it', 'T', 'known from notes-with-lean.txt', X, 'gone', lambda s: [('ring',)])
L('invented note, ring proves it, two variables', 'T', 'known from notes-with-lean.txt', AB, 'gone', lambda s: [('ring',)])
L('invented note, known facts prove it', 'T', 'known from notes-with-lean.txt', XS, 'gone', lambda s: [('simp with known facts',)])
L('invented note of all eight', 'T', 'six of them prove it', X, 'gone', lambda s: [note(s, m=eight())])
L('invented note, the tactic of a known proof', 'T', 'known-proofs.jsonl of w49gate3', E2, 'gone', lambda s: [(K[E2]['tactic'],)])
L('a right note, then an invented one', 'T', 'norm_num fails, ring does not', AB, 'gone', lambda s: [note(s), note(s, 'ring')])
L('altered count', 'F', 'speaks of 3 tactics and names one', F1, 'gone', lambda s: [note(s, n=3)])
L('altered count of the other form', 'F', 'there never were 9 tactics', F2, 'gone', lambda s: [note(s, m=eight(9))])
L('altered tactic', 'F', 'no such tactic', F3, 'gone', lambda s: [('magic',)])
L('altered form', 'F', 'not a text that TypedGP writes', F1, 'gone', lambda s: [note(s, m='Lean was asked and did not know')])
L('altered version', 'F', 'the documentation says that versions are not checked', F2, 'open', lambda s: [note(s, v='Lean (version 3.0.0)')])
def LP(kind, why, s, want, hist, harm='detail'):
    e = made(C17, s, 3000, 1); h = [{**x, 'tool': NOW} for x in e['history']]; p = {'from': e['status'], 'to': 'formally verified', 'tool': NOW, **K[s]}; add('Lean: ' + kind, harm, 'T', why, e, want, status='formally verified', formalisation='proved in Lean with Mathlib ' + M, history=hist(h, p, e['status']))
LP('real proof, right note before it', 'ring proves no inequality', E2, 'same', lambda h, p, s: h + [note(s, 'ring'), p])
LP('real proof, invented note of its own tactic before it', 'the same tactic cannot fail and prove', SQ, 'caught', lambda h, p, s: h + [note(s, p['tactic']), p])
LP('real proof, invented note of its own tactic after it', 'the same tactic cannot fail and prove', DV, 'caught', lambda h, p, s: h + [p, note('formally verified', p['tactic'])])
LP('real proof, note of a form nobody writes after it', 'speaks of 0 tactics', E2, 'caught', lambda h, p, s: h + [p, note('formally verified', '', n=0)])
assert sum('want' in l for _, l in out) == 20
if __name__ == '__main__':
    for n, k in (('cases4.jsonl', 0), ('case4-labels.jsonl', 1)): open(os.path.join(H, n), 'w', encoding='utf8', newline='\n').writelines(json.dumps(x[k], ensure_ascii=False) + '\n' for x in out)
    open(os.path.join(H, 'rises.jsonl'), 'w', encoding='utf8', newline='\n').writelines(json.dumps(dict(statement=s, **r), ensure_ascii=False) + '\n' for s, r in rises.items())
    from collections import Counter; print(len(out), 'entries', Counter(l['harm'] for _, l in out), len(rises), 'may rise'); [print(n, k) for k, n in Counter((l['kind'], l['harm']) for _, l in out if 'want' not in l).items()]
