#!/usr/bin/env python
"""Works out truth, a witness for every F, a value spoken of for every T, and rests again from the text of each claim.

python verify.py [claims.jsonl]. Shares no code with gen.py and looks at the labels only to compare.
A claim is evaluated at values chosen from its own text: the zeros of every divisor, logarithm, root, limit difference
and relation in it (also irrational ones, kept as terms such as sqrt(2) or pi / 2), their neighbours, the values
between them, and small standard ones. Arithmetic is in exact fractions; where a function occurs, in intervals. Two
sides are taken as equal when they agree to more than 100 digits, or 1830 in claims with huge numbers.
F, spoken of, undefined and empty are shown by a value; that no value fails, or that none is spoken of, is searched.
"""
import collections, itertools, json, math, os, random, re, sys, time
from fractions import Fraction as Q
from multiprocessing import Pool
from mpmath import iv, mp, mpf
HERE = os.path.dirname(os.path.abspath(__file__))
class Undefined(Exception): pass
class Unsure(Exception): pass
FUN = ('sin', 'cos', 'exp', 'log', 'sqrt', 'abs', 'zeta')

# ---------------------------------------------------------------- reading
class Read:
    def __init__(s, x): s.t = re.findall(r"\d+(?:\.\d+)?|[A-Za-z][\w']*|\.\.|<=|>=|/=|=>|[-+*/^()=<>,.:]", x) + ['$']; s.i = 0
    def nx(s): s.i += 1; return s.t[s.i - 1]
    def eat(s, x):
        if s.t[s.i] == x: s.i += 1; return True
    def need(s, x):
        if not s.eat(x): raise SyntaxError(x + ' expected before ' + ' '.join(s.t[s.i:s.i + 5]))
    def sum(s):
        a = s.prod()
        while s.t[s.i] in ('+', '-'): a = (s.nx(), a, s.prod())
        return a
    def prod(s):
        a = s.neg()
        while s.t[s.i] in ('*', '/'): a = (s.nx(), a, s.neg())
        return a
    def neg(s): return ('neg', s.neg()) if s.eat('-') else s.power()
    def power(s):
        a = s.atom()
        if s.eat('^'): g = -1 if s.eat('-') else 1; a = ('^', a, g * int(s.nx()))
        return a
    def atom(s):
        x = s.nx()
        if x == '(': a = s.sum(); s.need(')'); return a
        if x[0].isdigit(): return 'q', Q(x)
        if x in ('sum', 'prod'):
            s.need('('); k = s.nx(); s.need('='); a = s.sum(); s.need('..'); b = s.sum(); s.need(','); c = s.sum(); s.need(')'); return x, k, a, b, c
        if x in FUN: s.need('('); a = s.sum(); s.need(')'); return x, a
        if x in ('pi', 'e'): return (x,)
        if not x[0].isalpha(): raise SyntaxError(x)
        return 'v', x
    def rel(s): a = s.sum(); o = s.nx(); return o, a, s.sum()
    def claim(s):
        vs = []
        if s.eat('forall'):
            while True:
                ns = []
                while not s.eat(':'): ns.append(s.nx())
                d = s.nx(); vs += [(n, d) for n in ns]
                if not s.eat(','): break
            s.need('.')
        R = [s.rel()]
        while s.eat(','): R.append(s.rel())
        if s.eat('=>'): A, c = R, s.rel()
        else: A, c = [], R[0]
        s.need('$'); return vs, A, c

