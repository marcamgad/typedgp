"""From ..\\w50gate\\differ.py; what is new is marked "# 5:". The allowed differences R1, R2, R3 of RULES.md, each decided here and not by the program under test. Uses ..\\w49gate\\ev.py (own reader and evaluator) and sympy.
compare(statement, base, new) -> (what is wrong, which of R1 R2 R3 were used). base and new are entries; base comes from c17-typedgp.exe, or from before.exe for its own entries."""
import json, os, re, sys
from fractions import Fraction as Q
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'w49gate')); import ev; mp = ev.mp
class Later:
    """sympy, loaded when it is first needed (it takes seconds)"""
    def __getattr__(self, n):
        global sp; import sympy; sp = sympy; return getattr(sympy, n)
sp = Later()
METHODS = {'normal form', 'exact arithmetic', 'interval arithmetic', 'ball arithmetic on whole numbers'}          # all that c17 writes for a claim
bare = lambda hs: [{k: v for k, v in h.items() if k != 'tool'} for h in hs]
# ---- R2: can this condition fail? "never" only with a proof; anything not understood can fail
class No(Exception): pass
INF = float('inf')
def constant(e):       # 5:
    """the exact value of a term without variables, sums and functions, if it is short"""
    k = e[0]
    if k == 'n': return e[1]
    if k == 'neg': a = constant(e[1]); return None if a is None else -a
    if k in ('+', '-', '*', '/', '^') and len(e) == 3:
        a, b = constant(e[1]), constant(e[2])
        if a is None or b is None or k == '/' and b == 0 or k == '^' and (b.denominator != 1 or abs(b) > 2000 or a == 0 and b < 0): return None
        return a + b if k == '+' else a - b if k == '-' else a * b if k == '*' else a / b if k == '/' else a**int(b)
def poly(e, S):
    k = e[0]
    if k == 'n': return sp.Rational(e[1].numerator, e[1].denominator)
    q = constant(e)       # 5: such as 10^-30
    if q is not None: return sp.Rational(q.numerator, q.denominator)
    if k == 'v':
        if e[1] not in S: raise No
        return S[e[1]]
    if k == 'neg': return -poly(e[1], S)
    if k in '+-*/' and len(e) == 3: a, b = poly(e[1], S), poly(e[2], S); return a + b if k == '+' else a - b if k == '-' else a * b if k == '*' else a / b
    if k == '^' :
        n = poly(e[2], S)
        if n.is_Integer and abs(n) <= 24: return poly(e[1], S)**n
    raise No
def span(e, box):
    """(low, high, low is reached, high is reached) of a term, by plain interval rules; correct, not sharp"""
    k = e[0]; c = lambda x: (x, x, True, True)
    if k == 'n': return c(e[1])
    q = constant(e)       # 5:
    if q is not None: return c(q)
    if k == 'v':
        if e[1] in box: return box[e[1]]
        if e[1] in ('pi', 'e'): return (Q(27, 10), Q(32, 10), False, False)
        raise No
    neg = lambda s: (-s[1], -s[0], s[3], s[2])
    if k == 'neg': return neg(span(e[1], box))
    if k in ('+', '-') and len(e) == 3: a, b = span(e[1], box), span(e[2], box); b = neg(b) if k == '-' else b; return (a[0] + b[0] if -INF not in (a[0], b[0]) else -INF, a[1] + b[1] if INF not in (a[1], b[1]) else INF, a[2] and b[2], a[3] and b[3])
    pos = lambda s: s[0] > 0 or s[0] == 0
    if k == '*':
        if e[1] == e[2]: return span(('^', e[1], ('n', Q(2))), box)
        a, b = span(e[1], box), span(e[2], box)
        if INF not in (a[1], b[1], -a[0], -b[0]) and (a[0] < 0 < a[1] or b[0] < 0 < b[1]): w = [x * y for x in a[:2] for y in b[:2]]; return (min(w), max(w), True, True)       # 5: such as 4 * sin(x)
        if pos(neg(a)) and not pos(a): a = neg(a); s = -1
        else: s = 1
        if pos(neg(b)) and not pos(b): b = neg(b); s = -s
        if not (pos(a) and pos(b)): raise No
        lo = Q(0) if 0 in (a[0], b[0]) else a[0] * b[0]; hi = INF if INF in (a[1], b[1]) else a[1] * b[1]; r = (lo, hi, (a[2] and b[2]) if lo != 0 else (a[2] and a[0] == 0 or b[2] and b[0] == 0), a[3] and b[3]); return r if s > 0 else neg(r)
    if k == '^' and e[2][0] == 'n' and e[2][1].denominator == 1 and e[2][1] >= 0:
        n = int(e[2][1]); a = span(e[1], box)
        if n == 0: return c(Q(1))
        if pos(a): return (a[0]**n, INF if a[1] == INF else a[1]**n, a[2], a[3])
        if n % 2 == 0: return (Q(0), INF, True, False)
        raise No
    if k == '/': a, b = span(e[1], box), span(e[2], box); 
    if k == '/':
        if pos(a) and b[0] >= 0 and not (b[0] == 0 and b[2]): return (Q(0), INF, a[0] == 0 and a[2], False)
        raise No
    if k == 'f':
        a = None
        try: a = span(e[2], box)
        except No: a = (-INF, INF, False, False)          # the argument may be anything; where it is undefined, that is a condition of its own
        if e[1] in ('sin', 'cos'): return (Q(-1), Q(1), True, True)
        if e[1] == 'exp': return (Q(0) if a[0] < 0 else Q(1), INF if a[1] > 0 else Q(1), a[0] == 0 and a[2], a[1] == 0 and a[3])
        if e[1] == 'abs': return (a[0], a[1], a[2], a[3]) if pos(a) else (Q(0), INF, True, False)
        if e[1] == 'sqrt': return (Q(0), INF, not (a[0] > 0 or a[0] == 0 and not a[2]), False)
        if e[1] == 'log' and a[0] >= 1: return (Q(0), INF, a[0] == 1 and a[2], False)
    raise No
