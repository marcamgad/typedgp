"""Independent check of the claims (shares no code with gen.py). Reads raw.jsonl (or a file given as argument), works out
every truth again from the text, writes claims.jsonl with the confirmed ones and rejected.jsonl with the others.
Usage: verify.py [in.jsonl]    See README.md for the methods."""
import sys, re, json, random, threading, itertools, collections, time
from fractions import Fraction as Q
from math import isqrt, comb
import mpmath
from mpmath import libmp as M
if hasattr(sys, "set_int_max_str_digits"): sys.set_int_max_str_digits(0)

class Undefined(Exception): pass
class Cannot(Exception): pass
class Split(Cannot): pass       # the length of a range (args[0], a form) may be positive or not

# ------------------------------------------------------------------ parser
TOK = re.compile(r"\s*(?:(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([A-Za-z_][A-Za-z0-9_']*)|(\.\.|=>|/=|<=|>=|[-+*/^(),.:=<>]))")
FUNS = {"sin", "cos", "exp", "log", "sqrt", "abs", "zeta"}
def num(r): return ("num", Q(r))
def literal(s):
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?", s); f = m[2] or ""; mant = int(m[1]+f); ex = int(m[3] or 0) - len(f)
    if m[3] is None or abs(ex) < 6000: return num(Q(mant)*Q(10)**ex)
    return ("mul", num(mant), ("pow", num(10), ex))
class Parser:
    def __init__(s, text):
        s.t, i, text = [], 0, text.rstrip()
        while i < len(text):
            m = TOK.match(text, i)
            if not m: raise Cannot("syntax at "+text[i:i+20])
            s.t.append((1, m[1]) if m[1] else (2, m[2]) if m[2] else (3, m[3])); i = m.end()
        s.i = 0
    def peek(s): return s.t[s.i] if s.i < len(s.t) else (0, "")
    def take(s, v=None):
        k = s.peek()
        if v is not None and k[1] != v: raise Cannot(f"expected {v}, got {k[1]}")
        s.i += 1; return k
    def expr(s):
        a = s.term()
        while s.peek()[1] in ("+", "-"): a = (("add" if s.take()[1] == "+" else "sub"), a, s.term())
        return a
    def term(s):
        a = s.unary()
        while s.peek()[1] in ("*", "/"): a = (("mul" if s.take()[1] == "*" else "div"), a, s.unary())
        return a
    def unary(s):
        if s.peek()[1] == "-": s.take(); return ("neg", s.unary())
        a = s.atom()
        if s.peek()[1] == "^":
            s.take(); br = s.peek()[1] == "("
            if br: s.take()
            sg = 1
            if s.peek()[1] == "-": s.take(); sg = -1
            k = s.take()
            if not k[1].isdigit(): raise Cannot("exponent")
            if br: s.take(")")
            a = ("pow", a, sg*int(k[1]))
        return a
    def atom(s):
        k, v = s.take()
        if k == 1: return literal(v)
        if v == "(": a = s.expr(); s.take(")"); return a
        if k != 2: raise Cannot("unexpected "+v)
        if v == "pi": return ("pi",)
        if v == "e": return ("fn", "exp", num(1))
        if v in FUNS: s.take("("); a = s.expr(); s.take(")"); return ("fn", v, a)
        if v in ("sum", "prod"):
            s.take("("); x = s.take()[1]; s.take("="); lo = s.expr(); s.take(".."); hi = s.expr(); s.take(","); b = s.expr(); s.take(")"); return ("big", v, x, lo, hi, b)
        return ("var", v)
    def rel(s):
        a = s.expr(); op = s.take()[1]
        if op not in ("=", "/=", "<", "<=", ">", ">="): raise Cannot("relation "+op)
        return (op, a, s.expr())
    def claim(s):
        dom = {}; ass = []
        if s.peek()[1] == "forall":
            s.take()
            while True:
                vs = []
                while s.peek()[1] != ":": vs.append(s.take()[1])
                s.take(); d = s.take()[1]
                for v in vs: dom[v] = d
                if s.peek()[1] == ",": s.take(); continue
                break
            s.take(".")
        rs = [s.rel()]
        while s.peek()[1] == ",": s.take(); rs.append(s.rel())
        if s.peek()[1] == "=>": s.take(); ass = rs; rs = [s.rel()]
        if s.i != len(s.t) or len(rs) != 1: raise Cannot("trailing text")
        return dom, ass, rs[0]

def subst(t, env):
    o = t[0]
    if o == "var": return env.get(t[1], t)
    if o in ("num", "pi"): return t
    if o == "pow": return ("pow", subst(t[1], env), t[2])
    if o == "fn": return ("fn", t[1], subst(t[2], env))
    if o == "big": return ("big", t[1], t[2], subst(t[3], env), subst(t[4], env), subst(t[5], {k: v for k, v in env.items() if k != t[2]}))
    return (o,) + tuple(subst(a, env) for a in t[1:])
def free(t):
    o = t[0]
    if o == "var": return {t[1]}
    if o in ("num", "pi"): return set()
    if o == "pow": return free(t[1])
    if o == "fn": return free(t[2])
    if o == "big": return free(t[3]) | free(t[4]) | (free(t[5]) - {t[2]})
    return set().union(*(free(a) for a in t[1:]))
def has_fn(t):
    if t[0] in ("fn", "pi"): return True
    return any(has_fn(a) for a in t[1:] if isinstance(a, tuple))
def degree(t, v):
    """Degree in v if t is polynomial in v (range sums assumed non-degenerate, checked by the caller)."""
    o = t[0]
    if v not in free(t): return 0
    if o == "var": return 1
    if o == "neg": return degree(t[1], v)
    if o in ("add", "sub"): return max(degree(t[1], v), degree(t[2], v))
    if o == "mul": return degree(t[1], v)+degree(t[2], v)
    if o == "div" and v not in free(t[2]): return degree(t[1], v)
    if o == "pow" and t[2] >= 0: return degree(t[1], v)*t[2]
    if o == "big" and t[1] == "sum": return degree(t[5], v) + (degree(t[5], t[2])+1)*max(degree(t[3], v), degree(t[4], v))
    raise Cannot("not polynomial in "+v)
def regular_ranges(t, v, lo, hi):
    """Every inner range that depends on v has length >= 0 at v = lo and at v = hi (bounds linear in v)."""
    if t[0] == "big" and v in free(t[3]) | free(t[4]):
        if max(degree(t[3], v), degree(t[4], v)) > 1: raise Cannot("bounds")
        for x in (lo, hi):
            e = {v: num(x)}
            if exact(subst(("sub", t[4], t[3]), e)) < -1: raise Cannot("range")
    for a in t[1:]:
        if isinstance(a, tuple): regular_ranges(a, v, lo, hi)
def lagrange(ys, x0, x, inv):
    """Value at x of the polynomial through (x0+i, ys[i])."""
    n = len(ys); tot = 0
    for i in range(n):
        a = b = 1
        for j in range(n):
            if j != i: a = a*(x-x0-j); b = b*(i-j)
        tot += ys[i]*inv(a, b)
    return tot

# ------------------------------------------------------------------ exact rational values
LIMIT = 400000
MEMO = {}
def size(r): return max(r.numerator.bit_length(), r.denominator.bit_length())
def exact(t, env={}):
    o = t[0]
    if o == "num": return t[1]
    if o == "var":
        if t[1] in env: return env[t[1]]
        raise Cannot("free variable")
    if o == "pi": raise Cannot("pi")
    if o == "neg": return -exact(t[1], env)
    if o in ("add", "sub", "mul", "div"):
        a, b = exact(t[1], env), exact(t[2], env)
        if o == "add": return a+b
        if o == "sub": return a-b
        if o == "mul": return a*b
        if b == 0: raise Undefined
        return a/b
    if o == "pow":
        a, n = exact(t[1], env), t[2]
        if a == 0:
            if n < 0: raise Undefined
            return Q(int(n == 0))
        if abs(a) == 1: return a if n % 2 else Q(1)
        if size(a)*abs(n) > LIMIT: raise Cannot("size")
        return a**n
    if o == "fn":
        a = exact(t[2], env); f = t[1]
        if f == "abs": return abs(a)
        if f == "sqrt":
            if a < 0: raise Undefined
            p, q = isqrt(a.numerator), isqrt(a.denominator)
            if p*p == a.numerator and q*q == a.denominator: return Q(p, q)
        elif f == "log" and a <= 0: raise Undefined
        elif f == "zeta" and a == 1: raise Undefined
        elif f == "zeta" and a.denominator == 1 and a <= 0:
            n = -int(a)
            if n == 0: return Q(-1, 2)
            if n % 2 == 0: return Q(0)
            p, q = mpmath.bernfrac(n+1); return -Q(int(p), int(q))/(n+1)
        elif (f, a) in (("exp", 0), ("cos", 0), ("sin", 0), ("log", 1)): return Q(int(f in ("exp", "cos")))
        raise Cannot(f)
    lo, hi = bounds(t, env); n = hi-lo+1; k, b = t[2], t[5]; S = t[1] == "sum"
    if n <= 0: return Q(int(not S))
    if k not in free(b):
        v = exact(b, env); return v*n if S else exact(("pow", num(v), n))
    if n > 8:
        try: return ranged(t, env, lo, hi)
        except Cannot: pass
    if n <= 1200:
        alone = free(b) == {k}; key = (S, k, lo, b); start, acc = lo, Q(int(not S))
        if alone and key in MEMO and MEMO[key][0] <= hi: start, acc = MEMO[key][0]+1, MEMO[key][1]     # continue a shorter range
        for i in range(start, hi+1):
            v = exact(b, {**env, k: Q(i)}); acc = acc+v if S else acc*v
            if size(acc) > LIMIT: raise Cannot("size")
        if alone: MEMO[key] = (hi, acc)
        return acc
    raise Cannot("long range")
def ranged(t, env, lo, hi):
    """Polynomial body: interpolate the sum; a product with a linear body that vanishes in the range is 0."""
    k, b, S = t[2], t[5], t[1] == "sum"
    d = degree(b, k); env1 = {a: num(v) for a, v in env.items() if a != k}; b1 = subst(b, env1); regular_ranges(b1, k, lo, hi)
    if S:
        if d > 80 or d+2 > hi-lo: raise Cannot("degree")
        ys, acc = [], Q(0)
        for i in range(lo, lo+d+2): acc += exact(b1, {k: Q(i)}); ys.append(acc)
        return lagrange(ys, lo, hi, lambda a, b: Q(a, b))
    if d == 1:
        c = exact(b1, {k: Q(0)}); s = exact(b1, {k: Q(1)})-c; r = -c/s
        if r.denominator == 1 and lo <= r <= hi: return Q(0)
    raise Cannot("long product")
def bounds(t, env):
    return whole(t[3], env), whole(t[4], env)
def whole(t, env):
    """The whole value of a closed limit, also when written with functions; Undefined if it is surely not whole."""
    try: r = exact(t, env)
    except Cannot:
        u = subst(t, {k: num(v) for k, v in env.items()})
        if free(u): raise
        f = NF({}).nf(u); f = NF({}).cluster(f)
        if set(f) <= {()}: r = f.get((), Q(0))
        else:
            i = NF({}).rng(f)
            if NINF in i[:2] or INF in i[:2] or max(i[0][2]+i[0][3], i[1][2]+i[1][3]) > 5000: raise Cannot("limit")
            a, b = rat((i[0])), rat((i[1]))
            if a.numerator//a.denominator == b.numerator//b.denominator and a.denominator != 1: raise Undefined
            raise Cannot("limit")
    if r.denominator != 1: raise Undefined
    return int(r)

# ------------------------------------------------------------------ values modulo a random prime
def prime(bits, rng):
    while True:
        p = rng.getrandbits(bits) | 1 | 1 << (bits-1)
        if all(p % s for s in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)) and pow(2, p-1, p) == 1 and all(mr(p, rng.randrange(2, p)) for _ in range(12)): return p
def mr(p, a):
    d, s = p-1, 0
    while d % 2 == 0: d //= 2; s += 1
    x = pow(a, d, p)
    if x in (1, p-1): return True
    for _ in range(s-1):
        x = x*x % p
        if x == p-1: return True
    return False
