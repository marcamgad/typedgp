#!/usr/bin/env python
"""Second determination of every truth value, from the text in claims.jsonl alone.

Shares no code with gen.py: own reader of the claim language, own arithmetic (fractions, else
mpmath floating point at two precisions that must agree), other arguments for claims with variables.
python verify.py [path of parse.exe]
"""
import collections, hashlib, json, os, random, re, subprocess, sys, time
from fractions import Fraction as F
from math import isqrt, comb, gcd
from multiprocessing import Pool
from mpmath import mp, mpf
import mpmath
if hasattr(sys, 'set_int_max_str_digits'): sys.set_int_max_str_digits(0)
HERE = os.path.dirname(os.path.abspath(__file__))
FUN = {'sin', 'cos', 'exp', 'log', 'sqrt', 'abs', 'zeta'}
TOK = re.compile(r"\s*(?:(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([A-Za-z][A-Za-z0-9_']*)|(<=|>=|/=|!=|=>|[-+*/^()=<>,.:]))")

class Undefined(Exception): pass

class Reader:
    def __init__(self, s):
        self.t = []; i = 0; s = s.rstrip()
        while i < len(s):
            m = TOK.match(s, i)
            if not m: raise SyntaxError(s[i:i + 20])
            a, b, c = m.groups(); i = m.end()
            self.t.append(('n', F(a)) if a else ('w', b) if b else ('s', '/=' if c == '!=' else c))
        self.i = 0
    def pk(self): return self.t[self.i] if self.i < len(self.t) else ('end', None)
    def nx(self): x = self.pk(); self.i += 1; return x
    def eat(self, s):
        if self.pk() == ('s', s): self.i += 1; return True
        return False
    def need(self, s):
        if not self.eat(s): raise SyntaxError('expected %s at %d' % (s, self.i))
    def claim(self):
        vs = []
        if self.pk() == ('w', 'forall'):
            self.nx()
            while True:
                names = []
                while self.pk()[0] == 'w': names.append(self.nx()[1])
                self.need(':'); d = self.nx()[1]; assert d in ('nat', 'int', 'rat', 'real'); vs += [(n, d) for n in names]
                if not self.eat(','): break
            self.need('.')
        rs = [self.rel()]
        while self.eat(','): rs.append(self.rel())
        if self.eat('=>'): con = self.rel()
        else: con = rs.pop(); assert not rs
        assert self.pk()[0] == 'end'
        return vs, rs, con
    def rel(self):
        a = self.sum(); o = self.nx()[1]; assert o in ('=', '/=', '<', '<=', '>', '>='), o
        return o, a, self.sum()
    def sum(self):
        a = self.prod()
        while self.pk() in (('s', '+'), ('s', '-')):
            o = self.nx()[1]; b = self.prod(); a = ('add', a, b if o == '+' else ('mul', ('q', F(-1)), b))
        return a
    def prod(self):
        a = self.un()
        while True:
            k, v = self.pk()
            if (k, v) == ('s', '*'): self.nx(); a = ('mul', a, self.un())
            elif (k, v) == ('s', '/'): self.nx(); a = ('quo', a, self.un())
            elif (k, v) == ('s', '(') or k == 'n' or (k == 'w' and v != 'forall'): a = ('mul', a, self.un())
            else: return a
    def un(self):
        if self.eat('-'): return ('mul', ('q', F(-1)), self.un())
        a = self.atom()
        if self.eat('^'):
            b = self.eat('('); s = -1 if self.eat('-') else 1; k, n = self.nx(); assert k == 'n' and n.denominator == 1
            if b: self.need(')')
            return ('pow', a, s * int(n))
        return a
    def atom(self):
        k, v = self.nx()
        if k == 'n': return ('q', v)
        if (k, v) == ('s', '('): a = self.sum(); self.need(')'); return a
        assert k == 'w', (k, v)
        if v in ('pi', 'e'): return (v,)
        if v in ('sum', 'prod'):
            self.need('('); i = self.nx()[1]; self.need('='); lo = self.sum(); self.need('.'); self.need('.'); hi = self.sum(); self.need(','); b = self.sum(); self.need(')')
            return ('range', v, i, lo, hi, b)
        if v in FUN: self.need('('); a = self.sum(); self.need(')'); return ('f', v, a)
        return ('v', v)

