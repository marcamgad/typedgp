#!/usr/bin/env python
"""Exact rational claims with sums and products, and points with known status.

python gen.py -> claims.jsonl next to this file. One fixed seed. See README.md.
True claims are instances of identities; false ones are the same claims with one small change
and a point where they fail. Every status is computed with exact fractions.
"""
import itertools, json, os, random
from fractions import Fraction as Q
from multiprocessing import Pool
SEED = 14091973
HERE = os.path.dirname(os.path.abspath(__file__))
LIM = 10 ** 60; MAXRANGE = 200; MAXTERMS = 2500; MAXCHARS = 1500

class Skip(Exception): """a point or claim that is not used"""
class NotWhole(Skip): """a limit with a value that is not whole"""

# terms: ('num',Q,style) ('var',v) ('neg',a) ('+-*/',a,b) ('^',a,n) ('abs',a) ('big',op,k,lo,hi,body)
def N(q, style=0):
    q = Q(q); return ('neg', ('num', -q, style)) if q < 0 else ('num', q, style)
def V(v): return ('var', v)
def add(a, b): return ('+', a, b)
def sub(a, b): return ('-', a, b)
def mul(a, b): return ('*', a, b)
def div(a, b): return ('/', a, b)
def neg(a): return ('neg', a)
def pw(a, n): return ('^', a, n)
def ab(a): return ('abs', a)
def big(op, k, lo, hi, b): return ('big', op, k, lo, hi, b)
def S(k, lo, hi, b): return big('sum', k, lo, hi, b)
def P(k, lo, hi, b): return big('prod', k, lo, hi, b)
O, Z = N(1), N(0)
def plus(a, c):
    """a + c for a number c, tidily"""
    if a[0] in ('num', 'neg') and val(a) is not None: return N(val(a) + c)
    return a if c == 0 else add(a, N(c)) if c > 0 else sub(a, N(-c))
def val(t):
    if t[0] == 'num': return t[1]
    if t[0] == 'neg' and t[1][0] == 'num': return -t[1][1]
    return None

def free(t):
    o = t[0]
    if o == 'num': return set()
    if o == 'var': return {t[1]}
    if o == 'big': return free(t[3]) | free(t[4]) | (free(t[5]) - {t[2]})
    return set().union(*(free(x) for x in t[1:] if isinstance(x, tuple)))
def put(t, v, x):
    """x for the free v in t; Skip where a name would be captured"""
    o = t[0]
    if o == 'num': return t
    if o == 'var': return x if t[1] == v else t
    if o == 'big':
        b = t[5]
        if t[2] != v and v in free(b):
            if t[2] in free(x): raise Skip()
            b = put(b, v, x)
        return ('big', t[1], t[2], put(t[3], v, x), put(t[4], v, x), b)
    return (o,) + tuple(put(y, v, x) if isinstance(y, tuple) else y for y in t[1:])

# ---------------------------------------------------------------- values; None = undefined
def ev(t, e, c):
    o = t[0]
    if o == 'num': return t[1]
    if o == 'var': return e[t[1]]
    if o == 'big':
        lo, hi = ev(t[3], e, c), ev(t[4], e, c)
        if lo is None or hi is None: return None
        if lo.denominator != 1 or hi.denominator != 1: raise NotWhole()
        if hi - lo + 1 > MAXRANGE: raise Skip()
        acc = Q(0) if t[1] == 'sum' else Q(1); e2 = dict(e)
        for i in range(int(lo), int(hi) + 1):
            c[0] += 1
            if c[0] > MAXTERMS: raise Skip()
            e2[t[2]] = Q(i); v = ev(t[5], e2, c)
            if v is None or acc is None: acc = None
            else: acc = size(acc + v if t[1] == 'sum' else acc * v)
        return acc
    a = ev(t[1], e, c)
    if o == 'neg': return None if a is None else -a
    if o == 'abs': return None if a is None else abs(a)
    if o == '^':
        if a is None or a == 0 and t[2] < 0: return None
        return size(a ** t[2])                      # 0^0 = 1, as in exactValue of Term.hs
    b = ev(t[2], e, c)
    if a is None or b is None or o == '/' and b == 0: return None
    return size(a + b if o == '+' else a - b if o == '-' else a * b if o == '*' else a / b)
def size(q):
    if abs(q.numerator) >= LIM or q.denominator >= LIM: raise Skip()
    return q
def rel(o, a, b): return {'=': a == b, '/=': a != b, '<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b}[o]
def status(c, e):
    n = [0]; vs = [(o, ev(a, e, n), ev(b, e, n)) for o, a, b in c['asm'] + [c['con']]]
    if any(a is None or b is None for _, a, b in vs) or not all(rel(*x) for x in vs[:-1]): return 'excluded'
    return 'holds' if rel(*vs[-1]) else 'fails'

GRID = {'nat': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 25, 60], 'int': [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -9, 11, -13, 24, 61],
        'rat': [0, 1, -1, 2, -2, 3, -3, 4, 5, -5, 7, 12, Q(1, 2), Q(-1, 2), Q(3, 2), Q(1, 3), Q(-2, 3), Q(5, 2), Q(-7, 2), Q(1, 10), Q(99, 100), Q(101, 100), Q(-41, 7), 40]}
