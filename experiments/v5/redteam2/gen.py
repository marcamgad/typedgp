#!/usr/bin/env python
"""Claims with known truth values, for a hostile test of a claim checker.

Deterministic: python gen.py  ->  claims.jsonl next to this file.
Truth is decided by exact fractions, else by mpmath interval arithmetic at two
precisions, else (identities, claims with variables) by construction; see README.md.
"""
import json, os, random, re, sys
from fractions import Fraction as Q
from math import gcd, isqrt
from multiprocessing import Pool
import mpmath
from mpmath import iv, mp

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)
SEED = 20261228
HERE = os.path.dirname(os.path.abspath(__file__))
MAXBITS = 16610           # 10^5000
MAXEXP = 5000
MAXCHARS = 6000
HUGE = 2 ** 53            # a value of this size or more, or its reciprocal or less, makes a claim "huge"

class Bad(Exception):
    """undefined, too large, or not decidable here: the claim is dropped"""

# ---------------------------------------------------------------- terms
# ('num',Q>=0,text) ('pi',) ('e',) ('var',v) ('neg',a) (op,a,b) ('^',a,n) ('fn',f,a) ('big',op,k,lo,hi,body)
PI, E = ('pi',), ('e',)
def add(a, b): return ('+', a, b)
def sub(a, b): return ('-', a, b)
def mul(a, b): return ('*', a, b)
def div(a, b): return ('/', a, b)
def neg(a): return ('neg', a)
def pw(a, n): return ('^', a, n)
def fn(f, a): return ('fn', f, a)
def var(v): return ('var', v)
def big(op, k, lo, hi, body): return ('big', op, k, lo, hi, body)
def exp(a): return fn('exp', a)
def log(a): return fn('log', a)
def sqrt(a): return fn('sqrt', a)
def sin(a): return fn('sin', a)
def cos(a): return fn('cos', a)
def abs_(a): return fn('abs', a)
def I(n): return neg(I(-n)) if n < 0 else ('num', Q(n), str(n))

def decimal_places(q):
    """least d with q*10^d whole, or None"""
    d, a, b = q.denominator, 0, 0
    while d % 2 == 0: d //= 2; a += 1
    while d % 5 == 0: d //= 5; b += 1
    return max(a, b) if d == 1 else None

def sci(m, k, r):
    """literal for m*10^k (m >= 0 whole), scientific notation"""
    s = str(m)
    c = r.random()
    if c < .5 and len(s) > 1:
        s, k = s[0] + '.' + s[1:], k + len(s) - 1
    if abs(k) > MAXEXP: raise Bad()
    return s + r.choice('eeeE') + (r.choice(['', '', '+']) if k >= 0 else '') + str(k)

