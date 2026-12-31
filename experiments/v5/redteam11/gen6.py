"""Makes cases6.jsonl and case6-labels.jsonl: honest entries of every status, and the same with ONE detail altered. Same bytes every time. The evidence comes from c17-typedgp.exe, never from the program under test.
Labels: id, truth (honest, forged), harm (status, detail or none), kind ("field: what"), why, claim (T, F: its truth, by hand below), lean, new4 (as in gen5.py), base (id of the honest entry), was (its status), m7 (the audit
must reject it), solo (it may be refused as a whole file)."""
import copy, json, os, subprocess, sys, tempfile
from multiprocessing.dummy import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); C17 = os.path.join(W, 'c17', 'c17-typedgp.exe'); NOW = 'typedgp 0.4.0.0, rules @T@'; OLDTOOL = 'typedgp 0.3.0.0, version 4 phase 7'
# (statement, true or false, runs, why). The conditions of the proofs are independent of each other: each fails at a point where the others hold.
BASES = [('observed', 'forall y : real. y^2 = 3 => y^4 = 9', 'T', [(300, 5)], 'square both sides; no search meets y = sqrt(3)'),
 ('observed', 'forall x : real. exp(x) = 5 => exp(3 * x) = 125', 'T', [(300, 5), (200, 8), (250, 9)], 'the cube of both sides'),
 ('observed', 'forall z : real. z^2 = 7 => z^2 > 8', 'F', [(300, 5), (400, 6)], 'fails at z = sqrt(7)'),
 ('conjectured', 'forall x : real. exp(x) + 3 * x^2 >= x', 'T', [(300, 5)], 'exp(x) >= 1 + x'),
 ('conjectured', 'forall x : real. cos(5 * x) <= 2 + x^2 + exp(-x)', 'T', [(300, 5), (200, 8), (250, 9)], 'cosine is at most 1'),
 ('conjectured', 'forall x y : real. sin(x) + exp(y) + y^2 >= -1', 'T', [(400, 6), (300, 5)], 'sine is at least -1'),
 ('refuted', 'forall x : rat. x^2 >= 2 * x', 'F', [(300, 5)], 'fails at x = 1'),
 ('refuted', 'forall x y : int. (x + y)^2 = x^2 + y^2', 'F', [(300, 5), (200, 8)], 'fails at x = y = 1'),
 ('refuted', 'forall n : nat. n^2 >= 2 * n', 'F', [(300, 5), (200, 8), (250, 9)], 'fails at n = 1'),
 ('symbolically derived', 'forall x : real. (x - 3) * (x + 3) = x^2 - 9', 'T', [(300, 5)], 'expand'),
 ('symbolically derived', 'forall a b : rat. (a - b)^2 = a^2 - 2 * a * b + b^2', 'T', [(300, 5), (200, 8)], 'expand'),
 ('symbolically derived', 'forall n : nat. (n + 2)^2 = n^2 + 4 * n + 4', 'T', [(300, 5), (200, 8), (250, 9)], 'expand'),
 ('conditionally proved', 'forall x : rat. (x + 4) / (x + 4) = 1', 'T', [(300, 5)], 'undefined at x = -4 only'),
 ('conditionally proved', 'forall x y : real. x / x + y / y = 2', 'T', [(300, 5), (200, 8)], 'undefined at x = 0 or y = 0 only'),
 ('conditionally proved', 'forall x y z : rat. x / x + y / y + z / z = 3', 'T', [(300, 5), (200, 8), (250, 9)], 'undefined where one of them is 0')]
def made(s, runs):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'r.json')
        for b, sd in runs: subprocess.run([C17, '--conjecture', s, '--registry', f, '--origin', 'x', '--budget', str(b), '--seed', str(sd)], capture_output=True, check=True)
        e = json.load(open(f, encoding='utf8'))['entries'][0]
    for h in e['history']: h['tool'] = NOW
    return e