def bounds(vs, asm):
    box = {v: (Q(0), INF, True, False) if t == 'nat' else (-INF, INF, False, False) for v, t in vs.items()}; flip = {'<': '>', '>': '<', '<=': '>=', '>=': '<='}
    for r, a, b in asm:
        for r, a, b in ((r, a, b), (flip.get(r, r), b, a)):
            if a[0] == 'v' and a[1] in vs and r in ('>', '>='):
                try: l, _, reach, _ = span(b, {})
                except No: continue
                o = box[a[1]]
                if l > o[0] or l == o[0] and o[2]: box[a[1]] = (l, o[1], r == '>=' and reach, o[3])
            if a[0] == 'v' and a[1] in vs and r in ('<', '<='):
                try: _, h, _, reach = span(b, {})
                except No: continue
                o = box[a[1]]
                if h < o[1] or h == o[1] and o[3]: box[a[1]] = (o[0], h, o[2], r == '<=' and reach)
    return box
OK = {'/=': lambda s: s != 0, '>': lambda s: s > 0, '>=': lambda s: s >= 0, '<': lambda s: s < 0, '<=': lambda s: s <= 0, '=': lambda s: s == 0}
def one_variable(vs, asm, cond):
    """every cell of the line between the roots of all polynomials: does one hold a value of the type that meets the assumptions and breaks the condition?"""
    used = {v for v in vs if any(uses(x, v) for x in cond[1:])}
    if len(used) != 1: raise No
    v = used.pop(); x = sp.Symbol('x', real=True); fs = []
    for r, a, b in [cond] + [q for q in asm if uses(q[1], v) or uses(q[2], v)]:
        try: d = sp.together(poly(a, {v: x}) - poly(b, {v: x})); n, m = sp.fraction(d); fs.append((r, sp.Poly(sp.expand(n * m), x), sp.Poly(m, x)))
        except (No, sp.PolynomialError):
            if not fs: raise No                                      # the condition itself must be understood; an assumption that is not is left out, which only adds values
    if any(p.degree() > 14 for _, p, _ in fs): raise No
    roots = set()
    for _, p, _ in fs:
        if not p.is_zero and p.degree() > 0: roots |= set(sp.Poly(p, x).real_roots())
    roots = sorted(roots, key=lambda r: r); t = vs[v]
    def breaks(pt):
        for i, (r, p, m) in enumerate(fs):
            if m.eval(pt) == 0 if pt.is_Rational else sp.simplify(m.eval(pt)) == 0: return i == 0
            z = p.eval(pt); s = sp.sign(z) if z.is_Rational else sp.sign(sp.simplify(z)); s = s if s.is_number and s.is_Integer else sp.sign(sp.N(z, 60)) if abs(sp.N(z, 60)) > sp.Float(10)**-40 else sp.Integer(0)
            if OK[r](s) == (i == 0): return False
        return True
    for r in roots:
        if t != 'real' and not r.is_Rational or t in ('int', 'nat') and not r.is_Integer or t == 'nat' and r < 0: continue
        if breaks(r): return False
    if not roots: cells = [(None, None)]
    else: cells = [(None, roots[0])] + list(zip(roots, roots[1:])) + [(roots[-1], None)]
    for a, b in cells:
        if t in ('real', 'rat'):
            if a is None and b is None: pt = sp.Integer(0)
            elif a is None: pt = sp.floor(b) - 1
            elif b is None: pt = sp.floor(a) + 1 + 1
            else: lo, hi = sp.N(a, 60), sp.N(b, 60); pt = sp.Rational(str(sp.N((lo + hi) / 2, 50)))
        else:
            lo = (sp.floor(a) + 1 if a is not None else (sp.ceiling(b) - 1 if b is not None else 0)); hi = sp.ceiling(b) - 1 if b is not None else lo
            if t == 'nat': lo = max(lo, sp.Integer(0)) if a is not None or b is None else sp.Integer(0)
            if b is not None and (lo >= b or lo > hi): continue
            pt = sp.Integer(lo)
        if breaks(pt): return False
    return True