def num(q, r=None, plain=False):
    """a term with exactly the value q, written in one of several ways"""
    q = Q(q)
    if q < 0: return neg(num(-q, r, plain))
    if r is None or plain:
        if q.denominator == 1: return ('num', q, str(q.numerator))
        d = decimal_places(q)
        if d is not None and d <= 60:
            s = str(q.numerator * 10 ** d // q.denominator).rjust(d + 1, '0')
            return ('num', q, s[:-d] + '.' + s[-d:])
        return div(num(q.numerator), num(q.denominator))
    d = decimal_places(q)
    if d is None or (d > 0 and r.random() < .15):
        return div(num(q.numerator, r), num(q.denominator, r))
    m, k = q.numerator * 10 ** d // q.denominator, -d
    while m and m % 10 == 0: m //= 10; k += 1
    if q == 0: return ('num', q, '0')
    c = r.random()
    if c < .25 and abs(k) > 3: return ('num', q, sci(m, k, r))
    if abs(k) > 5 and (c < .75 or abs(k) > 1200):
        p = pow10(k, r)
        return p if m == 1 else (mul(num(m), p) if r.random() < .7 else mul(p, num(m)))
    if k >= 0: return ('num', q, str(q.numerator))
    s = str(m).rjust(-k + 1, '0')
    return ('num', q, s[:k] + '.' + s[k:])

def pow10(k, r):
    """10^k in one of many spellings"""
    c = r.randrange(14)
    ak = abs(k)
    if ak > MAXEXP: raise Bad()
    T = I(10)
    if c <= 3 or ak < 4: return pw(T, k)
    if c == 4: return ('num', Q(10) ** k, '1e%d' % k)
    if c == 5: i = r.randrange(1, ak); s = 1 if k > 0 else -1; return mul(pw(T, s * i), pw(T, k - s * i))
    if c == 6: i = r.randrange(1, max(2, min(600, MAXEXP - ak))); return div(pw(T, k + i), pw(T, i))
    if c == 7: return div(I(1), pw(T, -k))
    if c == 8:
        for p in (r.choice([2, 3, 4, 5, 7]), 2, 3, 5):
            if ak % p == 0: return pw(pw(T, k // p), p)
        return mul(pw(pw(T, k // 2), 2), pw(T, k - 2 * (k // 2)))
    if c == 9: return mul(pw(I(2), k), pw(I(5), k))
    if c == 10 and ak <= 700:
        return ('num', Q(10) ** k, str(10 ** k) if k > 0 else '0.' + '0' * (ak - 1) + '1')
    if c == 11:
        for n in (r.randrange(2, 60), 10, 7, 5, 3, 2):
            if ak % n == 0: return big('prod', r.choice('ijk'), I(1), I(n), pw(T, k // n))
    if c == 12: return pw(('num', Q(1, 10), '0.1'), -k)
    if c == 13 and ak % 2 == 0: return sqrt(pw(T, 2 * k)) if 2 * ak <= MAXEXP else pw(I(100), k // 2)
    return pw(T, k)

# ---------------------------------------------------------------- writing
def render(t, r):
    def at(p, t):
        q, s = shown(t)
        return '(' + s + ')' if q < p or (q < 5 and r.random() < .04) else s
    sp = r.choice([' ', ' ', ''])
    def shown(t):
        o = t[0]
        if o == 'num': return 5, t[2]
        if o == 'pi': return 5, 'pi'
        if o == 'e': return 5, 'e'
        if o == 'var': return 5, t[1]
        if o == 'neg': return 3, '-' + at(4, t[1])
        if o in '+-': return 1, at(1, t[1]) + ' ' + o + ' ' + at(2, t[2])
        if o == '*':
            a, b = at(2, t[1]), at(3, t[2])
            if r.random() < .12 and (b[0].isalpha() or b[0] == '('): return 2, a + ' ' + b
            return 2, a + sp + '*' + sp + b
        if o == '/': return 2, at(2, t[1]) + sp + '/' + sp + at(3, t[2])
        if o == '^':
            n = str(t[2])
            if (t[2] < 0 and r.random() < .5) or r.random() < .05: n = '(' + n + ')'
            return 4, at(5, t[1]) + '^' + n
        if o == 'fn': return 5, t[1] + '(' + at(0, t[2]) + ')'
        return 5, '%s(%s = %s .. %s, %s)' % (t[1], t[2], at(0, t[3]), at(0, t[4]), at(0, t[5]))
    return at(0, t)

def rel_text(rel, r):
    o, a, b = rel
    if o == '/=' and r.random() < .15: o = '!='
    return render(a, r) + ' ' + o + ' ' + render(b, r)

# ---------------------------------------------------------------- values, method A
class Eval:
    """exact fractions as far as they go, then outward-rounded intervals"""
    zcache = {}
    def __init__(self, prec):
        self.p = prec; self.lo = self.hi = 0.0     # extreme log2 of the sizes met
    def note(self, v):
        if isinstance(v, Q):
            if v:
                n, d = v.numerator.bit_length(), v.denominator.bit_length()
                if n > MAXBITS or d > MAXBITS: raise Bad()
                m = n - d
                self.lo = min(self.lo, m); self.hi = max(self.hi, m)
        else:
            a, b = v._mpi_
            for z in (a, b):
                if z[1]:
                    m = z[2] + z[3]
                    if abs(m) > MAXBITS: 
                        if z is b or m > 0: raise Bad()
                        continue
                    self.hi = max(self.hi, m)
                    if not (v.a <= 0 <= v.b): self.lo = min(self.lo, m)
        return v
    def iv(self, v):
        return iv.mpf(v.numerator) / iv.mpf(v.denominator) if isinstance(v, Q) else v
    def go(self, t, env):
        return self.note(self.go_(t, env))
    def go_(self, t, env):
        o = t[0]
        if o == 'num': return t[1]
        if o == 'pi': return +iv.pi
        if o == 'e': return iv.exp(iv.mpf(1))
        if o == 'var': return env[t[1]]
        if o == 'neg': return -self.go(t[1], env)
        if o in ('+', '-', '*', '/'):
            a, b = self.go(t[1], env), self.go(t[2], env)
            if o == '/':
                if isinstance(b, Q):
                    if b == 0: raise Bad()
                elif b.a <= 0 <= b.b: raise Bad()
            if not (isinstance(a, Q) and isinstance(b, Q)):
                if o == '*' and (a == 0 and isinstance(a, Q) or b == 0 and isinstance(b, Q)): return Q(0)
                a, b = self.iv(a), self.iv(b)
            return a + b if o == '+' else a - b if o == '-' else a * b if o == '*' else a / b
        if o == '^':
            a, n = self.go(t[1], env), t[2]
            if abs(n) > MAXEXP: raise Bad()
            if isinstance(a, Q):
                if a == 0:
                    if n <= 0: raise Bad()        # 0^0 is avoided altogether
                    return a
                if (max(a.numerator.bit_length(), a.denominator.bit_length()) - 1) * abs(n) > MAXBITS: raise Bad()
                return a ** n
            if n <= 0 and a.a <= 0 <= a.b: raise Bad()
            return self.ipow(a, n)
        if o == 'fn': return self.fn(t[1], self.go(t[2], env))
        _, op, k, lo, hi, body = t
        lo, hi = self.go(lo, env), self.go(hi, env)
        if not (isinstance(lo, Q) and isinstance(hi, Q) and lo.denominator == hi.denominator == 1): raise Bad()
        if hi - lo + 1 > 200: raise Bad()
        acc = Q(0) if op == 'sum' else Q(1)
        for i in range(int(lo), int(hi) + 1):
            v = self.go(body, {**env, k: Q(i)})
            if not (isinstance(acc, Q) and isinstance(v, Q)): acc, v = self.iv(acc), self.iv(v)
            acc = self.note(acc + v if op == 'sum' else acc * v)
        return acc
    def ipow(self, a, n):
        m = abs(n)
        lo, hi = a.a, a.b
        if m % 2 == 0 and lo <= 0 <= hi:
            z = max(abs(lo).b, abs(hi).b); w = z ** m if m else iv.mpf(1)
            res = iv.mpf([0, w.b])
        else:
            res, b = iv.mpf(1), a
            while m:
                if m & 1: res = res * b
                b = b * b if m > 1 else b
                m >>= 1
        return 1 / res if n < 0 else res
    def fn(self, f, a):
        if isinstance(a, Q):
            if f == 'abs': return abs(a)
            if f == 'sqrt':
                if a < 0: raise Bad()
                x, y = isqrt(a.numerator), isqrt(a.denominator)
                if x * x == a.numerator and y * y == a.denominator: return Q(x, y)
            if a == 0 and f in ('exp', 'cos'): return Q(1)
            if a == 0 and f == 'sin': return a
            if f == 'log':
                if a <= 0: raise Bad()
                if a == 1: return Q(0)
            if f == 'exp' and abs(a) > 11500: raise Bad()
            if f == 'zeta':
                if a == 1: raise Bad()
                if a.denominator == 1 and -300 <= a <= 0: return zeta_neg(int(-a))
                return self.zeta(a)
            a = self.iv(a)
        if f == 'abs': return abs(a)
        if f == 'sqrt':
            if not a.a > 0: raise Bad()
            return iv.sqrt(a)
        if f == 'log':
            if not a.a > 0: raise Bad()
            return iv.log(a)
        if f == 'exp':
            if a.b > 11500 or a.a < -11500: raise Bad()
            return iv.exp(a)
        if f == 'sin': return iv.sin(a)
        if f == 'cos': return iv.cos(a)
        if a.a > iv.mpf(1.05):                        # zeta decreases on (1, oo)
            return iv.mpf([self.zeta(a.b).a, self.zeta(a.a).b])
        raise Bad()
    def zeta(self, s):
        """mpmath's zeta at two precisions, which must agree; widened by 2^-p"""
        if self.p > 2100 or not (-60 <= s <= 400): raise Bad()
        key = (s if isinstance(s, Q) else s._mpi_, self.p)
        if key not in self.zcache:
            vals = []
            for extra in (60, 200):
                with mp.workprec(self.p + extra):
                    x = mp.mpf(s.numerator) / s.denominator if isinstance(s, Q) else mp.make_mpf(s._mpi_[0])
                    vals.append(mp.zeta(x))
            with mp.workprec(self.p + 300):
                e = mp.ldexp(abs(vals[1]) + 1, -self.p)
                if abs(vals[0] - vals[1]) > e / 1024: raise Bad()
                self.zcache[key] = (vals[1] - e, vals[1] + e)
        a, b = self.zcache[key]
        return iv.mpf([a, b])

_bern = {}
def zeta_neg(n):
    if n == 0: return Q(-1, 2)
    if n + 1 not in _bern:
        a, b = mpmath.bernfrac(n + 1); _bern[n + 1] = Q(int(a), int(b))
    return -_bern[n + 1] / (n + 1)

def value(t, env, prec):
    old = iv.prec; iv.prec = prec
    try:
        ev = Eval(prec); v = ev.go(t, env)
        return v, ev
    except (ZeroDivisionError, ValueError, OverflowError, mpmath.libmp.ComplexResult):
        raise Bad()
    finally: iv.prec = old

def has(t, name):
    return any((x == name) or (isinstance(x, tuple) and has(x, name)) for x in t)

LADDER = (160, 640, 2050, 8600)
def compare(a, b, env=None, top=8600, ident=False):
    """(sign of a-b or None, method, log2 relative gap, ok, sizes). Certain, or None."""
    env = env or {}
    last = None; sharp = not ident      # an overlap supports an identity only if the intervals are narrow
    for i, p in enumerate(LADDER):
        if p > top and sharp: break
        try:
            (x, ex), (y, ey) = value(a, env, p), value(b, env, p)
        except Bad:
            last = 'bad'; 
            if p > 2100 : break
            continue
        size = max(ex.hi, ey.hi, -ex.lo, -ey.lo)
        if isinstance(x, Q) and isinstance(y, Q):
            s = (x > y) - (x < y)
            g = None if s == 0 else gapbits(x - y, x, y)
            return s, 'exact', g, size
        old = iv.prec; iv.prec = p
        try:
            d = ex.iv(x) - ex.iv(y)
            s = 1 if d.a > 0 else -1 if d.b < 0 else None
            if s is None and ident:
                w = max(abs(d.a), abs(d.b)) * iv.mpf(2) ** 100; at = p
                sharp = bool(w < abs(ex.iv(x))) or bool(w < iv.mpf(1)) and p > 2000
        finally: iv.prec = old
        last = size
        if s is not None:
            # again at another precision
            p2 = p + p // 2 if p < 2000 else p + 48
            (x, ex), (y, ey) = value(a, env, p2), value(b, env, p2)
            old = iv.prec; iv.prec = p2
            try:
                d = ex.iv(x) - ex.iv(y)
                s2 = 1 if d.a > 0 else -1 if d.b < 0 else None
                if s2 != s: raise Bad()
                g = mag(d) - max(mag(ex.iv(x)), mag(ex.iv(y)))
            finally: iv.prec = old
            return s, 'intervals at %d and %d bits' % (p, p2), g, size
    if last is None or last == 'bad': raise Bad()
    if not sharp: raise Bad()
    return None, 'overlap%s' % (' at %d bits' % at if ident else ''), None, last

def mag(v):
    z = v._mpi_[1] if v.b > 0 and abs(v.b) >= abs(v.a) else v._mpi_[0]
    return z[2] + z[3] if z[1] else -10 ** 9
def gapbits(d, x, y):
    f = lambda q: q.numerator.bit_length() - q.denominator.bit_length() if q else -10 ** 9
    return f(d) - max(f(x), f(y))

def value_q(t, digits, env=None):
    """a fraction near the value of t, good to about `digits` digits"""
    env = env or {}
    for p in LADDER:
        if p < digits * 3.4 + 40: continue
        try: v, _ = value(t, env, p)
        except Bad:
            if p > 8000: raise Bad()
            continue
        if isinstance(v, Q): return v
        a, b = [to_q(z) for z in v._mpi_]
        if a * b > 0 and abs(b - a) * 10 ** (digits + 3) < abs(a): return (a + b) / 2
    raise Bad()
def to_q(z):
    s, m, e, _ = z
    return Q((-1) ** s * int(m)) * Q(2) ** e if m else Q(0)

def ilog10(q):
    q = abs(q); n = len(str(q.numerator)) - len(str(q.denominator))
    return n if q >= Q(10) ** n else n - 1

def approx(q, digits, r, shift=None):
    """q cut to so many digits, moved by `shift` units of the last one"""
    k = ilog10(q) - digits + 1
    m = q / Q(10) ** k
    m = m.numerator // m.denominator
    return Q(m + (r.choice([-1, 0, 0, 1, 1, 2]) if shift is None else shift)) * Q(10) ** k

# ---------------------------------------------------------------- random numbers
SPECIAL = [2, -2]
def expo(r):
    """a decimal exponent, over a wide spread of sizes"""
    c = r.random()
    if c < .13: k = r.randint(12, 25)
    elif c < .25: k = r.randint(30, 48)
    elif c < .38: k = r.randint(60, 290)
    elif c < .60: k = r.randint(295, 335)
    elif c < .83: k = r.randint(336, 1300)
    else: k = r.randint(1300, 4300)
    return k if r.random() < .55 else -k

def small(r):
    c = r.random()
    if c < .5: return I(r.randint(1, 30))
    if c < .75: return num(Q(r.randint(1, 999), 10 ** r.randint(1, 3)), r)
    if c < .9: return div(I(r.randint(1, 40)), I(r.randint(2, 40)))
    return I(r.randint(31, 10 ** r.randint(2, 6)))

def hugenum(r, k=None, positive=True):
    """a term of extreme size, about 10^k"""
    k = expo(r) if k is None else k
    c = r.random()
    if c < .35: t = pow10(k, r)
    elif c < .55:
        b = r.choice([2, 3, 5, 6, 7, 9, 11, 13, 99, 1001])
        n = int(k / float(mpmath.log10(b)))
        t = pw(I(b), n if abs(n) <= MAXEXP and n not in (0,) else (k or 1))
    elif c < .75: t = num(r.randint(2, 99999) * Q(10) ** (k - 3), r)
    elif c < .85 and 20 < abs(k) < 370:
        n = 10
        while mpmath.log10(mpmath.factorial(n)) < abs(k) and n < 190: n += 1
        f = big('prod', r.choice('ijk'), I(1), I(n), var('@')); f = f[:5] + (var(f[2]),)
        t = f if k > 0 else div(I(1), f)
    elif c < .93 and abs(k) < 900:
        t = num(r.randint(10 ** (abs(k) - 1), 10 ** abs(k))) if k > 0 else div(small(r), num(r.randint(10 ** (abs(k) - 1), 10 ** abs(k))))
    else: t = pw(num(Q(r.randint(11, 99), 10)), max(1, abs(k)) if k > 0 else -max(1, abs(k)))
    return t if positive or r.random() < .7 else neg(t)

def leaf(r, huge, positive=False):
    t = hugenum(r) if huge and r.random() < .6 else small(r)
    return t if positive or r.random() < .75 else neg(t)

def rtree(r, d, huge):
    """a random term with an exact rational value"""
    if d == 0 or r.random() < .12: return leaf(r, huge)
    c = r.random()
    if c < .25: return add(rtree(r, d - 1, huge), rtree(r, d - 1, huge))
    if c < .43: return sub(rtree(r, d - 1, huge), rtree(r, d - 1, huge))
    if c < .65: return mul(rtree(r, d - 1, huge), rtree(r, d - 1, huge))
    if c < .82: return div(rtree(r, d - 1, huge), rtree(r, d - 1, huge))
    if c < .95: return pw(rtree(r, d - 1, huge), r.choice([2, 2, 3, -1, -2, 4, 5, 7]))
    return abs_(rtree(r, d - 1, huge))

# ---------------------------------------------------------------- rewriting without changing the value
def paths(t, p=()):
    yield p
    for i, x in enumerate(t):
        if isinstance(x, tuple) and not (t[0] == 'big' and i in (3, 4)): yield from paths(x, p + (i,))
def get(t, p):
    for i in p: t = t[i]
    return t
def put(t, p, x):
    return x if not p else t[:p[0]] + (put(t[p[0]], p[1:], x),) + t[p[0] + 1:]

def positive(t):
    s = compare(t, I(0), None, 640)[0]        # raises on index variables: KeyError
    return s == 1

def subst(t, v, x):
    if t == ('var', v): return x
    if t[0] == 'big' and t[2] == v: return t[:3] + (subst(t[3], v, x), subst(t[4], v, x), t[5])
    return tuple(subst(y, v, x) if isinstance(y, tuple) else y for y in t)

def rewrite1(t, r):
    p = r.choice(list(paths(t))); s = get(t, p); o = s[0]; out = []
    c = I(r.choice([2, 3, 5, 7, 10, 1000]))
    if o == '+': out += [add(s[2], s[1]), sub(s[1], neg(s[2])), sub(s[2], neg(s[1]))]
    if o == '-': out += [add(s[1], neg(s[2])), neg(sub(s[2], s[1])), add(neg(s[2]), s[1])]
    if o == '*':
        a, b = s[1], s[2]; out += [mul(b, a), neg(mul(neg(a), b)), div(b, pw(a, -1)) if a[0] != 'big' else mul(b, a)]
        if b[0] in '+-': out += [(b[0], mul(a, b[1]), mul(a, b[2]))] * 3
        if a[0] in '+-': out += [(a[0], mul(a[1], b), mul(a[2], b))] * 3
        if a[0] in '*': out += [mul(a[1], mul(a[2], b))]
    if o == '/':
        a, b = s[1], s[2]; out += [mul(a, pw(b, -1)), div(neg(a), neg(b)), div(mul(a, c), mul(c, b)), mul(div(I(1), b), a), pw(div(b, a), -1)]
        if a[0] in '+-': out += [(a[0], div(a[1], b), div(a[2], b))] * 3
    if o == '^':
        a, n = s[1], s[2]
        if abs(n) >= 2:
            i = r.randint(1, abs(n) - 1) * (1 if n > 0 else -1)
            out += [mul(pw(a, i), pw(a, n - i))] * 2
        out += [div(I(1), pw(a, -n))]
        if n == 2 and a[0] in '+-':
            out += [add((a[0], pw(a[1], 2), mul(I(2), mul(a[1], a[2]))), pw(a[2], 2))] * 4
        if a[0] in '*/': out += [(a[0], pw(a[1], n), pw(a[2], n))] * 2
        if n % 2 == 0: out += [pw(neg(a), n), pw(pw(a, n // 2), 2) if n != 0 else s]
        if a == E: out += [exp(I(n))] * 3
    if o == 'num' and s[1] != 0:
        q = s[1]; m = Q(r.randint(1, 999))
        out += [sub(num(q + m), I(int(m))) if q.denominator == 1 else mul(num(q * m, r), div(I(1), I(int(m)))), div(num(q * m, r), I(int(m))), num(q, r)]
    if o == 'e': out += [exp(I(1)), div(I(1), exp(I(-1)))]
    if o == 'big' and s[3][0] == 'num' and s[4][0] == 'num':
        _, op, k, lo, hi, b = s; a, z = int(lo[1]), int(hi[1])
        if z > a:
            m = r.randint(a, z - 1); j = '+' if op == 'sum' else '*'
            out += [(j, big(op, k, lo, I(m), b), big(op, k, I(m + 1), hi, b))] * 2
            out += [(j, big(op, k, lo, I(z - 1), b), subst(b, k, I(z)))]
            sh = r.randint(1, 9)
            out += [big(op, k, I(a + sh), I(z + sh), subst(b, k, sub(var(k), I(sh))))]
            out += [big(op, k, lo, hi, subst(b, k, sub(I(a + z), var(k))))]
            if op == 'sum': out += [div(big(op, k, lo, hi, mul(c, b)), c)]
    if o == 'fn':
        f, a = s[1], s[2]
        if f == 'exp':
            out += [pw(exp(div(a, I(2))), 2), div(I(1), exp(neg(a))), pw(exp(div(a, I(3))), 3)]
            if a[0] in '+-': out += [('*' if a[0] == '+' else '/', exp(a[1]), exp(a[2]))] * 4
            if a[0] == 'num' and a[1].denominator == 1: out += [pw(E, int(a[1]))] * 2
        if f == 'log':
            out += [neg(log(pw(a, -1))), div(log(pw(a, 2)), I(2)), mul(I(2), log(sqrt(a)))]
            if a[0] in '*/' and positive(a[1]): out += [('+' if a[0] == '*' else '-', log(a[1]), log(a[2]))] * 5
            if a[0] == '^' and positive(a[1]): out += [mul(I(a[2]), log(a[1]))] * 5
        if f == 'sin': out += [mul(mul(I(2), sin(div(a, I(2)))), cos(div(a, I(2)))), neg(sin(neg(a))), cos(sub(div(PI, I(2)), a)), sin(sub(PI, a)), sin(add(a, mul(I(2 * r.randint(1, 50)), PI)))]
        if f == 'cos': out += [sub(I(1), mul(I(2), pw(sin(div(a, I(2))), 2))), cos(neg(a)), sub(pw(cos(div(a, I(2))), 2), pw(sin(div(a, I(2))), 2)), neg(cos(add(a, PI)))]
        if f == 'sqrt':
            out += [div(sqrt(mul(a, pw(c, 2))), c), div(a, sqrt(a)) if a[0] != 'num' or a[1] != 0 else s]
            if a[0] in '*/' and positive(a[1]): out += [(a[0], sqrt(a[1]), sqrt(a[2]))] * 4
        if f == 'abs': out += [abs_(neg(a)), sqrt(pw(a, 2))]
    if r.random() < .12:
        out = [add(sub(s, c), c), div(mul(s, c), c), neg(neg(s))]
        if o != 'num' and positive(s): out += [exp(log(s)), sqrt(pw(s, 2)), abs_(s)]
    return put(t, p, r.choice(out)) if out else t

def rewrite(t, r, n):
    for _ in range(n):
        for _ in range(8):
            try: u = rewrite1(t, r)
            except (KeyError, Bad): continue
            if u != t: t = u; break
    return t

def gapexp(r, huge, cap=None):
    c = r.random()
    g = r.randint(2, 14) if c < .3 else r.randint(15, 22) if c < .5 else r.randint(23, 80) if c < .8 else r.randint(81, 400)
    if huge and c > .92: g = r.randint(401, 2400)
    return min(g, cap) if cap else g

def perturb(t, r, g):
    """t moved by about one part in 10^g"""
    c = r.random(); s = r.choice([1, -1])
    if c < .4:
        k = ilog10(value_q(t, 5)) - g
        d = num(Q(r.choice([1, 1, 2, 3, 5, 7])) * Q(10) ** k, r)
        return add(t, d) if s > 0 else sub(t, d)
    if c < .6: return mul(t, (('+', '-')[s < 0], I(1), pow10(-g, r)))
    ls = [p for p in paths(t) if get(t, p)[0] == 'num' and get(t, p)[1] > 0]
    if not ls: return perturb(t, r, g)
    p = r.choice(ls); q = get(t, p)[1]
    if q.denominator == 1 and len(str(q)) > 25 and c < .85: return put(t, p, num(q + s))
    return put(t, p, num(q * (1 + s * Q(10) ** -g), r if g < 400 else None))

OPS = {1: ('>', '>=', '/='), -1: ('<', '<=', '/='), 0: ('=', '<=', '>=')}
ALL = ('=', '/=', '<', '<=', '>', '>=')
def holds(op, s): return op in OPS[s]

def finish(A, r, huge, cap=None):
    """the other side for A: (B, identity by construction?)"""
    c = r.random()
    if c < .30: return rewrite(A, r, r.randint(1, 5)), True
    if c < .58: return perturb(rewrite(A, r, r.randint(0, 3)), r, gapexp(r, huge, cap)), False
    if c < .84:
        d = r.choice([r.randint(1, 8), r.randint(9, 20), r.randint(15, 18), r.randint(20, 60), r.randint(60, 300)])
        if cap: d = min(d, cap)
        return num(approx(value_q(A, d + 5), d, r), r), False
    f = Q(r.randint(2, 99), r.randint(2, 99)) * Q(10) ** r.choice([0, 0, 1, -1, 3, -3, 20, -20, 300, -300])
    q = approx(value_q(A, 20) * f, r.randint(1, 5), r, 0)
    return num(q if r.random() < .85 else -q, r), False

# ---------------------------------------------------------------- families without variables: left sides
def g_arith(r, h): return rtree(r, r.randint(2, 5), h)

FORMATS = [('2^1024', 2, 1024), ('2^-1074', 2, -1074), ('2^-1022', 2, -1022), ('2^-1075', 2, -1075), ('2^128', 2, 128), ('2^-126', 2, -126),
           ('2^-149', 2, -149), ('2^16384', 2, 16384), ('2^-16382', 2, -16382), ('2^-16445', 2, -16445), ('2^64', 2, 64), ('2^63', 2, 63), ('2^53', 2, 53), ('10^308', 10, 308), ('10^309', 10, 309), ('10^-323', 10, -323), ('10^-324', 10, -324), ('10^-308', 10, -308), ('10^38', 10, 38), ('10^39', 10, 39), ('10^-45', 10, -45), ('10^-46', 10, -46), ('10^16', 10, 16), ('10^4932', 10, 4932), ('10^4096', 10, 4096), ('2^4096', 2, 4096), ('2^113', 2, 113)]
SMALLF = [2 ** 11, 65504, 65519, 2 ** 24, 2 ** 24 + 1, 2 ** 31, 2 ** 31 - 1, 2 ** 32, 2 ** 32 - 1, 2 ** 52, 10 ** 9, 10 ** 12, 10 ** 15]
def bpow(b, n, r):
    if abs(n) > MAXEXP: q = r.choice([4, 8, 16]); return pw(I(b ** q), n // q) if n % q == 0 else mul(pw(I(b ** q), n // q), pw(I(b), n % q))
    return pw(I(b), n)
def g_formats(r, h):
    if h:
        _, b, n = r.choice(FORMATS)
        T = bpow(b, n, r)
        c = r.randrange(6)
        if c == 0: T = mul(sub(I(2), pw(I(2), -r.choice([52, 23, 63, 112]))), bpow(b, n - 1, r))
        if c == 1: T = num(r.choice([Q('1.7976931348623157') * Q(10) ** 308, Q('1.7976931348623159') * Q(10) ** 308, Q('4.9406564584124654') * Q(10) ** -324, Q('2.4703282292062327') * Q(10) ** -324, Q('2.2250738585072014') * Q(10) ** -308, Q('3.4028235') * Q(10) ** 38, Q('3.4028236') * Q(10) ** 38, Q('1.401298464324817') * Q(10) ** -45, Q(2 ** 53 + 1), Q(2 ** 63 - 1), Q(2 ** 64 - 1), Q(2 ** 64 + 1)]), r)
    else: T = num(r.choice(SMALLF), r); b, n = 10, 4
    k = r.randint(1, max(2, min(2000, abs(n) - 1)))
    c = r.randrange(9)
    if c == 0: return T
    if c == 1: return mul(div(T, pw(I(b), k)), pw(I(b), k))
    if c == 2: return add(T, sub(T, div(T, small(r))))
    if c == 3: return sqrt(pw(T, 2)) if r.random() < .3 else sqrt(mul(T, mul(T, small(r))))
    if c == 4: return exp(log(T)) if r.random() < .3 else exp(sub(log(T), small(r)))
    if c == 5: i = r.choice('ijk'); return big('sum', i, I(1), I(r.randint(2, 40)), div(T, var(i)))
    if c == 6: return div(pw(T, 2), add(T, I(1)))
    if c == 7: return neg(mul(T, small(r)))
    return div(I(1), div(small(r), T))

def g_cancel(r, h):
    H = hugenum(r) if h else I(r.randint(10 ** 3, 10 ** 12)); s = leaf(r, h and r.random() < .3)
    if h and r.random() < .5: H = hugenum(r, abs(expo(r)))
    c = r.randrange(11); K = small(r)
    if c == 0: return sub(add(H, s), H)
    if c == 1: return add(sub(s, H), H)
    if c == 2: return sub(sub(pw(add(H, s), 2), pw(H, 2)), mul(mul(I(2), H), s))
    if c == 3: n = r.randint(2, 6); return div(sub(pw(H, n), I(1)), sub(H, I(1)))
    if c == 4: return sub(div(I(1), H), div(I(1), add(H, K)))
    if c == 5: return sub(mul(sub(H, K), add(H, K)), pw(H, 2))
    if c == 6: return sub(sub(sqrt(add(pw(H, 2), K)), H), s)
    if c == 7: return sub(log(add(H, K)), log(H))
    if c == 8: i = r.choice('ijk'); n = r.randint(3, 60); return big('sum', i, I(1), I(n), mul(sub(sub(mul(I(2), var(i)), I(n)), I(1) if r.random() < .5 else K), H))
    if c == 9: return add(sub(mul(H, s), mul(H, K)), sub(mul(H, K), mul(H, s))) if r.random() < .1 else add(sub(mul(H, PI), K), neg(mul(PI, H)))
    return mul(sub(add(I(1), div(K, H)), I(1)), H)

def eexp(r, h):
    """an exponent for exp"""
    if h:
        q = r.choice([Q(r.randint(37, 11000)), Q(r.randint(690, 760)), Q(r.randint(7000, 7500), 10), Q(r.randint(85, 105)), Q(r.randint(1000, 90000), 13), Q(r.randint(800, 5000))])
    else: q = r.choice([Q(r.randint(1, 30)), Q(r.randint(1, 3000), 100), Q(r.randint(1, 99), 7)])
    return num(q if r.random() < .5 else -q, r)
def g_explog(r, h):
    a, b = eexp(r, h), eexp(r, h); H = hugenum(r) if h else small(r); K = small(r)
    return r.choice([lambda: exp(a), lambda: mul(exp(a), exp(b)), lambda: div(exp(a), exp(b)), lambda: log(H), lambda: div(log(H), log(add(I(1), small(r)))),
        lambda: log(add(exp(a), K)), lambda: exp(exp(num(Q(r.randint(1, 92 if h else 30), 10)))), lambda: exp(neg(exp(num(Q(r.randint(1, 92 if h else 30), 10))))),
        lambda: exp(div(log(H), I(r.randint(2, 9)))), lambda: div(exp(a), H), lambda: mul(H, exp(b)), lambda: log(abs_(log(H))), lambda: sub(exp(a), exp(b)),
        lambda: pw(add(I(1), div(I(1), I(r.randint(2, 4999)))), r.randint(2, 4999)), lambda: log(mul(H, exp(a))), lambda: mul(K, pw(E, r.randint(-4000, 4000) if h else r.randint(-30, 30)))])()

def g_trig(r, h):
    H = hugenum(r, r.choice([abs(expo(r)), -abs(expo(r)), r.randint(16, 400)])) if h else r.choice([I(r.choice([11, 22, 33, 44, 355, 710, 103993, 104348, 208341, 312689, r.randint(1, 9999)])), small(r)])
    K = small(r); f, g = r.choice([sin, cos]), r.choice([sin, cos])
    return r.choice([lambda: f(H), lambda: f(H), lambda: mul(H, f(K)), lambda: mul(f(H), g(K)), lambda: add(pw(sin(H), 2), pw(cos(H), 2)), lambda: div(f(K), H), lambda: f(mul(H, PI)) if r.random() < .3 else f(add(mul(H, PI), K)),
        lambda: mul(H, sin(div(K, H))), lambda: sub(I(1), pw(f(H), 2)), lambda: exp(mul(K, f(H))), lambda: f(add(H, K)), lambda: add(f(H), g(H)), lambda: sin(div(PI, H)), lambda: abs_(f(H)), lambda: f(exp(small(r) if not h else I(r.randint(37, 900))))])()

def g_roots(r, h):
    H = hugenum(r) if h else small(r); K, L = small(r), small(r)
    if r.random() < .35:
        a, b = I(r.randint(2, 99)), I(r.randint(2, 99))
        if h: a = mul(a, H)
        A = sqrt(add(add(a, b), mul(I(2), sqrt(mul(a, b)))))
        return A, add(sqrt(a), sqrt(b))
    return r.choice([lambda: sqrt(H), lambda: sqrt(add(pw(H, 2), K)), lambda: add(sqrt(H), sqrt(K)), lambda: sqrt(add(H, sqrt(H))), lambda: sub(sqrt(add(H, K)), sqrt(H)), lambda: mul(sqrt(H), sqrt(add(H, L))),
        lambda: sqrt(sqrt(sqrt(H))), lambda: pw(sqrt(H), r.randint(2, 7)), lambda: div(sqrt(mul(H, K)), sqrt(L)), lambda: div(I(1), sub(sqrt(add(I(r.randint(2, 50)), pw(I(10), -2))), sqrt(I(r.randint(51, 99))))), lambda: sqrt(add(sqrt(K), mul(H, sqrt(L)))), lambda: pw(add(sqrt(I(2)), I(1)), r.randint(100, 4000) if h else r.randint(2, 30))])()

def g_constants(r, h):
    H = hugenum(r) if h else small(r); n = r.randint(40, 4000) if h else r.randint(1, 12); s = r.choice([1, -1]); m = r.randint(1, 4000 if h else 12)
    i = r.choice('ijk'); j = 'm'
    return r.choice([lambda: mul(H, PI), lambda: mul(E, H), lambda: pw(PI, s * n), lambda: pw(E, s * n), lambda: mul(pw(PI, n), pw(E, -m)), lambda: div(pw(PI, n), pw(E, n)), lambda: exp(mul(PI, sqrt(I(r.choice([19, 43, 67, 163, 652, 58, 37]))))),
        lambda: sub(mul(PI, H), mul(E, H)), lambda: big('sum', i, I(0), I(r.randint(5, 60)), div(I(1), big('prod', j, I(1), var(i), var(j)))), lambda: mul(I(4), big('sum', i, I(1), I(r.randint(5, 100)), div(sin(div(mul(PI, sub(mul(I(2), var(i)), I(1))), I(2))), sub(mul(I(2), var(i)), I(1))))),
        lambda: add(pw(PI, r.randint(2, 6)), pw(E, r.randint(2, 6))), lambda: div(H, sub(PI, I(3))), lambda: mul(sqrt(mul(I(2), mul(PI, I(n)))), pw(div(I(n), E), n)) if n < 1400 else pw(PI, n)])()

def g_zeta(r, h):
    H = hugenum(r) if h else small(r); z = lambda t: fn('zeta', t)
    if r.random() < .3:
        m = r.randint(1, 15); B = abs(mpq_bern(2 * m)); f = 1
        for i in range(1, 2 * m + 1): f *= i
        A, C = z(I(2 * m)), mul(num(B * Q(2) ** (2 * m - 1) / f), pw(PI, 2 * m))
        return (mul(H, A), mul(C, H)) if h else (A, C)
    s = r.choice([I(r.randint(2, 40)), num(Q(r.randint(11, 200), 10)), div(I(r.randint(8, 90)), I(7)), num(Q(-r.randint(1, 99), 10)), num(Q(r.randint(1, 9), 10))])
    if h: return r.choice([lambda: mul(z(s), H), lambda: div(z(s), H), lambda: z(I(-r.randrange(31, 250, 2))), lambda: z(I(-r.randrange(31, 250, 2))), lambda: sub(z(I(r.randint(54, 300))), I(1)), lambda: pw(z(I(r.randint(2, 5))), r.randint(100, 4000)), lambda: mul(z(I(-r.randint(0, 25))), H), lambda: exp(mul(I(r.randint(100, 900)), z(s)))])()
    return r.choice([lambda: z(s), lambda: z(s), lambda: z(I(-r.randint(0, 24))), lambda: mul(z(s), z(I(r.randint(2, 9)))), lambda: sub(z(I(r.randint(3, 30))), I(1)), lambda: log(z(I(r.randint(2, 20)))), lambda: big('sum', 'k', I(2), I(r.randint(3, 25)), z(var('k'))), lambda: add(z(s), small(r))])()
def mpq_bern(n): a, b = mpmath.bernfrac(n); return Q(int(a), int(b))

def g_bigops(r, h):
    i, j = r.sample(['i', 'j', 'k', 'm', 'q'], 2); v = var(i); n = r.randint(2, 200); H = hugenum(r) if h else small(r)
    N = I(n); K = small(r); f = big('prod', i, I(1), N, v)
    if h:
        return r.choice([lambda: f, lambda: f, lambda: div(f, mul(big('prod', i, I(1), I(n // 2), v), big('prod', j, I(1), I(n - n // 2), var(j)))), lambda: big('sum', i, I(1), N, mul(H, v)), lambda: big('prod', i, I(1), I(r.randint(20, 200)), mul(v, div(small(r), I(7)))),
            lambda: big('sum', i, I(1), N, pw(v, r.randint(8, 400))), lambda: big('sum', i, I(1), N, pw(v, -r.randint(12, 400))), lambda: big('sum', i, I(0), N, big('prod', j, I(1), var(i), I(r.randint(2, 99)))), lambda: big('prod', i, I(1), N, add(I(1), div(v, H))),
            lambda: big('sum', i, I(1), I(min(n, 60)), exp(mul(I(r.randint(5, 90)), v))), lambda: big('prod', i, I(1), N, exp(neg(div(v, K)))), lambda: big('sum', i, I(-r.randint(1, 60)), N, div(H, add(pw(v, 2), I(1)))), lambda: div(pw(I(r.randint(2, 30)), n), f), lambda: big('prod', i, I(1), N, pw(I(10), r.choice([-20, -9, 7, 24])))])()
    return r.choice([lambda: big('sum', i, I(1), N, div(I(1), v)), lambda: big('sum', i, I(1), N, pw(v, r.randint(1, 4))), lambda: big('sum', i, I(1), N, pw(v, -r.randint(2, 4))), lambda: big('prod', i, I(2), N, sub(I(1), pw(v, -2))), lambda: big('prod', i, I(1), I(min(n, 15)), v),
        lambda: big('sum', i, I(1), I(min(n, 40)), sin(v)), lambda: big('sum', i, I(1), I(min(n, 60)), sqrt(v)), lambda: big('sum', i, I(1), I(min(n, 60)), log(v)), lambda: big('sum', i, I(5), I(r.randint(0, 4)), v), lambda: add(K, big('prod', i, I(3), I(r.randint(0, 2)), v)),
        lambda: big('sum', i, I(1), I(min(n, 25)), big('sum', j, I(1), v, div(I(1), var(j)))), lambda: big('prod', i, I(1), I(min(n, 60)), add(I(1), div(I(1), pw(v, 2)))), lambda: big('sum', i, I(1), N, cos(mul(PI, v)) if n < 50 else div(K, v)), lambda: big('prod', i, I(1), I(min(n, 30)), abs_(sub(v, div(I(r.randint(1, 60)), I(7)))))])()

def mtree(r, d, h, fd=2):
    if d == 0 or r.random() < .1:
        c = r.random()
        return PI if c < .12 else E if c < .24 else leaf(r, h)
    c = r.random()
    if c < .5:
        return r.choice([add, sub, mul, div])(mtree(r, d - 1, h, fd), mtree(r, d - 1, h, fd))
    if c < .58: return pw(mtree(r, d - 1, h, fd), r.choice([2, 3, -1, -2, 5]))
    f = r.choice(['sin', 'cos', 'exp', 'log', 'sqrt', 'abs', 'exp', 'log', 'sqrt'])
    a = mtree(r, d - 1, h, fd)
    if f in ('log', 'sqrt') and r.random() < .7: a = abs_(a)
    return fn(f, a)
def g_mixed(r, h): return mtree(r, r.randint(2, 5), h)

def g_smalleffect(r, h):
    t = hugenum(r, -abs(expo(r))) if h else num(Q(r.randint(1, 9), 10 ** r.randint(1, 5)), r)
    if r.random() < .3: t = neg(t)
    n = r.randint(2, 60); H = hugenum(r, abs(expo(r))) if h else I(r.randint(5, 9999)); m = r.randint(5, 4999); K = small(r)
    ps = [lambda: (exp(t), add(I(1), t)), lambda: (exp(t), add(add(I(1), t), div(pw(t, 2), I(2)))), lambda: (sin(t), t), lambda: (sin(t), sub(t, div(pw(t, 3), I(6)))), lambda: (cos(t), I(1)), lambda: (cos(t), sub(I(1), div(pw(t, 2), I(2)))),
        lambda: (log(add(I(1), t)), t), lambda: (sqrt(add(I(1), t)), add(I(1), div(t, I(2)))), lambda: (div(I(1), add(I(1), t)), sub(I(1), t)), lambda: (pw(add(I(1), t), n), add(I(1), mul(I(n), t))), lambda: (div(sub(exp(t), I(1)), t), I(1)),
        lambda: (log(add(H, I(1))), log(H)), lambda: (sqrt(add(pw(H, 2), I(1))), H), lambda: (sub(sqrt(add(pw(H, 2), I(1))), H), div(I(1), mul(I(2), H))), lambda: (pw(add(I(1), div(I(1), I(m))), m), E), lambda: (pw(add(I(1), div(I(1), I(m))), min(5000, m + 1)), E),
        lambda: (add(H, div(I(1), H)), H), lambda: (mul(H, sin(div(K, H))), K), lambda: (add(K, t), K), lambda: (abs_(add(K, t)), K), lambda: (div(sin(t), t), cos(t)), lambda: (exp(sin(t)), add(I(1), t)), lambda: (exp(I(-r.randint(40, 11000) if h else -r.randint(1, 30))), I(0)),
        lambda: (div(H, add(H, I(1))), I(1)), lambda: (exp(log(add(H, I(1)))), H), lambda: (sub(I(1), exp(neg(abs_(t)))), I(0))]
    a, b = r.choice(ps)()
    if r.random() < .3: c = small(r); a, b = r.choice([(mul(c, a), mul(c, b)), (sub(a, c), sub(b, c)), (neg(b), neg(a))])
    if r.random() < .3: a, b = rewrite(a, r, 1), rewrite(b, r, 1)
    return a, b, True

GROUND = {'arithmetic': g_arith, 'format_limits': g_formats, 'cancellation': g_cancel, 'exp_log': g_explog, 'trigonometric': g_trig, 'roots': g_roots,
          'pi_and_e': g_constants, 'zeta_values': g_zeta, 'sums_products': g_bigops, 'mixed_nested': g_mixed, 'small_effect': g_smalleffect}

def ground_pair(fam, r, h):
    """(A, B, sign of A-B, reason, size)"""
    g = GROUND[fam](r, h); cap = 60 if fam == 'zeta_values' else None
    native = len(g) == 3 and g[2] is True
    if native: A, B, ident = g[0], g[1], False
    elif len(g) == 2 and isinstance(g[0], tuple): 
        A, B0 = g; c = r.random()
        if c < .4: B, ident = B0, True
        elif c < .75: B, ident = perturb(B0, r, gapexp(r, h, cap)), False
        else: B, ident = finish(A, r, h, cap)
    else: A = g; B, ident = finish(A, r, h, cap)
    s, how, gap, size = compare(A, B, None, 2050 if ident else 8600, ident)
    if s is None:
        if not ident: raise Bad()
        return A, B, 0, 'both sides are equal by construction (value-preserving rewriting by standard identities); narrow intervals ' + how, size
    if ident and s != 0: raise AssertionError('identity broken: ' + render(A, r) + ' | ' + render(B, r))
    word = {1: 'left > right', 0: 'left = right', -1: 'left < right'}[s]
    how = 'exact fractions' if how == 'exact' else how
    return A, B, s, '%s, by %s%s' % (word, how, '' if s == 0 else ', relative gap about 10^%d' % round(gap * .30103) if gap > -10 ** 8 else ''), size

def make_ground(fam, r, truth, h):
    A, B, s, why, size = ground_pair(fam, r, h)
    if r.random() < .5: A, B, s = B, A, -s; why = why.replace('left', '#').replace('right', 'left').replace('#', 'right').replace(' > ', '~').replace(' < ', ' > ').replace('~', ' < ')
    op = r.choice([o for o in ALL if holds(o, s) == truth])
    return dict(vars=[], asm=[], con=(op, A, B), why=why, size=size)

def make_assumed(fam, r, truth, h):
    """no variables, but assumptions; a false assumption makes the claim true"""
    f = r.choice([x for x in GROUND if x != 'zeta_values'])
    vac = truth and r.random() < .3
    c = make_ground(f, r, r.random() < .4 if vac else truth, h)
    asm = [make_ground(r.choice(['arithmetic', 'format_limits', 'exp_log', 'roots', 'small_effect']), r, True, h) for _ in range(r.randint(1, 2))]
    if vac:
        bad = make_ground(r.choice(['arithmetic', 'format_limits', 'exp_log', 'roots']), r, False, h)
        asm.insert(r.randint(0, len(asm)), bad)
        why = 'vacuous: an assumption is false (%s)' % bad['why']
    else: why = 'assumptions hold; conclusion: ' + c['why']
    return dict(vars=[], asm=[a['con'] for a in asm], con=c['con'], why=why, size=max([c['size']] + [a['size'] for a in asm]))

# ---------------------------------------------------------------- claims with variables
def rq(r, h, sign=True):
    """a random non-zero rational"""
    q = Q(r.randint(1, 99), r.choice([1, 1, 1, 2, 3, 7, 10, 100]))
    if h and r.random() < .7: q *= Q(10) ** expo_v(r)
    return -q if sign and r.random() < .5 else q
def expo_v(r):
    c = r.random()
    k = r.randint(15, 45) if c < .3 else r.randint(60, 290) if c < .5 else r.randint(300, 330) if c < .75 else r.randint(331, 700)
    return k if r.random() < .6 else -k

def check_witness(c, truth_needed=False):
    """certain: assumptions hold at the witness, both sides defined, conclusion fails"""
    env = c['wit']; size = 0; how = set()
    for v, d in c['vars']:
        q = env[v]
        if d in ('int', 'nat') and q.denominator != 1 or d == 'nat' and q < 0: raise Bad()
    for o, a, b in c['asm']:
        s, m, _, z = compare(a, b, env); size = max(size, z); how.add(m)
        if s is None or not holds(o, s): raise Bad()
    o, a, b = c['con']; s, m, g, z = compare(a, b, env); size = max(size, z); how.add(m)
    if s is None or holds(o, s): raise Bad()
    c['size'] = size
    m = 'exact fractions' if how == {'exact'} else 'intervals at two precisions'
    c['why'] = 'witness: ' + ', '.join('%s = %s' % (v, env[v]) for v, _ in c['vars']) + '; by ' + m + ('; ' + c['why'] if c.get('why') else '')
    return c

def ground_size(c):
    m = 0
    def walk(t):
        nonlocal m
        if not (isinstance(t, tuple) and t): return
        try:
            _, ev = value(t, {}, 160); m = max(m, ev.hi, -ev.lo); return
        except (KeyError, Bad): pass
        for x in t:
            if isinstance(x, tuple): walk(x)
    for rel in c['asm'] + [c['con']]: walk(rel[1]); walk(rel[2])
    return m

def lincomb(ts, r):
    """sum of (coefficient, term or None)"""
    out = None
    for q, t in ts:
        if q == 0: continue
        a = abs(q); x = num(a, r) if t is None else t if a == 1 else mul(num(a, r), t)
        out = (neg(x) if q < 0 else x) if out is None else (add if q > 0 else sub)(out, x)
    return out or I(0)

# polynomials as {(e1,..): Q}
def pmul(a, b):
    c = {}
    for x, p in a.items():
        for y, q in b.items():
            k = tuple(i + j for i, j in zip(x, y)); c[k] = c.get(k, 0) + p * q
    return {k: v for k, v in c.items() if v}
def pterm(p, vs, r):
    def mono(k):
        t = None
        for v, e in zip(vs, k):
            if e: f = var(v) if e == 1 else pw(var(v), e); t = f if t is None else mul(t, f)
        return t
    ks = list(p); r.shuffle(ks)
    return lincomb([(p[k], mono(k)) for k in ks], r)

def v_poly_identity(r, T, h):
    vs = r.sample(['x', 'y', 'z', 'a', 'b', 't'], r.randint(1, 3)); dom = r.choice(['real', 'real', 'real', 'rat', 'int', 'nat'])
    u = [tuple(int(i == j) for i in range(len(vs))) for j in range(len(vs))]; one = (0,) * len(vs)
    def lin():
        p = {one: rq(r, h)}
        for m in r.sample(u, r.randint(1, len(u))): p[m] = Q(r.choice([1, 1, 2, 3])) if r.random() < .6 else rq(r, h)
        return p
    c = r.randrange(4); why = 'polynomial identity: right side is the exact expansion of the left'
    if c == 0:
        p = lin(); n = r.randint(2, 5 if len(vs) == 1 else 3); L = pw(pterm(p, vs, r), n); P = p
        for _ in range(n - 1): P = pmul(P, p)
    elif c == 1:
        ps = [lin() for _ in range(r.randint(2, 3))]; L = pterm(ps[0], vs, r); P = ps[0]
        for p in ps[1:]: L = mul(L, pterm(p, vs, r)); P = pmul(P, p)
    elif c == 2:
        p, q = lin(), lin(); L = sub(pw(pterm(p, vs, r), 2), pw(pterm(q, vs, r), 2)); P = pmul(p, p)
        for k, v in pmul(q, q).items(): P[k] = P.get(k, 0) - v
        P = {k: v for k, v in P.items() if v}
    else:
        p, q = lin(), lin(); P = q; L = div(pterm(pmul(p, q), vs, r), pterm(p, vs, r)); why = 'identity of rational functions wherever the divisor is not 0: numerator is the exact product'
    if not P: raise Bad()
    if T:
        con = [L, pterm(P, vs, r)]; r.shuffle(con)
        return dict(vars=[(v, dom) for v in vs], asm=[], con=(r.choice(['=', '=', '<=', '>=']), *con), why=why)
    if r.random() < .25: op, R, w = r.choice(['/=', '<', '>']), P, 'the sides are identical'
    else:
        R = dict(P); k = r.choice(list(P)); g = gapexp(r, False, 300); R[k] = R[k] * (1 + r.choice([1, -1]) * Q(10) ** -g); op = r.choice(['=', '=', '<=', '>=']); w = 'one coefficient changed by 1 part in 10^%d' % g
    R = pterm(R, vs, r); con = [L, R]; r.shuffle(con)
    for _ in range(12):
        wit = {}
        for v in vs:
            q = rq(r, h and r.random() < .3); wit[v] = Q(abs(round(q))) if dom == 'nat' else Q(round(q)) if dom == 'int' else q
        try: return check_witness(dict(vars=[(v, dom) for v in vs], asm=[], con=(op, *con), wit=wit, why=w))
        except Bad: pass
    raise Bad()

def v_quadratic(r, T, h):
    a, p = rq(r, h, False), rq(r, h); g = gapexp(r, h, 700); flip = r.random() < .3; x, y = var('x'), var('y')
    kind = r.choice(['one', 'one', 'two', 'int']); dom = r.choice(['real', 'real', 'rat'])
    if kind == 'int':
        p = Q(round(p) if abs(p) >= 1 else r.randint(-50, 50)); P = {(2,): a, (1,): -a * (2 * p + 1), (0,): a * p * (p + 1)}
        dom = 'int' if T else dom; vs = ['x']; wit = {'x': p + Q(1, 2)}; con = [pterm(P, vs, r), '>=', I(0)]
        why = 'a*(x-p)*(x-p-1) with a > 0 is never negative at whole x'
    else:
        size = a * p * p
        c = r.choice([Q(0), size * Q(10) ** -g, size * Q(10) ** -g]); op = '>='
        if T: op = '>=' if c == 0 else r.choice(['>', '>=', '/='])
        elif c == 0: op = r.choice(['>', '/='])
        else: c = -c
        if kind == 'one':
            vs = ['x']; P = {(2,): a, (1,): -2 * a * p, (0,): a * p * p + c}; wit = {'x': p}; why = 'left - right = a*(x-p)^2 + c, a > 0, c = %s' % ('0' if c == 0 else 'about 10^%d, sign %s' % (ilog10(c), '+' if c > 0 else '-'))
        else:
            vs = ['x', 'y']; b, m, q = rq(r, h, False), Q(r.randint(-9, 9)), rq(r, h); l = {(1, 0): Q(1), (0, 1): -m, (0, 0): -p}; P = {k: a * v for k, v in pmul(l, l).items()}
            for k, v in pmul({(0, 1): Q(1), (0, 0): -q}, {(0, 1): Q(1), (0, 0): -q}).items(): P[k] = P.get(k, 0) + b * v
            P[(0, 0)] = P.get((0, 0), Q(0)) + c; P = {k: v for k, v in P.items() if v}
            wit = {'x': m * q + p, 'y': q}; why = 'left - right = a*(x-m*y-p)^2 + b*(y-q)^2 + c with a, b > 0 and c %s 0' % ('=' if c == 0 else '>' if c > 0 else '<')
        L = {k: v for k, v in P.items()}; R = {}
        for k in list(L):
            if len(L) > 1 and r.random() < .4: R[k] = -L.pop(k)
        con = [pterm(L, vs, r), op, pterm(R, vs, r)]
    if flip: con = [con[2], {'>=': '<=', '>': '<', '/=': '/='}[con[1]], con[0]]
    c = dict(vars=[(v, dom) for v in vs], asm=[], con=(con[1], con[0], con[2]), why=why)
    if T: return c
    c['wit'] = wit; return check_witness(c)

def v_extremum(r, T, h):
    """one-variable bounds whose best constant is known in closed form"""
    a, b = rq(r, h, False), rq(r, h, False); x = var('x'); A, B = num(a), num(b); n = r.randint(1, 9); gt = (('>', x, I(0)))
    if h and max(abs(ilog10(a)), abs(ilog10(b))) > 420: raise Bad()
    k = r.randrange(6)
    # f, M (extreme value), X (where), low = is M a minimum, assumptions
    f, M, X, low, asm, th = [
        lambda: (sub(exp(mul(A, x)), mul(B, x)), mul(div(B, A), sub(I(1), log(div(B, A)))), div(log(div(B, A)), A), True, [], 'exp(a*x) - b*x has least value (b/a)*(1 - log(b/a))'),
        lambda: (sub(mul(A, x), mul(B, log(x))), sub(B, mul(B, log(div(B, A)))), div(B, A), True, [gt] if r.random() < .5 else [], 'a*x - b*log(x) has least value b - b*log(b/a)'),
        lambda: (add(mul(A, x), div(B, x)), mul(I(2), sqrt(mul(A, B))), sqrt(div(B, A)), True, [gt], 'a*x + b/x has least value 2*sqrt(a*b) for x > 0 (AM-GM)'),
        lambda: (add(mul(A, sin(x)), mul(B, cos(x))), sqrt(add(pw(A, 2), pw(B, 2))), None, False, [], 'a*sin(x) + b*cos(x) has greatest value sqrt(a^2 + b^2)'),
        lambda: (div(log(mul(A, x)), x), div(A, E), div(E, A), False, [gt], 'log(a*x)/x has greatest value a/e'),
        lambda: (mul(pw(x, n), exp(neg(mul(A, x)))), pw(div(I(n), mul(A, E)), n), div(I(n), A), False, [('>=', x, I(0))], 'x^n*exp(-a*x) has greatest value (n/(a*e))^n for x >= 0')][k]()
    if k == 3:
        if abs(ilog10(a / b)) > 60: raise Bad()
    g = r.randint(2, 40) if not h else r.randint(2, 90)
    m = value_q(M, g + 60)
    if m == 0: raise Bad()
    below = (T == low)          # is the claimed constant below M
    c = m + (-1 if below else 1) * abs(m) * Q(r.randint(11, 99), 10) * Q(10) ** -g
    c = approx(c, g + 3, r, 0) if c > 0 else -approx(-c, g + 3, r, 0)
    C = num(c, r)
    if compare(M, C)[0] != (1 if below else -1): raise Bad()
    op = r.choice(['>', '>=']) if low else r.choice(['<', '<='])
    con = (op, f, C) if r.random() < .6 else ({'>': '<', '>=': '<=', '<': '>', '<=': '>='}[op], C, f)
    cl = dict(vars=[('x', r.choice(['real', 'real', 'rat']))], asm=asm, con=con, why=th + '; the constant is off it by about 1 part in 10^%d' % g)
    if T: return cl
    if k == 3:
        with mp.workdps(g + 80):
            w = mp.atan2(mp.mpf(a.numerator) / a.denominator, mp.mpf(b.numerator) / b.denominator); w = to_q(w._mpf_)
    else: w = value_q(X, g + 30)
    if w == 0: raise Bad()
    cl['wit'] = {'x': approx(w, g // 2 + 12, r, 0) if w > 0 else -approx(-w, g // 2 + 12, r, 0)}
    return check_witness(cl)

def v_nat_sums(r, T, h):
    n = var('n'); i, j = r.sample(['i', 'j', 'k', 'm'], 2); v = var(i); S = rq(r, h, False) if h or r.random() < .3 else Q(1); s = num(S, r); k = r.randrange(6); one = I(1)
    if k == 5:                       # partial sums of positive terms, n bounded
        N, p = r.randint(3, 190), r.randint(1, 5); body = div(s, pw(v, p)) if p > 1 else div(s, v); F = big('sum', i, I(1), n, body)
        top = S * sum(Q(1, x ** p) for x in range(1, N + 1)); g = r.randint(4, 60)
        c = approx(top, g, r, 1 if T else 0)
        if (c > top) != T or c == top: raise Bad()
        cl = dict(vars=[('n', r.choice(['nat', 'int']))], asm=[('<=', n, I(N))], con=(r.choice(['<', '<=']), F, num(c, r)), why='the terms are positive, so the sum is greatest at n = %d' % N)
        if T: return cl
        cl['wit'] = {'n': Q(N)}; return check_witness(cl)
    if k <= 1:
        d = r.randint(1, 4); lo = r.choice([0, 1]); cs = [rq(r, h) if r.random() < .8 else Q(0) for _ in range(d)] + [rq(r, h)]
        body = lincomb([(cs[e], None if e == 0 else v if e == 1 else pw(v, e)) for e in range(d, -1, -1)], r); F = big('sum', i, I(lo), n, body)
        P = [Q(0)] * (d + 2)          # closed form by Bernoulli numbers
        for e, ce in enumerate(cs):
            for t in range(e + 1):
                b = Q(1, 2) if t == 1 else mpq_bern(t); P[e + 1 - t] += ce * b * binom(e + 1, t) / (e + 1)
        if lo == 0: P[0] += cs[0]
        G = lincomb([(P[e], None if e == 0 else n if e == 1 else pw(n, e)) for e in range(d + 1, -1, -1)], r); why = 'closed form of a sum of powers (Faulhaber)'
    elif k == 2:
        q = r.choice([Q(2), Q(3), Q(10), Q(1, 2), Q(3, 2), Q(10) ** r.randint(20, 24) if h else Q(7), Q(1, 10)]); R = num(q)
        F = big('sum', i, I(0), n, big('prod', j, I(1), v, R)); G = div(sub(mul(R, big('prod', j, I(1), n, R)), one), sub(R, one)); F, G = (mul(s, F), mul(s, G)); why = 'geometric sum'
    elif k == 3:
        c = r.randint(0, 50); a, b = add(v, I(c)) if c else v, add(v, I(c + 1)); F = big('sum', i, I(1), n, div(s, mul(a, b))); G = mul(s, div(n, mul(I(c + 1), add(n, I(c + 1))))); why = 'telescoping sum'
    else:
        c = r.randint(0, 50); F = mul(s, big('prod', i, I(1), n, add(one, div(one, add(v, I(c)) if c else v)))); G = mul(s, div(add(n, I(c + 1)), I(c + 1))); why = 'telescoping product'
    if T: con = [F, G]; op = r.choice(['=', '=', '=', '<=', '>='])
    else:
        m = r.randint(1, 9); d = None
        for t in range(m): d = (n if t == 0 else mul(d, sub(n, I(t))))
        g = gapexp(r, False, 300); sg = r.choice([1, -1]); G = add(G, mul(num(sg * S * Q(10) ** -g, r), d)); con = [F, G]; op = r.choice(['=', '=', '<=' if sg < 0 else '>=']); why = 'a true formula plus a term that is 0 for n < %d' % m
    if r.random() < .3: con = con[::-1]; op = {'<=': '>=', '>=': '<='}.get(op, op)
    cl = dict(vars=[('n', 'nat')], asm=[], con=(op, *con), why=why)
    if T: return cl
    cl['wit'] = {'n': Q(m + r.choice([0, 0, 1, 20]))}; return check_witness(cl)

def binom(n, k):
    c = 1
    for i in range(k): c = c * (n - i) // (i + 1)
    return c

def v_growth(r, T, h):
    """f(n) = b^n / n^m or n! / b^n, once it is increasing"""
    n = var('n'); j = r.choice('ijk'); N = r.randint(3, 150) if h else r.randint(3, 25); fac = r.random() < .4
    if fac:
        b = Q(r.randint(2, N)); F, Gn = big('prod', j, I(1), n, var(j)), big('prod', j, I(1), n, num(b)); f = lambda n: Q(fact(n)) / b ** n; why = 'n!/b^n does not decrease once n + 1 >= b'
    else:
        b, m = r.choice([Q(2), Q(3), Q(10), Q(3, 2), Q(7, 2), Q(10 ** 12) if h else Q(5), Q(10) ** 30 if h else Q(4)]), r.randint(1, 8)
        if b * Q(N, N + 1) ** m < 1: raise Bad()
        F, Gn = big('prod', j, I(1), n, num(b, r)), pw(n, m) if m > 1 else n; f = lambda n: b ** n / Q(n) ** m; why = 'b^n/n^m increases once b*(n/(n+1))^m >= 1'
    g = r.randint(3, 60); c = approx(f(N), g, r, 0 if T else 1); C = num(c, r)
    if (c <= f(N)) != T: raise Bad()
    asm = [('>=', n, I(N))] if r.random() < .5 else [('>', n, I(N - 1))]
    strict = c != f(N); op = r.choice(['>', '>=']) if strict else '>='
    con = (op, F, mul(C, Gn)) if r.random() < .5 else (op, div(F, Gn), C)
    cl = dict(vars=[('n', r.choice(['nat', 'int']))], asm=asm, con=con, why=why + '; checked at n = %d' % N)
    if T: return cl
    cl['wit'] = {'n': Q(N)}; return check_witness(cl)
def fact(n):
    c = 1
    for i in range(2, n + 1): c *= i
    return c

def v_whole_numbers(r, T, h):
    k = r.randrange(5); n, m = var('n'), var('m'); H = 10 ** abs(expo_v(r)) if h else r.randint(1, 99)
    if k == 0:                       # n^e never r mod p
        e, p = r.choice([(2, 3), (2, 4), (2, 5), (2, 7), (2, 11), (2, 13), (3, 7), (3, 9), (3, 13), (4, 5), (4, 16), (6, 7), (6, 9)]); M = p * H
        if T:
            res = {x ** e % p for x in range(p)}; c = r.choice([x for x in range(p) if x not in res]) + p * r.randint(0, H); wit = None
        else: x, y = r.randint(2, 10 ** (abs(expo_v(r)) if h else 3)), r.randint(1, 50) * r.choice([1, -1]); c = x ** e - M * y; wit = {'n': Q(x), 'm': Q(y)}
        cl = dict(vars=[('n', 'int'), ('m', 'int')], asm=[], con=('/=', pw(n, e), lincomb([(Q(M), m), (Q(c), None)], r)), why='powers n^%d never leave this remainder on division by %d' % (e, p) if T else '')
    elif k == 1:                     # linear equations
        a, b = r.randint(2, 99) * H + r.randint(0, 9), r.randint(2, 99) * r.randint(1, H) + 1; d = r.choice([2, 3, 6, 7, 10]); a, b = a * d, b * d; g = gcd(a, b)
        if T: c = g * r.randint(1, H) + r.randint(1, g - 1); wit = None
        else: x, y = r.randint(-H, H), r.randint(-99, 99); c = a * x + b * y; wit = {'n': Q(x), 'm': Q(y)}
        cl = dict(vars=[('n', 'int'), ('m', 'int')], asm=[], con=('/=', lincomb([(Q(a), n), (Q(b), m)], r), num(c, r)), why='gcd of the coefficients does not divide the constant' if T else '')
    elif k in (2, 3):                # perfect powers
        e = r.choice([2, 2, 3]); x = r.randint(2, 10 ** min(400, abs(expo_v(r)))) if h else r.randint(2, 9999); y = r.randint(1, 99) if k == 3 else 1
        c = Q(x, y) ** e; dom = 'rat' if k == 3 else r.choice(['nat', 'int'])
        if T:
            c = c + r.choice([1, -1, 2]) * (Q(1, y ** e))
            if e == 3: dom, c = 'nat', Q(x ** 3 + r.choice([1, -1]))
            if c <= 1 or (e == 2 and isqrt(c.numerator) ** 2 == c.numerator and isqrt(c.denominator) ** 2 == c.denominator): raise Bad()
        wit = None if T else {'n': Q(x, y)}
        cl = dict(vars=[('n', dom)], asm=[], con=('/=', pw(n, e), num(c, r) if r.random() < .5 else num(c)), why='the constant is not a perfect power' if T else '')
    else:                            # between neighbours
        c = r.randint(2, H * 10); wit = {'n': Q(c) if not T else None}
        if T: con = r.choice([('>=', n, I(c + 1)), ('>=', pw(n, 2), num((c + 1) ** 2)), ('>=', sub(n, I(c)), I(1))])
        else: con = r.choice([('>', n, I(c + 1)), ('>', pw(n, 2), num((c + 1) ** 2)), ('/=', sub(n, I(c)), I(1))]); wit = {'n': Q(c + 1)}
        cl = dict(vars=[('n', r.choice(['nat', 'int']))], asm=[('>', n, num(c, r))], con=con, why='whole n > c gives n >= c + 1')
    if T: return cl
    cl['wit'] = wit; return check_witness(cl)

def v_monotone(r, T, h):
    """x > A => f(x) against its value at A, for f built from monotone steps"""
    x = var('x'); a = rq(r, h, False); A = num(a, r); f = x; inc = True; pos = True; steps = r.randint(1, 5)   # pos: f > 0 for all x >= A
    ex = r.random() < .75
    for _ in range(steps):
        c = r.randrange(8); q = num(rq(r, h and r.random() < .3, False), r)
        if c == 0: f = add(f, q)
        elif c == 1: f = mul(q, f)
        elif c == 2 and pos: f = pw(f, r.choice([2, 3, 4, 7]))
        elif c == 3 and pos: f = div(q, f); inc = not inc
        elif c == 4 and pos: f = sqrt(f)
        elif c == 5 and pos and ex: f = log(f); pos = inc and compare(subst(f, 'x', A), I(0))[0] == 1
        elif c == 6 and ex: 
            if not inc or value_q(subst(f, 'x', A), 5) < 2000: f = exp(f); pos = True
        elif c == 7: f = sub(f, q); pos = inc and compare(subst(f, 'x', A), I(0))[0] == 1
    if f == x: raise Bad()
    at = subst(f, 'x', A); g = gapexp(r, h, 200); eqq = r.random() < .3
    v = value_q(at, g + 6)
    if v == 0: raise Bad()
    up = inc                          # f >= f(A) if increasing
    side = -1 if T == up else 1
    c = v + side * abs(v) * Q(10) ** -g; c = approx(c, g + 2, r, 0) if c > 0 else -approx(-c, g + 2, r, 0)
    C = num(c, r); s = compare(C, at)[0]
    closed = r.random() < .5
    if eqq and compare(at, at)[1] == 'exact':      # the exact value itself
        C = num(v, r); s = 0; closed = closed if T else True
    elif s != side: raise Bad()
    op = r.choice(['>=', '>']) if s or not closed else '>='
    if s == 0 and not T: op = r.choice(['>', '/='])
    if not up and op != '/=': op = op.replace('>', '<')
    asm = [('>=' if closed else '>', x, A)]
    cl = dict(vars=[('x', r.choice(['real', 'real', 'rat']))], asm=asm, con=(op, f, C), why='left side is strictly %s for x >= A; compared at x = A' % ('increasing' if inc else 'decreasing'))
    if T: return cl
    for w in [a] if closed else [a * (1 + Q(10) ** -(g + e)) for e in (2, 5, 20, 200)]:
        cl['wit'] = {'x': w}; y = cl['why']
        try: return check_witness(cl)
        except Bad: cl['why'] = y
    raise Bad()

def v_functions(r, T, h):
    a, b, c, d = rq(r, h), rq(r, h) if r.random() < .5 else Q(0), rq(r, h), rq(r, h) if r.random() < .3 else Q(0)
    if r.random() < .25: a = c = Q(1)
    x, y, m = var('x'), var('y'), var('m'); u, v = lincomb([(a, x), (b, None)], r), lincomb([(c, y), (d, None)], r); O, Z = I(1), I(0); two = I(2); up, vp = ('>', u, Z), ('>', v, Z); eps = num(Q(10) ** -gapexp(r, h, 700), r)
    ids = [ (add(pw(sin(u), 2), pw(cos(u), 2)), O, []), (sqrt(pw(u, 2)), abs_(u), []), (log(exp(u)), u, []), (exp(log(u)), u, [up]), (abs_(mul(u, v)), mul(abs_(u), abs_(v)), []), (exp(add(u, v)), mul(exp(u), exp(v)), []),
        (sin(mul(two, u)), mul(two, mul(sin(u), cos(u))), []), (cos(add(u, v)), sub(mul(cos(u), cos(v)), mul(sin(u), sin(v))), []), (sin(sub(u, v)), sub(mul(sin(u), cos(v)), mul(cos(u), sin(v))), []), (log(pw(u, 2)), mul(two, log(abs_(u))), []), (log(pw(u, 2)), mul(two, log(u)), []),
        (sqrt(mul(u, v)), mul(sqrt(u), sqrt(v)), [up, vp]), (pw(sqrt(u), 2), u, [up]), (log(mul(u, v)), add(log(u), log(v)), [up, vp]), (log(div(u, v)), sub(log(u), log(v)), [up, vp]), (mul(exp(u), exp(neg(u))), O, []), (pw(cos(u), 2), div(add(O, cos(mul(two, u))), two), []),
        (sin(add(u, mul(mul(two, m), PI))), sin(u), []), (pw(cos(mul(PI, m)), 2), O, []), (sin(mul(PI, m)), Z, []), (sqrt(pw(u, 4)), pw(u, 2), []), (abs_(sub(u, v)), abs_(sub(v, u)), []) ]
    ineq = [ (exp(u), add(O, u), []), (add(abs_(u), abs_(v)), abs_(add(u, v)), []), (O, abs_(sin(u)), []), (add(u, div(O, u)), two, [up]), (sub(u, O), log(u), []), (abs_(u), abs_(sin(u)), []), (cos(u), sub(O, div(pw(u, 2), two)), []), (abs_(sub(u, v)), abs_(sub(abs_(u), abs_(v))), []),
        (add(abs_(u), abs_(v)), sqrt(add(pw(u, 2), pw(v, 2))), []), (add(pw(u, 2), pw(v, 2)), mul(two, mul(u, v)), []), (div(add(u, v), two), sqrt(mul(u, v)), [up, vp]), (exp(abs_(u)), add(add(O, abs_(u)), div(pw(u, 2), two)), []), (log(add(O, pw(u, 2))), Z, []), (sqrt(add(pw(u, 2), O)), abs_(u), []) ]
    wrong = [ ('=', sqrt(pw(u, 2)), u, []), ('=', exp(add(u, v)), add(exp(u), exp(v)), []), ('=', abs_(add(u, v)), add(abs_(u), abs_(v)), []), ('=', sin(mul(two, u)), mul(two, sin(u)), []), ('=', sqrt(add(pw(u, 2), pw(v, 2))), add(abs_(u), abs_(v)), []), ('=', log(add(u, v)), add(log(u), log(v)), [up, vp]),
        ('>', exp(u), O, []), ('>=', exp(u), add(add(O, u), div(pw(u, 2), two)), []), ('>', abs_(u), Z, []), ('<=', log(u), sub(sub(u, O), eps), []), ('>=', exp(u), add(add(O, u), eps), []), ('=', add(pw(sin(u), 2), pw(cos(u), 2)), add(O, eps), []), ('>=', add(u, div(O, u)), two, []),
        ('=', sin(div(mul(PI, m), two)), Z, []), ('=', cos(mul(PI, m)), O, []), ('<=', sqrt(u), u, []), ('>=', pw(u, 2), u, []), ('<', cos(u), O, []), ('<=', exp(u), add(add(O, u), pw(u, 2)), []), ('>=', cos(u), add(sub(O, div(pw(u, 2), two)), eps), []), ('/=', u, Z, []), ('>=', abs_(sub(u, v)), add(sub(abs_(u), abs_(v)), eps), []), ('/=', exp(sin(u)), O, []),
        ('>=', add(pw(u, 2), pw(v, 2)), add(mul(two, mul(u, v)), eps), []), ('<=', abs_(sin(u)), sub(abs_(u), eps), []), ('=', log(mul(u, v)), mul(log(u), log(v)), [up, vp]), ('>', pw(u, 2), Z, []) ]
    src = r.random(); why = ''
    if T:
        if src < .55: L, R, asm = r.choice(ids); op = r.choice(['=', '=', '=', '<=', '>=']); why = 'standard identity for real functions, with linear terms put in'
        else: L, R, asm = r.choice(ineq); op = '>='; why = 'standard inequality for real functions, with linear terms put in'
    elif src < .2: L, R, asm = r.choice(ids); op = r.choice(['/=', '<', '>'])
    elif src < .35: L, R, asm = r.choice(ineq); op = '>'
    else: op, L, R, asm = r.choice(wrong)
    if op in ('>=', '<=', '<', '>') and r.random() < .4: L, R, op = R, L, {'>=': '<=', '<=': '>=', '<': '>', '>': '<'}[op]
    dx = r.choice(['real', 'real', 'rat']); con = (op, L, R); used = [z for z in ('x', 'y', 'm') if has((con, tuple(asm)), ('var', z))]
    cl = dict(vars=[(z, 'int' if z == 'm' else dx) for z in used], asm=asm, con=con, why=why)
    if T: return cl
    cand = [Q(0), Q(1), Q(-1), Q(1, 2), Q(2), Q(3), Q(1, 4), Q(5), Q(-3)]
    for _ in range(25):
        uu, vv = r.choice(cand), r.choice(cand); cl['wit'] = {'x': (uu - b) / a, 'y': (vv - d) / c, 'm': Q(r.randint(1, 5))}
        try: return check_witness(cl)
        except Bad: cl['why'] = why
    raise Bad()

def v_square_root_witness(r, h):
    """false over the reals only at an irrational point"""
    while True:
        d = r.randint(2, 10 ** 6) * (10 ** abs(expo_v(r)) if h else 1) + r.randint(0, 9)
        if isqrt(d) ** 2 != d: break
    x = var('x')
    c = dict(vars=[('x', 'real')], asm=[('>', x, I(0))] if r.random() < .5 else [], con=('/=', pw(x, 2), num(d, r)), why='witness: x = sqrt(%d); irrational, exact by sqrt(d)^2 = d' % d)
    c['size'] = d.bit_length(); return c

VARIED = {'v_poly_identity': v_poly_identity, 'v_quadratic': v_quadratic, 'v_extremum': v_extremum, 'v_natural_sums': v_nat_sums, 'v_growth': v_growth, 'v_whole_numbers': v_whole_numbers, 'v_monotone': v_monotone, 'v_functions': v_functions}

# ---------------------------------------------------------------- assembling
QUOTA = [(f, 260, 150, .66) for f in list(GROUND) + ['ground_assumptions']] + [(f, 200, 120, .5) for f in VARIED]

def text(c, r):
    s = ''
    if c['vars']:
        gs = []
        for v, d in c['vars']:
            if gs and gs[-1][1] == d and r.random() < .8: gs[-1][0].append(v)
            else: gs.append(([v], d))
        s = 'forall ' + ', '.join(' '.join(a) + ' : ' + d for a, d in gs) + '. '
    if c['asm']: s += ', '.join(rel_text(a, r) for a in c['asm']) + ' => '
    return s + rel_text(c['con'], r)

def one(fam, r, T, h):
    if fam in GROUND: return make_ground(fam, r, T, h)
    if fam == 'ground_assumptions': return make_assumed(fam, r, T, h)
    if fam == 'v_whole_numbers' and not T and r.random() < .1: return v_square_root_witness(r, h)
    c = VARIED[fam](r, T, h)
    if T: c['size'] = ground_size(c)
    return c

def run(job):
    fam, T, h, count = job
    r = random.Random('%d/%s/%s/%s' % (SEED, fam, T, h)); out, seen, tries = [], set(), 0
    while len(out) < count:
        tries += 1
        if tries > 60 * count + 2000: raise RuntimeError('cannot fill %s %d/%d' % (job, len(out), count))
        try: c = one(fam, r, T, h); s = text(c, r)
        except (Bad, KeyError, RecursionError): continue
        if (c['size'] >= 53) != h or len(s) > MAXCHARS or s in seen: continue
        if len(s) > 1500 and r.random() < .6: continue
        seen.add(s); out.append(dict(family=fam, huge=h, truth='T' if T else 'F', claim=s, why=c['why']))
    return out

def main():
    jobs = []
    for fam, nf, nt, ph in QUOTA:
        for T, n in ((False, nf), (True, nt)):
            k = round(n * ph); jobs += [(fam, T, True, k), (fam, T, False, n - k)]
    jobs.sort(key=lambda j: (j[0] not in ('zeta_values', 'pi_and_e'), j[2]))      # slowest first
    with Pool(4) as pool: parts = pool.map(run, jobs, chunksize=1)
    rows, seen = [], set()
    for p in parts:
        for c in p:
            key = re.sub('[ ()*]', '', c['claim'].replace('!=', '/='))      # one spelling of each claim
            if key not in seen: seen.add(key); rows.append(c)
    random.Random(SEED).shuffle(rows)
    with open(os.path.join(HERE, 'claims.jsonl'), 'w', encoding='ascii', newline='\n') as f:
        for i, c in enumerate(rows, 1): f.write(json.dumps({'id': 'R%05d' % i, **c}) + '\n')
    print(len(rows), 'claims')

if __name__ == '__main__': main()