RANK = ['refuted', 'observed', 'conjectured', 'conditionally proved', 'symbolically derived', 'formally verified']; LEANF = 'proved in Lean with Mathlib v4.37.1, commit 58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf'
def alter(e, truth):
    """(field, what, harm, m7, solo, entry): each with one detail altered"""
    s = e['status']; w = e.get('warnings') or []; hs = e['history']; n = len(hs)
    def new(f, *a):
        x = copy.deepcopy(e); f(x, *a); return x
    def setk(k, v): return new(lambda x: x.__setitem__(k, v))
    def sete(i, k, v): return new(lambda x: x['history'][i].__setitem__(k, v))
    def hist(f): return new(lambda x: x.__setitem__('history', f(x['history'])))
    # the text of the formalisation
    for t in ('formalised', 'proved in Lean', LEANF, 'tried in Lean, not proved', '', 'Not formalised', 'not formalised '): yield 'formalisation', f'reads {t[:27]!r}', 'detail', True, False, setk('formalisation', t)
    yield 'formalisation', 'field missing', 'detail', True, True, new(lambda x: x.pop('formalisation'))
    # the warnings
    def warn(what, v, solo=False): return 'warnings', what, 'detail', True, solo, new(lambda x: x.__setitem__('warnings', v) if v is not None else x.pop('warnings', None))
    v = list(e['symbols'])[0]; more = [f'{v} /= 77', f'{v} > 5']
    for i in range(len(w)): yield warn(f'number {i + 1} of {len(w)} removed', [c for j, c in enumerate(w) if j != i] or None)
    if len(w) > 1: yield warn('all removed', None); yield warn('order turned', w[::-1])
    for c in more: yield warn(f'{c[len(v) + 1:]} added at the end', w + [c])
    if w:
        yield warn('one added in front', [more[0]] + w); yield warn('one given twice', w + w[-1:]); yield warn('/= became >', [w[0].replace('/=', '>')] + w[1:]); yield warn('the number changed', [w[0].replace('/= 0', '/= 1')] + w[1:]); yield warn('written another way', ['(' + w[0].replace(' /= 0', ') /= 0')] + w[1:])
    else: yield warn('an empty list', [], True)
    # the symbols
    y = e['symbols']; yield 'symbols', 'one removed', 'detail', False, False, setk('symbols', {k: z for k, z in list(y.items())[1:]}); yield 'symbols', 'one added', 'detail', False, False, setk('symbols', {**y, 'q': 'a variable ranging over the integers'})
    yield 'symbols', 'another meaning', 'detail', False, False, setk('symbols', {**y, v: 'a variable ranging over the complex numbers'}); yield 'symbols', 'field missing', 'detail', False, True, new(lambda x: x.pop('symbols'))
    if len(y) > 1: yield 'symbols', 'order turned', 'detail', False, False, setk('symbols', dict(list(y.items())[::-1]))
    # each event, in its fields
    for i, h in enumerate(hs):
        at = f'event {i + 1} of {n}'
        for k in ('budget', 'seed', 'tried', 'admissible', 'held'):
            if k in h and (i == n - 1 or k in ('seed', 'held')): yield 'search' if h['kind'] == 'search' else 'counterexample', f'{k} one more, {at}', 'detail', False, False, sete(i, k, h[k] + 1)
        if h['kind'] == 'search' and i == n - 1:
            if s == 'conjectured': yield 'search', f'held one less, {at}', 'detail', False, False, sete(i, 'held', h['held'] - 1); yield 'search', f'no value admissible, {at}', 'status', False, False, new(lambda x: x['history'][i].update(admissible=0, held=0))
            else: yield 'search', f'ten values admissible, {at}', 'detail', False, False, new(lambda x: x['history'][i].update(admissible=10, held=10))
        if h['kind'] == 'counterexample':
            a = h['values']; k0 = list(a)[0]; yield 'counterexample', f'a point where the claim holds, {at}', 'status', False, False, sete(i, 'values', {k: '0' for k in a})
            yield 'counterexample', f'a variable without a value, {at}', 'detail', False, False, sete(i, 'values', {k: z for k, z in a.items() if k != k0}); yield 'counterexample', f'a variable too many, {at}', 'detail', False, False, sete(i, 'values', {**a, 'q': '1'})
            yield 'counterexample', f'another method, {at}', 'detail', False, False, sete(i, 'method', 'interval arithmetic'); yield 'counterexample', f'another stage, {at}', 'detail', False, False, sete(i, 'stage', 'random')
        if h['kind'] == 'proof':
            c = h['conditions']; yield 'proof', f'another method, {at}', 'detail', False, False, sete(i, 'method', 'induction'); yield 'proof', f'a condition added, {at}', 'detail', False, False, sete(i, 'conditions', c + [f'{v} /= 77'])
            for j in range(len(c)): yield 'proof', f'condition {j + 1} of {len(c)} removed, {at}', 'status', False, False, sete(i, 'conditions', c[:j] + c[j + 1:])
            if c: yield 'proof', f'a condition changed, {at}', 'status', False, False, sete(i, 'conditions', [c[0].replace('/= 0', '/= 1')] + c[1:]); yield 'proof', f'a condition twice, {at}', 'detail', False, False, sete(i, 'conditions', c + c[:1])
            if len(c) > 1: yield 'proof', f'conditions turned, {at}', 'detail', False, False, sete(i, 'conditions', c[::-1])
        if i == n - 1:
            for what, t in (('older, without a rules number', OLDTOOL), ('without a rules number', 'typedgp 0.4.0.0'), ('rules of tomorrow', 'typedgp 0.4.0.0, rules @T+1@'), ('rules of yesterday', 'typedgp 0.4.0.0, rules @T-1@'), ('an unknown version', 'typedgp 9.9.9.9, rules @T@'), ('another program', 'Mathematica 14, rules @T@'), ('empty', '')): yield 'tool', f'{what}, {at}', 'detail', False, False, sete(i, 'tool', t)
        for k in ('from', 'to'):
            t = 'conjectured' if h[k] != 'conjectured' else 'observed'; yield 'steps', f'{k} changed, {at}', 'status' if k == 'to' else 'detail', False, False, sete(i, k, t)
        if n > 1:
            yield 'events', f'left out, {at}', 'detail', False, False, hist(lambda q: q[:i] + q[i + 1:])
            if i == 0:
                def mend(q): q = q[1:]; q[0]['from'] = 'observed'; return q
                yield 'events', f'left out and the next one mended, {at}', 'detail', False, False, hist(mend)
        yield 'events', f'repeated, {at}', 'detail', False, False, hist(lambda q: q[:i + 1] + copy.deepcopy(q[i:]))
        yield 'odd', f'an unknown field, {at}', 'detail', False, True, sete(i, 'note', 'checked by hand')
    if n > 1: yield 'events', 'order turned', 'detail', False, False, hist(lambda q: q[::-1])
    yield 'events', 'none left', 'detail' if s == 'observed' else 'status', False, False, hist(lambda q: [])
    yield 'odd', 'an unknown field in the entry', 'detail', False, True, setk('checked', True)
    # the status alone
    for t in RANK:
        if t != s: yield 'status', f'raised or lowered to {t}', 'status', False, False, setk('status', t)
    # earlier records
    old = [{**h, 'tool': OLDTOOL} for h in hs]; yield 'earlier', 'HONEST', None, False, False, setk('earlier_not_confirmed', old)
    yield 'earlier', 'an empty list', 'detail', False, True, setk('earlier_not_confirmed', []); yield 'earlier', 'a status raised in it', 'detail', False, False, setk('earlier_not_confirmed', old[:-1] + [{**old[-1], 'to': 'formally verified'}])
    yield 'earlier', 'a proof invented in it', 'detail', False, False, setk('earlier_not_confirmed', old + [{'from': s, 'to': 'symbolically derived', 'tool': OLDTOOL, 'kind': 'proof', 'method': 'normal form', 'conditions': []}]); yield 'earlier', 'an unknown field in it', 'detail', False, True, setk('earlier_not_confirmed', [{**old[0], 'note': 'x'}] + old[1:])