GRID['real'] = GRID['rat']
def fits(q, d): return d in ('rat', 'real') or q.denominator == 1 and (d == 'int' or q >= 0)
def points(c, r, n):
    vs = c['vars']; ls = [GRID[d] for _, d in vs]; total = 1
    for l in ls: total *= len(l)
    if total <= n: ps = list(itertools.product(*ls))
    else:
        k = 5 if len(vs) < 3 else 3; ps = list(itertools.product(*(l[:k] for l in ls)))[:n // 2]
        ps += [tuple(r.choice(l[:9]) if r.random() < .6 else r.choice(l) for l in ls) for _ in range(n - len(ps))]
    out, seen = [], set()
    for p in ps:
        e = {v: Q(x) for (v, _), x in zip(vs, p)}
        if r.random() < .85:                        # follow assumptions of the form  x = term
            for o, a, b in c['asm']:
                if o != '=': continue
                if a[0] != 'var': a, b = b, a
                if a[0] == 'var' and a[1] not in free(b):
                    try: x = ev(b, e, [0])
                    except Skip: continue
                    if x is not None and fits(x, dict(vs)[a[1]]): e[a[1]] = x
        k = tuple(e.values())
        if k not in seen: seen.add(k); out.append(e)
    return out
def survey(c, r, n):
    """(point, status) over the grid; a limit that is not whole under true assumptions is reported"""
    res, odd = [], False
    for e in points(c, r, n):
        try: res.append((e, status(c, e)))
        except NotWhole:
            try: ok = all((lambda a, b: a is not None and b is not None and rel(o, a, b))(ev(x, e, [0]), ev(y, e, [0])) for o, x, y in c['asm'])
            except Skip: ok = True
            odd = odd or ok
        except Skip: pass
    return res, odd

# ---------------------------------------------------------------- writing
def render(t, r):
    tight = r.random() < .3
    def at(p, t):
        q, s = show(t); return '(' + s + ')' if q < p or q < 5 and r.random() < .03 else s
    def show(t):
        o = t[0]
        if o == 'num': return number(t[1], t[2])
        if o == 'var': return 5, t[1]
        if o == 'neg': return 3, '-' + at(4, t[1])
        if o in '+-': return 1, at(1, t[1]) + ' ' + o + ' ' + at(2, t[2])
        if o in '*/':
            a, b = at(2, t[1]), at(3, t[2])
            if o == '*' and r.random() < .15 and (b[0].isalpha() or b[0] == '('): return 2, a + ' ' + b
            return 2, a + (o if tight else ' ' + o + ' ') + b
        if o == '^':
            n = str(t[2]); return 4, at(5, t[1]) + '^' + ('(' + n + ')' if t[2] < 0 and r.random() < .5 else n)
        if o == 'abs': return 5, 'abs(' + at(0, t[1]) + ')'
        return 5, '%s(%s = %s%s%s, %s)' % (t[1], t[2], at(0, t[3]), '..' if tight else ' .. ', at(0, t[4]), at(0, t[5]))
    def number(q, style):
        if q.denominator != 1:
            if style and 1000 % q.denominator == 0:
                m = q.numerator * 1000 // q.denominator; return 5, ('%d.%03d' % (m // 1000, m % 1000)).rstrip('0')
            return 2, '%d/%d' % (q.numerator, q.denominator)
        if style == 1: return 5, '%d.0' % q
        if style == 2 and q and q % 10 == 0: return 5, '%de1' % (q // 10)
        return 5, str(q.numerator)
    return at(0, t)
def text(c, r):
    s = ''
    if c['vars']:
        g = []
        for v, d in c['vars']:
            if g and g[-1][1] == d and r.random() < .7: g[-1][0].append(v)
            else: g.append(([v], d))
        s = 'forall ' + ', '.join(' '.join(a) + ' : ' + d for a, d in g) + '. '
    f = lambda x: render(x[1], r) + ' ' + ('!=' if x[0] == '/=' and r.random() < .1 else x[0]) + ' ' + render(x[2], r)
    return s + (', '.join(map(f, c['asm'])) + ' => ' if c['asm'] else '') + f(c['con'])

# ---------------------------------------------------------------- pieces
FLIP = {'=': '=', '/=': '/=', '<': '>', '<=': '>=', '>': '<', '>=': '<='}
def rl(o, a, b, r): return (o, a, b) if r.random() < .7 else (FLIP[o], b, a)
def small(r, nz=False):
    while True:
        q = Q(r.randint(-6, 9)) if r.random() < .75 else Q(r.randint(-9, 9), r.choice([2, 3, 4, 5, 10]))
        if q or not nz: return q
def lit(q, r): return N(q, r.choice([0, 0, 0, 1, 2]))
def poly(cs, x, r):
    """sum of cs[i]*x^i"""
    t = None
    for i in range(len(cs) - 1, -1, -1):
        q = cs[i]
        if q == 0: continue
        m = N(abs(q)) if i == 0 else (x if i == 1 else pw(x, i))
        if i and abs(q) != 1: m = mul(N(abs(q), r.choice([0, 0, 1])), m)
        t = (neg(m) if q < 0 else m) if t is None else (add if q > 0 else sub)(t, m)
    return t or Z
def prefix(cs):
    """P with P(0) = 0 and P(k) - P(k-1) = sum cs[i] k^i"""
    d = len(cs); out = [Q(0)] * (d + 1); rest = [Q(c) for c in cs]
    for j in range(d - 1, -1, -1):
        a = rest[j] / (j + 1); out[j + 1] = a; b = Q(1)      # k^(j+1) - (k-1)^(j+1)
        for i in range(j, -1, -1):
            b = b * (i + 1) / (j + 1 - i); rest[i] -= a * b * (-1) ** (j - i)
    return out
def pval(cs, x): return sum(c * Q(x) ** i for i, c in enumerate(cs))

class Ctx:
    """declared variables and assumptions of a claim being built"""
    def __init__(self, r): self.r = r; self.vars = []; self.asm = []; self.ix = ['k', 'j', 'i', 'p', 'q']; r.shuffle(self.ix); self.names = ['n', 'm', 'a', 'b', 'c']
    def var(self, d=None, names=None):
        v = self.names.pop(0) if names is None else r_pop(names, [x for x, _ in self.vars]); self.vars.append((v, d or self.r.choice(['nat', 'nat', 'int', 'int']))); return V(v)
    def index(self): return self.ix.pop()
    def dom(self, v): return dict(self.vars)[v]
    def need(self, o, a, b): self.asm.append(rl(o, a, b, self.r))
def r_pop(names, used): return next(x for x in names if x not in used)

def limit(c, simple=False):
    """a term with a whole value wherever the assumptions hold, and its least value if known"""
    r = c.r; n = c.var(); v = n[1]; nat = c.dom(v) == 'nat'; lo = 0 if nat else None; k = r.randint(1, 4)
    if simple or r.random() < .3: return n, lo
    x = r.randrange(20)
    if x == 0: return add(n, N(k)), None if lo is None else k
    if x == 1: return sub(n, N(k)), None if lo is None else -k
    if x == 2: return add(mul(N(k + 1), n), N(k)), None if lo is None else k
    if x == 3: return sub(N(k + 3), n), None
    if x == 4: return sub(pw(n, 2), N(k)), -k
    if x == 5: return div(mul(n, add(n, O)), N(2)), 0
    if x == 6: return ab(sub(n, N(k))), 0
    if x == 7: return mul(n, c.var()), None
    if x == 8: return add(n, c.var()), None
    if x == 9: return sub(n, c.var()), None
    if x == 10: return mul(pw(N(2), -1), mul(N(4), n)), lo
    if x == 11: return div(mul(N(6), n), N(3)), lo
    if x == 12: return div(sub(n, O), N(Q(1, 2), r.randint(0, 1))), None if lo is None else -2
    if x == 13: return S(c.index(), O, n, O), 0
    if x == 14: j = c.index(); return S(j, O, n, V(j)), 0
    if x == 15: return P(c.index(), O, N(2), n), 0
    if x == 16: return add(n, pw(n, 0)), None if lo is None else 1
    if x == 17: m, q = c.var('int'), c.var(); c.need('=', n, mul(m, q)); return div(n, m), None
    if x == 18: return neg(n), None
    return neg(ab(n)), None
def lower(c, var=.35):
    r = c.r
    if r.random() < var:
        m = c.var(); return r.choice([lambda: m, lambda: m, lambda: neg(m), lambda: sub(m, N(r.randint(1, 3))), lambda: mul(N(2), m)])()
    return N(r.choice([1, 1, 1, 0, 0, 2, 3, -1, -2, -4]))
def atleast(c, H, hmin, L, off=1):
    """assume H >= L - off unless it always holds"""
    r = c.r; l = val(L)
    if l is not None and hmin is not None and hmin >= l - off: return
    x = r.randrange(3)
    if x == 0: c.need('>=', H, plus(L, -off))
    elif x == 1: c.need('>', H, plus(L, -off - 1))
    else: c.need('<=', L, plus(H, off))
def eqrel(c, a, b): return rl(c.r.choice(['=', '=', '=', '=', '<=', '>=']), a, b, c.r)

def body(c, k, deep=True):
    """a term in the index k, perhaps with another variable or an inner sum"""
    r = c.r; K = V(k); q = N(r.randint(1, 4)); x = r.randrange(13)
    if x <= 1: return poly([small(r) for _ in range(r.randint(1, 3))] + [Q(r.randint(1, 3))], K, r)
    if x == 2: return div(N(r.randint(1, 5)), add(K, q))
    if x == 3: return pw(sub(K, q), -r.randint(1, 2))
    if x == 4: return ab(sub(K, q))
    if x == 5: return div(K, add(pw(K, 2), O))
    if x in (6, 7, 8):
        y = c.var(r.choice(['rat', 'real', 'int', 'nat']), ['x', 'y', 'z', 't'])
        return [mul(y, K), pw(add(K, y), 2), div(O, sub(K, y))][x - 6]
    if x == 9 and deep: j = c.index(); return S(j, O, K, V(j))
    if x == 10 and deep: j = c.index(); return P(j, O, N(2), add(K, V(j)))
    if x == 11 and deep: j = c.index(); return S(j, K, add(K, q), sub(V(j), K))
    return mul(K, sub(K, q))
def anyop(r): return r.choice(['sum', 'sum', 'prod'])
def join(op, a, b): return add(a, b) if op == 'sum' else mul(a, b)

# ---------------------------------------------------------------- families: each returns (conclusion, why)
def f_power_sums(c):
    r = c.r; k = c.index(); H, m = limit(c); L = lower(c); cs = [small(r) for _ in range(r.randint(0, 2))] + [small(r, True)]
    atleast(c, H, m, L); G = prefix(cs); l = val(L)
    if l is not None: g = list(G); g[0] -= pval(G, l - 1); rhs = poly(g, H, r)
    else: rhs = sub(poly(G, H, r), poly(G, sub(L, O), r))
    return eqrel(c, S(k, L, H, poly(cs, V(k), r)), rhs), 'closed form of a power sum, valid from the empty range hi = lo - 1 on'
def f_telescoping(c):
    r = c.r; k = c.index(); H, m = limit(c); L = lower(c, .25); K = V(k); a = N(r.choice([0, 1, 2, 3, -1, -3])); g0 = c.r.choice(['lin', 'inv', 'sq', 'abs']); atleast(c, H, m, L)
    lin = lambda x: x if a == Z else plus(x, val(a))
    if r.random() < .5:
        g = {'lin': lin, 'inv': lambda x: div(O, lin(x)), 'sq': lambda x: pw(lin(x), 2), 'abs': lambda x: ab(lin(x))}[g0]; s = small(r, True); w = (lambda t: t) if s == 1 else (lambda t: mul(N(s), t))
        t = div(O, mul(lin(K), lin(plus(K, 1)))) if g0 == 'inv' else sub(g(plus(K, 1)), g(K)); lhs = S(k, L, H, w(t))
        return eqrel(c, lhs, w(sub(g(L), g(plus(H, 1))) if g0 == 'inv' else sub(g(plus(H, 1)), g(L)))), 'telescoping sum'
    e = r.choice([1, 1, 2, -1]); p = (lambda t: t) if e == 1 else (lambda t: pw(t, e))
    return eqrel(c, P(k, L, H, p(div(lin(plus(K, 1)), lin(K)))), p(div(lin(plus(H, 1)), lin(L)))), 'telescoping product'
def f_geometric(c):
    r = c.r; n, i, j = c.var(), c.index(), c.index(); nat = c.dom(n[1]) == 'nat'
    q = c.var(r.choice(['rat', 'real', 'int']), ['x', 'y']) if r.random() < .45 else N(r.choice([2, 3, -2, Q(1, 2), Q(3, 2), -1, 5, Q(-1, 3)]), r.randint(0, 1))
    a = r.choice([0, 0, 1]); hi, top = r.choice([(n, plus(n, 1)), (plus(n, -1), n), (plus(n, 1), plus(n, 2))]); m = (0 if nat else None)
    if m is not None: m += {'+': 1, '-': -1}.get(hi[0], 0)
    atleast(c, hi, m, N(a)); pj = P(j, O, V(i), q); first = O if a == 0 else q
    return eqrel(c, S(i, N(a), hi, pj), div(sub(P(j, O, top, q), first), sub(q, O))), 'geometric sum, powers written as products'
def f_split(c):
    r = c.r; op = anyop(r); k = c.index()
    if r.random() < .25:
        n = c.var(); B = body(c, k, False)
        if c.dom(n[1]) != 'nat': c.need('>=', n, Z)
        K = V(k); return eqrel(c, big(op, k, O, mul(N(2), n), B), big(op, k, O, n, join(op, put(B, k, sub(mul(N(2), K), O)), put(B, k, mul(N(2), K))))), 'terms taken in pairs'
    H, _ = limit(c, r.random() < .5); L = lower(c, .3); m = c.var('int'); B = body(c, k)
    c.need('>=', m, plus(L, -1)); c.need('<=', m, H)
    return eqrel(c, big(op, k, L, H, B), join(op, big(op, k, L, m, B), big(op, k, plus(m, 1), H, B))), 'range split at m, lo - 1 <= m <= hi'
def f_reindex(c):
    r = c.r; op = anyop(r); k = c.index(); H, _ = limit(c); L = lower(c); B = body(c, k)
    if r.random() < .5:
        s = r.choice([1, 2, -1, -3, 5]); return eqrel(c, big(op, k, L, H, B), big(op, k, plus(L, s), plus(H, s), put(B, k, plus(V(k), -s)))), 'index shifted'
    if r.random() < .5: return eqrel(c, big(op, k, L, H, B), big(op, k, neg(H), neg(L), put(B, k, neg(V(k))))), 'index negated'
    return eqrel(c, big(op, k, L, H, B), big(op, k, L, H, put(B, k, sub(add(L, H), V(k))))), 'range run backwards'
def f_peel(c):
    r = c.r; op = anyop(r); k = c.index(); H, m = limit(c); L = lower(c); B = body(c, k); atleast(c, H, m, L, 0)
    if r.random() < .5: return eqrel(c, big(op, k, L, H, B), join(op, big(op, k, L, plus(H, -1), B), put(B, k, H))), 'last term taken off, valid if the range is not empty'
    return eqrel(c, big(op, k, L, H, B), join(op, put(B, k, L), big(op, k, plus(L, 1), H, B))), 'first term taken off, valid if the range is not empty'
def f_empty_single(c):
    r = c.r; op = anyop(r); k = c.index(); u = Z if op == 'sum' else O; x = r.randrange(7)
    if x == 0:
        H, _ = limit(c); L = lower(c); B = body(c, k); c.need(*r.choice([('<', H, L), ('<=', H, plus(L, -1))])); return eqrel(c, big(op, k, L, H, B), u), 'empty range'
    if x == 1: H, _ = limit(c); B = body(c, k); return eqrel(c, big(op, k, H, H, B), put(B, k, H)), 'range of one term'
    if x == 2: H, _ = limit(c); B = body(c, k); return eqrel(c, big(op, k, H, plus(H, -r.randint(1, 3)), B), u), 'empty range'
    if x == 3: H, _ = limit(c); B = body(c, k); return eqrel(c, big(op, k, H, plus(H, 1), B), join(op, put(B, k, H), put(B, k, plus(H, 1)))), 'range of two terms'
    if x == 4: H, _ = limit(c); return eqrel(c, big(op, k, O, neg(ab(H)), div(N(r.randint(1, 5)), sub(V(k), V(k)))), u), 'empty range, so the undefined terms do not occur'
    n = c.var(); K = V(k)
    if x == 5: return eqrel(c, S(k, neg(n), n, r.choice([K, pw(K, 3), mul(N(small(r, True)), K), div(K, add(pw(K, 2), O))])), Z), 'odd terms over a symmetric range'
    q = small(r, True); atleast(c, n, 0 if c.dom(n[1]) == 'nat' else None, Z, 0); return eqrel(c, S(k, neg(n), n, N(q)), mul(N(q), add(mul(N(2), n), O))), 'number of terms from -n to n'
def f_nested(c):
    r = c.r; i, j = c.index(), c.index(); I, J = V(i), V(j); x = r.randrange(7)
    if x <= 1:
        H, m = limit(c); a = r.choice([1, 1, 0, 2, -1]); s = r.choice([0, 0, 1, -1, -2, 2]); b = a + s + 1 - r.choice([0, 0, 1, 1, 2]); cs = [small(r) for _ in range(r.randint(0, 1))] + [Q(r.randint(1, 3))]
        G = prefix(cs); g = [Q(0)] * len(G)                      # G(i+s) - G(b-1), a polynomial in i
        for e, q in enumerate(G):
            t = Q(1)
            for d in range(e, -1, -1): g[d] += q * t * Q(s) ** (e - d) if s or e == d else 0; t = t * d / (e - d + 1)
        g[0] -= pval(G, b - 1); GG = prefix(g); GG[0] -= pval(GG, a - 1); atleast(c, H, m, N(a))
        return eqrel(c, S(i, N(a), H, S(j, N(b), plus(I, s), poly(cs, J, r))), poly(GG, H, r)), 'closed form of a double sum whose inner limit is the outer index'
    f = r.choice([mul(I, J), add(I, J), sub(I, mul(N(2), J)), pw(add(I, J), 2), ab(sub(I, J)), div(O, add(I, J)), div(I, add(J, N(3)))])
    if x == 2: H, _ = limit(c); L = lower(c); return eqrel(c, S(i, L, H, S(j, I, H, f)), S(j, L, H, S(i, L, J, f))), 'order of summation in a triangle exchanged'
    if x == 3:
        op = anyop(r); n, m = c.var(), c.var(); a, b = lower(c, 0), lower(c, 0); return eqrel(c, big(op, i, a, n, big(op, j, b, m, f)), big(op, j, b, m, big(op, i, a, n, f))), 'order of two independent ranges exchanged'
    n = c.var(); nat = c.dom(n[1]) == 'nat'
    if x == 4:
        if not nat: c.need('>=', n, Z)
        return eqrel(c, S(i, O, n, mul(I, P(j, O, I, J))), sub(P(j, O, plus(n, 1), J), O)), 'sum of k * k! is (n+1)! - 1'
    if x == 5:
        q = N(r.choice([2, -1, -2, 3, Q(1, 2)]))
        if not nat: c.need('>=', n, N(-1))
        return eqrel(c, P(i, O, n, P(j, O, I, q)), P(j, O, div(mul(n, plus(n, 1)), N(2)), q)), 'product of powers, exponents 1 + ... + n; also valid at n = -1'
    q = small(r, True); return eqrel(c, S(i, Z, n, S(j, O, pw(I, 2), N(q))), mul(N(q), S(i, O, n, pw(I, 2)))), 'inner range has i^2 terms'
def f_algebra(c):
    r = c.r; k = c.index(); H, m = limit(c); L = lower(c); x = r.randrange(9); q = small(r, True); s = lambda b: S(k, L, H, b); p = lambda b: P(k, L, H, b)
    if x == 0: atleast(c, H, m, L); return eqrel(c, s(N(q)), mul(N(q), plus(sub(H, L), 1))), 'number of terms is hi - lo + 1, from the empty range hi = lo - 1 on'
    A = body(c, k)
    if x == 1: B = body(c, k); return eqrel(c, s(add(mul(N(q), A), B)), add(mul(N(q), s(A)), s(B))), 'linearity'
    if x == 2: B = body(c, k); return eqrel(c, p(mul(A, B)), mul(p(A), p(B))), 'product of products'
    if x == 3: e = r.choice([2, 3, -1, -2]); return eqrel(c, p(pw(A, e)), pw(p(A), e)), 'power of a product'
    if x == 4: return eqrel(c, p(ab(A)), ab(p(A))), 'absolute value of a product'
    if x == 5: return eqrel(c, s(div(A, N(q))), div(s(A), N(q))), 'constant divisor taken out'
    if x == 6: return eqrel(c, s(neg(A)), neg(s(A))), 'sign taken out'
    if x == 7: return eqrel(c, p(div(O, A)), div(O, p(A))), 'product of reciprocals'
    return eqrel(c, p(neg(A)), mul(p(N(-1)), p(A))), 'signs taken out of a product'
def f_inequalities(c):
    r = c.r; k = c.index(); K = V(k); x = r.randrange(11); n = c.var(); nat = c.dom(n[1]) == 'nat'
    def frm(a):
        if not (nat and a <= 0): c.need(*r.choice([('>=', n, N(a)), ('>', n, N(a - 1))]))
    op = r.choice(['>=', '>=', '<=']); rr = lambda a, b: rl('>=', a, b, r)
    if x == 0: L = lower(c); return rr(S(k, L, n, r.choice([pw(sub(K, N(r.randint(0, 3))), 2), ab(body(c, k))])), Z), 'terms are never negative'
    if x == 1: A = body(c, k); L = lower(c); return rr(S(k, L, n, ab(A)), ab(S(k, L, n, A))), 'triangle inequality for sums'
    if x == 2: frm(1); return rr(sub(N(2), div(O, n)), S(k, O, n, pw(K, -2))), 'sum of 1/k^2 is at most 2 - 1/n, equal at n = 1'
    if x == 3: m = c.var(); c.need('<=', m, n); L = lower(c, .2); A = r.choice([pw(K, 2), ab(K), O]); return rr(S(k, L, n, A), S(k, L, m, A)), 'more terms that are not negative'
    if x == 4: frm(4); return rr(P(k, O, n, K), P(k, O, n, N(2))), 'n! >= 2^n from n = 4 on'
    if x == 5: frm(5); return rl('>', P(k, O, n, N(2)), pw(n, 2), r), '2^n > n^2 from n = 5 on'
    if x == 6: return rr(P(k, O, n, N(2)), plus(n, 1)), '2^n >= n + 1 for n >= 0; for n < 0 the product is 1 and n + 1 <= 0'
    if x == 7: y = c.var(r.choice(['rat', 'real', 'int']), ['x', 'y']); c.need('>=', y, N(-1)); frm(0); return rr(P(k, O, n, add(O, y)), add(O, mul(n, y))), "Bernoulli's inequality"
    if x == 8: A = body(c, k); frm(0); return rr(mul(n, S(k, O, n, pw(A, 2))), pw(S(k, O, n, A), 2)), "Cauchy's inequality"
    if x == 9: frm(1); return rr(S(k, O, n, div(O, K)), div(mul(N(2), n), plus(n, 1))), 'harmonic mean at most arithmetic mean, equal at n = 1'
    frm(1); return rr(P(k, O, n, sub(O, div(O, mul(N(2), K)))), div(O, mul(N(2), n))), 'product of (2k-1)/(2k) is at least 1/(2n), equal at n = 1'
def f_typed_limits(c):
    """rational and real variables in limits"""
    r = c.r; k = c.index(); op = anyop(r); x = c.var(r.choice(['rat', 'real']), ['x', 'y'])
    if r.random() < .3:                          # valid however a limit that is not whole is read
        L = lower(c, 0); y = r.randrange(3)
        if y == 0: B = body(c, k); s = r.choice([1, 2, -1]); return eqrel(c, big(op, k, L, x, B), big(op, k, plus(L, s), plus(x, s), put(B, k, plus(V(k), -s)))), 'index shifted'
        if y == 1: A, B = body(c, k), body(c, k); return eqrel(c, S(k, L, x, add(A, B)), add(S(k, L, x, A), S(k, L, x, B))), 'linearity'
        return rl('>=', S(k, L, x, pw(sub(V(k), N(r.randint(0, 3))), 2)), Z, r), 'terms are never negative'
    n = c.var(); s = r.randint(1, 4)
    X, lim = r.choice([(n, x), (n, x), (add(n, N(s)), x), (sub(n, N(s)), x), (div(n, N(2)), mul(N(2), x)), (neg(n), x), (div(n, N(3)), div(x, N(Q(1, 3)))), (add(n, N(Q(1, 2))), sub(x, N(Q(1, 2), 1))), (mul(N(Q(1, 2)), n), add(x, x)), (mul(n, n), x)])
    c.need('=', x, X); L = lower(c, .2); y = r.randrange(4)
    if y <= 1:
        cs = [small(r) for _ in range(r.randint(0, 1))] + [small(r, True)]; G = prefix(cs); atleast(c, lim, None, L); return eqrel(c, S(k, L, lim, poly(cs, V(k), r)), sub(poly(G, lim, r), poly(G, plus(L, -1), r))), 'closed form of a power sum; the assumption makes the limit whole'
    B = body(c, k); atleast(c, lim, None, L, 0)
    if y == 2: return eqrel(c, big(op, k, L, lim, B), join(op, big(op, k, L, plus(lim, -1), B), put(B, k, lim))), 'last term taken off; the assumption makes the limit whole'
    return eqrel(c, big(op, k, L, lim, B), join(op, put(B, k, L), big(op, k, plus(L, 1), lim, B))), 'first term taken off; the assumption makes the limit whole'

def shadow(t, names, r, done):
    """rename indices to names already in use outside, where the meaning stays the same"""
    if t[0] in ('num', 'var'): return t
    if t[0] == 'big':
        _, op, k, lo, hi, b = t; ok = [v for v in names if v != k and v not in free(b)]
        if ok and r.random() < .8:
            v = r.choice(ok)
            try: b = put(b, k, V(v)); k = v; done.append(v)
            except Skip: pass
        return ('big', op, k, shadow(lo, names, r, done), shadow(hi, names, r, done), shadow(b, names + [k], r, done))
    return (t[0],) + tuple(shadow(x, names, r, done) if isinstance(x, tuple) else x for x in t[1:])
def f_same_name(c):
    r = c.r; x = r.random()
    if x < .2:
        k = c.var('nat', ['k', 'n']); K = V(k[1]); kk = k[1]; y = r.randrange(5); q = N(r.randint(2, 5)); T = lambda a: div(mul(a, plus(a, 1)), N(2))
        a, b = [(mul(K, S(kk, O, K, q)), mul(q, pw(K, 2))), (add(K, S(kk, O, K, K)), div(mul(K, plus(K, 3)), N(2))), (S(kk, O, plus(K, val(q)), K), T(plus(K, val(q)))), (sub(S(kk, Z, K, S(kk, O, K, q)), K), sub(mul(q, T(K)), K)), (S(kk, O, K, add(K, S(kk, O, K, O))), mul(K, plus(K, 1)))][y]
        return eqrel(c, a, b), 'an index with the name of the variable; the limit means the variable, the body the index'
    f = r.choice([f_power_sums, f_nested, f_nested, f_peel, f_split, f_empty_single, f_algebra, f_reindex, f_typed_limits, f_geometric]); con, why = f(c); names = [v for v, _ in c.vars]; done = []
    con = (con[0], shadow(con[1], names, r, done), shadow(con[2], names, r, done)); c.asm = [(o, shadow(a, names, r, done), shadow(b, names, r, done)) for o, a, b in c.asm]
    if not done: raise Skip()
    return con, why + '; an index has a name also used outside'

def wnum(q, r):
    """a whole number written as a small calculation"""
    q = Q(q); x = r.randrange(12); s = r.randint(1, 4)
    return [N(q), N(q), N(q, 1), sub(N(q + s), N(s)), div(N(q * s), N(s)), mul(N(q * 2), N(Q(1, 2), 1)), add(N(q - s), pw(N(s), 1)), sub(N(q + 4), pw(N(2), 2)), ab(N(-q)) if q >= 0 else neg(ab(N(q))), add(N(q - 1), pw(N(s), 0)), mul(N(4 * q), pw(N(2), -2)), add(N(q - s), S('u', O, N(s), O))][x]
def f_ground(c):
    r = c.r; ks = ['k', 'j', 'i', 'k']; x = r.randrange(5); op = anyop(r); k, j = 'k', r.choice(['j', 'j', 'k']); K = V(k); lo = r.randint(-6, 5); n = r.choice([0, 0, 1, 1, 2, 3, 4, 6, 9, -2]); L, H = wnum(lo, r), wnum(lo + n - 1, r)
    B = r.choice([K, pw(K, 2), add(K, N(small(r))), div(O, add(K, N(7))), div(K, add(pw(K, 2), O)), ab(sub(K, O)), pw(sub(K, N(Q(1, 2))), -1), S(j, O, K, V(j)), P(j, K, add(K, O), V(j)), S(j, K, N(3), V(j)), mul(N(small(r, True)), K), S(j, neg(K), K, pw(V(j), 2))])
    A = big(op, k, L, H, B); return A, None
def make_ground(r, T):
    for _ in range(60):
        A, _ = f_ground(Ctx(r))
        try: v = ev(A, {}, [0])
        except Skip: continue
        if v is None: continue
        x = r.randrange(4); _, op, k, L, H, B = A
        if x == 0: R = N(v)
        elif x == 1: R = N(v + r.choice([1, -1, Q(1, 10), Q(-1, 1000)]))
        elif x == 2: R = big(op, k, plus(L, r.choice([0, 0, 1, -1])), plus(H, r.choice([0, 0, 0, 1, -1])), B)
        else: R = join(op, big(op, k, L, plus(H, -1), B), put(B, k, r.choice([H, H, plus(H, 1)])))
        o = r.choice(['=', '=', '/=', '<', '<=', '>', '>=']); c = dict(vars=[], asm=[], con=(o, A, R) if r.random() < .6 else (o, R, A))
        try: s = status(c, {})
        except Skip: continue
        if s != ('holds' if T else 'fails') or r.random() < .5 and o == '/=': continue
        return dict(c, why='both sides worked out exactly', pts=[({}, s)])
    raise Skip()

# ---- without sums or products
def lin(c, names=('x', 'y', 'z'), plain=.5, d=None):
    r = c.r; x = c.var(d or r.choice(['rat', 'real', 'int', 'nat']), list(names)); q, s = small(r, True), small(r)
    return x if r.random() < plain else poly([s, q], x, r)
def f_quotients(c):
    r = c.r; u, v = lin(c), lin(c); q = small(r, True); K = N(q); x = r.randrange(10); w = add(u, K)
    return [(eqrel(c, div(mul(u, v), v), u), 'common factor'), (eqrel(c, div(sub(pw(u, 2), N(q * q)), sub(u, K)), w), 'difference of squares'), (eqrel(c, sub(div(O, u), div(O, w)), div(K, mul(u, w))), 'difference of reciprocals'), (eqrel(c, add(div(O, u), div(O, v)), div(add(u, v), mul(u, v))), 'sum of reciprocals'),
        (eqrel(c, div(div(u, v), w), div(u, mul(v, w))), 'quotient of a quotient'), (eqrel(c, div(u, div(v, w)), div(mul(u, w), v)), 'division by a quotient'), (eqrel(c, div(sub(pw(u, 3), N(q ** 3)), sub(u, K)), add(add(pw(u, 2), mul(K, u)), N(q * q))), 'difference of cubes'), (eqrel(c, mul(div(u, v), v), u), 'division undone'),
        (eqrel(c, div(add(u, v), w), add(div(u, w), div(v, w))), 'quotient of a sum'), (eqrel(c, div(u, u), O), 'a number by itself')][x]
def f_powers(c):
    r = c.r; u = lin(c); v = lin(c); a, b = r.randint(1, 4), r.randint(1, 4); x = r.randrange(13); need = c.need
    if x == 0: return eqrel(c, pw(div(u, v), -a), pw(div(v, u), a)), 'negative power of a quotient'
    if x == 1: return eqrel(c, pw(u, 0), O), 'power 0 is 1, also of 0'
    if x == 2: return eqrel(c, pw(pw(u, -a), -b), pw(u, a * b)), 'power of a power'
    if x == 3: return eqrel(c, mul(pw(u, a), pw(u, -b)), pw(u, a - b)), 'exponents added'
    if x == 4: return eqrel(c, pw(mul(u, v), -a), mul(pw(u, -a), pw(v, -a))), 'power of a product'
    if x == 5: return rl('>', pw(u, -2 * r.randint(1, 2)), Z, r), 'even powers are positive where defined'
    if x == 6: need('>=', u, O); return rl('<=', pw(u, -a), O, r), 'negative power of a number from 1 on'
    if x == 7: need('>', u, Z); return rl('>=', add(u, pw(u, -1)), N(2), r), 'u + 1/u >= 2, equal at 1'
    if x == 8: need('>', u, Z); need('<=', u, O); return rl('>=', pw(u, -a), O, r), 'negative power of a number up to 1'
    if x == 9: return eqrel(c, pw(u, -a), div(O, pw(u, a))), 'meaning of a negative power'
    if x == 10: return eqrel(c, pw(neg(u), -a), pw(u, -a) if a % 2 == 0 else neg(pw(u, -a))), 'sign and power'
    if x == 11: need('>', u, Z); need('<', u, v); return rl('<', pw(v, -a), pw(u, -a), r), 'negative powers reverse the order of positive numbers'
    return eqrel(c, neg(pw(u, 2 * a)), sub(Z, pw(ab(u), 2 * a))), 'a minus sign before a power applies to the power'
def f_absolute(c):
    r = c.r; u, v = lin(c), lin(c); x = r.randrange(13); q, s = small(r), Q(r.randint(1, 5)); need = c.need
    if x == 0: return eqrel(c, ab(mul(u, v)), mul(ab(u), ab(v))), 'absolute value of a product'
    if x == 1: return rl('<=', ab(add(u, v)), add(ab(u), ab(v)), r), 'triangle inequality'
    if x == 2: return rl('<=', ab(sub(ab(u), ab(v))), ab(sub(u, v)), r), 'triangle inequality, reversed'
    if x == 3: return eqrel(c, div(ab(u), ab(v)), ab(div(u, v))), 'absolute value of a quotient'
    if x == 4: need('>=', u, Z); return eqrel(c, ab(u), u), 'absolute value from 0 on'
    if x == 5: need('<=', u, Z); return eqrel(c, ab(u), neg(u)), 'absolute value up to 0'
    if x == 6: need('>=', u, N(q - s)); need('<=', u, N(q + s)); return rl('<=', ab(sub(u, N(q))), N(s), r), 'distance from the middle of an interval'
    if x == 7: need('<=', ab(sub(u, N(q))), N(s)); return rl(*r.choice([('<=', u, N(q + s)), ('>=', u, N(q - s))]), r), 'ends of an interval given by a distance'
    if x == 8: need('/=', u, Z); return rl('>', ab(u), Z, r), 'absolute value is positive except at 0'
    if x == 9: need('>', ab(u), N(s)); return rl('>', pw(u, 2), N(s * s), r), 'squares keep the order of absolute values'
    if x == 10: return eqrel(c, pw(ab(u), 2), pw(u, 2)), 'square of the absolute value'
    if x == 11: return eqrel(c, div(add(add(u, v), ab(sub(u, v))), N(2)), sub(add(u, v), div(sub(add(u, v), ab(sub(u, v))), N(2)))), 'larger and smaller of two numbers add to their sum'
    need('/=', u, Z); return eqrel(c, pw(div(u, ab(u)), 2), O), 'square of the sign'
def f_whole_numbers(c):
    r = c.r; d = r.choice(['nat', 'int']); n, m = c.var(d), c.var(r.choice(['nat', 'int'])); x = r.randrange(15); q = r.randint(-3, 6); s = r.randint(2, 6); need = c.need; K = N(q); W = N(s); nn = d == 'nat'
    if x == 0: return rl('>=', pw(n, 2), n, r), 'n^2 >= n for whole n'
    if x == 1: need('>', n, K); return rl('>=', n, N(q + 1), r), 'next whole number'
    if x == 2: need('<', n, m); return rl('<=', add(n, O), m, r), 'next whole number'
    if x == 3: return rl('>=', mul(sub(n, K), sub(n, N(q + 1))), Z, r), 'no whole number lies between neighbours'
    if x == 4: a = r.randint(1, s - 1); return rl('/=', add(mul(W, n), N(a)), mul(W, m), r), 'remainder on division'
    if x == 5: return eqrel(c, add(sub(n, m), m), n), 'subtraction is that of numbers of any sign'
    if x == 6: return eqrel(c, mul(div(n, W), W), n), 'division is exact'
    if x == 7: return eqrel(c, mul(div(n, m), m), n), 'division is exact'
    if x == 8: need('<', n, m); return rl('<', sub(n, m), Z, r), 'a difference may be negative'
    if x == 9: need('/=', n, Z); return rl('>=', ab(n), O, r), 'whole numbers other than 0'
    if x == 10: need('>', n, Z); return rl('<=', div(O, n), O, r), 'reciprocal of a positive whole number'
    if x == 11: return rl('/=', div(add(mul(N(2), n), O), N(2)), m, r), 'half an odd number is not whole'
    if x == 12: return eqrel(c, sub(sub(n, m), K), sub(n, add(m, K))), 'differences grouped'
    if x == 13: y = c.var(r.choice(['rat', 'real']), ['x']); need('=', y, div(n, W)); return eqrel(c, mul(W, y), n), 'a whole number over a number is a fraction'
    return eqrel(c, add(div(n, W), div(m, W)), div(add(n, m), W)), 'fractions added'
def f_chains(c):
    r = c.r; x = r.randrange(11); need = c.need; ty = r.choice(['rat', 'real', 'int', 'nat']); u, v, w = (c.var(ty if r.random() < .6 else r.choice(['rat', 'real', 'int']), ['x', 'y', 'z']) for _ in range(3)); a, b = Q(r.randint(1, 6)), Q(r.randint(1, 6))
    if x == 0: o = r.choice([('<=', '<', '<'), ('<', '<=', '<'), ('<=', '<=', '<='), ('<=', '=', '<=')]); need(o[0], u, v); need(o[1], v, w); return rl(o[2], u, w, r), 'order is transitive'
    if x == 1: need('>=', u, Z); need('<=', u, N(a)); need('>=', v, Z); need('<=', v, N(b)); return rl('<=', mul(u, v), N(a * b), r), 'product of bounded numbers'
    if x == 2: need('>=', u, Z); need('>=', v, u); need('>=', w, v); return rl('>=', mul(v, w), pw(u, 2), r), 'products keep the order from 0 on'
    if x == 3: need('=', u, mul(N(a), v)); need('/=', v, Z); return eqrel(c, div(u, v), N(a)), 'given ratio'
    if x == 4: need('=', u, add(v, N(a))); need('=', v, sub(w, N(b))); return eqrel(c, sub(u, w), N(a - b)), 'equations added'
    if x == 5: need('>', u, Z); need('>', v, Z); return rl('>=', div(add(u, v), N(2)), div(mul(N(2), mul(u, v)), add(u, v)), r), 'arithmetic and harmonic mean'
    if x == 6: need('<=', u, v); need('<=', w, Z); return rl('>=', mul(u, w), mul(v, w), r), 'a factor up to 0 reverses the order'
    if x == 7: need('/=', u, v); return rl('>', add(pw(u, 2), pw(v, 2)), mul(N(2), mul(u, v)), r), 'square of a difference that is not 0'
    if x == 8: need('>', u, Z); need('>', v, Z); need('<', u, v); return rl('>', div(O, u), div(O, v), r), 'reciprocals reverse the order of positive numbers'
    if x == 9: need('=', mul(u, v), Z); need('/=', u, Z); return eqrel(c, v, Z), 'a product is 0 only if a factor is'
    need('=', add(u, v), N(a)); need('>=', u, Z); need('>=', v, Z); return rl('<=', mul(u, v), N(a * a / 4), r), 'product of two parts of a number'

RANGED = {'power_sums': f_power_sums, 'telescoping': f_telescoping, 'geometric': f_geometric, 'split_ranges': f_split, 'reindexed': f_reindex, 'end_terms': f_peel, 'empty_and_single': f_empty_single, 'nested': f_nested, 'range_algebra': f_algebra, 'range_inequalities': f_inequalities, 'typed_limits': f_typed_limits, 'same_name': f_same_name}
PLAIN = {'quotients': f_quotients, 'whole_powers': f_powers, 'absolute_values': f_absolute, 'whole_numbers': f_whole_numbers, 'assumption_chains': f_chains}
FAMS = {**RANGED, **PLAIN}
QUOTA = {**{f: (184, 92) for f in RANGED}, 'ground_ranges': (184, 92), **{f: (170, 85) for f in PLAIN}}

# ---------------------------------------------------------------- one small change
WEAK = {'<': '<=', '>': '>=', '<=': '<', '>=': '>'}
def places(t, p=()):
    yield p, t
    for i, x in enumerate(t):
        if isinstance(x, tuple): yield from places(x, p + (i,))
def setat(t, p, x): return x if not p else t[:p[0]] + (setat(t[p[0]], p[1:], x),) + t[p[0] + 1:]
def mutate(c, r):
    c = dict(vars=list(c['vars']), asm=list(c['asm']), con=c['con']); x = r.random()
    if x < .13:
        o = c['con'][0]; new = r.choice({'=': ['<', '>', '/=']}.get(o) or ([WEAK[o]] if o in WEAK else ['='])); c['con'] = (new,) + c['con'][1:]; return c, 'relation %s for %s' % (new, o)
    if x < .3 and c['asm']:
        i = r.randrange(len(c['asm'])); o = c['asm'][i][0]
        if o in WEAK and r.random() < .6: c['asm'][i] = (WEAK[o],) + c['asm'][i][1:]; return c, 'assumption with %s for %s' % (WEAK[o], o)
        del c['asm'][i]; return c, 'assumption left out'
    if x < .42:
        i = r.randrange(len(c['vars'])); v, d = c['vars'][i]; new = {'nat': ['int'], 'int': ['rat', 'real']}.get(d)
        if not new: raise Skip()
        c['vars'][i] = (v, r.choice(new)); return c, '%s of type %s for %s' % (v, c['vars'][i][1], d)
    whole = (tuple(c['asm']), c['con']); ps = [(p, t) for j in (0, 1) for p, t in (((j,) + q, s) for q, s in places_rel(whole[j], j))]
    ps = [(p, t) for p, t in ps if t[0] in ('num', '^', 'big')]
    if not ps: raise Skip()
    p, t = r.choice(ps)
    if t[0] == 'num':
        q = t[1] + r.choice([1, -1])
        if q < 0: raise Skip()
        new, w = ('num', q, t[2]), '%s for %s' % (q, t[1])
    elif t[0] == '^':
        n = t[2] + r.choice([1, -1]) if r.random() < .7 else -t[2]
        if n == t[2] or n == 0 and t[2] == 1: raise Skip()
        new, w = ('^', t[1], n), 'power %d for %d' % (n, t[2])
    else:
        i = r.choice([3, 4]); s = r.choice([1, -1]); new = t[:i] + (plus(t[i], s),) + t[i + 1:]; w = '%s limit moved by %d' % ('lower' if i == 3 else 'upper', s)
    whole = setat(whole, p, new); c['asm'], c['con'] = list(whole[0]), whole[1]; return c, w
def places_rel(x, j):
    if j == 1:
        for i in (1, 2): yield from (((i,) + p, t) for p, t in places(x[i]))
    else:
        for a, y in enumerate(x):
            for i in (1, 2): yield from (((a, i) + p, t) for p, t in places(y[i]))

def simple(e): return sum(abs(q.numerator) + 3 * (q.denominator - 1) + (q < 0) * .5 for q in e.values())
def pick_true(res, r):
    h = sorted((e for e, s in res if s == 'holds'), key=simple); x = [e for e, s in res if s == 'excluded']
    if len(h) < 3 or len(h) + len(x) < 4: raise Skip()
    want = r.randint(4, 8); nx = min(len(x), r.choice([0, 1, 1, 2, 3]), want - 3); out = [h[0], h[-1]]; n = [e for e in h if any(q < 0 for q in e.values())]
    if n: out.append(r.choice(n))
    out += h[1:3] + r.sample(h, min(len(h), 8)); out = distinct(out)[:want - nx]; x.sort(key=simple); ex = distinct(x[:nx // 2 + 1] + r.sample(x, min(len(x), nx)))[:nx]
    if len(out) + len(ex) < 4: ex = distinct(ex + x)[:4 - len(out)]
    if len(out) < 3 or len(out) + len(ex) < 4: raise Skip()
    return [(e, 'holds') for e in out] + [(e, 'excluded') for e in ex]
def distinct(es):
    out = []
    for e in es:
        if e not in out: out.append(e)
    return out
def pick_false(res, r):
    f = sorted((e for e, s in res if s == 'fails'), key=simple); w = f[0]; out = [(e, 'fails') for e in distinct([w] + ([r.choice(f) for _ in range(r.randint(0, 2))]))]
    near = sorted((q for q in res if q[1] != 'fails'), key=lambda q: sum(abs(q[0][v] - w[v]) for v in w)); more = []
    for q in near[:2] + (r.sample(near, 1) if near else []):
        if q not in more: more.append(q)
    return out + more[:r.randint(1, 3)]
def key(c): return repr((c['vars'], [strip(x) for x in c['asm']], strip(c['con'])))
def strip(t): return t[:2] if t[0] == 'num' else tuple(strip(x) if isinstance(x, tuple) else x for x in t)

def run(job):
    fam, part, nf, nt = job; r = random.Random('%d/%s/%d' % (SEED, fam, part)); T, F, seen = [], [], set(); tries = 0
    def keep(l, c, truth, res):
        k = key(c)
        if k in seen: return False
        s = text(c, r)
        if len(s) > MAXCHARS: return False
        seen.add(k); l.append(dict(family=fam, truth=truth, claim=s, points=[{'at': {v: str(q) for v, q in e.items()}, 'status': st} for e, st in res], why=c['why'], key=k)); return True
    while len(T) < nt or len(F) < nf:
        tries += 1
        if tries > 100 * (nt + nf): raise RuntimeError('cannot fill %s: %d %d' % (fam, len(T), len(F)))
        if fam == 'ground_ranges':
            t = len(T) < nt and (len(F) >= nf or r.random() < .4); c = make_ground(r, t); keep(T if t else F, c, 'FT'[t], c['pts']); continue
        x = Ctx(r)
        try: con, why = FAMS[fam](x)
        except (Skip, IndexError): continue
        used = set().union(*(free(q[1]) | free(q[2]) for q in x.asm + [con])); c = dict(vars=[z for z in x.vars if z[0] in used], asm=x.asm, con=con, why=why)
        r.shuffle(c['vars']); r.shuffle(c['asm'])
        if not c['vars']: continue
        res, odd = survey(c, r, 180)
        if any(s == 'fails' for _, s in res): raise AssertionError('not true: %s at %s' % (text(c, r), next(e for e, s in res if s == 'fails')))
        if odd and not (fam in ('typed_limits', 'same_name') and why.split(';')[0] in ('index shifted', 'linearity', 'terms are never negative')): raise AssertionError('limit not whole: ' + text(c, r))
        try: pts = pick_true(res, r)
        except Skip: continue
        if len(T) < nt and not keep(T, c, 'T', pts): continue
        if len(F) >= nf: continue
        ms = []
        for _ in range(9):
            if len(ms) >= 5: break
            try: d, w = mutate(c, r); res, _ = survey(d, r, 110)
            except Skip: continue
            n = sum(s == 'fails' for _, s in res); a = sum(s != 'excluded' for _, s in res)
            if n: d['why'] = 'fails at the first point; a true claim (%s) with one change: %s' % (why, w); ms.append((n / a, len(ms), d, res))
        ms.sort(key=lambda z: z[:2])
        for z in (ms[:1] + (r.sample(ms[1:], 1) if len(ms) > 1 else [])):
            if len(F) < nf: keep(F, z[2], 'F', pick_false(z[3], r))
    return T + F
def main():
    jobs = [(f, p, nf // 4 + (p < nf % 4), nt // 4 + (p < nt % 4)) for f, (nf, nt) in QUOTA.items() for p in range(4)]
    slow = ['nested', 'range_algebra', 'split_ranges', 'same_name', 'end_terms', 'geometric']; jobs.sort(key=lambda j: j[0] not in slow)
    with Pool(4) as pool: parts = pool.map(run, jobs, chunksize=1)
    rows, seen = [], set()
    for c in itertools.chain(*parts):
        k = c.pop('key')
        if k not in seen: seen.add(k); rows.append(c)
    random.Random(SEED).shuffle(rows)
    with open(os.path.join(HERE, 'claims.jsonl'), 'w', encoding='ascii', newline='\n') as f:
        for i, c in enumerate(rows, 1): f.write(json.dumps({'id': 'M%05d' % i, **c}) + '\n')
    print(len(rows), 'claims')
if __name__ == '__main__': main()