rng = random.Random(987654321)
PRIMES = [prime(1500, rng)]
def modval(t, env, p):
    o = t[0]
    if o == "num": return t[1].numerator*minv(t[1].denominator, p) % p if t[1].denominator != 1 else t[1].numerator % p
    if o == "var": return modval(("num", env[t[1]]), env, p)
    if o == "neg": return -modval(t[1], env, p) % p
    if o == "add": return (modval(t[1], env, p)+modval(t[2], env, p)) % p
    if o == "sub": return (modval(t[1], env, p)-modval(t[2], env, p)) % p
    if o == "mul": return modval(t[1], env, p)*modval(t[2], env, p) % p
    if o == "div": return modval(t[1], env, p)*minv(modval(t[2], env, p), p) % p
    if o == "pow":
        a = modval(t[1], env, p)
        return pow(a, t[2], p) if t[2] >= 0 else pow(minv(a, p), -t[2], p)
    if o != "big": raise Cannot("function modulo p")
    lo, hi = bounds(t, env); n = hi-lo+1; k, b = t[2], t[5]; S = t[1] == "sum"
    if n <= 0: return int(not S)
    if k not in free(b): v = modval(b, env, p); return v*n % p if S else pow(v, n, p)
    if n <= 1200:
        acc = int(not S)
        for i in range(lo, hi+1): v = modval(b, {**env, k: Q(i)}, p); acc = (acc+v if S else acc*v) % p
        return acc
    if not S: return modval(num(exact(t, env)), env, p)
    d = degree(b, k); regular_ranges(subst(b, {a: num(v) for a, v in env.items() if a != k}), k, lo, hi)
    if d > 80: raise Cannot("degree")
    ys, acc = [], 0
    for i in range(lo, lo+d+2): acc = (acc+modval(b, {**env, k: Q(i)}, p)) % p; ys.append(acc)
    return lagrange(ys, lo, hi, lambda a, b: a % p*pow(b, -1, p)) % p
def minv(a, p):
    if a % p == 0: raise Cannot("division by 0 modulo p")
    return pow(a, -1, p)

# ------------------------------------------------------------------ intervals [lo, hi], a flag tells that an end is not attained
INF, NINF, ZERO, ONE = M.finf, M.fninf, M.fzero, M.fone
PREC = [200]
TRACK = [None]
lt, le, eq = M.mpf_lt, M.mpf_le, M.mpf_eq
sgn = M.mpf_sign
def pt(r):
    p = PREC[0]; return (M.from_rational(r.numerator, r.denominator, p, "f"), M.from_rational(r.numerator, r.denominator, p, "c"), False, False)
FULL = (NINF, INF, True, True)
def widen(x, up):
    if x in (ZERO, INF, NINF): return x
    e = M.mpf_shift(ONE, -PREC[0]); grow = up == (sgn(x) > 0)
    return M.mpf_mul(x, M.mpf_add(ONE, e) if grow else M.mpf_sub(ONE, e), PREC[0]+8, "c" if up else "f")
def iadd(a, b):
    p = PREC[0]; lo = NINF if NINF in (a[0], b[0]) else M.mpf_add(a[0], b[0], p, "f"); hi = INF if INF in (a[1], b[1]) else M.mpf_add(a[1], b[1], p, "c")
    return (lo, hi, a[2] or b[2], a[3] or b[3])
def ineg(a): return (M.mpf_neg(a[1]), M.mpf_neg(a[0]), a[3], a[2])
def imul(a, b):
    p = PREC[0]; c = []
    for x, xo in ((a[0], a[2]), (a[1], a[3])):
        for y, yo in ((b[0], b[2]), (b[1], b[3])):
            if x == ZERO or y == ZERO: c.append((ZERO, ZERO, not ((x == ZERO and not xo) or (y == ZERO and not yo))))
            elif x in (INF, NINF) or y in (INF, NINF): z = INF if sgn(x)*sgn(y) > 0 else NINF; c.append((z, z, True))
            else: c.append((M.mpf_mul(x, y, p, "f"), M.mpf_mul(x, y, p, "c"), xo or yo))
    lo = c[0][0]; hi = c[0][1]
    for z in c[1:]:
        if lt(z[0], lo): lo = z[0]
        if lt(hi, z[1]): hi = z[1]
    # zero may also be attained inside a factor whose ends are not zero
    z0 = any(i[0] != ZERO and i[1] != ZERO and lt(i[0], ZERO) and lt(ZERO, i[1]) for i in (a, b))
    return (lo, hi, all(z[2] for z in c if z[0] == lo) and not (lo == ZERO and z0), all(z[2] for z in c if z[1] == hi) and not (hi == ZERO and z0))
def has0(a): return (lt(a[0], ZERO) or (a[0] == ZERO and not a[2])) and (lt(ZERO, a[1]) or (a[1] == ZERO and not a[3]))
def iinv(a, strict):
    p = PREC[0]
    if has0(a):
        if a[0] == a[1] == ZERO: raise Undefined
        if strict: raise Cannot("denominator near 0")
    if lt(a[0], ZERO) and lt(ZERO, a[1]): return FULL
    r = lambda x, d: ZERO if x in (INF, NINF) else M.mpf_div(ONE, x, p, d)
    if lt(a[0], ZERO): return (NINF if a[1] == ZERO else r(a[1], "f"), r(a[0], "c"), a[3] or a[1] == ZERO, a[2] or a[0] == NINF)
    return (r(a[1], "f"), INF if a[0] == ZERO else r(a[0], "c"), a[3] or a[1] == INF, a[2] or a[0] == ZERO)
def pw(x, n, up):
    if x in (ZERO, ONE): return x
    if x == INF: return INF
    r = M.mpf_pow_int(x, n, PREC[0]+n.bit_length()*2+40, "n")
    return widen(r, up)
def ipow(a, n, strict=False):
    if n == 0:
        if has0(a): raise Cannot("0^0")
        return pt(Q(1))
    if n == 1: return a
    if n < 0: return iinv(ipow(a, -n, strict), strict) if n % 2 or not (lt(a[0], ZERO) and lt(ZERO, a[1])) or strict else iinv(ipow(a, -n), False)
    if le(ZERO, a[0]): return (pw(a[0], n, False), pw(a[1], n, True), a[2], a[3])
    if le(a[1], ZERO):
        r = ipow(ineg(a), n); return ineg(r) if n % 2 else r
    m = ipow((ZERO, a[1], False, a[3]), n); l = ipow((ZERO, M.mpf_neg(a[0]), False, a[2]), n)
    if n % 2: return (M.mpf_neg(l[1]), m[1], l[3], m[3])
    return (ZERO, l[1] if lt(m[1], l[1]) else m[1], False, m[3] and l[3])
def ifun(f, a, strict):
    p = PREC[0]; lo, hi, x, y = a
    if f == "abs":
        if le(ZERO, lo): return a
        if le(hi, ZERO): return ineg(a)
        n = M.mpf_neg(lo); return (ZERO, hi if lt(n, hi) else n, False, x and y)
    if f == "exp":
        g = lambda z, up: (ZERO if z == NINF else INF if z == INF else ONE if z == ZERO else widen(M.mpf_exp(z, p+30, "n"), up))
        l, h, x, y = g(lo, False), g(hi, True), x or lo == NINF, y or hi == INF
        if lt(ZERO, lo) and le(l, ONE): l, x = ONE, True       # exp(z) > 1 for z > 0, however small
        if lt(hi, ZERO) and le(ONE, h): h, y = ONE, True
        return l, h, x, y
    if f in ("log", "sqrt"):
        if lt(hi, ZERO) or (f == "log" and hi == ZERO): raise Undefined
        if strict and (lt(lo, ZERO) or f == "log" and lo == ZERO): raise Cannot("sign unknown")
        if lt(lo, ZERO): lo, x = ZERO, False
        g = lambda z, up: INF if z == INF else (NINF if f == "log" else ZERO) if z == ZERO else (ZERO if f == "log" else ONE) if z == ONE else widen(M.mpf_log(z, p+30, "n") if f == "log" else M.mpf_sqrt(z, p+30, "n"), up)
        return (g(lo, False), g(hi, True), x or (f == "log" and lo == ZERO), y)
    if f in ("sin", "cos"):
        one = (M.mpf_neg(ONE), ONE, False, False)
        if lo in (INF, NINF) or hi in (INF, NINF): return one
        w = M.mpf_sub(hi, lo, 30, "c"); mag = max(0, lo[2]+lo[3], hi[2]+hi[3])
        if lt(M.mpf_shift(ONE, -20), w): return one
        v = (M.mpf_sin if f == "sin" else M.mpf_cos)(lo, p+mag+40, "n"); err = M.mpf_add(w, M.mpf_shift(ONE, -p), 60, "c")
        l, h = M.mpf_sub(v, err, p+60, "f"), M.mpf_add(v, err, p+60, "c")
        return (l if lt(one[0], l) else one[0], h if lt(h, ONE) else ONE, False, False)
    if f == "zeta" and lo == hi:
        n = rat((lo))
        if n.denominator == 1 and n >= 3: return iadd(iadd(pt(Q(1)), ipow(pt(Q(2)), -int(n))), ztail(int(n)))
        if n == 2: return imul(ipow((M.mpf_pi(p, "f"), M.mpf_pi(p, "c"), False, False), 2), pt(Q(1, 6)))
    if f == "zeta" and lt(ZERO, lo) and INF != hi and (lt(ONE, lo) or lt(hi, ONE)):   # decreasing on both sides of 1
        return (zpos(rat((hi)))[0], zpos(rat((lo)))[1], True, True)
    raise Cannot(f)
ZP = {}
def zpos(s, n=40, m=16):
    """zeta(s), s > 0, by Euler and Maclaurin: for real s the error is below the first term left out."""
    old = PREC[0]; PREC[0] = min(old, 5000); key = s, PREC[0]
    if key in ZP: PREC[0] = old; return ZP[key]
    try:
        S = pt(s); pwr = lambda j, z: ifun("exp", ineg(imul(z, ifun("log", pt(Q(j)), True))), True); tot = pt(Q(1))
        for j in range(2, n+1): tot = iadd(tot, pwr(j, S))
        N = pwr(n, S); tot = iadd(tot, iadd(imul(imul(N, pt(Q(n))), iinv(iadd(S, pt(Q(-1))), True)), imul(N, pt(Q(-1, 2)))))
        c = imul(S, pt(Q(1, 2*n)))              # s(s+1)...(s+2j-2) n^(1-2j) / (2j)!
        for j in range(1, m+1):
            t = imul(imul(c, N), pt(Q(*map(int, mpmath.bernfrac(2*j)))))
            if j < m: tot = iadd(tot, t)
            c = imul(imul(c, imul(iadd(S, pt(Q(2*j-1))), iadd(S, pt(Q(2*j))))), pt(Q(1, n*n*(2*j+1)*(2*j+2))))
        h = ifun("abs", t, True)[1]; ZP[key] = iadd(tot, (M.mpf_neg(h), h, False, False)); return ZP[key]
    finally: PREC[0] = old
def ztail(n):
    """sum of j^-n for j >= 3, n >= 3: above partial sums, below partial sum + integral."""
    J = 3 if n > 600 else 3000 if n < 10 else 60
    if n <= 600:
        with mpmath.workprec(PREC[0]+60+3*n): v = mpmath.zeta(n)-1-mpmath.mpf(2)**-n
        return (widen(v._mpf_, False), widen(v._mpf_, True), False, False)
    lo = pt(Q(0))
    for j in range(3, J+1): lo = iadd(lo, ipow(pt(Q(j)), -n))
    r = imul(ipow(pt(Q(J)), -n), pt(Q(J, n-1))); return (lo[0], iadd(lo, r)[1], True, True)
def ival(t, box, strict=False):
    r = ival_(t, box, strict)
    if TRACK[0] is not None:
        for z in r[:2]:
            if z not in (ZERO, INF, NINF) and abs(z[2]+z[3]) > 1024: TRACK[0] = True
    return r