# ---------------------------------------------------------------- evaluating
class At:
    """evaluation at one precision; last: small enough means equal"""
    def __init__(s, dps, tiny, last): s.dps = dps; s.tiny = tiny; s.last = last; s.memo = {}; s.far = False  # far: exp of a large number occurred, so a tiny difference may be real
    def snap(s, x):
        """a fraction, if the interval x is, for all we can tell, a whole number"""
        if isinstance(x, Q): return x
        if not s.last: return x
        if abs(x).b < 1e15 or True:
            m = mp.nint(x.mid) if abs(x.mid) < mpf(10) ** 1500 else None
            if m is not None and abs(x - m).b < s.tiny: return Q(int(m))
        return x
    def iv(s, x): return iv.mpf(x.numerator) / x.denominator if isinstance(x, Q) else x
    def sign(s, x):
        if isinstance(x, Q): return (x > 0) - (x < 0)
        if x.a > 0: return 1
        if x.b < 0: return -1
        if s.last and abs(x).b < s.tiny and not s.far: return 0
        raise Unsure()
    def ev(s, t, e, flag):
        k = t[0]; go = lambda u: s.ev(u, e, flag)
        if k == 'q': return t[1]
        if k == 'v': return e[t[1]]
        if k == 'pi': return +iv.pi
        if k == 'e': return iv.exp(iv.mpf(1))
        if k in ('+', '-', '*', '/'):
            a, b = go(t[1]), go(t[2])
            if k == '/' and s.sign(b) == 0: raise Undefined()
            if not (isinstance(a, Q) and isinstance(b, Q)):
                if k == '*' and (a == 0 if isinstance(a, Q) else b == 0 if isinstance(b, Q) else False): return Q(0)
                a, b = s.iv(a), s.iv(b)
            return a + b if k == '+' else a - b if k == '-' else a * b if k == '*' else a / b
        if k == 'neg': return -go(t[1])
        if k == '^':
            a = go(t[1]); n = t[2]
            if n == 0: return Q(1)
            if n < 0 and s.sign(a) == 0: raise Undefined()
            if isinstance(a, Q) and abs(n) * max(a.numerator.bit_length(), a.denominator.bit_length()) > 200000: raise Unsure()
            return a ** n if isinstance(a, Q) or n > 0 else 1 / a ** -n
        if k in ('sum', 'prod'):
            a, b = s.snap(go(t[2])), s.snap(go(t[3]))
            for x in (a, b):
                if isinstance(x, Q):
                    if x.denominator != 1: raise Undefined()
                elif mp.floor(x.a) == mp.floor(x.b) and x.a > mp.floor(x.a): raise Undefined()
                else: raise Unsure()
            if b < a: flag.append(1)
            if b - a > 260: raise Unsure()
            o = Q(k == 'prod'); un = None
            for i in range(int(a), int(b) + 1):
                try: x = s.ev(t[4], {**e, t[1]: Q(i)}, flag)
                except Unsure: un = 1; continue
                if un: continue
                if not (isinstance(o, Q) and isinstance(x, Q)): o, x = s.iv(o), s.iv(x)
                o = o + x if k == 'sum' else o * x
            if un: raise Unsure()
            return o
        a = go(t[1])
        if k == 'abs': return abs(a)
        if k == 'zeta': a = s.snap(a)
        if k == 'sqrt' and not isinstance(a, Q) and s.sign(a) == 0: return Q(0)
        if k == 'log' and s.sign(a) <= 0 or k == 'sqrt' and s.sign(a) < 0 or k == 'zeta' and s.sign(a - 1) == 0: raise Undefined()
        if isinstance(a, Q):
            if a == 0 and k in ('sin', 'sqrt', 'cos', 'exp'): return Q(k in ('cos', 'exp'))
            if a == 1 and k == 'log': return Q(0)
            if k == 'sqrt':
                n, d = math.isqrt(a.numerator), math.isqrt(a.denominator)
                if n * n == a.numerator and d * d == a.denominator: return Q(n, d)
            if k == 'zeta':
                if abs(a) > 60 or a.denominator > 50: raise Unsure()
        elif k == 'zeta': raise Unsure()
        if k == 'exp' and abs(s.iv(a)).b > (3100 if s.dps > 1000 else 200): s.far = True
        key = (k, a) if isinstance(a, Q) else None
        if key in s.memo and key: return s.memo[key]
        if k == 'sqrt' and not isinstance(a, Q) and a.a < 0: return iv.sqrt(iv.mpf([0, a.b]))
        if k == 'exp' and abs(s.iv(a)).b > 20000: raise Unsure()
        if k in ('sin', 'cos') and abs(s.iv(a)).b > mpf(10) ** 1500: raise Unsure()
        if k == 'zeta':
            with mp.workdps(s.dps + 25): z = mp.zeta(mpf(a.numerator) / a.denominator); w = mpf(10) ** (12 - s.dps); y = iv.mpf([z - w, z + w])
        else: y = getattr(iv, k)(s.iv(a))
        if key: s.memo[key] = y
        return y
    def rel(s, r, e, flag):
        o, a, b = r; a = s.ev(a, e, flag); b = s.ev(b, e, flag)
        if isinstance(a, Q) and isinstance(b, Q): d = s.sign(a - b)
        else:  # a difference in the last fifth of the digits is not trusted: the interval functions may round wrongly
            a, b = s.iv(a), s.iv(b); size = max(abs(a).b, abs(b).b); gap = abs(a - b)
            if gap.b <= size * mpf(10) ** (-s.dps * 4 // 5):
                if gap.b < s.tiny * max(1, size) and s.last and not s.far: d = 0
                else: raise Unsure()
            elif s.last and not s.far and gap.b < s.tiny * max(1, size): d = 0
            else: d = s.sign(a - b)
        return {'=': d == 0, '/=': d != 0, '<': d < 0, '<=': d <= 0, '>': d > 0, '>=': d >= 0}[o]
SMALL = [At(40, 0, False), At(170, mpf(10) ** -105, True)]; HUGE = [At(60, 0, False), At(2300, mpf(10) ** -1830, True), At(5200, mpf(10) ** -1830, True)]
def judge(claim, p, levels):
    """(outcome, empty) at the values p, terms without variables"""
    vs, A, c = claim
    for L in levels:
        iv.dps = L.dps; mp.dps = L.dps; flag = []; L.far = False
        try:
            try: e = {v: L.ev(t, {}, []) for v, t in p.items()}
            except Undefined: return 'no value', False
            for a in A:
                try:
                    if not L.rel(a, e, flag): return 'assumption', False
                except Undefined: return 'assumption', False
            try: return ('holds' if L.rel(c, e, flag) else 'fails'), bool(flag)
            except Undefined:
                return 'undefined', bool(flag)
        except (Unsure, OverflowError, ZeroDivisionError, ValueError): pass
    return 'unsure', False

# ---------------------------------------------------------------- values worth trying
def has(t, v): return t[0] == 'v' and t[1] == v or any(isinstance(x, tuple) and has(x, v) for i, x in enumerate(t[1:]) if not (t[0] in ('sum', 'prod') and t[1] == v and i == 3))
def put(t, e):
    if t[0] == 'v': return ('q', e[t[1]]) if t[1] in e and isinstance(e[t[1]], Q) else e.get(t[1], t)
    if t[0] in ('sum', 'prod'): return (t[0], t[1], put(t[2], e), put(t[3], e), put(t[4], {k: x for k, x in e.items() if k != t[1]}))
    return tuple(put(x, e) if isinstance(x, tuple) else x for x in t)
def rf(t, v):
    """t as a quotient of polynomials in v, coefficient lists, or None"""
    k = t[0]; mul = lambda a, b: [sum(a[i] * b[n - i] for i in range(len(a)) if 0 <= n - i < len(b)) for n in range(len(a) + len(b) - 1)]
    def plus(a, b, s): n = max(len(a), len(b)); return [(a[i] if i < len(a) else 0) + s * (b[i] if i < len(b) else 0) for i in range(n)]
    if k == 'q': return [t[1]], [Q(1)]
    if k == 'v': return ([Q(0), Q(1)], [Q(1)]) if t[1] == v else None
    if k == 'neg': a = rf(t[1], v); return a and ([-x for x in a[0]], a[1])
    if k in ('+', '-', '*', '/'):
        a, b = rf(t[1], v), rf(t[2], v)
        if not a or not b: return None
        if k == '*': return mul(a[0], b[0]), mul(a[1], b[1])
        if k == '/': return (mul(a[0], b[1]), mul(a[1], b[0])) if any(b[0]) else None
        return (plus(a[0], b[0], 1 if k == '+' else -1), a[1]) if a[1] == b[1] else (plus(mul(a[0], b[1]), mul(b[0], a[1]), 1 if k == '+' else -1), mul(a[1], b[1]))
    if k == '^':
        a = rf(t[1], v); n = abs(t[2])
        if not a or n * (len(a[0]) + len(a[1])) > 24 and len(a[0]) + len(a[1]) > 2: return None
        if len(a[0]) == len(a[1]) == 1: 
            if t[2] < 0 and a[0][0] == 0: return None
            return [(a[0][0] / a[1][0]) ** t[2]], [Q(1)]
        o = ([Q(1)], [Q(1)])
        for _ in range(n): o = mul(o[0], a[0]), mul(o[1], a[1])
        return o if t[2] >= 0 else (o[1], o[0])
    return None
def root(q):
    if q < 0: return []
    n, d = math.isqrt(q.numerator), math.isqrt(q.denominator); s = ('q', Q(n, d)) if n * n == q.numerator and d * d == q.denominator else ('sqrt', ('q', q)); return [s, ('neg', s)]
def zeros(t, v, c=('q', Q(0)), deep=0):
    """some values of v, as terms, where t = c"""
    if deep > 12 or not has(t, v): return []
    d = t if c == ('q', 0) else ('-', t, c); p = rf(d, v)
    if p:
        a = p[0][:]
        while a and a[-1] == 0: a.pop()
        out = []
        while a and a[0] == 0: a = a[1:]; out = [('q', Q(0))]
        if len(a) == 2: return out + [('q', -a[0] / a[1])]
        if len(a) == 3: h = -a[1] / (2 * a[2]); return out + ([z if h == 0 else ('+', ('q', h), z) if z[0] != 'q' else ('q', h + z[1]) for z in root(h * h - a[0] / a[2])]) + [('q', h)]
        if len(a) == 5 and a[1] == a[3] == 0: return out + [w for z in zeros(('+', ('+', ('q', a[0]), ('*', ('q', a[2]), ('v', '_'))), ('*', ('q', a[4]), ('^', ('v', '_'), 2))), '_') if z[0] == 'q' for w in root(z[1])]
        if out or len(a) < 2: return out
    k = t[0]; go = lambda u, x: zeros(u, v, x, deep + 1); zero = c[0] == 'q' and c[1] == 0
    if k == 'v': return [c]
    if k == 'neg': return go(t[1], ('neg', c))
    if zero and k == '*': return go(t[1], c) + go(t[2], c)
    if zero and k == '/': return go(t[1], c)
    if zero and k == '^': return go(t[1], c)
    if k == '+' and zero and has(t[1], v) and has(t[2], v): return go(t[1], c) + go(t[2], c)
    if k == '-' and has(t[1], v) and has(t[2], v): return go(t[1], c) + go(t[2], c) if zero else []
    if k in ('+', '-', '*', '/') and has(t[1], v) != has(t[2], v):
        l = has(t[1], v); u, w = (t[1], t[2]) if l else (t[2], t[1])
        return go(u, ('-', c, w) if k == '+' else (('+', c, w) if l else ('-', w, c)) if k == '-' else ('/', c, w) if k == '*' else ('*', c, w) if l else ('/', w, c))
    if k == 'abs': return go(t[1], c) + ([] if zero else go(t[1], ('neg', c)))
    if k == 'exp': return go(t[1], ('log', c))
    if k == 'log': return go(t[1], ('exp', c))
    if k == 'sqrt': return go(t[1], ('^', c, 2))
    if k == '^' and t[2] in (2, 4): w = ('sqrt', c) if t[2] == 2 else ('sqrt', ('sqrt', c)); return go(t[1], w) + go(t[1], ('neg', w))
    if k in ('sin', 'cos'):
        try: iv.dps = mp.dps = 60; x = At(60, mpf(10) ** -40, True).snap(At(60, mpf(10) ** -40, True).ev(c, {}, []))
        except (Undefined, Unsure, KeyError): return []
        h = {('sin', 0): (0, 1, -1, 2), ('sin', 1): (Q(1, 2), Q(-3, 2)), ('sin', -1): (Q(-1, 2),), ('cos', 0): (Q(1, 2), Q(-1, 2)), ('cos', 1): (0, 2, -2), ('cos', -1): (1, -1)}.get((k, x), ()); return [z for m in h for z in go(t[1], ('*', ('q', Q(m)), ('pi',)) if m else ('q', Q(0)))]
    return []
def sub(a, b): return a if b == ('q', 0) else ('-', a, b)
later = []
def critical(t, out, bound=()):
    """terms whose zeros are where something changes"""
    k = t[0]; w = lambda x: out.append(x) or [out.append(put(x, {b: Q(i)})) for b in bound for i in range(-4, 7) if has(x, b)]
    if k == '/': w(t[2])
    if k == '^' and t[2] < 0: w(t[1])
    if k in ('log', 'sqrt', 'abs'): w(t[1])
    if k in ('log', 'zeta'): w(sub(t[1], ('q', Q(1))))
    if k == 'zeta': w(t[1])
    if k in ('sum', 'prod'): w(sub(t[3], t[2])); w(('+', sub(t[3], t[2]), ('q', Q(1)))); w(t[3]); w(t[2]); [out.append(('-', t[3], ('q', Q(i)))) for i in (1, 2, 3)]
    if k in FUN and k != 'abs': out.append(t[1])
    if k in ('sin', 'cos'): out.append(sub(t, ('q', Q(1)))); out.append(('+', t, ('q', Q(1)))); out.append(t)
    if k in ('sin', 'cos', 'exp', 'log', 'sqrt') and t[1][0] != 'v': later.extend(('-', t[1], ('q', x)) for x in (Q(1), Q(-1), Q(1, 4), Q(3)))
    for i, x in enumerate(t[1:]):
        if isinstance(x, tuple): critical(x, out, bound + ((t[1],) if k in ('sum', 'prod') and i == 3 else ()))
STD = [Q(x) for x in (0, 1, -1, 2, -2, 3, 5, '1/2', '-1/2', 4, -3, 6, '1/3', '3/2', 7, 8, -5, 10, '-7/3', 12, 20)]
def open_(t): return t[0] == 'v' or any(isinstance(x, tuple) and open_(x) for x in t[1:])  # solved terms contain no sums
def exact(t):
    try: x = SMALL[0].ev(t, {}, []); return x if isinstance(x, Q) else None
    except (Undefined, Unsure): return None
def candidates(crit, v, d, e, n, huge):
    """values for v, best first, when the other variables are e"""
    S = []; T = []; whole = d in ('nat', 'int')
    for c in crit:
        try: z = zeros(put(c, {a: b for a, b in e.items()}), v)
        except (Undefined, ZeroDivisionError, OverflowError): continue
        for x in z:
            if open_(x): continue
            q = exact(x)
            if q is not None: q not in S and S.append(q)
            elif d == 'real' and x not in T: T.append(x)
    S = S[:60]; o = []
    def a(x):
        if (not whole or x.denominator == 1) and (d != 'nat' or x >= 0) and x not in o: o.append(x)
    for s in S: a(s)
    if huge and not whole: [a(s + i) for s in S[:4] for i in (Q(1, 10 ** 750), -Q(1, 10 ** 750))]
    z = sorted(S)[:24]; [a((x + y) / 2 if not whole else Q(math.floor((x + y) / 2))) for x, y in zip(z, z[1:])]
    for s in S:
        if whole: f = Q(math.floor(s)); [a(f + i) for i in (0, 1, -1)]
        else: a(s + Q(1, 2)); a(s + 1); a(s - 1)
    for s in S[:12]: 
        if whole: a(Q(math.floor(s)) + 2); a(Q(math.floor(s)) - 2)
    for x in STD[:12]: a(x)
    z = sorted(S); [a((x + y) / 2 if not whole else Q(math.floor((x + y) / 2))) for x, y in zip(z, z[1:])]
    if not whole:
        for s in S[:14]: a(s + Q(1, 1000)); a(s - Q(1, 1000)); a(s - Q(1, 2)); a(s + Q(1, 4))
        if huge:
            for s in S[:6]: a(s + Q(1, 10 ** 750)); a(s - Q(1, 10 ** 750))
    for x in STD[12:]: a(x)
    a(Q(1000))
    return T[:14] + [('q', x) for x in o][:max(8, n - len(T[:14]))]
def study(line):
    try: return study_(line)
    except Exception as x: return dict(id=json.loads(line)['id'], truth='error', rests=[], witness=None, spoken=None, n={'error': 1}, odd=False, huge=False, t=0, error=repr(x)[:200])
def study_(line):
    c = json.loads(line); t0 = time.time(); claim = vs, A, con = Read(c['claim']).claim(); huge = bool(re.search(r'\^-?\d{3}|exp\(-?\d{3}|\.\. 1[7-9]\d,', c['claim'])); levels = HUGE if huge else SMALL; r = random.Random(c['id']); crit = []; later.clear()
    for o, a, b in A + [con]: crit.append(sub(a, b)); critical(a, crit); critical(b, crit)
    u = []; [u.append(x) for x in crit + later if x not in u]; crit = u; dom = dict(vs); names = [v for v, _ in vs]; pts = []
    if not vs: pts = [{}]
    elif len(vs) == 1: v, d = vs[0]; pts = [{v: x} for x in candidates(crit, v, d, {}, 60 if huge else 110, huge)]
    else:
        first = {v: candidates(crit, v, dom[v], {}, 24, huge) for v in names}; std = {v: [('q', x) for x in STD if (dom[v] in ('real', 'rat') or x.denominator == 1) and (dom[v] != 'nat' or x >= 0)] for v in names}
        for i in range(30 if huge else 60):
            ns = names[:]; r.shuffle(ns); e = {}
            for j, v in enumerate(ns[:-1]):
                l = first[v] if j == 0 else candidates(crit, v, dom[v], e, 16, huge); e[v] = l[i // 2 % len(l)] if i % 3 == 0 and l else r.choice((l or std[v]) if i % 3 == 1 else std[v][:9])
            l = candidates(crit, ns[-1], dom[ns[-1]], {k: x if x[0] != 'q' else x[1] for k, x in e.items()} if False else {k: (x[1] if x[0] == 'q' else x) for k, x in e.items()}, 14, huge)
            for x in l[:4 if huge else 7]: pts.append({**e, ns[-1]: x})
            pts.append({v: r.choice(std[v]) for v in names})
        for x in itertools.product(*[first[v][:12 if len(vs) == 2 else 5] for v in names]): pts.append(dict(zip(names, x)))
    if huge and 'zeta' in c['claim']: pts = sorted(pts, key=lambda p: any(x[0] != 'q' or x[1].denominator > 1 for x in p.values()))[:14]
    n = collections.Counter(); wit = spo = und = emp = None; odd = 0
    good = []; i = -1
    while True:
        i += 1
        if i == len(pts) and len(vs) > 1 and good is not None:  # from two values it speaks of, move one variable at a time
            for g in good[:1] + good[-1:]:
                for v in names: pts += [{**g, v: x} for x in candidates(crit, v, dom[v], {k: (x[1] if x[0] == 'q' else x) for k, x in g.items() if k != v}, 40, huge)]
            good = None
        if i >= len(pts): break
        p = pts[i]
        if time.time() - t0 > 40: n['time'] += 1; break
        o, m = judge(claim, p, levels); n[o] += 1
        if o == 'fails' and not wit: wit = p
        if o in ('holds', 'undefined') and good is not None: good.append(p)
        if o in ('holds', 'fails'): spo = spo or p; emp = emp or (m and p)
        if o == 'undefined': und = und or p; odd += m
    truth = 'F' if wit is not None else 'T' if spo is not None else 'V'; rests = [k for k, x in (('undefined', und), ('empty', emp)) if x not in (None, False)] if truth == 'T' else []
    f = lambda p: None if p is None or p is False else {k: say(x) for k, x in p.items()}
    return dict(id=c['id'], truth=truth, rests=rests, witness=f(wit), spoken=f(spo), n=dict(n), odd=bool(odd and not emp and truth == 'T'), huge=huge, t=time.time() - t0)
def say(t):
    if t[0] == 'q': s = str(t[1]); return s if len(s) < 90 else s[:40] + '...'
    if t[0] == 'v' or len(t) == 1: return t[-1]
    return '%s(%s)' % (t[0], say(t[1])) if len(t) == 2 else '(%s %s %s)' % ((say(t[1]), t[0], t[2]) if t[0] == '^' else (say(t[1]), t[0], say(t[2])))
def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'claims.jsonl'); L = open(path, encoding='utf8').read().splitlines(); step = int(sys.argv[2]) if len(sys.argv) > 2 else 1; L = L[::step]; C = [json.loads(l) for l in L]; t = time.time()
    with Pool(4) as p: R = list(p.imap(study, L, 8))
    bad = []; n = collections.Counter(); k = collections.Counter()
    if len({re.sub(r'\s', '', c['claim']) for c in C}) != len(C): bad.append('claims twice')
    for c, x in zip(C, R):
        n.update(x['n']); k[c['truth'], '+'.join(c['rests']), c['huge']] += 1
        if set(c) != {'id', 'family', 'huge', 'truth', 'rests', 'claim', 'why'}: bad.append((c['id'], 'fields'))
        if (c['truth'], c['rests']) != (x['truth'], x['rests']): bad.append((c['id'], c['family'], c['truth'], c['rests'], 'found', x['truth'], x['rests'], x.get('error') or x['witness'], x['n'], c['claim'][:230], c['why'][:90]))
        if x['odd']: bad.append((c['id'], 'a sum without terms only where a side is undefined', c['claim'][:150]))
        if x['huge'] and not c['huge']: bad.append((c['id'], 'huge?', c['claim'][:150]))
        if 'time' in x['n']: n['claims cut short'] += 1
    with open(os.path.join(HERE, 'found.jsonl'), 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps({a: x[a] for a in ('id', 'truth', 'rests', 'witness', 'spoken')}) + '\n' for x in R)
    print('claims', len(C), 'seconds', round(time.time() - t)); print('values tried', dict(n)); [print('  ', *a, b) for a, b in sorted(k.items())]; print('disagreements', len(bad))
    for b in bad[:int(os.environ.get('SHOW', 25))]: print(b)
    return bool(bad)
if __name__ == '__main__': sys.exit(main())