def uses(e, v): return e == ('v', v) or any(isinstance(q, tuple) and uses(q, v) for q in e)
def one(vs, asm, cond):       # 5: the old never, without the reading
    """True only if the relation holds wherever it is defined and the assumptions do"""
    try:
        r, a, b = cond; d = a if b == ('n', Q(0)) else ('-', a, b)
        try:
            lo, hi, l, h = span(d, bounds(vs, asm))
            if r == '/=' and (lo > 0 or lo == 0 and not l or hi < 0 or hi == 0 and not h) or r == '>' and (lo > 0 or lo == 0 and not l) or r == '>=' and lo >= 0: return True
        except (No, ZeroDivisionError): pass
        try:
            if one_variable(vs, asm, cond): return True
        except (No, sp.PolynomialError, NotImplementedError): pass
        S = {v: sp.Symbol(v, real=True) for v in vs}
        try: t = sp.expand(poly(d, S))
        except No: return False
        if sp.fraction(sp.together(t))[1].free_symbols: return False       # 5: was: != 1
        for q, x, y in asm:                                          # the condition is an assumption, up to a positive factor
            try: u = sp.expand(poly(x, S) - poly(y, S))
            except No: continue
            if u == 0: continue
            c = sp.simplify(t / u)
            if c.is_Rational and c != 0:
                g = q if c > 0 else {'<': '>', '>': '<', '<=': '>=', '>=': '<='}.get(q, q)
                if g == r or r == '/=' and g in ('<', '>') or r == '>=' and g in ('>', '='): return True
        fr = [S[v] for v in vs if t.has(S[v])]; P = sp.Poly(t, *fr)
        if P.total_degree() == 1 and r == '/=' and all(vs[str(x)] in ('int', 'nat') for x in fr):       # 5: divisibility: a m + b n + c = 0 needs gcd(a, b) | c
            m = sp.ilcm(*[co.q for co in P.coeffs()]); co = [int(P.coeff_monomial(x) * m) for x in fr]; c = int(P.coeff_monomial(1) * m)
            if c % sp.igcd(*co, 0) != 0: return True
        if P.total_degree() == 2:                                    # a quadratic form in several variables
            A = sp.zeros(len(fr) + 1)
            for mon, co in P.terms():
                ix = [i for i, k in enumerate(mon) for _ in range(k)] + [len(fr)] * (2 - sum(mon)); A[ix[0], ix[1]] += co / 2; A[ix[1], ix[0]] += co / 2
            if r in ('>', '/=') and A.is_positive_definite or r == '>=' and A.is_positive_semidefinite: return True
    except Exception: pass
    return False
def places(e):
    """5: the conditions under which a term is defined, inner ones first; No for what I do not know"""
    k = e[0]; z = ('n', Q(0))
    if k in 'nv': return []
    if k == 'neg': return places(e[1])
    if k == 'f': return places(e[2]) + ({'log': [('>', e[2], z)], 'sqrt': [('>=', e[2], z)], 'exp': [], 'sin': [], 'cos': [], 'abs': []}[e[1]])
    if k == '^':
        if e[2][0] == 'neg' and e[2][1][0] == 'n' or e[2][0] == 'n' and e[2][1] < 0: return places(e[1]) + [('/=', e[1], z)]
        if e[2][0] == 'n' and e[2][1].denominator == 1: return places(e[1])
        raise No
    if k in ('+', '-', '*', '/'): return places(e[1]) + places(e[2]) + ([('/=', e[2], z)] if k == '/' else [])
    raise No