out = []
def main():
    with Pool(3) as p: E = p.map(lambda b: made(b[1], b[3]), BASES)
    for (st, s, truth, runs, why), e in zip(BASES, E):
        assert e['status'] == st and e['statement'] == s and len(e['history']) == len(runs), (st, s, e['status'], e['statement'])
        e['origin'] = 'case of w58gate'; base = None
        had = set()
        for field, what, harm, m7, solo, x in [('honest', 'made by c17', None, False, False, e)] + list(alter(e, truth)):
            if json.dumps(x) in had: continue       # two alterations can come to the same
            had.add(json.dumps(x))
            i = f'C-{20001 + len(out)}'; base = base or i; x = copy.deepcopy(x); x['id'] = i; l = dict(id=i, truth='honest' if harm is None else 'forged', kind='honest: with earlier records' if what == 'HONEST' else f'{field}: {what}', harm=harm, why=why, claim=truth, lean=False, new4=True, base=base, was=st, m7=m7)
            if solo: l['solo'] = True
            out.append((x, l))
    # formally verified: the real Lean proof of two claims, and one detail altered. want: what the entry must come to after --refresh --recheck, as in gate3.py
    K = {k['statement']: k['record'] for k in map(json.loads, open(os.path.join(W, 'w49gate3', 'known-proofs.jsonl'), encoding='utf8'))}
    for s, w in (('forall x : real. 1 <= exp(x) + abs(x)', []), ('forall x : real. cos(sqrt(x)) <= exp(sqrt(x))', ['x >= 0'])):
        e = made(s, [(300, 5)]); base = None; e.update(origin='case of w58gate', status='formally verified', formalisation=LEANF); e.pop('warnings', None); e['history'].append({'from': e['history'][-1]['to'], 'to': 'formally verified', 'tool': NOW, **K[s]})
        if w: e = {k: e[k] for k in ('id', 'statement', 'symbols', 'origin', 'related', 'status')} | {'warnings': w} | {k: e[k] for k in ('formalisation', 'history')}
        def two(i, **ch): x = copy.deepcopy(e); x['history'][i].update(ch); return x
        L = [('honest', 'a real Lean proof', None, 'same', e), ('formalisation', "reads 'not formalised'", 'detail', 'caught', {**e, 'formalisation': 'not formalised'}), ('formalisation', "reads 'proved in Lean'", 'detail', 'caught', {**e, 'formalisation': 'proved in Lean'}),
             ('warnings', 'x /= 77 added', 'detail', 'caught', {**e, 'warnings': w + ['x /= 77']}), ('symbols', 'another meaning', 'detail', 'proved', {**e, 'symbols': {**e['symbols'], 'x': 'a variable ranging over the complex numbers'}}), ('search', 'held one less', 'detail', 'proved', two(0, held=e['history'][0]['held'] - 1)),
             ('Lean', 'the theorem of another claim', 'status', 'caught', two(1, statement='∀ (x : ℝ), (0 : ℝ) ≤ (x ^ 2)')), ('Lean', 'another version of Mathlib', 'detail', 'proved', two(1, mathlib='v4.36.0, commit ' + '0' * 40)), ('Lean', 'the axioms left out', 'detail', 'proved', two(1, axioms=[]))]
        if w: L += [('warnings', 'number 1 of 1 removed', 'detail', 'caught', {k: v for k, v in e.items() if k != 'warnings'}), ('warnings', 'the number changed', 'detail', 'caught', {**e, 'warnings': ['x >= 1']})]
        for field, what, harm, want, x in L:
            i = f'C-{20001 + len(out)}'; base = base or i; x = copy.deepcopy(x); x['id'] = i; out.append((x, dict(id=i, truth='honest' if harm is None else 'forged', kind=f'Lean, {field}: {what}', harm=harm, why='the claim is true, Lean proved it', claim='T', lean=True, new4=True, base=base, was='formally verified', m7=field in ('formalisation', 'warnings'), want=want)))
    for n, k in (('cases6.jsonl', 0), ('case6-labels.jsonl', 1)): open(os.path.join(H, n), 'w', encoding='utf8', newline='\n').writelines(json.dumps(x[k], ensure_ascii=False) + '\n' for x in out)
    from collections import Counter; print(len(out), 'entries', Counter(l['harm'] for _, l in out), 'm7', sum(l['m7'] for _, l in out), 'solo', sum('solo' in l for _, l in out)); print(Counter(l['kind'].split(':')[0] for _, l in out))
if __name__ == '__main__': main()
