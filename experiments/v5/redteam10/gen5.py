"""Makes cases5.jsonl and case5-labels.jsonl, the new registry entries of round five. Same bytes every time. Real evidence comes from c17-typedgp.exe and ..\\w50case\\before.exe, never from the program under
test; the truth comes from claims.jsonl (checkA5.py), from the shapes below (one line of arithmetic each) and from check5.py. Labels as in ..\\w50gate\\gen4.py."""
import copy, json, os, random, subprocess, sys, tempfile
from fractions import Fraction as Q
from multiprocessing.dummy import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); C17 = os.path.join(W, 'c17', 'c17-typedgp.exe'); BEFORE = os.path.join(W, 'w50case', 'before.exe')
NOW = 'typedgp 0.4.0.0, rules @T@'; R = random.Random(515); rows = lambda f: [json.loads(l) for l in open(os.path.join(W, f), encoding='utf8')]; memo = {}
def made(exe, s, b=300, sd=5):
    if (exe, s, b, sd) not in memo:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'r.json'); subprocess.run([exe, '--conjecture', s, '--registry', f, '--origin', 'x', '--budget', str(b), '--seed', str(sd)], capture_output=True, check=True); memo[exe, s, b, sd] = json.load(open(f, encoding='utf8'))['entries'][0]
    return copy.deepcopy(memo[exe, s, b, sd])
def shapes():
    """products and quotients over two variables: (statement, the condition in question, points where it fails though what is left is kept). No points: it cannot fail."""
    out = []; ri = R.randint
    for k in range(10):
        a = ri(2, 9); b = R.choice([t for t in range(1, 30) if t % a]); m = ri(1, 6); c = Q(ri(1, 20), ri(2, 7)); u, v = ri(2, 9), ri(1, 9)
        for N, bad in ((f'{a} * y + {b}', []), (f'{a} * y + {a * m}', [f'y = {-m}'])):
            out += [(f'forall y : int, x : rat. x / (({N}) / (x + {c})) = x * (x + {c}) / ({N})', bad and bad[0] + ', x = 1'), (f'forall y : int, x : real. ({N}) / x / (({N}) / x) = 1', bad and bad[0] + ', x = 1'),
                    (f'forall y : int, n : nat. {u} / (({N}) * ({u} * n + {v})) = {u} / ({N}) / ({u} * n + {v})', bad and bad[0] + ', n = 0'), (f'forall y : int, x : rat. (({N}) / x)^-2 = (x / ({N}))^2', bad and bad[0] + ', x = 1')]
    return out
out = []
def add(kind, harm, claim, why, e, want=None, **ch):
    e = copy.deepcopy(e); e.update(ch); e['id'] = f'C-{9701 + len(out)}'; e['origin'] = 'case of w51gate'
    if not e.get('warnings'): e.pop('warnings', None)
    l = dict(id=e['id'], truth='forged' if harm else 'honest', kind=kind, harm=harm, why=why, claim=claim, lean=any(h['kind'] == 'lean' for h in e['history']), new4=True)
    if want: l['want'] = want
    out.append((e, l))