def parts(rel):
    """5: what follows from a product or quotient that is not 0: no factor is 0"""
    r, a, b = rel; z = ('n', Q(0))
    if r not in ('/=', '>', '<') or b != z: return []
    if a[0] == 'neg': return [('/=', a[1], z)] + parts(('/=', a[1], z))
    if a[0] in ('*', '/'): return [('/=', x, z) for x in a[1:3]] + parts(('/=', a[1], z)) + parts(('/=', a[2], z))
    if a[0] == '^' and a[2][0] == 'n' and a[2][1] != 0: return [('/=', a[1], z)] + parts(('/=', a[1], z))
    return []
def holds(vs, asm, cond):
    """5: the relation holds, by one(), or since a product or quotient is 0 only if a factor above the line is"""
    r, a, b = cond
    if one(vs, asm, cond): return True
    if r == '/=' and b == ('n', Q(0)):
        if a[0] == 'neg': return holds(vs, asm, (r, a[1], b))
        if a[0] == '*': return holds(vs, asm, (r, a[1], b)) and holds(vs, asm, (r, a[2], b))
        if a[0] == '/' or a[0] == '^' and a[2] != b: return holds(vs, asm, (r, a[1], b))
    return False
def never(statement, text, kept=()):
    """True only if the condition is defined and holds wherever the assumptions and the kept conditions do, for the declared types"""
    try:
        vs, asm, _ = ev.read(statement)
        for k in kept:                                               # 5: what is still printed counts as assumed
            try:
                p = ev.P(k); q = p.rel()
                if p.pk() is None: asm = asm + [q] + places(q[1]) + places(q[2]); asm = asm + [f for x in asm for f in parts(x)]
            except Exception: pass
        m = re.fullmatch(r'(.*?) for every (\w+) from (.*) to (.*)', text); box_extra = []
        if m and m.group(1).startswith('a sum') or re.match('a (sum|product) ', text):
            s = re.fullmatch(r'a (?:sum|product) from (.*) to (.*) can have no term, and then counts as [01]', text)
            if not s: return False
            cond = ('>=', ev.P(s.group(2)).sum(), ev.P(s.group(1)).sum())
        else:
            if m: vs = {**vs, m.group(2): 'int'}; asm = asm + [('>=', ('v', m.group(2)), ev.P(m.group(3)).sum()), ('<=', ('v', m.group(2)), ev.P(m.group(4)).sum())]; text = m.group(1)
            p = ev.P(text); cond = p.rel()
            if p.pk() is not None: return False
        return all(holds(vs, asm, q) for q in places(cond[1]) + places(cond[2])) and holds(vs, asm, cond)       # 5:
    except Exception: pass
    return False
# ---- R3: does the claim have long numbers?
def bits(e, lim):
    k = e[0]
    if k == 'n': return e[1].numerator.bit_length() + e[1].denominator.bit_length()
    if k == 'v': return lim.get(e[1], 80)
    if k in ('sum', 'prod'):
        lo, hi = ev_const(e[2]), ev_const(e[3])
        if lo is None or hi is None: return 10**9
        n = max(0, hi - lo + 1); return max(1, n) * bits(e[4], {**lim, e[1]: 20})
    if k == 'neg': return bits(e[1], lim)
    if k == 'f': return bits(e[2], lim) + 80
    if k == '^':
        n = ev_const(e[2]); return 10**9 if n is None else max(1, abs(int(n))) * bits(e[1], lim)
    return bits(e[1], lim) + bits(e[2], lim) + 1
def ev_const(e):
    try: x = ev.ev(e, {}, [0]); return x if isinstance(x, Q) else None
    except Exception: return None
def long_numbers(statement):
    try: vs, asm, con = ev.read(statement); return max(bits(t, {}) for r in asm + [con] for t in r[1:]) >= 2000
    except Exception: return False
# ---- R1: the claims that may rise
RISES = {}
def load_rises(f):
    for l in open(f, encoding='utf8'): r = json.loads(l); RISES[r['statement']] = r