# ------------------------------------------------------------- values, method B: balls (centre, radius) on mpmath mp numbers
peak = [0]
def tomp(x): return mpf(x.numerator) / mpf(x.denominator) if isinstance(x, F) else x.m if isinstance(x, Ball) else x
class Ball:
    """centre m and radius r: the true value is within r of m. Each rounding adds 2^(8-p)*|m|."""
    __slots__ = ('m', 'r')
    def __init__(self, m, r=0): self.m = m; self.r = r + mp.ldexp(abs(m), 8 - mp.prec)
    def zero(self): return abs(self.m) <= self.r
def ball(x): return x if isinstance(x, Ball) else Ball(tomp(x))
def seen(x):
    if isinstance(x, F):
        m = abs(x.numerator).bit_length() - x.denominator.bit_length() if x else 0
        if x.numerator.bit_length() > 16700 or x.denominator.bit_length() > 16700: raise OverflowError
    else: m = mpmath.mag(x.m) if not x.zero() else 0
    if abs(m) > peak[0]: peak[0] = abs(int(m))
    if abs(m) > 16700: raise OverflowError
    return x
def root(q):
    if q < 0: raise Undefined('sqrt')
    a, b = isqrt(q.numerator), isqrt(q.denominator)
    return F(a, b) if a * a == q.numerator and b * b == q.denominator else None
def bern(n, memo={}):
    """Bernoulli numbers by the Akiyama-Tanigawa scheme"""
    if n not in memo:
        a = [0] * (n + 1)
        for m in range(n + 1):
            a[m] = F(1, m + 1)
            for j in range(m, 0, -1): a[j - 1] = j * (a[j - 1] - a[j])
        memo[n] = a[0]
    return memo[n]
def zetaval(x):
    if isinstance(x, Ball):
        c = zetaval_mp(x.m); return Ball(c, 2 * abs(zetaval_mp(x.m - x.r) - zetaval_mp(x.m + x.r)) + mp.ldexp(abs(c) + 1, 40 - mp.prec))
    if x == 1: raise Undefined('zeta')
    if x.denominator == 1 and x <= 0:
        n = int(-x)
        if n == 0: return F(-1, 2)
        if n % 2 == 0: return F(0)
        return -bern(n + 1) / (n + 1)
    if x < 0:                               # functional equation, unlike method A
        y = tomp(1 - x); c = 2 * (2 * mp.pi) ** (-y) * mp.cos(mp.pi * y / 2) * mp.gamma(y) * mp.zeta(y)
    elif x.denominator == 1 and x % 2 == 0 and x < 90: n = int(x); c = abs(tomp(bern(n))) * (2 * mp.pi) ** n / (2 * mp.factorial(n))
    else: c = zetaval_mp(tomp(x))
    return Ball(c, mp.ldexp(abs(c) + 1, 40 - mp.prec))
def zetaval_mp(y): return mp.altzeta(y) / (1 - mpf(2) ** (1 - y))
def times(a, b): return Ball(a.m * b.m, abs(a.m) * b.r + abs(b.m) * a.r + a.r * b.r)
def inverse(b):
    if b.zero(): raise Undefined('division, or too coarse')
    return Ball(1 / b.m, b.r / (abs(b.m) * (abs(b.m) - b.r)))