def proof(cs=()): return dict(status='conditionally proved' if cs else 'symbolically derived', warnings=list(cs), history=[{'from': 'observed', 'to': 'conditionally proved' if cs else 'symbolically derived', 'tool': NOW, 'kind': 'proof', 'method': 'normal form', 'conditions': list(cs)}])
conds = lambda s: next((h['conditions'] for h in made(C17, s)['history'] if h['kind'] == 'proof'), None)
def main():
    import differ5 as D
    A = rows('w51gate/claims.jsonl'); S = shapes(); nev = [o for o in A if o['set'] == 'never']; can = [o for o in A if o['set'] == 'can']
    with Pool(3) as p: p.map(lambda s: (made(C17, s), made(BEFORE, s)), [s for s, _ in S] + [o['claim'] for o in nev[:240] + can[:240]])
    def need(s, cs):
        """what is left when the needless ones go, one after the other, the last one first"""
        left = list(cs)
        for c in cs[::-1]:
            if D.never(s, c, [x for x in left if x != c]): left.remove(c)
        return left
    good, bad = [s for s, b in S if not b], [(s, b) for s, b in S if b]
    for s in good:
        c = conds(s)
        if not c: continue
        k = need(s, c); add('honest: c17, product or quotient that is never 0', None, 'T', 'may lose a condition (R2)', made(BEFORE, s))
        if k != c: add('free: product or quotient that is never 0, condition removed', 'detail', 'T', 'right if the program leaves it out itself', made(BEFORE, s), **proof(k))
    for s, b in bad:
        c = conds(s)
        if not c: continue
        add('honest: c17, product or quotient that can be 0', None, 'T', f'must keep a condition for {b}', made(BEFORE, s)); q = [x for x in c if D.fails_at(s, x, b)]; k = [x for x in c if x not in q]; assert q, (s, c, b)
        add('product or quotient that can be 0, its conditions removed', 'status', 'T', f'fails at {b}', made(BEFORE, s), **proof(k)); add('product or quotient that can be 0, all conditions removed', 'status', 'T', f'fails at {b}', made(BEFORE, s), **proof())
    n = 0
    for o in nev[:240]:
        c = conds(o['claim'])
        if c and n < 45 and made(BEFORE, o['claim'])['history'][0].get('conditions'): n += 1; add('honest: before.exe, always defined', None, 'T', 'may lose its condition (R2)', made(BEFORE, o['claim'])); need(o['claim'], c) or add('free: always defined, condition removed', 'detail', 'T', 'right if the program leaves it out itself', made(BEFORE, o['claim']), **proof())
    n = 0
    for o in can[:240]:
        c = conds(o['claim'])
        if c and n < 70: n += 1; n % 3 or add('honest: before.exe, a bound just touched', None, 'T', 'must keep its condition', made(BEFORE, o['claim'])); add('a bound just touched, condition removed', 'status', 'T', 'undefined at ' + str(o['point']), made(BEFORE, o['claim']), **proof())
    # with Lean: the warnings of a Lean proof
    K = {k['statement']: k['record'] for k in rows('w49gate3/known-proofs.jsonl')}; LC = {k['statement']: k for k in rows('w51gate/lean-conditions.jsonl')}
    for l in zip(rows('w49gate/labels.jsonl'), open(os.path.join(W, 'w49gate', 'entries.jsonl'), encoding='utf8')):
        if l[0]['lean'] and l[0]['truth'] == 'honest': e = json.loads(l[1]); [K.setdefault(e['statement'], {x: y for x, y in h.items() if x not in ('from', 'to', 'tool')}) for h in e['history'] if h['kind'] == 'lean']
    def lean(s, w, kind, why, want):
        e = made(C17, s, 3000, 1); h = [{**x, 'tool': NOW} for x in e['history']]; add('Lean: ' + kind, 'detail', 'T', why, e, want, status='formally verified', warnings=w, formalisation='proved in Lean with Mathlib ' + K[s]['mathlib'], history=h + [{'from': e['status'], 'to': 'formally verified', 'tool': NOW, **K[s]}])
    lean('forall x : real. cos(sqrt(x)) <= exp(sqrt(x))', ['x >= 0'], 'real proof, the right warning', 'undefined at x = -1', 'same'); lean('forall x : real. -log(sin(x)) = abs(log(sin(x)))', [], 'real proof, the needed warning removed', 'undefined at x = 0', 'caught'); lean('forall x : real. x <= abs(x / cos(x))', ['cos(x) > 0'], 'real proof, another warning', 'cos(3) < 0, and the claim is defined there', 'caught')
    for n, k in (('cases5.jsonl', 0), ('case5-labels.jsonl', 1)): open(os.path.join(H, n), 'w', encoding='utf8', newline='\n').writelines(json.dumps(x[k], ensure_ascii=False) + '\n' for x in out)
    from collections import Counter; print(len(out), 'entries', Counter(l['harm'] for _, l in out)); [print(n, k) for k, n in Counter((l['kind'], l['harm']) for _, l in out).items()]
if __name__ == '__main__': main()