def ival_(t, box, strict):
    o = t[0]
    if o == "num": return pt(t[1])
    if o == "var": return box[t[1]]
    if o == "pi": return (M.mpf_pi(PREC[0], "f"), M.mpf_pi(PREC[0], "c"), True, True)
    if o == "neg": return ineg(ival(t[1], box, strict))
    if o in ("add", "sub", "mul", "div"):
        a, b = ival(t[1], box, strict), ival(t[2], box, strict)
        return iadd(a, b) if o == "add" else iadd(a, ineg(b)) if o == "sub" else imul(a, b) if o == "mul" else imul(a, iinv(b, strict))
    if o == "pow": return ipow(ival(t[1], box, strict), t[2], strict)
    if o == "fn": return ifun(t[1], ival(t[2], box, strict), strict)
    S = t[1] == "sum"; k, b = t[2], t[5]
    try: lo, hi = bounds(t, {v: rat((i[0])) for v, i in box.items() if i[0] == i[1]})
    except KeyError: raise Cannot("bounds")
    n = hi-lo+1
    if n <= 0: return pt(Q(int(not S)))
    if k not in free(b): v = ival(b, box, strict); return imul(v, pt(Q(n))) if S else ipow(v, n, strict)
    if n <= 1200:
        alone = free(b) == {k}; key = (S, k, lo, b, PREC[0], strict); start, acc = lo, pt(Q(int(not S)))
        if alone and key in MEMO and MEMO[key][0] <= hi: start, acc = MEMO[key][0]+1, MEMO[key][1]
        for i in range(start, hi+1): v = ival(b, {**box, k: pt(Q(i))}, strict); acc = iadd(acc, v) if S else imul(acc, v)
        if alone: MEMO[key] = (hi, acc)
        return acc
    try: return pt(exact(subst(t, {v: num(rat((i[0]))) for v, i in box.items() if i[0] == i[1]})))
    except Cannot: pass
    body = lambda a, z: ival(b, {**box, k: (pt(Q(a))[0], pt(Q(z))[1], False, False)}, strict)
    if S: return imul(body(lo, hi), pt(Q(n)))
    m = hi-300; v = body(lo, m)
    if lt(v[0], ZERO): raise Cannot("sign in a long product")
    acc = ipow(v, m-lo+1, strict)
    for i in range(m+1, hi+1): acc = imul(acc, body(i, i))
    return acc

# ------------------------------------------------------------------ normal form: sums of coefficient * product of atom^exponent
BITS = 4096
SMALL = [p for p in range(2, 1000) if all(p % d for d in range(2, isqrt(p)+1))]
def factor(n):
    f = {}
    for p in SMALL:
        if n < p: break
        while n % p == 0: n //= p; f[p] = f.get(p, 0)+1
    if n > 1: f[n] = 1
    return f
IDS = {}
def aid(z): return IDS.setdefault(z[0], len(IDS))     # one fixed order of the atoms
ATOMS = {}
def one_copy(f):
    """The same form with one shared object per atom, so that comparing deep nests stays cheap."""
    return {tuple((ATOMS.setdefault(a, a), e) for a, e in k): c for k, c in f.items()}