def ev(t, e): return seen(ev_(t, e))
def ev_(t, e):
    o = t[0]
    if o == 'q': return t[1]
    if o == 'v': return e[t[1]]
    if o == 'pi': return Ball(+mp.pi)
    if o == 'e': return Ball(+mp.e)
    if o in ('add', 'mul', 'quo'):
        a, b = ev(t[1], e), ev(t[2], e)
        if o == 'quo' and isinstance(b, F) and b == 0: raise Undefined('division')
        if isinstance(a, F) and isinstance(b, F): return a + b if o == 'add' else a * b if o == 'mul' else a / b
        if o == 'mul' and any(isinstance(z, F) and z == 0 for z in (a, b)): return F(0)
        a, b = ball(a), ball(b)
        return Ball(a.m + b.m, a.r + b.r) if o == 'add' else times(a, b if o == 'mul' else inverse(b))
    if o == 'pow':
        a, n = ev(t[1], e), t[2]
        if isinstance(a, F):
            if a == 0 and n <= 0: raise Undefined('power')
            if max(a.numerator.bit_length(), a.denominator.bit_length()) * abs(n) > 40000: raise OverflowError
            return a ** n
        if n <= 0 and a.zero(): raise Undefined('power, or too coarse')
        c = Ball(mpf(1))
        for bit in bin(abs(n))[2:]:
            c = times(c, c)
            if bit == '1': c = times(c, a)
        return inverse(c) if n < 0 else c
    if o == 'range':
        lo, hi = ev(t[3], e), ev(t[4], e); assert lo.denominator == hi.denominator == 1
        if hi - lo > 199: raise OverflowError
        acc = F(0) if t[1] == 'sum' else F(1)
        for i in range(int(lo), int(hi) + 1):
            v = ev(t[5], dict(e, **{t[2]: F(i)}))
            if isinstance(v, F) and isinstance(acc, F): acc = acc + v if t[1] == 'sum' else acc * v
            else: v, acc = ball(v), ball(acc); acc = Ball(acc.m + v.m, acc.r + v.r) if t[1] == 'sum' else times(acc, v)
            seen(acc)
        return acc
    f, a = t[1], ev(t[2], e)
    if f == 'zeta': return zetaval(a)
    if isinstance(a, F):
        if f == 'abs': return abs(a)
        if f == 'sqrt':
            r = root(a)
            if r is not None: return r
        if f == 'log':
            if a <= 0: raise Undefined('log')
            if a == 1: return F(0)
        if a == 0: return F(0) if f == 'sin' else F(1)
        a = Ball(tomp(a))
    if f == 'abs': return Ball(abs(a.m), a.r)
    if f in ('sqrt', 'log'):
        if a.m <= a.r: raise Undefined(f + ', or too coarse')
        return Ball(mp.sqrt(a.m), a.r / mp.sqrt(a.m)) if f == 'sqrt' else Ball(mp.log(a.m), a.r / (a.m - a.r))
    if f == 'exp':
        if abs(a.m) > 12000 or a.r > 1: raise OverflowError
        c = mp.exp(a.m); return Ball(c, 2 * c * a.r)
    if a.r > 1: return Ball(mpf(0), mpf(1))
    return Ball(getattr(mp, f)(a.m), a.r)
def uses(t, name): return any(x == name or isinstance(x, tuple) and uses(x, name) for x in t)

LEVELS = ((250, 330), (1200, 1450), (3000, 3300), (9500, 9900), (13000, 13500))
def order(a, b, e=None, top=3000):
    """-1, 0, 1 for a against b, and how: 'exact', 'two precisions' or 'not separated'"""
    e = e or {}
    if uses((a, b), 'zeta'): top = min(top, 1600)
    trouble = None; good = 0; sharp = False
    for p, q in LEVELS:
        if p > top and (sharp or uses((a, b), 'zeta')): break       # go on while the balls are too wide to mean anything
        d = []
        try:
            for w in (p, q):
                with mp.workprec(w):
                    x, y = ev(a, e), ev(b, e)
                    if isinstance(x, F) and isinstance(y, F): return (x > y) - (x < y), 'exact'
                    x, y = ball(x), ball(y); z = Ball(x.m - y.m, x.r + y.r); d.append(0 if z.zero() else 1 if z.m > 0 else -1)
                    if not d[-1]: small = mp.ldexp(z.r, 100); sharp = small < max(abs(x.m), abs(y.m)) or (p >= 13000 and small < 1); break
        except (Undefined, OverflowError, ValueError) as u: trouble = u; continue
        good += 1
        if d[-1]: assert d[0] == d[1]; return d[1], 'two precisions'
    if not good: raise trouble
    assert sharp, 'overlap too wide to mean anything'
    return 0, 'not separated'