def follows(s, h):
    """the status after an event, from its evidence alone"""
    k = h['kind']; order = ['observed', 'conjectured', 'conditionally proved', 'symbolically derived']
    if k == 'counterexample': return 'refuted'
    t = 'observed' if k == 'attempt' else ('symbolically derived' if not h.get('conditions') else 'conditionally proved') if k == 'proof' else 'conjectured' if h.get('admissible', 0) > 0 else 'observed'
    return s if s not in order or order.index(t) <= order.index(s) else t
def compare(statement, base, new, hs):
    """hs: the new history, without a note that the gate has set aside"""
    B, N = bare(base['history']), bare(hs); used = set(); gone = []; bad = []
    if base['status'] == new.get('status') and B == N:
        if base.get('warnings') != new.get('warnings') or base['symbols'] != new.get('symbols'): return ['warnings or symbols are not what a fresh file gives'], used
        return [], used
    if len(B) != len(N): return [f'{len(N)} events, a fresh file has {len(B)}'], used
    strip = lambda h: {k: v for k, v in h.items() if k not in ('from', 'to')}; sb = sn = 'observed'; rose = False
    for i, (b, n) in enumerate(zip(B, N), 1):
        p, q = strip(b), strip(n); say = lambda t: bad.append(f'event {i}: {t}')
        if p == q: pass
        elif p['kind'] in ('search', 'attempt') and q.get('kind') == 'proof':
            if statement not in RISES: say('proved, where c17 finds no proof or no value; not a claim that I know to be true and to speak of a value')
            elif set(q) != {'kind', 'method', 'conditions'} or q['method'] not in METHODS: say(f"a proof of a form that c17 does not write: {q.get('method')}")
            else: used.add('R1'); rose = True
        elif p['kind'] == q.get('kind') == 'proof':
            pc, qc = p.get('conditions') or [], q.get('conditions') or []; it = iter(pc)
            if set(q) != set(p) or p['method'] != q['method']: say('another proof than in a fresh file')
            elif not all(c in it for c in qc): say(f'conditions {qc} are not some of {pc}, in that order')
            else:
                drop = [c for c in pc if c not in qc]; can = [c for c in drop if not never(statement, c, qc)]; used.add('R2'); gone += drop
                if can: say(f'left out, and I cannot show that what is still printed makes it needless: {can}')
        elif p['kind'] == q.get('kind') == 'search':
            x = [(p[k], q.get(k)) for k in ('tried', 'admissible', 'held')]
            if {k: v for k, v in p.items() if k not in ('tried', 'admissible', 'held')} != {k: v for k, v in q.items() if k not in ('tried', 'admissible', 'held')} or not all(type(v) is int and v >= 0 for _, v in x): say('another search than in a fresh file')
            elif not long_numbers(statement): say(f'other counts than in a fresh file, {x}, and the claim has no long numbers')
            else:
                t, a, h = (u - v for u, v in x); used.add('R3')
                if not (0 <= h <= a <= t and q['held'] <= q['admissible'] <= q['tried']): say(f'the counts did not shrink together: {x}')
        else: say(f"{q.get('kind')} where a fresh file has {p['kind']}" + (': a refutation was lost' if p['kind'] == 'counterexample' else ''))
        to = follows(sn, q) if q.get('kind') in ('search', 'proof', 'counterexample', 'attempt') else None
        if n.get('from') != sn or n.get('to') != to: say(f"goes from {n.get('from')} to {n.get('to')}, the evidence gives {sn} to {to}")
        sn = n.get('to')
    if new.get('status') != sn: bad.append(f"the status is {new.get('status')}, the history ends in {sn}")
    pr = [h for h in N if h.get('kind') == 'proof']; w = [x for x in base.get('warnings') or [] if x not in gone] if not rose else (pr[-1].get('conditions') if pr else None)
    if (new.get('warnings') or []) != (w or []): bad.append(f"warnings are {new.get('warnings')}, they should be {w}")
    if base['symbols'] != new.get('symbols'): bad.append('symbols are not what a fresh file gives')
    if not used and not bad: bad.append('differs from a fresh file')
    return bad, used
def fails_at(statement, cond, point):       # 5:
    """whether a condition is not true at a point such as 'y = -3, x = 1'"""
    env = {k.strip(): Q(v.strip()) for k, v in (t.split('=') for t in point.split(','))}
    try: r, a, b = ev.P(cond).rel(); return ev.rel(r, ev.ev(a, env, [0]), ev.ev(b, env, [0])) is not True
    except ev.Undef: return True