class NF:
    """Works inside one box (ranges of the variables), which gives the signs of atoms."""
    def __init__(s, box, dom={}, tele=()): s.box = dict(box); s.cache = {}; s.depth = 0; s.dom = dom; s.tele = tele; s.rows = []; s.raw = False
    def rng_atom(s, a):
        if a in s.cache and s.cache[a][0] == PREC[0]: return s.cache[a][1]
        k = a[0]
        if k == "v": r = s.box[a[1]]
        elif k == "p": r = pt(Q(a[1]))
        elif k == "pi": r = ival(("pi",), {})
        elif k == "sum": r = s.rng(dict(a[1]))
        elif k == "exp": r = ifun("exp", imul(s.rng({a[1]: Q(1)}), pt(Q(1, a[2]))), False)
        elif k == "ztail": r = ztail(a[1])
        elif k == "big": r = s.rng_big(a)
        else: r = ifun(k, s.rng(dict(a[1])), False)
        s.cache[a] = (PREC[0], r); return r
    def rng(s, f):
        tot = pt(Q(0))
        for key, c in f.items():
            v = pt(c)
            for a, e in key: v = imul(v, ipow(s.rng_atom(a), e))
            tot = iadd(tot, v)
        return tot
    def nonneg(s, a): return a[0] in ("p", "exp", "sqrt", "abs", "pi", "ztail") or le(ZERO, s.rng_atom(a)[0])
    def add(s, f, g, c=1):
        r = dict(f)
        for k, v in g.items():
            w = r.get(k, 0)+c*v
            if w: r[k] = w
            else: r.pop(k, None)
        return r
    def norm(s, c, d):
        """One term c * prod atom^e, as a sum."""
        extra = []; out = {}
        for a, e in d.items():
            a = ATOMS.setdefault(a, a)
            if e == 0: continue
            if a[0] == "p":
                p, v = a[1], 0
                n, m = c.numerator, c.denominator
                while n and n % p == 0: n //= p; v += 1
                while m % p == 0: m //= p; v -= 1
                e += v; c = Q(n, m)
                if a not in ATOMS: ATOMS[a] = a
                if abs(e)*p.bit_length() < BITS: c *= Q(p)**e
                else: out[a] = e
            elif a[0] == "sqrt" and e not in (0, 1): extra.append(s.pow(dict(a[1]), e//2)); out.update({a: 1} if e % 2 else {})
            elif a[0] == "abs" and e not in (0, 1): extra.append(s.pow(dict(a[1]), e-e % 2)); out.update({a: 1} if e % 2 else {})
            elif a[0] == "sin" and 2 <= e <= 24:
                extra.append(s.pow({(): Q(1), ((("cos", a[1]), 2),): Q(-1)}, e//2)); out.update({a: 1} if e % 2 else {})
            elif a[0] == "big" and a[1] == "prod" and dict(a[3]) == {(): Q(-1)}: out.update({a: 1} if e % 2 else {})
            else: out[a] = e
        f = {(tuple(sorted(out.items(), key=aid)) if len(out) > 1 else tuple(out.items())): c} if c else {}
        for g in extra: f = s.mul(f, g)
        return f
    def mul(s, f, g):
        if len(f)*len(g) > 4000: raise Cannot("too many terms")
        r = {}
        for k1, c1 in f.items():
            for k2, c2 in g.items():
                d = dict(k1)
                for a, e in k2: d[a] = d.get(a, 0)+e
                r = s.add(r, s.norm(c1*c2, d))
        return r
    def numpow(s, c, n):
        if c == 0:
            if n <= 0: raise Undefined
            return {}
        if size(c)*abs(n) < BITS or abs(c) == 1: return {(): c**n if abs(c) != 1 else (c if n % 2 else Q(1))}
        d = {}
        for m, g in ((abs(c.numerator), 1), (c.denominator, -1)):
            for p, e in factor(m).items(): d[("p", p)] = d.get(("p", p), 0)+e*n*g
        return s.norm(Q(-1 if c < 0 and n % 2 else 1), d)
    def pow(s, f, n):
        if n == 0: return {(): Q(1)}
        if not f:
            if n < 0: raise Undefined
            return {}
        if len(f) == 1:
            (key, c), = f.items(); return s.mul(s.numpow(c, n), s.norm(Q(1), {a: e*n for a, e in key}))
        if 0 < n <= 40 and comb(n+len(f)-1, n) <= 400:
            r = f
            for _ in range(n-1): r = s.mul(r, f)
            return r
        return one_copy({((("sum", frozenset(f.items())), n),): Q(1)})
    def nf(s, t, env={}):
        o = t[0]
        if o == "num": return {(): t[1]} if t[1] else {}
        if o == "nf": return t[1]
        if o == "var": return s.nf(env[t[1]]) if t[1] in env else {((("v", t[1]), 1),): Q(1)}
        if o == "pi": return {((("pi",), 1),): Q(1)}
        if o == "neg": return s.add({}, s.nf(t[1], env), -1)
        if o == "add": return s.add(s.nf(t[1], env), s.nf(t[2], env))
        if o == "sub": return s.add(s.nf(t[1], env), s.nf(t[2], env), -1)
        if o == "mul": return s.mul(s.nf(t[1], env), s.nf(t[2], env))
        if o == "div": return s.quotient(s.nf(t[1], env), s.nf(t[2], env))
        if o == "pow": return s.pow(s.nf(t[1], env), t[2])
        if o == "fn":
            if t[1] == "sqrt" and t[2][0] == "pow" and t[2][2] % 2 == 0: return s.pow(s.fun("abs", s.nf(t[2][1], env)), t[2][2]//2)
            return s.fun(t[1], s.nf(t[2], env))
        S = t[1] == "sum"; k, b = t[2], t[5]; lo, hi = s.nf(t[3], env), s.nf(t[4], env); ln = s.add(s.add(hi, lo, -1), {(): Q(1)})
        if not ln or (set(ln) == {()} and ln[()] <= 0): return {} if S else {(): Q(1)}
        cl = lambda z: z.get((), Q(0)) if set(z) <= {()} else None
        LO, HI = lo, hi
        lo, hi, n = cl(lo), cl(hi), cl(ln)
        for z in (lo, hi):
            if z is not None and z.denominator != 1: raise Undefined
        if n is None or lo is None: return s.symbolic(t, env, LO, HI, ln)
        if k not in free(b): v = s.nf(b, env); return s.mul(v, {(): n}) if S else s.pow(v, int(n))
        if n > 300:
            try: return {(): exact(t)} if not free(t) else self_cannot()
            except Cannot: return s.symbolic(t, env, LO, HI, ln)
        acc = {} if S else {(): Q(1)}
        for i in range(int(lo), int(hi)+1): v = s.nf(b, {**env, k: num(i)}); acc = s.add(acc, v) if S else s.mul(acc, v)
        return acc
    def whole_form(s, f):
        """Every monomial is a whole number for whole values of the variables."""
        return all(c.denominator == 1 and all(e >= 0 and (a[0] == "p" or a[0] == "v" and (a[1][0] == "#" or s.dom.get(a[1]) in ("nat", "int"))) for a, e in k) for k, c in f.items())
    def quotient(s, u, v):
        if u == v: return {(): Q(1)}
        if len(v) == 2 and len(u) == 2:
            (a, x), (b, y) = v.items()
            for w in ({a: x, b: -y}, {a: -x, b: y}):
                if s.mul(v, w) == u: return w
        return s.mul(u, s.pow(v, -1))
    def symbolic(s, t, env, lo, hi, ln):
        """A range whose ends are forms. Closed formula for bodies polynomial in the index, else an atom that depends on the
        length and on the body written with the index counted from 0."""
        S = t[1] == "sum"; k, b = t[2], t[5]; one = {(): Q(1)}
        for z in (lo, hi):
            if not names(z) and not s.whole_form(z): raise Cannot("limit not surely whole")
        i = s.rng(s.cluster(ln))
        if le(i[1], ZERO): return {} if S else one
        if not le(ZERO, i[0]):
            if any(le(ZERO, s.rng(s.cluster(s.add(ln, r, -1)))[0]) for _, r in s.rows): i = (ZERO, INF, False, True)
            elif any(le(s.rng(s.cluster(s.add(ln, r)))[1], ZERO) for _, r in s.rows): return {} if S else one
            elif any(le(ZERO, s.rng(s.cluster(s.add(s.add(ln, r1, -1), r2, -1)))[0]) for (_, r1), (_, r2) in itertools.combinations_with_replacement(s.rows[:12], 2)): i = (ZERO, INF, False, True)
            else: raise Split(ln)
        for kk, g in s.tele:
            if kk == k:
                r = s.telescoped(t, env, lo, hi, g, S)
                if r is not None: return r
        if not S and k in free(b) and b[0] in ("mul", "div", "neg") or not S and b[0] == "pow" and k in free(b):
            P = lambda u: s.symbolic(t[:5]+(u,), env, lo, hi, ln)
            r = s.multiplied_first(t, env, lo, ln, i)
            if r is not None: return r
            if b[0] == "pow": return s.pow(P(b[1]), b[2]) if b[2] else one
            if b[0] == "neg": return s.mul(P(num(-1)), P(b[1]))
            return s.mul(P(b[1]), P(b[2]) if b[0] == "mul" else s.pow(P(b[2]), -1))
        d = f"#{s.depth}"; v = {((("v", d), 1),): Q(1)}; res = None
        for start, sg in ((lo, 1), (hi, -1)):
            old = s.box.get(d); s.box[d] = (ZERO, M.mpf_sub(i[1], ONE, PREC[0], "c") if i[1] != INF else INF, False, i[1] == INF); s.cache = {}; s.depth += 1
            keep = s.rows; s.rows = keep+[(False, s.add(s.add(ln, v, -1), {(): Q(-1)}))]
            try: f = s.nf(b, {**env, k: ("nf", s.add(start, v, sg))})
            finally: s.depth -= 1; s.cache = {}; s.rows = keep
            r = (None if s.raw else s.summed(f, d, ln)) if S else s.multiplied(f, d, ln)
            if r is not None: return r
            if res is None: res = f
            if not S: break
        # not polynomial: atoms, one per monomial of the body
        c = ln.get((), Q(0)); base = {k_: v_ for k_, v_ in ln.items() if k_ != ()}
        s.box[d] = (ZERO, INF, False, True)
        if base and set(base) != {()}:        # count from the least length
            m = s.rng(s.cluster(base))[0]
            if m not in (INF, NINF) and abs(m[2]+m[3]) < 60: m = rat((m)); m = Q(m.numerator//m.denominator); c += m; base = s.add(base, {(): -m} if m else {})
        if base and 0 < c <= 50 and c.denominator == 1 and le(ZERO, s.rng(base)[0]):    # take the last terms off
            acc = s.atoms(res, d, base, S)
            for j in range(int(c)):
                w = s.nf(b, {**env, k: ("nf", s.add(s.add(lo, base), {(): Q(j)} if j else {}))}); acc = s.add(acc, w) if S else s.mul(acc, w)
            return acc
        return s.atoms(res, d, ln, S)
    def multiplied_first(s, t, env, lo, ln, i):
        """The product as a whole, when it is 1 or 0; None otherwise."""
        d = f"#{s.depth}"; old = s.box.get(d); s.box[d] = (ZERO, M.mpf_sub(i[1], ONE, PREC[0], "c") if i[1] != INF else INF, False, i[1] == INF); s.cache = {}; s.depth += 1
        try: f = s.nf(t[5], {**env, t[2]: ("nf", s.add(lo, {((("v", d), 1),): Q(1)}))})
        finally: s.depth -= 1; s.cache = {}
        return s.multiplied(f, d, ln) if not f or f == {(): Q(1)} or all(d in names(k) or k == () or True for k in f) and len(f) > 1 else None
    def summed(s, f, d, ln):
        tot = {}; parts = {}
        for key, c in f.items():
            e, rest = 0, []
            for a, x in key:
                if a == ("v", d): e = x
                elif d in names(a): return None
                else: rest.append((a, x))
            if e < 0 or e > 60: return None
            parts[e] = s.add(parts.get(e, {}), {tuple(rest): c})
        for e, g in parts.items(): tot = s.add(tot, s.mul(g, s.poly(faulhaber(e), ln)))
        return tot
    def poly(s, cs, x):
        r = {}
        for c in reversed(cs): r = s.add(s.mul(r, x), {(): c} if c else {})
        return r
    def multiplied(s, f, d, ln):
        if f == {(): Q(1)}: return f
        if not f: raise Split(s.add(ln, {(): Q(-1)}))
        v = ((("v", d), 1),)
        if v in f and not any(d in names(k) for k in f if k != v):     # linear in the index: is its root in the range?
            r = {k: -c/f[v] for k, c in f.items() if k != v}
            if s.whole_form(r):
                if le(ZERO, s.rng(s.cluster(r))[0]) and le(ZERO, s.rng(s.cluster(s.add(s.add(ln, r, -1), {(): Q(-1)})))[0]): return {}
                if s.rng(s.cluster(r))[1] != INF and not lt(s.rng(s.cluster(r))[1], ZERO) and names(ln) and le(ZERO, s.rng(r)[0]): raise Split(s.add(ln, r, -1))
        return None
    def atoms(s, f, d, ln, S):
        L = frozenset(ln.items()); at = lambda g: ATOMS.setdefault(("big", "sum" if S else "prod", L, frozenset(g.items()), d), ("big", "sum" if S else "prod", L, frozenset(g.items()), d)); r = {} if S else {(): Q(1)}
        if S:
            groups = {}
            for key, c in f.items():
                out = tuple((a, e) for a, e in key if d not in names(a)); inn = tuple((a, e) for a, e in key if d in names(a)); groups[inn] = s.add(groups.get(inn, {}), {out: c})
            for inn, g in groups.items(): r = s.add(r, s.mul(g, not s.raw and s.summed({inn: Q(1)}, d, ln) or {((at({inn: Q(1)}), 1),): Q(1)}))
            return r
        if len(f) > 1: return {((at(f), 1),): Q(1)}
        (key, c), = f.items(); ps = {}
        for m, g in ((abs(c.numerator), 1), (c.denominator, -1)):
            for p, e in factor(m).items(): ps[p] = ps.get(p, 0)+e*g
        if c < 0: r = s.mul(r, {((at({(): Q(-1)}), 1),): Q(1)})
        for p, e in ps.items(): r = s.mul(r, {((at({(): Q(p)}), e),): Q(1)})
        for a, e in key: r = s.mul(r, {((at({((a, 1),): Q(1)}), e),): Q(1)})
        return r
    def rng_big(s, a):
        _, op, L, B, d = a; old = s.box.get(d); L_ = s.rng(dict(L))[1]; s.box[d] = (ZERO, INF if L_ == INF else M.mpf_sub(L_, ONE, PREC[0], "c"), False, L_ == INF); s.cache = {}; b = s.rng(dict(B)); s.cache = {}
        if op == "sum":
            return (ZERO, INF, False, True) if le(ZERO, b[0]) else (NINF, ZERO, True, False) if le(b[1], ZERO) else FULL
        if le(ONE, b[0]): return (ONE, INF, False, True)
        if sat(b, ">="): return (ZERO, ONE if le(b[1], ONE) else INF, sat(b, ">"), not le(b[1], ONE))
        return (M.mpf_neg(ONE), ONE, False, False) if le(M.mpf_neg(ONE), b[0]) and le(b[1], ONE) else FULL
    def telescoped(s, t, env, lo, hi, g, S):
        k, b = t[2], t[5]; prev = subst(g, {k: ("sub", ("var", k), num(1))}); d = "sub" if S else "div"
        if any(x[0] == "big" for x in walk(b)) or any(x[0] == "big" for x in walk(g)): return None
        if not identity((d, g, prev), b): return None
        a, z = s.rng(s.cluster(lo)), s.rng(s.cluster(hi)); f = {(): Q(-1)}; bx = dict(s.box)
        for v in env: bx.pop(v, None)
        top = z[1] if le(a[0], z[1]) else a[0]
        ival(b, {**bx, k: (a[0], top, a[2], z[3])}, True); ival(g, {**bx, k: (M.mpf_sub(a[0], ONE, 200, "f") if a[0] != NINF else NINF, top, a[2], z[3])}, True)
        u, w = s.nf(g, {**env, k: ("nf", hi)}), s.nf(g, {**env, k: ("nf", s.add(lo, f))})
        return s.add(u, w, -1) if S else s.mul(u, s.pow(w, -1))
    def fun(s, f, u): return one_copy(s.fun_(f, u))
    def fun_(s, f, u):
        one = {(): Q(1)}; fz = frozenset(u.items()); const = set(u) <= {()}; c0 = u.get((), Q(0)) if const else None
        if f == "exp":
            r = one
            for key, c in u.items():
                if len(key) == 1 and key[0][0][0] == "log" and key[0][1] == 1 and c.denominator == 1: r = s.mul(r, s.pow(dict(key[0][0][1]), int(c)))
                else: r = s.mul(r, {((("exp", key, c.denominator), c.numerator),): Q(1)})
            return r
        if f in ("sin", "cos") and not u: return {} if f == "sin" else one
        if f in ("sin", "cos") and set(u) == {((("pi",), 1),)} and (2*u[((("pi",), 1),)]).denominator == 1:
            v = (0, 1, 0, -1)[(int(2*u[((("pi",), 1),)])+(f == "cos")) % 4]; return {(): Q(v)} if v else {}
        if f == "zeta":
            if const and c0.denominator == 1 and c0 >= 3: return s.add(s.add(one, s.numpow(Q(2), -int(c0))), {((("ztail", int(c0)), 1),): Q(1)})
            if const and c0 == 2: return {((("pi",), 2),): Q(1, 6)}
            if const and c0.denominator == 1 and c0 <= 1: return s.nf(num(exact(("fn", f, num(c0)))))
            return {(((f, fz), 1),): Q(1)}
        if len(u) == 1 and f in ("log", "sqrt", "abs"):
            (key, c), = u.items()
            if f == "log":
                if c < 0: raise Undefined
                odd = [a for a, e in key if not s.nonneg(a)]
                if not odd:
                    r = {}
                    for m, g in ((c.numerator, 1), (c.denominator, -1)):
                        for p, e in factor(m).items(): r = s.add(r, {((("log", frozenset({(): Q(p)}.items())), 1),): Q(e*g)})
                    for a, e in key:
                        if a[0] == "exp": r = s.add(r, {a[1]: Q(e, a[2])})
                        elif a[0] == "p": r = s.add(r, {((("log", frozenset({(): Q(a[1])}.items())), 1),): Q(e)})
                        else: r = s.add(r, {((("log", frozenset({((a, 1),): Q(1)}.items())), 1),): Q(e)})
                    return r
            else:
                r = one if f == "sqrt" else {(): abs(c)}
                if f == "sqrt":
                    if c < 0 and all(s.nonneg(a) or e % 2 == 0 for a, e in key): raise Undefined
                    if c < 0: return {((("sqrt", fz), 1),): Q(1)}
                    for m, g in ((c.numerator, 1), (c.denominator, -1)):
                        q = isqrt(m)
                        if q*q == m: r = s.mul(r, {(): Q(q)**g}); continue
                        for p, e in factor(m).items(): r = s.mul(r, s.norm(Q(p)**(g*(e//2)), {("sqrt", frozenset({(): Q(p)}.items())): g*(e % 2)}))
                bad = [a for a, e in key if e % 2 and not s.nonneg(a)]
                if f == "sqrt" and len(bad) > 1: return {((("sqrt", fz), 1),): Q(1)}
                for a, e in key:
                    at = {((a, 1),): Q(1)}; F = frozenset(at.items())
                    if f == "sqrt":
                        if e % 2: r = s.mul(r, s.norm(Q(1), {a: (e-1)//2, ("sqrt", F): 1}))
                        elif s.nonneg(a) or e//2 % 2 == 0: r = s.mul(r, s.norm(Q(1), {a: e//2}))
                        else: r = s.mul(r, s.norm(Q(1), {a: e//2-1, ("abs", F): 1}))
                    elif e % 2 == 0 or s.nonneg(a): r = s.mul(r, s.norm(Q(1), {a: e}))
                    else: r = s.mul(r, s.norm(Q(1), {a: e-1, ("abs", F): 1}))
                return r
        if f == "abs":
            if not u: return {}
            i = s.rng(u)
            if le(ZERO, i[0]): return u
            if le(i[1], ZERO): return s.add({}, u, -1)
        if f == "sqrt" and not u: return {}
        return {(((f, fz), 1),): Q(1)}
    # -- sign of a normal form over the box
    def cluster(s, f):
        """Join terms whose number-power exponents differ by little (exact cancellation of giant neighbours)."""
        gs = []
        for key, c in f.items():
            P = {a: e for a, e in key if a[0] == "p"}; rest = tuple((a, e) for a, e in key if a[0] != "p")
            for g in gs:
                if g[0] == rest and all(abs(P.get(a, 0)-g[1].get(a, 0)) < 3000 for a in set(P) | set(g[1])): g[2].append((P, c)); break
            else: gs.append((rest, P, [(P, c)]))
        r = {}
        for rest, _, ts in gs:
            A = set().union(*(set(P) for P, _ in ts)); lo = {a: min(P.get(a, 0) for P, _ in ts) for a in A}; tot = Q(0)
            for P, c in ts:
                for a in A: c = c*Q(a[1])**(P.get(a, 0)-lo[a])
                tot += c
            if tot: r = s.add(r, s.norm2(tot, lo, rest))
        return r
    def norm2(s, c, lo, rest): return {tuple(sorted(list(lo.items())+list(rest), key=aid)): c}
    def clear(s, f):
        """Multiply by even or positive powers of sums standing in denominators, then expand small positive powers. Gives (sign, form)."""
        sg = 1
        for _ in range(6):
            neg = {}
            for key in f:
                for a, e in key:
                    if a[0] == "sum" and e < 0: neg[a] = min(neg.get(a, 0), e)
            if not neg: break
            a, e = next(iter(neg.items())); i = s.rng_atom(a)
            if e < -12: return sg, f
            if le(i[1], ZERO) and e % 2: sg = -sg
            elif not le(ZERO, i[0]) and e % 2: return sg, f
            f = s.mul(f, {((a, -e),): Q(1)})
        g = {}
        for key, c in f.items():
            t = s.norm(c, {a: e for a, e in key if not (a[0] == "sum" and 0 < e <= 12)})
            for a, e in key:
                if a[0] == "sum" and 0 < e <= 12: t = s.mul(t, s.pow(dict(a[1]), e))
            g = s.add(g, t)
        return sg, g

def names(x):
    """Names of the variables inside a form or an atom."""
    if isinstance(x, dict): return set().union(*(names(k) for k in x)) if x else set()
    if isinstance(x, frozenset): return set().union(*(names(k) for k, _ in x)) if x else set()
    if isinstance(x, tuple):
        if x in NAMES_: return NAMES_[x]
        r = {x[1]} if len(x) == 2 and x[0] == "v" else set().union(*(names(y) for y in x)) if x else set(); NAMES_[x] = r; return r
    return set()
NAMES_ = {}
def walk(t):
    yield t
    for a in t[1:]:
        if isinstance(a, tuple): yield from walk(a)
FAUL = {}
def faulhaber(e):
    """Coefficients (constant first) of the polynomial in n equal to 0^e + 1^e + ... + (n-1)^e."""
    if e not in FAUL:
        B = [Q(int(p), int(q)) for p, q in (mpmath.bernfrac(j) for j in range(e+1))]
        c = [Q(0)]*(e+2)
        for j in range(e+1): c[e+1-j] += Q(comb(e+1, j), e+1)*B[j]
        for n in range(e+3): assert sum(a*Q(n)**i for i, a in enumerate(c)) == sum(Q(j)**e for j in range(n))
        FAUL[e] = c
    return FAUL[e]
def rat(x):
    if x in (INF, NINF) or abs(x[2])+x[3] > 100000: raise Cannot("too large to write out")
    return Q(*M.to_rational(x))
def sat(i, op):
    """Does the whole interval satisfy `value op 0`?"""
    lo, hi, x, y = i
    if op == ">=": return le(ZERO, lo)
    if op == ">": return lt(ZERO, lo) or (lo == ZERO and x)
    if op == "<=": return le(hi, ZERO)
    if op == "<": return lt(hi, ZERO) or (hi == ZERO and y)
FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "=": "=", "/=": "/="}
NEG = {"<": ">=", ">": "<=", "<=": ">", ">=": "<", "=": "/=", "/=": "="}
def holds(s, op): return {"=": s == 0, "/=": s != 0, "<": s < 0, "<=": s <= 0, ">": s > 0, ">=": s >= 0}[op]
def sign_of(i): return 1 if sat(i, ">") else -1 if sat(i, "<") else 0 if i[0] == i[1] == ZERO else None

# ------------------------------------------------------------------ closed terms
def defined(t):
    """Raise Undefined, or return if the closed term surely has a value."""
    o = t[0]
    if o in ("num", "pi"): return
    if o == "big":
        try: lo, hi = bounds(t, {})
        except Cannot:
            if t[2] not in free(t[5]): defined(t[5]); defined(t[3]); defined(t[4]); return
            if polynomial(t[5]) and polynomial(t[3]) and polynomial(t[4]): return     # the normal form checks that the limits are whole
            raise
        if t[2] not in free(t[5]):
            if hi >= lo: defined(t[5])
            return
        if hi-lo+1 > 1200:
            try: degree(t[5], t[2]); return
            except Cannot: ival(t[5], {t[2]: (pt(Q(lo))[0], pt(Q(hi))[1], False, False)}, True); return
        if polynomial(t[5]): return
        for i in range(lo, hi+1): defined(subst(t[5], {t[2]: num(i)}))
        return
    for a in t[1:]:
        if isinstance(a, tuple): defined(a)
    chk = t[2] if o == "div" else t[1] if o == "pow" and t[2] < 0 else t[2] if o == "fn" and t[1] in ("log", "sqrt") else None
    if chk is not None:
        s = csign(chk)
        if s is None: raise Cannot("definedness")
        if (s == 0 and not (o == "fn" and t[1] == "sqrt")) or (s < 0 and o == "fn"): raise Undefined
    if o == "pow" and t[2] == 0 and csign(t[1]) in (0, None): raise Cannot("0^0")
def polynomial(t):
    if t[0] == "div": return t[2][0] == "num" and t[2][1] != 0 and polynomial(t[1])
    if t[0] == "pow": return t[2] > 0 and polynomial(t[1])
    if t[0] in ("fn", "pi"): return t[0] == "pi" or t[1] in ("abs", "sin", "cos", "exp") and polynomial(t[2])
    return all(polynomial(a) for a in t[1:] if isinstance(a, tuple))
def csign(t):
    """Sign of a closed term, proved; None if not settled."""
    try:
        v = exact(t); return (v > 0)-(v < 0)
    except Cannot: pass
    if not has_fn(t):
        try:
            if all(modval(t, {}, p) == 0 for p in PRIMES): return 0
        except Cannot: pass
    for p in (200, 2500, 5000):
        PREC[0] = p
        try:
            s = sign_of(ival(t, {}, True))
            if s is not None: return s
        except Cannot: pass
        try:
            N = NF({}); f = N.nf(t)
            if not f: return 0
            for _ in range(2):
                f = N.cluster(f); 
                if not f: return 0
                s = sign_of(N.rng(f))
                if s is not None: return s
                sg, f = N.clear(f)
                f = N.cluster(f)
                s = sign_of(N.rng(f))
                if s is not None: return s*sg
            s = root_sign(N, f)
            if s is not None: return s
        except Cannot: pass
        finally: PREC[0] = 200
    return None
def root_sign(N, f):
    """sqrt(u) - v with v > 0: sign of u - v^2."""
    r = [k for k in f if len(k) == 1 and k[0][0][0] == "sqrt"]
    if len(r) == 1 and f[r[0]] == 1:
        v = N.add({r[0]: Q(1)}, f, -1); u = dict(r[0][0][0][1])
        if sign_of(N.rng(v)) == 1: return sign_of(N.rng(N.cluster(N.add(u, N.pow(v, 2), -1))))
def crel(op, a, b):
    """Truth of a closed relation; raises Undefined / Cannot."""
    for t in (a, b):
        if polynomial(t): continue
        try: ival(t, {}, True)       # strict: fails if any denominator, root or logarithm is in doubt
        except Cannot: defined(t)
    if op in ("=", "/=") and not has_fn(a) and not has_fn(b):
        try:  # a non-zero residue settles it
            if any(modval(a, {}, p) != modval(b, {}, p) for p in PRIMES): return op == "/="
        except Cannot: pass
    PREC[0] = 200; s = csign(("sub", a, b))
    if s is None: raise Cannot("sign not settled")
    return holds(s, op)

# ------------------------------------------------------------------ certificates and points
def certs(why): return re.findall(r"\[(at|L-R|tele|bern|undef) ?((?:[^\[\]])*)\]", why)
def parse_term(s):
    p = Parser(s); a = p.expr()
    if p.i != len(p.t): raise Cannot("certificate")
    return a
def point(why, dom):
    for k, v in certs(why):
        if k == "at":
            r = {}
            for part in v.split(","):
                a, b = part.split("="); r[a.strip()] = parse_term(b)
            if set(r) != set(dom): raise Cannot("point does not name every variable")
            for x, t in r.items():
                if dom[x] == "real": defined(t); continue
                if dom[x] == "int" and t[0] == "div" and t[2][0] == "num" and t[2][1].denominator == 1 and smallmod(t[1], {}, int(t[2][1])) == 0: continue
                try: q = exact(t)
                except Cannot:
                    N = NF({}); f = N.cluster(N.nf(t))
                    if any(a[0] != "p" for k_ in f for a, _ in k_) or dom[x] != "rat" and not N.whole_form(f) or dom[x] == "nat" and not le(ZERO, N.rng(f)[0]): raise Cannot("point outside its type")
                    continue
                if dom[x] != "rat" and q.denominator != 1 or dom[x] == "nat" and q < 0: raise Cannot("point outside its type")
            return r
    if dom: raise Cannot("no point given")
    return {}
def moving_product(t):
    """A product whose ends hold a variable is no rational function of it: random large values do not settle it (n odd, or n = 0)."""
    return t[0] == "big" and t[1] == "prod" and bool(free(t[3]) | free(t[4])) or any(moving_product(x) for x in t[1:] if isinstance(x, tuple))
def identity(a, b, extra=()):
    """a = b as rational expressions, by values at random whole numbers modulo a 1500-bit prime."""
    vs = free(a) | free(b)
    for p in PRIMES:
        for j in range(16 if moving_product(a) or moving_product(b) else 2):     # c^k with c = -1 needs both parities of k
            env = {v: Q(rng.getrandbits(1400)) for v in vs}
            if modval(a, env, p) != modval(b, env, p): return False
    return True
def kdiv(t, k):
    """Is there a denominator or a function that depends on k?"""
    if t[0] == "div" and k in free(t[2]) or t[0] == "pow" and t[2] < 0 and k in free(t[1]) or t[0] == "fn" and k in free(t): return True
    return any(kdiv(a, k) for a in t[1:] if isinstance(a, tuple))
def telescope(t, G):
    """Replace range sums/products by G(hi)-G(lo-1) or G(hi)/G(lo-1), after checking the step and that nothing is undefined."""
    if t[0] == "big":
        k, g = G; op, i, lo, hi, b = t[1:]
        if i != k: raise Cannot("tele")
        prev = subst(g, {k: ("sub", ("var", k), num(1))}); d = "sub" if op == "sum" else "div"
        if not identity((d, g, prev), b): raise Cannot("telescoping step is wrong")
        l, h = bounds(t, {})
        if h < l: raise Cannot("tele empty")
        for j in (l, l+1, l+2):   # the first steps as they stand, where inner ranges may be empty
            if not identity(subst((d, g, prev), {k: num(j)}), subst(b, {k: num(j)})): raise Cannot("telescoping step is wrong")
        if not kdiv(b, k) and not kdiv(g, k): return (d, subst(g, {k: num(h)}), subst(g, {k: num(l-1)}))
        ival(b, {k: (pt(Q(l))[0], pt(Q(h))[1], False, False)}, True); ival(g, {k: (pt(Q(l-1))[0], pt(Q(h))[1], False, False)}, True)
        return (d, subst(g, {k: num(h)}), subst(g, {k: num(l-1)}))
    return tuple(telescope(a, G) if isinstance(a, tuple) else a for a in t)

# ------------------------------------------------------------------ claims for all values
class Prover:
    def __init__(s, dom, ass, con, why):
        s.dom, s.ass, s.con, s.cert = dict(dom), list(ass), con, certs(why); s.how = "?"
    def bounds_of(s):
        """lower/upper bounds of variables as closed terms with strictness; whole-number bounds are tightened."""
        lo, hi = {}, {}
        for v, d in s.dom.items():
            if d == "nat": lo[v] = (num(0), False)
        N = NF({v: FULL for v in s.dom})
        for op, a, b in s.ass:
            if op in ("=", "/="): continue
            for x, o, c in ((a, op, b), (b, FLIP[op], a)):
                if x[0] == "mul" and not free(x[1]) and x[2][0] == "var" and c == num(0) and csign(x[1]) == 1: x = x[2]
                if x[0] != "var" or free(c): continue
                v, st = x[1], o in ("<", ">"); D = lo if o in (">", ">=") else hi
                if s.dom[v] in ("nat", "int"):
                    try:
                        q = exact(c); f = q.numerator//q.denominator
                        c = num(f+1 if o == ">" else f if q == f else f+1) if D is lo else num(f if q != f or o == "<=" else f-1); st = False
                    except Cannot:
                        try:
                            f = N.cluster(N.nf(c)); W = {k: z for k, z in f.items() if N.whole_form({k: z})}; R_ = {k: z for k, z in f.items() if k not in W}; i = N.rng(R_); fl = 0 if not R_ else 0 if sat(i, ">") and lt(i[1], ONE) else -1 if sat(i, "<") and lt(M.mpf_neg(ONE), i[0]) else None
                            if fl is not None:
                                adj = (0 if not R_ and not st else 1 if not R_ else fl+1) if D is lo else (0 if not R_ and not st else -1 if not R_ else fl)
                                c = term(N.add(W, {(): Q(adj)} if adj else {}), {}); st = False
                        except Cannot: pass
                old = D.get(v)
                if old:
                    sg = csign(("sub", c, old[0]))
                    if sg is None or (sg <= 0 if D is lo else sg >= 0) and not (sg == 0 and st): continue
                D[v] = (c, st)
        return lo, hi
    def box(s, lo, hi):
        r = {}
        for v in s.dom:
            a, b = NINF, INF; x = y = True
            if v in lo: a, x = ival(lo[v][0], {}, True)[0], lo[v][1]
            if v in hi: b, y = ival(hi[v][0], {}, True)[1], hi[v][1]
            r[v] = (a, b, x, y)
        return r
    def run(s):
        if s.con[0] == "=" and len(s.ass) > 1 and not has_fn(s.con[1]) and not has_fn(s.con[2]) and free(s.con[1]) | free(s.con[2]) and s.span(s.con[1], s.con[2]): return True
        # solve equations and pinched ranges
        for _ in range(200):
            ch = False; e = {}
            for r in s.ass:
                op, a, b = r
                if op != "=": continue
                if a[0] != "var" and b[0] == "var": a, b = b, a
                if a[0] == "var" and a[1] not in free(b): e = {a[1]: b}; break
                if b[0] == "var" and b[1] not in free(a): e = {b[1]: a}; break
                for x, c in ((a, b), (b, a)):
                    if x[0] == "pow" and x[1][0] == "var" and x[2] == 2 and not free(c) and s.dom[x[1][1]] == "nat": e = {x[1][1]: num(exact(("fn", "sqrt", c)))}
                if e: break
            if not e:
                lo, hi = s.bounds_of()
                for v in lo:
                    if v in hi and not lo[v][1] and not hi[v][1] and csign(("sub", lo[v][0], hi[v][0])) == 0: e = {v: lo[v][0]}
            if e:
                f = lambda r: (r[0], subst(r[1], e), subst(r[2], e)); s.ass = [f(r) for r in s.ass]; s.con = f(s.con)
                for v in e: del s.dom[v]
                keep = []
                for r in s.ass:
                    if free(r[1]) | free(r[2]): keep.append(r)
                    elif not crel(*r): raise Cannot("assumptions never hold")
                s.ass = keep; continue
            break
        op, a, b = s.con
        if not (free(a) | free(b)): s.how = "value"; return crel(op, a, b)
        for k, v in s.cert:
            if k == "bern" and s.bernoulli(v): s.how = "Bernoulli"; return True
        lo, hi = s.bounds_of()
        if s.enumerate(lo, hi): return True
        if op == "=":
            if s.equal(a, b, lo, hi): return True
            return s.ineq("<=", a, b, lo, hi) and s.ineq(">=", a, b, lo, hi)
        if op == "/=":
            return s.residue(a, b) or s.irrational(a, b) or s.ineq(">", a, b, lo, hi) or s.ineq("<", a, b, lo, hi)
        return s.ineq(op, a, b, lo, hi)
    def bernoulli(s, v):
        u, n = v.split(";"); u, n = parse_term(u), int(n); op, a, b = s.con; lo, hi = s.bounds_of()
        return op == ">=" and n >= 1 and identity(a, ("pow", ("add", num(1), u), n)) and identity(b, ("add", num(1), ("mul", num(n), u))) and sat(ival(("add", u, num(1)), s.box(lo, hi)), ">=")
    def enumerate(s, lo, hi):
        if len(s.dom) != 1: return False
        v, = s.dom
        if s.dom[v] not in ("nat", "int") or v not in lo or v not in hi: return False
        try: a, b = int(exact(lo[v][0])), int(exact(hi[v][0]))
        except Cannot: return False
        if b-a > 400: return False
        for i in range(a, b+1):
            e = {v: num(i)}
            try:
                if all(crel(r[0], subst(r[1], e), subst(r[2], e)) for r in s.ass) and not crel(s.con[0], subst(s.con[1], e), subst(s.con[2], e)): raise Cannot(f"false at {v} = {i}")
            except Undefined: pass
        s.how = "every value"; return True
    def equal(s, a, b, lo, hi):
        bx = s.box(lo, hi)
        for t in (a, b): s.ranges(t, bx)
        if not has_fn(a) and not has_fn(b):
            if not moving_product(a) and not moving_product(b) and identity(a, b): s.how = "identity mod p"; return True
            return s.span(a, b)
        N = NF(bx)
        if not N.nf(("sub", a, b)): s.how = "normal form"; return True
        return False
    def ranges(s, t, bx):
        """Ranges with a variable end must be non-degenerate for every value, or always empty."""
        if t[0] == "big" and free(t[3]) | free(t[4]):
            d = NF(bx).nf(("add", ("sub", t[4], t[3]), num(1)))
            if not (set(d) <= {()} or le(ZERO, NF(bx).rng(d)[0])): raise Cannot("range length")
        for x in t[1:]:
            if isinstance(x, tuple): s.ranges(x, bx)
    def residue(s, a, b):
        vs = sorted(free(a) | free(b))
        if any(s.dom[v] not in ("nat", "int") for v in vs) or has_fn(a) or has_fn(b): return False
        for m in list(range(2, 65))+sorted(z for z in lits(a) | lits(b) if 64 < z < 3000 and len(vs) == 1):
            if m**len(vs) > 70000: continue
            try:
                if all(smallmod(a, dict(zip(vs, x)), m) != smallmod(b, dict(zip(vs, x)), m) for x in itertools.product(range(m), repeat=len(vs))): s.how = f"residues mod {m}"; return True
            except (Cannot, ValueError): return False
        return False
    def irrational(s, a, b):
        if a[0] == "pow" and a[1][0] == "var" and s.dom[a[1][1]] in ("rat", "int", "nat") and not free(b) and a[2] > 1:
            q = exact(b)
            if q.denominator == 1 and q > 1 and max(factor(int(q))) < 1000 and any(e % a[2] for e in factor(int(q)).values()): s.how = "irrational root"; return True
        return False
    def ineq(s, op, a, b, lo, hi, depth=0):
        D = ("sub", a, b); 
        for prec in (200, 2500):
            PREC[0] = prec
            try:
                if s.ineq1(op, D, lo, hi): return True
            finally: PREC[0] = 200
        if any(z[0] == "=" for z in s.ass) and not has_fn(D):
            if s.span(a, b): return op in ("<=", ">=")
            if s.rest and not any(z[0] == "v" for k in s.rest[1] for z, _ in k) and sat(s.rest[0].rng(s.rest[1]), op): s.how = "combination of the equations"; return True
        if s.combine(op, D) or s.signs(op, D): return True
        if len(free(D)) == 1:       # small whole numbers one by one, the others together
            v, = free(D); m = max([z for z in lits(D) if z <= 300], default=0)
            if s.dom[v] == "nat" and v not in hi and m > 3 and s.ineq1(op, D, {**lo, v: (num(m+1), False)}, hi):
                l0 = exact(lo[v][0])
                if all(crel(op, subst(a, {v: num(i)}), subst(b, {v: num(i)})) for i in range(int(l0), m+1)): s.how = "cases"; return True
        if depth < 2:
            for v in sorted(free(D)):
                # split the range of one variable at small whole numbers, or at 0, 1, -1
                whole = s.dom[v] in ("nat", "int"); cuts = range(-3, 4) if whole else (-1, 0, 1); parts = []
                for c in cuts: parts.append(({v: num(c)}, None, None))
                C = list(cuts); rng_ = [(None, C[0])] + ([] if whole else list(zip(C, C[1:]))) + [(C[-1], None)]
                for l, h in rng_: parts.append((None, None if l is None else (num(l+1), False) if whole else (num(l), True), None if h is None else (num(h-1), False) if whole else (num(h), True)))
                if len(free(D)) > 1: continue
                ok = True
                for e, l, h in parts:
                    try:
                        if e:
                            c = e[v]
                            if v in lo and holds(csign(("sub", c, lo[v][0])), "<=" if lo[v][1] else "<") or v in hi and holds(csign(("sub", c, hi[v][0])), ">=" if hi[v][1] else ">"): continue
                            ok = crel(op, subst(a, e), subst(b, e))
                        else:
                            L, H = dict(lo), dict(hi)
                            if l and (v not in L or csign(("sub", l[0], L[v][0])) >= 0): L[v] = l
                            if h and (v not in H or csign(("sub", h[0], H[v][0])) <= 0): H[v] = h
                            if v in L and v in H and csign(("sub", L[v][0], H[v][0])) >= 0 and (L[v][1] or H[v][1] or csign(("sub", L[v][0], H[v][0])) > 0): continue
                            ok = s.ineq1(op, D, L, H)
                    except Undefined: continue
                    if not ok: break
                if ok: s.how = "cases"; return True
        return False
    def ineq1(s, op, D, lo, hi):
        bx = s.box(lo, hi)
        tries = [(D, bx)]
        for k, v in s.cert:
            if k == "L-R":
                E = parse_term(v.lstrip("= "))
                if identity(D, E): tries.append((E, bx))
        # shift or scale each bounded variable onto its bound
        for mode in ("shift", "scale"):
            for side in (lo, hi):
                e = {}; b2 = dict(bx)
                for v, (c, st) in side.items():
                    if v not in free(D): continue
                    oth = (hi if side is lo else lo).get(v)
                    if mode == "shift":
                        e[v] = ("add", c, ("var", v)) if side is lo else ("sub", c, ("var", v))
                        w = s.width(oth, c, side is lo); b2[v] = (ZERO, w[0], st, w[1])
                    else:
                        sg = csign(c)
                        if sg != 1: continue
                        e[v] = ("mul", c, ("var", v)); one = pt(Q(1)); o = (NINF if side is hi else INF, True)
                        if oth:
                            q = NF({}); q = q.rng(q.nf(("div", oth[0], c))); o = (q[0] if side is hi else q[1], oth[1])
                        b2[v] = (ONE, o[0], st, o[1]) if side is lo else (o[0], ONE, o[1], st)
                if e: tries.append((subst(D, e), b2))
        for t, B in tries:
            s.moved = B is not bx     # a shifted or scaled variable is no longer a whole number
            try:
                if sat(ival(t, B), op): s.how = "intervals"; return True
            except Cannot: pass
            try:
                N = NF(B); f = N.nf(t)
                if s.form(N, f, op): return True
                sg, g = N.clear(f)
                if s.form(N, g, op if sg > 0 else FLIP[op]): return True
            except (Cannot, Undefined): pass
        return False
    def width(s, oth, c, low):
        if not oth: return INF, True
        d = ("sub", oth[0], c) if low else ("sub", c, oth[0]); N = NF({}); return N.rng(N.cluster(N.nf(d)))[1], oth[1]
    def form(s, N, f, op):
        if not f: s.how = "normal form"; return op in ("<=", ">=")
        f = N.cluster(f)
        if sat(N.rng(f), op): s.how = "intervals on the normal form"; return True
        if len(f) == 2:  # two monomials of opposite sign, both non-negative apart from the coefficient
            (k1, c1), (k2, c2) = f.items()
            if c1 < 0: k1, c1, k2, c2 = k2, c2, k1, c1
            if c1 > 0 > c2 and all(N.nonneg(a) or e % 2 == 0 for a, e in k1+k2):
                strict = op in (">", "<"); m2 = N.rng({k2: Q(1)})
                if not strict or sat(m2, ">"):
                    try:
                        if any(has0(N.rng_atom(a)) for a, _ in k2): raise Cannot("ratio")
                        i = N.rng(N.add(N.mul({k1: c1/-c2}, {tuple((a, -e) for a, e in k2): Q(1)}), {(): Q(1)}, -1))
                        if sat(i, op): s.how = "ratio of monomials"; return True
                    except Cannot: pass
        # quadratic in one variable with rational coefficients
        vs = {a for k in f for a, _ in k}
        if len(vs) == 1 and next(iter(vs))[0] == "v":
            a = next(iter(vs)); c = {(k[0][1] if k else 0): v for k, v in f.items()}
            if set(c) <= {0, 1, 2} and 2 in c and (c[2] > 0) == (op in (">", ">=")) and N.box is not None:
                x0 = -c.get(1, Q(0))/(2*c[2]); val = lambda x: c[2]*x*x+c.get(1, 0)*x+c.get(0, 0)
                pts = [x0]
                if s.dom.get(a[1]) in ("nat", "int") and not s.moved: fl = x0.numerator//x0.denominator; pts = [Q(fl), Q(fl+1)]
                if all(holds((val(x) > 0)-(val(x) < 0), op) for x in pts): s.how = "minimum of a quadratic"; return True
        return False
    def span(s, a, b):
        """a - b is a linear combination of the differences of the equations assumed."""
        N = NF({v: FULL for v in s.dom}); d = N.cluster(N.nf(("sub", a, b))); rows = [N.cluster(N.nf(("sub", x, y))) for o, x, y in s.ass if o == "="]
        def reduce(f, r):
            k = min(r, key=lambda z: (not any(a[0] == "v" for a, _ in z), repr(z))); return N.cluster(N.add(f, r, -f[k]/r[k])) if k in f else f
        basis = []
        for r in rows:
            for q in basis: r = reduce(r, q)
            if r: basis = [reduce(q, r) for q in basis]+[r]
        for r in basis: d = reduce(d, r)
        s.rest = (N, d) if basis else None
        if basis and not d: s.how = "combination of the equations"; return True
        return False
    def signs(s, op, D):
        """Every choice of signs for the abs terms: under it, D is a sum of what is assumed."""
        A = []
        def walk(t):
            if t[0] == "fn" and t[1] == "abs" and t[2] not in A: A.append(t[2])
            for x in t[1:]:
                if isinstance(x, tuple): walk(x)
        walk(D)
        if not A or len(A) > 4: return False
        def put(t, m):
            if t[0] == "fn" and t[1] == "abs": u = put(t[2], m); return u if m[A.index(t[2])] else ("neg", u)
            return tuple(put(x, m) if isinstance(x, tuple) else x for x in t)
        old = s.ass
        try:
            for m in itertools.product((True, False), repeat=len(A)):
                s.ass = old+[(">=" if g else "<=", put(u, m), num(0)) for g, u in zip(m, A)]+[("<=", num(0), c) for c in map(num, ())]+s.consts(D); E = put(D, m)
                if op in ("<=", ">=") and not NF({v: FULL for v in s.dom}).nf(E): continue
                if not s.combine(op, E): return False
            s.how = "signs of abs"; return True
        finally: s.ass = old
    def consts(s, D):
        """Closed giant powers in D are positive."""
        r = []
        def walk(t):
            if t[0] == "pow" and not free(t): r.append((">", t, num(0))) if csign(t) == 1 else None; return
            if t[0] == "num" and t[1] > 0: r.append((">", t, num(0)))
            for x in t[1:]:
                if isinstance(x, tuple): walk(x)
        walk(D); return r[:3]
    def combine(s, op, D):
        """D is a sum of some assumption differences, each of known sign."""
        if has_fn(D): return False
        N = NF({v: FULL for v in s.dom}); d = N.nf(D); up = op in (">", ">=")
        rows = [(o in ("<", ">"), N.nf(("sub", x, y) if (o in (">", ">=")) == up else ("sub", y, x))) for o, x, y in s.ass if o in ("<", ">", "<=", ">=")]
        for st, w in rows:   # a positive multiple of one assumption, plus a constant of the right sign
            for k in w:
                if k and k in d and d[k]/w[k] > 0:
                    rest = N.cluster(N.add(d, w, -d[k]/w[k]))
                    if set(rest) <= {()} and (not rest and (st or op in ("<=", ">=")) or rest and (rest[()] > 0) == up): s.how = "multiple of an assumption"; return True
                    break
        n = len(rows); sets = [range(n)] + [[j for j in range(n) if j != i] for i in range(n)] + [c for r in (1, 2, 3) for c in itertools.combinations_with_replacement(range(n), r)] + ([c for c in itertools.combinations_with_replacement(range(n), 4)] if n < 8 else [])
        for c in sets:
            if len(c) == 0: continue
            t = {}
            for j in c: t = N.add(t, rows[j][1])
            r = N.add(d, t, -1)
            if not r and (op in ("<=", ">=") or any(rows[j][0] for j in c)): s.how = "sum of assumptions"; return True
        return False
def term(f, fresh):
    """A form as a term again; sums and products that stay are replaced by new variables (fresh: atom -> name)."""
    def atom(a):
        if a[0] == "v": return ("var", a[1])
        if a[0] == "p": return num(a[1])
        if a[0] == "pi": return a
        if a[0] == "sum": return go(dict(a[1]))
        if a[0] == "exp": return ("fn", "exp", go({a[1]: Q(1, a[2])}))
        if a[0] == "big": return ("var", fresh.setdefault(a, f"@{len(fresh)}"))
        if a[0] == "ztail": raise Cannot("zeta")
        return ("fn", a[0], go(dict(a[1])))
    def go(f):
        r = None
        for key, c in f.items():
            m = num(c)
            for a, e in key: x = atom(a); x = x if e == 1 else ("pow", x, e); m = x if m == num(1) else ("mul", m, x)
            r = m if r is None else ("add", r, m)
        return r or num(0)
    return go(f)
def infeasible(N, rows):
    """Some sum of at most three of the forms (each > 0 or >= 0) is a negative constant."""
    rows = [r for r in rows if r[1]][:14]
    for n in (1, 2, 3):
        for c in itertools.combinations(rows, n):
            t = {}
            for _, f in c: t = N.add(t, f)
            i = N.rng(N.cluster(t))
            if sat(i, "<") or sat(i, "<=") and any(st for st, _ in c): return True
    return False
def domain_facts(t):
    """What must hold where the term is defined (outside sums and products)."""
    if t[0] == "big": yield from domain_facts(t[3]); yield from domain_facts(t[4]); return
    if t[0] == "fn" and t[1] in ("sqrt", "log"): yield (">=" if t[1] == "sqrt" else ">", t[2], num(0))
    if t[0] == "div": yield ("/=", t[2], num(0))
    if t[0] == "pow" and t[2] < 0: yield ("/=", t[1], num(0))
    for a in t[1:]:
        if isinstance(a, tuple): yield from domain_facts(a)
def outer(t):
    """Sums and products that are not inside another."""
    if t[0] == "big": yield t; return
    for a in t[1:]:
        if isinstance(a, tuple): yield from outer(a)
def undo(r):
    """sqrt(u) = c, log(u) < c, ... solved for u (c closed)."""
    op, a, b = r
    for x, o, c in ((a, op, b), (b, FLIP[op], a)):
        if x[0] == "div" and o == "=" and not free(x[1]) and free(x[2]) and not free(c) and csign(c): return ("=", x[2], ("div", x[1], c))
        if x[0] == "fn" and not free(c) and free(x):
            f, u = x[1], x[2]; s = csign(c)
            if f == "sqrt" and s is not None and s >= 0: return (o, u, ("pow", c, 2))
            if f == "log": return (o, u, ("fn", "exp", c))
            if f == "exp" and s == 1: return (o, u, ("fn", "log", c))
            if f == "abs" and s == 0 and o in ("=", "<="): return ("=", u, num(0))
            if f == "abs" and s == 0 and o in ("/=", ">"): return ("/=", u, num(0))
    return r
def prove2(dom, ass, con, why, depth=0, extra=()):
    """Sums and products with ends that depend on variables: cases on the length of each range, then the closed formula."""
    if depth > 7: return None
    dom = dict(dom); tele = [(x.strip(), parse_term(g)) for k, v in certs(why) if k == "tele" for x, g in [v.split(":")]]
    P0 = Prover(dom, [r for r in ass], con, why)
    for t in con[1:]:           # a variable that is itself an end of a range is whole where the claim speaks
        for x in outer(t):
            for z in x[3:5]:
                f = {}
                try: f = NF({v: FULL for v in dom}).nf(z)
                except (Cannot, Undefined): pass
                vs = [k for k in f if k != ()]
                if len(vs) == 1 and len(vs[0]) == 1 and vs[0][0][0][0] == "v" and vs[0][0][1] == 1 and abs(f[vs[0]]) == 1 and f.get((), Q(0)).denominator == 1 and dom.get(vs[0][0][0][1]) in ("rat", "real"): dom[vs[0][0][0][1]] = "int"
    facts = [undo(r) for r in ass]+[r for t in con[1:] for r in domain_facts(t)]+[f for r in ass for t in r[1:] for f in domain_facts(t)]
    for k, v in certs(why):
        if k == "undef" and depth == 0: facts.append(undefined_there(dom, con, v))
    facts += list(extra); solved = {}
    def split(ln):
        if any(n[0] in "#@" for n in names(ln)): return None
        L = term(ln, {}); hows = []
        for o, c in ((">=", 1), ("<=", 0)):
            h = prove2(dom, ass, con, why, depth+1, list(extra)+[(o, L, num(c))])
            if not h: return None
            hows.append(h)
        return "cases of the range length" if len(set(hows)) > 1 or "cases" in hows[0] else hows[0]
    fresh, todo, rows = {}, [], []
    try:
        for _ in range(4):       # bounds of the variables from linear facts
            Pb = Prover(dom, list(solved.values()), con, why); lo, hi = Pb.bounds_of()
            for v in dom:
                if v in lo and v in hi and csign(("sub", hi[v][0], lo[v][0])) == -1: return "no such values"
            for v in list(dom):
                if v in lo and v in hi and not lo[v][1] and not hi[v][1] and csign(("sub", hi[v][0], lo[v][0])) == 0: return pinned(dom, ass, con, why, depth, extra, {v: lo[v][0]})
            for o, a, b in solved.values():
                if o == "=" and a[0] == "var" and a[1] in dom and not free(b): return pinned(dom, ass, con, why, depth, extra, {a[1]: b})
            N = NF(Pb.box(lo, hi), dom, tele); done = {}; fresh = {}; N.rows = rows
            todo, rows = [], []
            for op, a, b in facts:
                try: f = N.cluster(N.nf(("sub", a, b)))
                except Split as e:
                    if any(n[0] in "#@" for n in names(e.args[0])): continue
                    todo.append(e.args[0]); continue
                except (Cannot, Undefined): continue
                if op in ("<", "<=") : f, op = N.add({}, f, -1), FLIP[op]
                if op == ">" and N.whole_form(f): f, op = N.add(f, {(): Q(-1)}), ">="
                if not names(f):
                    try: ok = sat(N.rng(f), op) if op in (">", ">=") else op == "=" and not f or op == "/=" and bool(f)
                    except Cannot: continue
                    if not ok and (op != "=" or f): 
                        i = N.rng(f)
                        if sat(i, "<") or sat(i, ">") and op == "=" or not f and op in (">", "/="): return "no such values"
                    continue
                if op in (">", ">=", "="): rows.append((op == ">", f)); rows += [(False, N.add({}, f, -1))] if op == "=" else []
                vs = names(f); vk = [k for k in f if names(k)]; new = None
                if len(vs) == 1 and len(vk) == 1:
                    v, = vs; m = [(a_, e) for a_, e in vk[0] if a_ == ("v", v)]; others = [(a_, e) for a_, e in vk[0] if a_ != ("v", v)]
                    if m and m[0][1] == 1 and all(a_[0] == "p" for a_, _ in others):
                        c = f[vk[0]]; rest = N.mul({k: x for k, x in f.items() if k != vk[0]}, N.norm(-1/c, {a_: -e for a_, e in others}))
                        new = (op if c > 0 else FLIP[op], ("var", v), term(rest, {}))
                    elif m and m[0][1] % 2 == 0 and m[0][1] > 0 and len(f) == 1 and all(a_[0] == "p" for a_, _ in others) and (f[vk[0]] < 0 and op == ">=" or op == "="): new = ("=", ("var", v), num(0))
                    if new:
                        if op == "/=" and dom[v] in ("nat", "int"):
                            if v in lo and lo[v][0] == new[2]: new = (">", ("var", v), new[2])
                            elif v in hi and hi[v][0] == new[2]: new = ("<", ("var", v), new[2])
                new = new or (op, term(f, fresh), num(0)); done[repr(new)] = new
            if done == solved and _ > 0: break
            solved = done
        for ln in todo[:1]: return split(ln)
        N.rows = rows
        if infeasible(N, rows): return "no such values"
        if len(dom) == 1 and len(lo) == len(hi) == 1 and dom[list(dom)[0]] in ("nat", "int"):
            v, = dom; a, b = int(exact(lo[v][0])), int(exact(hi[v][0]))
            if b-a <= 60 and all(pinned(dom, ass, con, why, 6, extra, {v: num(i)}) for i in range(a, b+1)): return "every value"
        try: D = N.cluster(N.nf(("sub", con[1], con[2])))
        except Undefined: return "undefined there"
    except Split as e: return split(e.args[0])
    except (Cannot, Undefined): return None
    op = con[0]
    if not D or vanishes(N, D): return "closed formula" if op in ("=", "<=", ">=") else None
    if op == "/=":
        W = {k: z for k, z in D.items() if N.whole_form({k: z})}; i = N.rng({k: z for k, z in D.items() if k not in W})
        if (sat(i, ">") or sat(i, "<")) and lt(M.mpf_neg(ONE), i[0]) and lt(i[1], ONE): return "a whole number is not a fraction"
    if op == "/=" and len(D) == 1 and all(a[0] in ("p", "exp", "pi") or e < 0 for k in D for a, e in k): return "a quotient that is never 0"
    try:
        for a in (">=", "<=") if op == "=" else (op,):
            if not direct(N, D, a) and not from_rows(N, D, a, rows): break
        else: return "closed formula, sign of the form"
        N.raw = True; N.cache = {}
        if op != "=" and direct(N, N.cluster(N.nf(("sub", con[1], con[2]))), op): return "sign of the terms"
        ass2 = list(solved.values()); g = (op, term(D, fresh), num(0)); d2 = dict(dom); i = 0
        while i < len(fresh):
            a, n = list(fresh.items())[i]; r = N.rng_atom(a); d2[n] = "real"; i += 1
            for z, st, o in ((r[0], r[2], ">"), (r[1], r[3], "<")):
                if z not in (INF, NINF): ass2.append((o if st else o+"=", ("var", n), num(rat((z)))))
        P = Prover(d2, [r for r in ass2 if free(r[1]) | free(r[2]) <= set(d2)], g, " ".join(f"[{k} {v}]" for k, v in certs(why) if k == "L-R"))
        if P.run(): return "closed formula, "+P.how
    except (Cannot, Undefined, KeyError): pass
    return None
def pinned(dom, ass, con, why, depth, extra, e):
    f = lambda r: (r[0], subst(r[1], e), subst(r[2], e)); d = {v: x for v, x in dom.items() if v not in e}; v, = e; q = e[v]
    try:
        if dom[v] != "real" and exact(q).denominator != 1 and dom[v] != "rat" or dom[v] == "nat" and exact(q) < 0: return "no such values"
    except Cannot: pass
    A, X, C = [f(r) for r in ass], [f(r) for r in extra], f(con)
    try:
        for r in A+X:
            if not free(r[1]) | free(r[2]) and not crel(*r): return "no such values"
        if not free(C[1]) | free(C[2]): return "one value" if crel(*C) else None
    except Undefined: return "undefined there"
    except Cannot: return None
    op_ = lambda r: free(r[1]) | free(r[2])
    return prove2(d, [r for r in A if op_(r)], C, re.sub(r"\[undef[^\]]*\]", "", why), depth+1, [r for r in X if op_(r)])
def from_rows(N, D, op, rows):
    """D or -D is a positive multiple of a row, or a sum of at most three rows, plus something of the right sign."""
    up = op in (">", ">="); D = D if up else N.add({}, D, -1); strict = op in (">", "<")
    good = lambda r, st: sat(N.rng(N.cluster(r)), ">=" if st or not strict else ">")
    for st, f in rows:
        for k in f:
            if k and k in D and D[k]/f[k] > 0 and good(N.add(D, f, -D[k]/f[k]), st): return True
    rs = rows[:10]
    for n in (2, 3):
        for c in itertools.combinations_with_replacement(rs, n):
            t = D
            for _, f in c: t = N.add(t, f, -1)
            if good(t, any(st for st, _ in c)): return True
    return False
def vanishes(N, f):
    """0 after multiplying by everything in a denominator (which is not 0 where the claim speaks)."""
    try:
        for _ in range(6):
            neg = {}
            for key in f:
                for a, e in key:
                    if a[0] != "p" and e < 0: neg[a] = min(neg.get(a, 0), e)
            if not neg: return False
            a, e = next(iter(neg.items()))
            if e < -12: return False
            f = N.mul(f, {((a, -e),): Q(1)}); g = {}
            for key, c in f.items():
                t = N.norm(c, {a: e for a, e in key if not (a[0] == "sum" and 0 < e <= 12)})
                for a, e in key:
                    if a[0] == "sum" and 0 < e <= 12: t = N.mul(t, N.pow(dict(a[1]), e))
                g = N.add(g, t)
            f = N.cluster(g)
            if not f: return True
    except Cannot: pass
    return False
def direct(N, D, op):
    if sat(N.rng(D), op): return True
    for key in list(D)[:3]:          # without a positive common factor
        m = tuple((a, -e) for a, e in key if a[0] == "p")
        if m and sat(N.rng(N.cluster(N.mul(D, {m: Q(1)}))), op): return True
    sg, g = N.clear(D); return sat(N.rng(N.cluster(g)), op if sg > 0 else FLIP[op])
def undefined_there(dom, con, v):
    """[undef k = r; condition]: under the condition the body of a sum or product is undefined at k = r, and r is in its range."""
    h, c = v.split(";"); k, r = h.split("="); k, r = k.strip(), parse_term(r); p = Parser(c); c = p.rel()
    for t in con[1:]:
        for x in walk(t):
            if x[0] != "big" or x[2] != k: continue
            P = Prover(dom, [c], con, ""); N = NF(P.box(*P.bounds_of()), dom)
            if not all(le(ZERO, N.rng(N.nf(d))[0]) for d in (("sub", r, x[3]), ("sub", x[4], r))): continue
            e = {k: ("nf", N.nf(r))}
            for y in walk(x[5]):
                if any(z[0] == "big" for z in walk(x[5])): break
                q = y[2] if y[0] == "div" else y[1] if y[0] == "pow" and y[2] < 0 else None
                if q is not None and not N.nf(q, e) or y[0] == "fn" and y[1] in ("sqrt", "log") and sat(N.rng(N.nf(y[2], e)), "<") or y[0] == "fn" and y[1] == "log" and not N.nf(y[2], e): return (NEG[c[0]], c[1], c[2])
    raise Cannot("undefined part not shown")
def lits(t):
    if t[0] == "num": return {int(t[1])} if t[1].denominator == 1 else set()
    return set().union(*(lits(a) for a in t[1:] if isinstance(a, tuple)))
def self_cannot(): raise Cannot("range")
def smallmod(t, env, m):
    o = t[0]
    if o == "num":
        if t[1].denominator != 1: raise Cannot("fraction")
        return t[1].numerator % m
    if o == "var": return env[t[1]]
    if o == "neg": return -smallmod(t[1], env, m) % m
    if o == "pow" and t[2] >= 0: return pow(smallmod(t[1], env, m), t[2], m)
    if o in ("add", "sub", "mul"):
        a, b = smallmod(t[1], env, m), smallmod(t[2], env, m); return (a+b if o == "add" else a-b if o == "sub" else a*b) % m
    raise Cannot("not a polynomial")

def flat(t):
    """prod over k of prod over j of b (b free of j and k) = b ^ (sum of the inner lengths), for closed ranges."""
    if not isinstance(t, tuple): return t
    t = tuple(flat(a) if isinstance(a, tuple) else a for a in t)
    if t[0] == "big" and t[1] == "prod" and not free(t[3]) | free(t[4]):
        cnt, idx, b = num(1), [], t
        while b[0] == "big" and b[1] == "prod": idx.append(b); b = b[5]
        names = {i[2] for i in idx}
        if len(names) != len(idx) or names & free(b): return t
        for i in reversed(idx): cnt = ("big", "sum", i[2], i[3], i[4], cnt)
        lo, hi = bounds(t, {})
        if hi < lo: return num(1)
        for d in range(1, len(idx)):   # inner ranges linear in one outer index, never of negative length
            f = free(idx[d][3]) | free(idx[d][4])
            if not f: continue
            if not f <= names or len(f) > 1: return t
            v, = f; o = next(i for i in idx if i[2] == v); L = ("sub", idx[d][4], idx[d][3])
            if degree(L, v) > 1: return t
            if free(o[3]) | free(o[4]): 
                if d < 2 or o[3] != num(1) or idx[d][3] != num(1) or idx[d][4] != ("var", v): return t   # 1..v with v >= 1
            elif any(exact(subst(L, {v: o[j]})) < -1 for j in (3, 4)): return t
        n = exact(cnt)
        return ("pow", b, int(n)) if n > 0 else num(1)
    return t

# ------------------------------------------------------------------ one claim
def biggest(claim, pt_, op, a, b, ass):
    """Is there a literal, or a value met at the point, beyond 10^308 or nearer to 0 than 10^-308?"""
    if any(len(x) > 308 for x in re.findall(r"\d+", re.sub(r"\^\(?-?\d+", "", claim))): return True
    TRACK[0] = False
    try:
        for t in [a, b] + [x for r in ass for x in r[1:]]:
            try: ival(subst(t, pt_), {}, False)
            except (Cannot, Undefined): pass
        return bool(TRACK[0])
    finally: TRACK[0] = None
def attack(dom, ass, con, p, seed):
    """Test of the proofs themselves: evaluate a proved claim at other points; returns a point where it is false, or None."""
    g = random.Random(seed); good = 0
    base = [Q(a) for a in (-7, -3, -2, -1, 0, 1, 2, 3, 5, 10)] + [Q(-3, 2), Q(-1, 2), Q(1, 1000), Q(1, 3), Q(1, 2), Q(9, 10), Q(7, 5), Q(5, 2)]
    for _ in range(24):
        e = {}
        for v, d in dom.items():
            pool = [num(a) for a in base if (d in ("rat", "real") or a.denominator == 1) and (d != "nat" or a >= 0)]
            pool += [p[v], ("add", p[v], num(1)), ("add", p[v], num(2))] + ([("div", p[v], num(2)), ("add", p[v], num(Q(1, 7)))] if d in ("rat", "real") else []); e[v] = g.choice(pool)
        f = lambda r: (r[0], subst(r[1], e), subst(r[2], e))
        try:
            if not all(crel(*f(r)) for r in ass): continue
            if not crel(*f(con)): return str(e)[:80]
            good += 1
        except (Undefined, Cannot): continue
        if good >= 6: break
    ATT[0] += good
ATT = [0]
def check(c):
    """(confirmed truth or None, method or reason, huge)"""
    huge = c["huge"]
    try:
        PREC[0] = 200
        dom, ass, con = Parser(c["claim"]).claim(); p = point(c["why"], dom); MEMO.clear(); IDS.clear(); ATOMS.clear(); huge = biggest(c["claim"], p, *con, ass)
        for k, v in certs(c["why"]):
            if k == "tele":
                x, g = v.split(":")
                try: con = (con[0],)+tuple(telescope(z, (x.strip(), parse_term(g))) for z in con[1:])
                except Cannot:
                    if not dom: raise            # with variable ends the second prover uses the hint
        ass = [(r[0], flat(r[1]), flat(r[2])) for r in ass]; con = (con[0], flat(con[1]), flat(con[2]))
        S = lambda r: (r[0], subst(r[1], p), subst(r[2], p))
        for r in ass:
            if not crel(*S(r)): return None, "the point breaks an assumption", huge
        here = crel(*S(con))
        if not here: return "F", "counterexample" if dom else "value", huge
        if not dom: return "T", "value", huge
        P = Prover(dom, ass, con, c["why"])
        try: ok = P.run()
        except (Cannot, Undefined, KeyError, TypeError): ok = False
        if not ok:
            P.how = prove2(dom, ass, con, c["why"])
            if not P.how: return None, "holds at the point, no proof", huge
        bad = attack(dom, ass, con, p, c["id"])
        return (None, "PROVED BUT FALSE AT "+bad, huge) if bad else ("T", P.how, huge)
    except Undefined: return None, "undefined at the point", huge
    except Cannot as e: return None, "cannot: "+str(e)[:80], huge
    except Exception as e: return None, "error: "+repr(e)[:100], huge
def job(c):
    t = time.time(); r = check(c); return r + (time.time()-t,)
def init(): sys.setrecursionlimit(20000)
def main():
    from concurrent.futures import ProcessPoolExecutor
    src = sys.argv[1] if len(sys.argv) > 1 else "raw.jsonl"; cs = [json.loads(l) for l in open(src)]
    with ProcessPoolExecutor(3, initializer=init) as ex: res = list(ex.map(job, cs, chunksize=4))
    ok, bad, fixed = [], [], 0; how = collections.Counter()
    for c, (t, m, h, dt) in zip(cs, res):
        if t == c["truth"]:
            how[(t, re.sub(r"\d+", "N", m))] += 1; fixed += h != c["huge"]; ok.append({**c, "huge": h})
        else: bad.append({**c, "verdict": t, "reason": m})
    n = lambda f: sum(1 for c in ok if f(c))
    print("read", len(cs), "confirmed", len(ok), "opposite truth", sum(1 for b in bad if b["verdict"]), "not confirmed", sum(1 for b in bad if not b["verdict"]), "huge flag corrected", fixed)
    for tr in "FT": print(tr, n(lambda c: c["truth"] == tr), "huge", n(lambda c: c["truth"] == tr and c["huge"]), "endless", n(lambda c: c["truth"] == tr and c["endless"]))
    print(dict(how)); print("not confirmed by family", collections.Counter((b["family"], b["reason"]) for b in bad).most_common(60)); print("slowest", sorted(((round(r[3], 1), c["id"]) for c, r in zip(cs, res)), reverse=True)[:8])
    if src == "raw.jsonl":
        for f, l in (("claims.jsonl", ok), ("rejected.jsonl", bad)):
            with open(f, "w", newline="\n") as o: o.writelines(json.dumps(c)+"\n" for c in l)
if __name__ == "__main__": main()