def true_at(rel, e=None, top=3000):
    s, how = order(rel[1], rel[2], e, top)
    return {'=': s == 0, '/=': s != 0, '<': s < 0, '<=': s <= 0, '>': s > 0, '>=': s >= 0}[rel[0]], how

# ------------------------------------------------------------- claims with variables, true
def rat(t, vs):
    """term -> (numerator, denominator), polynomials {exponents: Fraction}"""
    o = t[0]; z = (0,) * len(vs)
    def times(a, b):
        c = {}
        for x, p in a.items():
            for y, q in b.items(): k = tuple(map(sum, zip(x, y))); c[k] = c.get(k, F(0)) + p * q
        return {k: v for k, v in c.items() if v}
    def plus(a, b):
        c = dict(a)
        for k, v in b.items(): c[k] = c.get(k, F(0)) + v
        return {k: v for k, v in c.items() if v}
    if not any(uses((t,), ('v', v)) for v in vs):
        c = ev(t, {}); assert isinstance(c, F); return ({z: c} if c else {}), {z: F(1)}
    if o == 'v': return {tuple(int(v == t[1]) for v in vs): F(1)}, {z: F(1)}
    if o == 'pow':
        n, d = rat(t[1], vs); assert t[2] > 0; N, D = n, d
        for _ in range(t[2] - 1): N, D = times(N, n), times(D, d)
        return N, D
    assert o in ('add', 'mul', 'quo'), o
    (a, b), (c, d) = rat(t[1], vs), rat(t[2], vs)
    if o == 'mul': return times(a, c), times(b, d)
    if o == 'quo': assert c; return times(a, d), times(b, c)
    assert o == 'add'; return plus(times(a, d), times(c, b)), times(b, d)
def difference(con, vs):
    n, d = rat(('add', con[1], ('mul', ('q', F(-1)), con[2])), vs); return n, d

def t_poly(vs, asm, con, rnd):
    assert not asm and con[0] in ('=', '<=', '>='); assert difference(con, [v for v, _ in vs])[0] == {}; return 'expanded: difference is the zero polynomial'
def t_quad(vs, asm, con, rnd):
    names = [v for v, _ in vs]; P, D = difference(con, names); z = (0,) * len(vs); assert set(D) == {z} and not asm; op = con[0]
    P = {k: v / D[z] for k, v in P.items()}
    if op in ('<', '<='): P = {k: -v for k, v in P.items()}; op = {'<': '>', '<=': '>='}[op]
    if op == '/=' and P[(2,) + z[1:]] < 0: P = {k: -v for k, v in P.items()}
    g = lambda *k: P.get(k, F(0))
    if len(vs) == 1:
        a, b, c = g(2), g(1), g(0); assert a > 0 and set(P) <= {(0,), (1,), (2,)}; disc = b * b - 4 * a * c
        if disc < 0 or (disc == 0 and op == '>='): return 'discriminant'
        assert vs[0][1] in ('int', 'nat') and op == '>='; f = (-b / (2 * a)).__floor__(); assert all(a * n * n + b * n + c >= 0 for n in (f, f + 1)); return 'least at the whole numbers next to the vertex'
    assert all(sum(k) <= 2 for k in P); a, b, c, d, e, f = g(2, 0), g(1, 1) / 2, g(0, 2), g(1, 0) / 2, g(0, 1) / 2, g(0, 0)
    det = a * (c * f - e * e) - b * (b * f - e * d) + d * (b * e - c * d); assert a > 0 and a * c - b * b > 0 and (det > 0 or det == 0 and op == '>='); return 'principal minors'
