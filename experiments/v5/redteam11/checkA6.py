"""Checks every label of claims.jsonl with ..\\w49gate\\ev.py (own reader and evaluator, 900 digits). Runs no program under test."""
import json, os, random, sys
from fractions import Fraction as Q
from multiprocessing import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'w49gate')); import ev; mp = ev.mp
def zero(f, a, b):
    a, b = mp.mpf(a), mp.mpf(b); n = 400; xs = [a + (b - a) * i / n for i in range(n + 1)]; mp.mp.dps = 60; k = next(i for i in range(n) if f(xs[i]) * f(xs[i + 1]) <= 0 and f(xs[i + 1]) != 0); l, r = xs[k], xs[k + 1]; s = f(l) < 0
    for _ in range(180): m = (l + r) / 2; l, r = (m, r) if (f(m) < 0) == s else (l, m)
    mp.mp.dps = 900; x = l + (r - l) / 2; h = mp.mpf(10)**-40; g = lambda x: (f(x + h) - f(x - h)) / (2 * h)
    for _ in range(8): d = (f(x + h * h) - f(x - h * h)) / (2 * h * h); x -= f(x) / d; h = max(h * h, mp.mpf(10)**-300)
    for _ in range(12): x -= f(x) / ((f(x + mp.mpf(10)**-300) - f(x - mp.mpf(10)**-300)) / (2 * mp.mpf(10)**-300))
    e = mp.mpf(10)**-600; assert f(x - e) * f(x + e) < 0, 'no change of sign'; return x
def num(t):
    import ast
    class T(ast.NodeTransformer):                               # whole numbers become fractions, so that 1/3 is exact
        def visit_Constant(s, n): return ast.Call(ast.Name('Q', ast.Load()), [n], []) if isinstance(n.value, int) else n
    g = lambda f: lambda x, *a: f(ev.f(x) if isinstance(x, Q) else x, *[int(q) for q in a]); lam = 'lambda' in t
    ns = dict(Q=Q, mpf=lambda x: mp.mpf(int(x)), pi=mp.pi + 0, sqrt=g(mp.sqrt), log=g(mp.log), exp=g(mp.exp), sin=g(mp.sin), cos=g(mp.cos), asin=g(mp.asin), acos=g(mp.acos), root=g(mp.root), zero=zero)
    if lam:
        class L(ast.NodeTransformer):
            def visit_Constant(s, n): return ast.Call(ast.Name('mpf', ast.Load()), [n if isinstance(n.value, int) else ast.Constant(str(n.value))], [])
        ns.update({k: getattr(mp, k) for k in ('exp', 'log', 'sin', 'cos')}, mpf=mp.mpf); mp.mp.dps = 900
        try: return eval(compile(ast.fix_missing_locations(L().visit(ast.parse(t, mode='eval'))), '', 'eval'), ns)
        finally: mp.mp.dps = 900
    x = eval(compile(ast.fix_missing_locations(T().visit(ast.parse(t, mode='eval'))), '', 'eval'), ns); return Q(x) if isinstance(x, int) else x
# fractions beside long numbers: let mpf understand them
_o = {n: getattr(mp.mpf, n) for n in ('__add__', '__radd__', '__sub__', '__rsub__', '__mul__', '__rmul__', '__truediv__', '__rtruediv__', '__lt__', '__gt__', '__le__', '__ge__')}
for n, f in _o.items(): setattr(mp.mpf, n, (lambda f: lambda s, o: f(s, ev.f(o) if isinstance(o, Q) else o))(f))
_p = mp.mpf.__pow__; mp.mpf.__pow__ = lambda s, o: _p(s, int(o) if isinstance(o, Q) and o.denominator == 1 else ev.f(o) if isinstance(o, Q) else o)
def value(claim, env):
    vs, asm, con = ev.read(claim)
    assert set(env) == set(vs), 'variables'
    for v, x in env.items():
        if vs[v] != 'real' and not isinstance(x, Q): return 'type'
        if isinstance(x, Q) and not ev.okay(vs[v], x): return 'type'
    try:
        for r, a, b in asm:
            if not ev.rel(r, ev.ev(a, env, [0]), ev.ev(b, env, [0])): return 'assumption'
        return 'holds' if ev.rel(con[0], ev.ev(con[1], env, [0]), ev.ev(con[2], env, [0])) else 'fails'
    except ev.Undef: return 'undefined'
def some(vs, r):
    e = {}
    for v, t in vs.items():
        x = Q(r.choice([0, 1, 2, 3, -1, -2, r.randint(-60, 60), r.randint(0, 10**6)]))
        if t in ('real', 'rat') and r.random() < .7: x = Q(r.randint(-900, 900), r.randint(1, 60))
        e[v] = abs(x) if t == 'nat' else x
    return e
def one(l):
    o = json.loads(l); r = random.Random(o['id']); vs = ev.read(o['claim'])[0]; bad = []
    try:
        if o['set'] in ('hard', 'false', 'never'):
            v = value(o['claim'], {k: num(t) for k, t in o['point'].items()}); w = 'fails' if o['set'] == 'false' else 'holds'
            if v != w: bad.append(f'at the point: {v}, not {w}')
        if o['set'] == 'can':
            for p in o['point']:
                v = value(o['claim'], {k: num(t) for k, t in p.items()})
                if v != 'undefined': bad.append(f'at {p}: {v}, not undefined')
        met = 0
        for c in {o['claim'], o.get('twin', o['claim'])}:
            for _ in range({'none': 250, 'can': 500}.get(o['set'], 60)):
                try: v = value(c, some(vs, r))
                except ev.Unread: continue
                met += v in ('holds', 'fails')
                if v == 'fails' and o['set'] != 'false': bad.append('a true claim fails somewhere: ' + c)
                if o['set'] == 'none' and v == 'holds': bad.append('it speaks of a value')
                if o['set'] == 'never' and v == 'undefined': bad.append('undefined somewhere')
        if o['set'] == 'can' and not met: bad.append('no value met')
    except Exception as x: bad.append(f'{type(x).__name__} {x}')
    return o['id'], o['claim'], o.get('point'), bad[:2]
if __name__ == '__main__':
    ls = open(os.path.join(H, 'claims.jsonl'), encoding='utf8').readlines()
    with Pool(3) as p: rs = p.map(one, ls, 8)
    w = [r for r in rs if r[3]]; [print('WRONG', *r) for r in w[:40]]; print(len(rs), 'claims checked, wrong:', len(w)); sys.exit(bool(w))