def t_extremum(vs, asm, con, rnd):
    """numerical search for the extreme value at high precision, against the claimed constant"""
    v = vs[0][0]; op, a, b = con; f, c = (a, b) if uses((a,), ('v', v)) else (b, a); f_on_left = f is a; low = (op[0] == '>') == f_on_left
    trig = uses((f,), 'sin') or uses((f,), 'cos'); positive = bool(asm) or uses((f,), 'log')
    with mp.workprec(1100):
        def at(u):
            x = mp.exp(u) if positive else mp.sinh(u) if not trig else u
            y = tomp(evq(f, {v: x})); return -y if low else y
        lo, hi = (mpf(-1700), mpf(1700)) if not trig else (None, None)
        if trig: k = max(range(200), key=lambda i: at(mpf(i) / 30)); lo, hi = mpf(k - 2) / 30, mpf(k + 2) / 30
        phi = (mp.sqrt(5) - 1) / 2; x1, x2 = hi - phi * (hi - lo), lo + phi * (hi - lo); y1, y2 = at(x1), at(x2)
        for _ in range(620 if not trig else 560):
            if y1 < y2: lo, x1, y1 = x1, x2, y2; x2 = lo + phi * (hi - lo); y2 = at(x2)
            else: hi, x2, y2 = x2, x1, y1; x1 = hi - phi * (hi - lo); y1 = at(x1)
        best = max(y1, y2); C = tomp(ev(c, {})); C = -C if low else C
        assert best < C and C - best > (abs(C) + abs(best)) * mpf(2) ** -800, 'extreme value'
        return 'numerical search for the extreme value'
def evq(t, e):
    """like ev without the size limits (search far from the extremum)"""
    o = t[0]
    if o == 'q': return tomp(t[1])
    if o == 'v': return e[t[1]]
    if o in ('pi', 'e'): return +getattr(mp, o)
    if o == 'range': return tomp(ev(t, {}))
    if o == 'pow': return evq(t[1], e) ** t[2]
    if o == 'f':
        if t[1] == 'abs': return abs(evq(t[2], e))
        return getattr(mp, t[1])(evq(t[2], e))
    a, b = evq(t[1], e), evq(t[2], e); return a + b if o == 'add' else a * b if o == 'mul' else a / b
def t_sums(vs, asm, con, rnd):
    v, d = vs[0]
    if asm:
        assert len(asm) == 1 and asm[0][0] == '<=' and asm[0][1] == ('v', v); N = int(ev(asm[0][2], {})); assert all(true_at(con, {v: F(n)}) == (True, 'exact') for n in range(-1 if d == 'int' else 0, N + 1)); return 'every case up to n = %d' % N
    assert con[0] in ('=', '<=', '>=') and d == 'nat'; assert all(order(con[1], con[2], {v: F(n)}) == (0, 'exact') for n in range(41)); return 'equal at n = 0..40, more points than the unknowns in either form'
def t_growth(vs, asm, con, rnd):
    v = vs[0][0]; (o, a, b), = asm; assert a == ('v', v); N = int(ev(b, {})) + (o == '>'); assert o in ('>', '>='); assert con[0] in ('>', '>='); last = None; k = 0
    for n in range(N, 200):
        try: x, y = ev(con[1], {v: F(n)}), ev(con[2], {v: F(n)})
        except OverflowError: break
        assert x > y or (x == y and con[0] == '>='); q = x / y; assert last is None or q >= last; last = q; k += 1
    assert k > 5; return 'every case for %d values of n, with non-decreasing quotient' % k
def t_whole(vs, asm, con, rnd):
    names = [v for v, _ in vs]
    if asm:
        (o, a, b), = asm; c = ev(b, {}); assert o == '>' and a == ('v', names[0]) and c.denominator == 1 and con[0] == '>=' and c > 0; assert all(true_at(con, {names[0]: c + i}) == (True, 'exact') for i in (1, 2, 3, 10, 10 ** 9)); return 'at the least whole number allowed; left side increases'
    assert con[0] == '/='; P, D = difference(con, names); z = (0,) * len(names); assert set(D) == {z}; P = {k: x / D[z] for k, x in P.items()}
    if len(names) == 1:
        e = max(P)[0]; assert set(P) == {(e,), (0,)}; q = -P[(0,)] / P[(e,)]
        if e == 2: assert root(q) is None; return 'not a square'
        assert e == 3 and q.denominator == 1 and vs[0][1] in ('nat', 'int'); lo, hi = 0, 1 << (q.numerator.bit_length() // 3 + 2)
        while lo < hi:
            m = (lo + hi) // 2
            if m ** 3 < q: lo = m + 1
            else: hi = m
        assert lo ** 3 != q; return 'not a cube'
    assert all(d == 'int' for _, d in vs) and all(x.denominator == 1 for x in P.values()); c = int(P.get(z, 0)); ks = [k for k in P if k != z]
    if all(sum(k) == 1 for k in ks): g = gcd(*[int(P[k]) for k in ks]); assert c % g; return 'gcd'
    (e, k1), = [(max(k), k) for k in ks if sum(k) > 1]; (k2,) = [k for k in ks if sum(k) == 1]; assert abs(P[k1]) == 1 and k1.index(e) != k2.index(1); M = int(P[k2]); s = int(P[k1])
    for p in (3, 4, 5, 7, 9, 11, 13, 16):
        if M % p == 0 and all((s * x ** e + c) % p for x in range(p)): return 'remainders on division by %d' % p
    raise AssertionError('remainders')
def t_monotone(vs, asm, con, rnd):
    """f is followed from x = A to the limit at infinity; x occurs once, every step is monotone between the two ends"""
    v = vs[0][0]; (o, a, b), = asm; assert a == ('v', v) and o in ('>', '>='); A = ev(b, {}); op, f, c = con; assert op in ('<', '<=', '>', '>='); inf = mp.inf
    with mp.workprec(3000):
        def ends(t):
            if not uses((t,), ('v', v)): x = tomp(ev(t, {})); return x, x
            k = t[0]
            if k == 'v': return tomp(A), inf
            if k in ('add', 'mul', 'quo'):
                (p, q), (r, s) = ends(t[1]), ends(t[2])
                if k == 'add': return p + r, q + s
                if k == 'mul': assert p == q or r == s; assert not (p == q == 0 or r == s == 0); return p * r, q * s
                assert r > 0 and s >= 0 or r == s != 0; assert s != 0 or q > 0
                return p / r, (mpf(0) if s == inf else inf if s == 0 else q / s)
            p, q = ends(t[1] if k == 'pow' else t[2])
            if k == 'pow': assert p > 0 and q >= 0 and t[2] > 0; return p ** t[2], q ** t[2]
            g = t[1]
            if g == 'exp': return mp.exp(p), inf if q == inf else mpf(0) if q == -inf else mp.exp(q)
            assert p > 0 and q >= 0
            if g == 'sqrt': return mp.sqrt(p), mp.sqrt(q)
            assert g == 'log'; return mp.log(p), inf if q == inf else -inf if q == 0 else mp.log(q)
        p, q = ends(f)
    s, how = order(f, c, {v: A}); up = op[0] == '>'; assert (q > p) == up, 'direction'
    if s == 0: assert how == 'exact' and (op in ('>=', '<=') or o == '>')
    else: assert (s > 0) == up
    return 'followed from x = A to infinity'
def t_functions(vs, asm, con, rnd):
    ok = 0; base = [F(0), F(1), F(-1), F(1, 2), F(-7, 3), F(10), F(355, 113), F(-1, 1000)]; tries = 0
    ts = []
    def lin(t):                              # the linear arguments, to aim samples at moderate values of them
        if isinstance(t, tuple):
            if t and t[0] in ('add', 'mul', 'v'):
                for w, _ in vs:
                    try:
                        n, d = rat(t, [w])
                        if set(d) == {(0,)} and set(n) <= {(0,), (1,)} and (1,) in n: ts.append((w, n[(1,)] / d[(0,)], n.get((0,), F(0)) / d[(0,)]))
                    except (AssertionError, KeyError, ValueError): pass
            for x in t: lin(x)
    lin(con)
    while ok < 14 and tries < 200:
        tries += 1; e = {}
        for w, d in vs:
            x = rnd.choice(base) * rnd.choice([1, 1, 1, F(3, 2), 40]); mine = [z for z in ts if z[0] == w]
            if d == 'int': x = F(rnd.randint(-30, 30))
            elif mine and rnd.random() < .85: _, a, b = rnd.choice(mine); x = (x - b) / a
            e[w] = x
        try:
            if not all(true_at(z, e, 1200)[0] for z in asm): continue
            assert true_at(con, e, 1200)[0], 'fails at %s' % e
        except (Undefined, OverflowError): continue
        ok += 1
    assert ok >= 5, 'too few samples'; return 'no failure at %d sample points (1200 bits)' % ok
TRUE = dict(v_poly_identity=t_poly, v_quadratic=t_quad, v_extremum=t_extremum, v_natural_sums=t_sums, v_growth=t_growth, v_whole_numbers=t_whole, v_monotone=t_monotone, v_functions=t_functions)

def decide(c, top=3000):
    """(truth found, how)"""
    vs, asm, con = Reader(c['claim']).claim(); peak[0] = 0
    if not vs:
        hs = [true_at(a, None, top) for a in asm]
        # both sides of a claim without variables must be defined, even under a false assumption
        t, how = true_at(con, None, top)
        if any(h[1] == 'not separated' for h in hs): how = 'not separated'
        return ('T' if t or not all(h[0] for h in hs) else 'F'), how
    if c['truth'] == 'T': return 'T', TRUE[c['family']](vs, asm, con, random.Random(c['id']))
    m = re.match(r'witness: x = sqrt\((\d+)\)', c['why'])
    if m:
        d = int(m[1]); P, D = difference(con, ['x']); assert con[0] == '/=' and D == {(0,): F(1)} and P in ({(2,): F(1), (0,): F(-d)}, {(2,): F(-1), (0,): F(d)}) and vs[0][1] == 'real' and d > 0
        assert all(a == ('>', ('v', 'x'), ('q', F(0))) for a in asm); return 'F', 'x^2 - d = 0 at sqrt(d)'
    w = {n: F(x) for n, x in re.findall(r"(\w+) = (-?\d+(?:/\d+)?)(?=[,;])", c['why'].split('; ')[0] + ';')}; assert set(w) == {n for n, _ in vs}, 'witness'
    for n, d in vs: assert d in ('real', 'rat') or w[n].denominator == 1 and (d == 'int' or w[n] >= 0), 'type'
    for a in asm: h = true_at(a, w, top); assert h[0] and h[1] != 'not separated', 'assumption'
    t, how = true_at(con, w, top); return 'TF'[not t], how
def work(c):
    t0 = time.time()
    try:
        try: t, how = decide(c)
        except (Undefined, OverflowError): t, how = None, 'not separated'
        if how == 'not separated':
            built = 'equal by construction' in c['why']
            if t != c['truth'] or not built or '=>' in c['claim'] and not c['claim'].startswith('forall'): t, how = decide(c, 13000)
            assert how != 'not separated' or built or '=>' in c['claim'], 'a strict difference is claimed but not confirmed'
            if how == 'not separated' and not built: how = 'an assumption not separated'
    except Exception as x: t, how = '?', '%s: %s' % (type(x).__name__, x)
    return c['id'], t, how, peak[0], time.time() - t0

def main():
    raw = open(os.path.join(HERE, 'claims.jsonl'), 'rb').read(); cs = [json.loads(l) for l in raw.decode('ascii').splitlines()]; bad = 0
    exe = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'parse', 'parse.exe')
    out = subprocess.run([exe], input='\n'.join(c['claim'] for c in cs) + '\n', capture_output=True, text=True).stdout.splitlines()
    print('parse.exe: %d lines, %d ok' % (len(out), sum(x == 'ok' for x in out)))
    print('claims %d, distinct texts %d, distinct after parsing %d, ids %d, longest %d' % (len(cs), len({c['claim'] for c in cs}), len({repr(Reader(c['claim']).claim()) for c in cs}), len({c['id'] for c in cs}), max(len(c['claim']) for c in cs)))
    def powers(t): return max(([abs(t[2])] if t[0] == 'pow' else []) + [powers(x) for x in t if isinstance(x, tuple) and x] + [0])
    print('largest exponent after ^ %d, in exponent notation %d' % (max(powers(r[1:]) for c in cs for r in (lambda k: k[1] + [k[2]])(Reader(c['claim']).claim())), max(abs(int(e)) for c in cs for e in re.findall(r'(?<![A-Za-z_])\d[eE]([+-]?\d+)', c['claim']))))
    gaps = collections.Counter((c['truth'], 'equal' if 'left = right' in c['why'] or 'equal by' in c['why'] or 'right = left' in c['why'] else (lambda g: 'gap 10^-%s' % ('0..2' if g < 3 else '3..14' if g < 15 else '15..22' if g < 23 else '23..80' if g < 81 else '81..'))(-int(re.findall(r'gap about 10\^(-?\d+)', c['why'])[-1]))) for c in cs if c['huge'] and not c['claim'].startswith('forall') and '=>' not in c['claim'])
    print('huge claims without variables, by relative gap:', sorted(gaps.items()))
    with Pool(4) as p: res = p.map(work, cs, chunksize=8)
    hows = collections.Counter(); by = {c['id']: c for c in cs}; mags = collections.Counter()
    for i, t, how, pk, _ in res:
        c = by[i]; k = 'variables' if c['claim'].startswith('forall') else 'ground'
        if t != c['truth']: bad += 1; print('DISAGREE', i, c['family'], c['truth'], t, how, c['claim'][:300], '##', c['why'][:200])
        else: hows[(k, c['truth'], re.sub(r'\d+', 'N', how))] += 1
        if k == 'ground' or c['truth'] == 'F':
            if (pk >= 54) != c['huge'] and abs(pk - 53) > 1: print('size', i, pk, c['huge'], c['claim'][:200])
            d = pk * .30103; mags[(c['truth'], '<16' if d < 16 else '16-45' if d < 46 else '46-290' if d < 291 else '291-335' if d < 336 else '336-1300' if d < 1300 else '1300-5000')] += 1
    print('disagreements', bad)
    for k, n in sorted(hows.items()): print('%6d %s' % (n, ' | '.join(k)))
    print('largest |log10| of a value met:'); [print('%6d %s %s' % (n, *k)) for k, n in sorted(mags.items())]
    tab = collections.Counter((c['family'], c['truth'], c['huge']) for c in cs)
    print('%-20s %8s %8s %8s %8s' % ('family', 'F huge', 'F', 'T huge', 'T'))
    for f in sorted({c['family'] for c in cs}): print('%-20s %8d %8d %8d %8d' % (f, *(tab[f, t, h] for t in 'FT' for h in (True, False))))
    print('%-20s %8d %8d %8d %8d' % ('all', *(sum(tab[f, t, h] for f in {c['family'] for c in cs}) for t in 'FT' for h in (True, False))))
    g = [c for c in cs if c['huge']]; print('huge without variables: %d of %d' % (sum(not c['claim'].startswith('forall') for c in g), len(g)))
    rel = collections.Counter((Reader(c['claim']).claim()[2][0], c['truth']) for c in cs); print('relations', dict(sorted(rel.items())))
    print('slowest', sorted(((round(r[4], 1), r[0]) for r in res), reverse=True)[:5]); print('sha256 claims.jsonl', hashlib.sha256(raw).hexdigest()); print('sha256 gen.py', hashlib.sha256(open(os.path.join(HERE, 'gen.py'), 'rb').read()).hexdigest())
if __name__ == '__main__': main()
