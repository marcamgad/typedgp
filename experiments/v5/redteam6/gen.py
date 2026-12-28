#!/usr/bin/env python
"""Claims that say nothing, or rest on something. python gen.py [FILE] -> claims.jsonl, one seed, same file every time.

Truth is known by construction. A template speaks of a linear term L whose zero is known, or of a sum whose closed form
telescopes; families over whole numbers are labelled by exact evaluation on a box that contains every value where
their behaviour can change (all constants there are at most 12 in size). See README.md.
"""
import collections, itertools, json, math, os, random, re, sys
from fractions import Fraction as Q
HERE = os.path.dirname(os.path.abspath(__file__)); SEED = 150150; r = random.Random(SEED)
U, E, UE = ['undefined'], ['empty'], ['undefined', 'empty']
class C:
    def __init__(s, fam, truth, rests, vs, asm, l, op, rr, why, huge=False): s.fam = fam; s.truth = truth; s.rests = list(rests); s.vs = vs; s.asm = list(asm); s.l = l; s.op = op; s.r = rr; s.why = why; s.huge = huge
    def text(s):
        g = [];
        for v, d in s.vs:
            if g and g[-1][1] == d: g[-1][0].append(v)
            else: g.append([[v], d])
        return ('forall ' + ', '.join(' '.join(a) + ' : ' + d for a, d in g) + '. ' if g else '') + (', '.join(s.asm) + ' => ' if s.asm else '') + '%s %s %s' % (s.l, s.op, s.r)

# ---------------------------------------------------------------- numbers and linear terms
def big(): return r.choice([lambda: '10^%d' % r.randint(309, 640), lambda: '10^-%d' % r.randint(309, 640), lambda: '%d * 10^%d' % (r.randint(2, 99), r.randint(309, 500)), lambda: '%d^%d' % (r.choice([2, 3, 5, 7, 11, 13]), r.randint(1100, 1500)), lambda: '%d^-%d' % (r.choice([2, 3, 7, 12]), r.randint(1100, 1400)), lambda: '10^%d / %d' % (r.randint(312, 420), r.randint(3, 19))])()
def bigint(): return r.choice([lambda: '10^%d' % r.randint(309, 640), lambda: '%d^%d' % (r.choice([2, 3, 5, 7, 11, 13]), r.randint(1100, 1500)), lambda: '(10^%d + %d)' % (r.randint(309, 500), r.randint(1, 99))])()
def small(): return r.choice(['%d' % r.randint(1, 60), '%d' % r.randint(1, 9), '(%d/%d)' % (r.randint(1, 40), r.choice([2, 3, 5, 7, 9, 11])), '%d.%d' % (r.randint(0, 9), r.randint(1, 99))])
def pos(h): return '(%s)' % big() if h else small()
NAMES = 'x y z t u v w a b c s'.split(); WNAMES = 'n m k i j p q a b'.split()
class Lin:
    """a term in one variable with a known zero"""
    def __init__(s, h, dom=None):
        s.dom = dom or r.choice(['real', 'real', 'rat']); s.whole = s.dom in ('nat', 'int'); s.v = r.choice(WNAMES if s.whole else NAMES); v = s.v; s.vs = [(v, s.dom)]
        if s.whole:
            q = bigint() if h else str(r.randint(2, 30)); a = r.randint(2, 9); s.root = q; s.t = r.choice(['(%s - %s)' % (v, q), '(%d * %s - %d * %s)' % (a, v, a, q), '(%s - %s)' % (q, v)])
        else:
            if r.random() < .12 and not h: s.root = '0'; s.t = v
            else:
                x = r.randrange(2) if h else -1; a = pos(x == 0 or h and r.random() < .3); c = pos(x == 1); k = r.randrange(5)
                if k == 0: s.t = '(%s * %s - %s)' % (a, v, c); s.root = '%s / %s' % (c, a)
                if k == 1: s.t = '(%s * %s + %s)' % (a, v, c); s.root = '-%s / %s' % (c, a)
                if k == 2: s.t = '(%s - %s * %s)' % (c, a, v); s.root = '%s / %s' % (c, a)
                if k == 3: s.t = '(%s - %s)' % (v, pos(h)); s.root = s.t[len(v) + 4:-1]
                if k == 4: s.t = '(%s + %s)' % (v, pos(h)); s.root = '-' + s.t[len(v) + 4:-1]
        s.at0 = '%s = %s, where %s is 0' % (v, s.root, s.t)
def anyterm(v): return r.choice([v, v + '^2', '%d * %s' % (r.randint(2, 9), v), '(%s + %d)' % (v, r.randint(1, 9)), '(%s^2 + 1)' % v])

# ---------------------------------------------------------------- templates over L
T = {}
def fam(f): T[f.__name__] = f; return f
@fam
def quotient(h):
    a = Lin(h, r.choice(['real', 'rat', 'real', 'int', 'nat'])); L, v = a.t, a.v; M = anyterm(v); c = small(); f = lambda t, rs, asm, l, o, rr, w: C('quotient', t, rs, a.vs, asm, l, o, rr, w, h); z = 'undefined at ' + a.at0 + ', true elsewhere'
    yield from [f('T', U, [], *x, z) for x in [(L + ' / ' + L, '=', '1'), (L + ' * ' + L + '^-1', '=', '1'), (L + '^2 / ' + L, '=', L), ('%s * %s / %s' % (M, L, L), '=', M), ('%s / %s' % (c, L), '/=', '0'), (L + '^-2', '>', '0'), (L + '^-3 * ' + L + '^4', '=', L), ('1 / (1 / %s)' % L, '=', L), ('abs(%s) / %s * abs(%s)' % (L, L, L), '=', L)]]
    n = '%s /= 0' % L; yield from [f('T', [], [x], *y, 'the assumption keeps away the zero of the divisor') for x in (n, '%s /= %s' % (v, a.root), L + ' > 0') for y in [(L + ' / ' + L, '=', '1'), ('%s * (%s / %s)' % (L, M, L), '=', M), (L + '^-2', '>', '0')]]
    w = 'every value but the zero of %s is a witness' % L
    yield from [f('F', [], [], *x, w) for x in [(L + ' / ' + L, '=', '0'), ('1 / %s' % L, '=', '0'), (L + '^-1 * ' + L, '<', '1'), ('%s * (1 / %s)' % (L, L), '/=', '1')]]
    yield from [f('F', [], [L + ' >= 0'], *x, w + ' (at the zero alone nothing is said)') for x in [(L + ' / ' + L, '<=', '0'), ('abs(%s) / %s' % (L, L), '=', '-1'), ('1 / ' + L, '<=', '0')]] if not (a.whole and h) else []
    yield f('F', [], [L + ' >= 0'], L, '>', '0', 'fails only at the edge, ' + a.at0); yield f('F', [], [L + ' <= 0'], '%s^2' % L, '>', '0', 'fails only at the edge, ' + a.at0)
    y = 'the assumption leaves only %s, and there the divisor is 0' % a.at0
    yield from [f('V', [], [x], *g, y) for x in ('%s = %s' % (v, a.root), L + ' = 0', L + '^2 <= 0', 'abs(%s) <= 0' % L) for g in [('1 / ' + L, '=', '0'), (L + ' / ' + L, '=', r.choice(['0', '1', c])), (L + '^-1', r.choice(['<', '>', '=', '/=']), c), ('%s * (%s / %s)' % (L, M, L), '=', '0')]]
    yield f('V', [], [L + ' >= 0', L + ' <= 0'], M + ' / ' + L, '=', '0', y)
@fam
def onepoint(h):
    a = Lin(h, r.choice(['real', 'rat', 'real', 'int', 'nat'])); L, v = a.t, a.v; f = lambda t, rs, asm, l, o, rr, w: C('onepoint', t, rs, a.vs, asm, l, o, rr, w, h); only = 'the assumptions leave exactly one value, ' + a.at0
    for asm in ([L + '^2 <= 0'], ['abs(%s) <= 0' % L], [L + ' <= 0', L + ' >= 0'], ['-(%s^2) >= 0' % L], [L + '^4 = 0'], ['sqrt(abs(%s)) <= 0' % L]):
        yield f('T', [], asm, v, '=', a.root, only); yield f('T', [], asm, L, '=', '0', only); yield f('T', [], asm, 'exp(%s)' % L, '=', '1', only); yield f('F', [], asm, v, '/=', a.root, only); yield f('F', [], asm, v, r.choice('<>'), a.root, only); yield f('F', [], asm, 'cos(%s)' % L, '<', '1', only)
    s = 'a square or an absolute value is never negative'
    for asm in ([L + '^2 < 0'], ['abs(%s) < 0' % L], ['abs(%s) <= -%s' % (L, small())], [L + '^2 + %s <= 0' % small()], [L + '^4 < -%s' % pos(h)]): yield f('V', [], asm, v, r.choice(['=', '<', '>', '/=']), r.choice([a.root, '0', small()]), s)
    yield f('V', [], [L + ' > 0', L + ' < 0'], v, '=', small(), 'no number is above and below 0'); yield f('V', [], [L + ' >= 0', L + ' < 0'], v + '^2', '=', small(), 'no number is at least 0 and below 0')
@fam
def logarithm(h):
    a = Lin(h); L, v = a.t, a.v; f = lambda t, rs, asm, l, o, rr, w: C('logarithm', t, rs, a.vs, asm, l, o, rr, w, h); P = L + ' > 0'; z = 'undefined where %s <= 0; ' % L; g1 = '%s = 1' % L; R = a.dom == 'rat'
    for asm, rs in (([], U), ([P], []), ([L + ' >= 0'], U)):
        yield from [f('T', rs, asm, *x, z + y) for *x, y in [('exp(log(%s))' % L, '=', L, 'inverse functions'), ('log(%s)' % L, '<=', L + ' - 1', 'tangent at 1'), ('log(%s^2)' % L, '=', '2 * log(%s)' % L, 'law of logarithms'), ('log(1 / %s)' % L, '=', '-log(%s)' % L, 'law of logarithms'), ('log(%s)' % L, '<', L, 'log t <= t - 1 < t'), ('exp(2 * log(%s))' % L, '=', L + '^2', 'inverse functions')]]
        yield f('F', [], asm, 'log(%s)' % L, '<', L + ' - 1', 'fails only where ' + g1); yield f('F', [], asm, 'log(%s)' % L, '/=', '0', 'fails only where ' + g1); yield f('F', [], asm, 'log(%s)' % L, '>', '0', 'fails where %s lies in (0, 1]' % L); yield f('F', [], asm, 'log(%s)' % L, '=', '0', 'fails where %s > 0 is not 1, as with 0 for every logarithm' % L); yield f('F', [], asm, 'log(%s)' % L, '<=', '0', 'fails where %s > 1' % L)
    yield f('T', U, [], 'log(%s^2)' % L, '=', '2 * log(abs(%s))' % L, 'undefined only at ' + a.at0); yield f('T', U, [], 'exp(log(abs(%s)))' % L, '=', 'abs(%s)' % L, 'undefined only at ' + a.at0)
    yield f('F', [], [], 'exp(log(abs(%s)))' % L, '=', L, 'fails where %s < 0, though the logarithm is defined there' % L); yield f('T', [], [], 'log(1 + %s^2)' % L, '>=', '0', 'the argument is at least 1'); yield f('F', [], [], 'log(1 + %s^2)' % L, '>', '0', 'fails only at ' + a.at0); yield f('T', [], [], 'log(exp(%s))' % L, '=', L, 'inverse functions'); yield f('F', [], [], 'log(exp(%s))' % L, '=', 'abs(%s)' % L, 'fails where %s < 0' % L)
    n = 'the argument of a logarithm is never positive'; c = small()
    for x in ('log(-(%s^2))' % L, 'log(-abs(%s))' % L, 'log(-exp(%s))' % L, 'log(-%s - %s^2)' % (pos(h), L), 'log(cos(%s) - 1)' % L, 'log(sin(%s) - 1)' % L, 'log(%s - %s)' % (L, L)): yield f('V', [], [], x, r.choice(['=', '<', '>=', '/=']), r.choice(['0', c, v]), n)
    e = 'the logarithms need %s > 0 and %s < 0 at once' % (L, L); yield f('V', [], [], 'log(%s) + log(-%s)' % (L, L), '=', r.choice(['0', '2 * log(abs(%s))' % L, 'log(-(%s^2))' % L]), e); yield f('V', [], [], 'log(%s)' % L, r.choice(['=', '<', '/=']), 'log(-%s)' % L, e)
    e = 'the assumption excludes the only values where the logarithm is defined'
    for asm in ([L + ' <= 0'], [L + ' < 0'], [L + ' = 0'], [L + ' < -%s' % c]): yield f('V', [], asm, r.choice(['log(%s)' % L, 'exp(log(%s))' % L, '%s * log(%s)' % (L, L)]), r.choice(['=', '<=', '>']), r.choice(['0', L, c]), e)
    yield f('T', U, [L + ' <= 1'], 'log(%s)' % L, '<=', '0', z + 'log is increasing'); yield f('F', [], [L + ' <= 1'], 'log(%s)' % L, '<', '0', 'fails only where ' + g1)
@fam
def root(h):
    a = Lin(h); L, v = a.t, a.v; f = lambda t, rs, asm, l, o, rr, w: C('root', t, rs, a.vs, asm, l, o, rr, w, h); z = 'undefined where %s < 0; ' % L; S = 'sqrt(%s)' % L; c = small(); o1 = 'defined only at ' + a.at0
    for asm, rs in (([], U), ([L + ' >= 0'], []), ([L + ' > 0'], [])):
        yield from [f('T', rs, asm, *x, z + 'a root is not negative and squares to its argument') for x in [(S + '^2', '=', L), (S, '>=', '0'), (S, '<=', L + ' + 1'), (S + '^4', '=', L + '^2'), ('sqrt(4 * %s)' % L, '=', '2 * ' + S)]]; yield f('F', [], asm, S, '<=', L, 'fails where %s = 1/4' % L); yield f('F', [], asm, S, '=', '0', 'fails where %s > 0, as with 0 for every root' % L)
    yield f('F', [], [], S, '>', '0', 'fails only at the edge, ' + a.at0); yield f('F', [], [L + ' >= 0'], S + '^2', '>', '0', 'fails only at the edge, ' + a.at0)
    yield f('T', [], [], 'sqrt(%s^2)' % L, '=', 'abs(%s)' % L, 'root of a square'); yield f('F', [], [], 'sqrt(%s^2)' % L, '=', L, 'fails where %s < 0' % L); yield f('T', [], [L + ' >= 0'], 'sqrt(%s^2)' % L, '=', L, 'root of a square'); yield f('F', [], [L + ' <= 0'], 'sqrt(%s^2)' % L, '=', L, 'fails where %s < 0, holds at the edge' % L)
    for x in ('sqrt(-(%s^2))' % L, 'sqrt(-abs(%s))' % L, '%s * sqrt(-%s)' % (S, L), 'sqrt(cos(%s) - 1) * %s' % (L, L) if a.dom == 'rat' else 'sqrt(-(%s^4))' % L):
        yield f('T', U, [], x, '=', '0', o1); yield f('F', [], [], x, r.choice(['=', '>=']), c, o1 + ', where it is 0'); yield f('F', [], [], x, '/=', '0', o1); yield f('T', U, [], v, '=', a.root + ' + ' + x, o1); yield f('V', [], [], '1 / (%s)' % x, r.choice(['=', '>', '/=']), r.choice(['0', c]), 'the root is defined only where it is 0, and then the divisor is 0')
    for x in ('sqrt(-(%s^2) - %s)' % (L, pos(h)), 'sqrt(-exp(%s))' % L, '%s * sqrt(-%s - %s)' % (S, L, c), 'sqrt(sin(%s) - 2)' % L, 'sqrt(-1 - abs(%s))' % L): yield f('V', [], [], x, r.choice(['=', '>=', '<', '/=']), r.choice(['0', c, v]), 'the argument of a root is always negative')
    yield f('V', [], [L + ' < 0'], r.choice([S, S + '^2', 'abs(%s)' % S]), r.choice(['=', '>=']), r.choice(['0', L, c]), 'the assumption makes the argument of the root negative'); yield f('T', U, [L + ' <= 0'], S, '=', '0', o1); yield f('T', U, [L + ' <= 0'], v, '=', a.root + ' + ' + S, o1); yield f('F', [], [L + ' <= 0'], S, '>', '0', o1); yield f('V', [], [L + ' <= 0'], '1 / ' + S, '=', '0', 'needs %s > 0 against the assumption' % L)
@fam
def exponential(h):
    a = Lin(h); L, v = a.t, a.v; f = lambda t, rs, asm, l, o, rr, w: C('exponential', t, rs, a.vs, asm, l, o, rr, w, h); X = 'exp(%s)' % L; c = small()
    yield from [f('T', [], [], *x, 'laws of exp, which is positive') for x in [(X, '>', '0'), (X, '>=', L + ' + 1'), (X + ' * exp(-%s)' % L, '=', '1'), ('exp(2 * %s)' % L, '=', X + '^2'), (X + '^-1', '=', 'exp(-%s)' % L), (X, '/=', '-' + c), ('%s / (1 + %s)' % (X, X), '<', '1')]]
    yield f('F', [], [], X, '>', L + ' + 1', 'fails only at ' + a.at0); yield f('F', [], [], X, '/=', '1', 'fails only at ' + a.at0); yield f('F', [], [L + ' >= 0'], X, '>', '1', 'fails only at ' + a.at0); yield f('F', [], [], X, '>=', '1', 'fails where %s < 0' % L)
    yield f('T', [], [X + ' = 1'], v, '=', a.root, 'exp is 1 only at 0'); yield f('F', [], [X + ' <= 1'], v, '=', a.root, 'fails where %s < 0' % L); yield f('T', U, [], '(%s - 1) / (%s - 1)' % (X, X), '=', '1', 'undefined only at ' + a.at0); yield f('F', [], [], '(%s - 1) / (%s - 1)' % (X, X), '=', '0', 'fails wherever it is defined')
    for asm in ([X + ' <= 0'], [X + ' < 0'], [X + ' = 0'], [X + ' = -' + c], [X + ' + %s^2 <= 0' % L]): yield f('V', [], asm, v, r.choice(['=', '<', '/=']), r.choice(['0', c, a.root]), 'exp is positive')
@fam
def trigonometric(h):
    a = Lin(h); L, v = a.t, a.v; f = lambda t, rs, asm, l, o, rr, w: C('trigonometric', t, rs, a.vs, asm, l, o, rr, w, h); R = a.dom == 'rat'; c = small(); s, k = 'sin(%s)' % L, 'cos(%s)' % L; n = 'multiples of pi other than 0 are not rational' 
    if h and not re.search(r'\^-', L) and False: return
    yield from [f('T', [], [], *x, 'sine and cosine lie on the unit circle') for x in [(s + '^2 + ' + k + '^2', '=', '1'), ('abs(%s)' % s, '<=', '1'), (k, '>=', '-1'), ('sin(2 * %s)' % L, '=', '2 * %s * %s' % (s, k)), ('cos(-%s)' % L, '=', k), (s, '/=', '1 + ' + c)]]
    yield f('T' if R else 'F', [], [], s, '<', '1', n if R else 'fails where %s = pi / 2' % L); yield f('T' if R else 'F', [], [], k, '/=', '0', n if R else 'fails where %s = pi / 2' % L); yield f('T' if R else 'F', [], [s + ' = 0'], v, '=', a.root, n if R else 'fails where %s = pi' % L); yield f('T' if R else 'F', [], [k + ' >= 1'], L, '=', '0', n if R else 'fails where %s = 2 * pi' % L); yield f('F', [], [], k, '<', '1', 'fails at ' + a.at0)
    yield f('T', U, [], s + ' / ' + s, '=', '1', 'undefined at ' + a.at0); yield f('T', [] if R else U, [], '%s / %s' % (k, k), '=', '1', n if R else 'undefined where %s = pi / 2' % L); yield f('T', U, [], '%s^2 / (1 - %s)' % (s, k), '=', '1 + ' + k, 'undefined at ' + a.at0); yield f('F', [], [], '%s / %s' % (s, s), '=', '0', 'fails wherever it is defined'); yield f('T', [] if R else U, [], '1 / (1 - %s)' % s, '>', '0', n if R else 'undefined where %s = pi / 2' % L)
    yield f('V' if R else 'T', [] if R else U, [], 'sqrt(%s - 1)' % s, '=', '0', 'a rational has no sine 1, and elsewhere the argument is negative' if R else 'defined only where %s = pi / 2 up to whole turns' % L); yield f('V' if R else 'F', [], [], 'sqrt(-(%s^2))' % k, '>', '0', 'a rational has no cosine 0, and elsewhere the argument is negative' if R else 'where %s = pi / 2 it is 0' % L); yield f('V' if R else 'F', [], [s + ' >= 1'], v, '=', a.root, 'a rational has no sine 1' if R else 'where %s = pi / 2' % L); yield f('T', U, [], 'sqrt(%s - 1)' % k, '=', '0', 'defined at ' + a.at0); yield f('F', [], [], 'sqrt(%s - 1)' % k, '=', '1', 'it is 0 at ' + a.at0)
    for asm in ([s + ' > 1'], [k + ' < -1'], ['%s^2 + %s^2 = %s' % (s, k, '2')], [s + ' = 1 + ' + c], ['abs(%s) >= 1 + %s' % (k, c)]): yield f('V', [], asm, v, r.choice(['=', '<', '>']), r.choice(['0', c]), 'sine and cosine never leave [-1, 1]')
@fam
def irrational(h):
    d = r.choice(['real', 'real', 'rat', 'int', 'nat']); v = r.choice(NAMES if d in ('real', 'rat') else WNAMES); p = '10^%d' % (2 * r.randint(155, 300) + 1) if h else str(r.choice([2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 17, 18, 19, 20, 21, 23, 26, 29, 31, 37, 41, 43, 47, 53])); R = d == 'real'; f = lambda t, rs, asm, l, o, rr, w: C('irrational', t, rs, [(v, d)], asm, l, o, rr, w, h); D = '(%s^2 - %s)' % (v, p); n = '%s is not the square of a rational' % p; w = 'at %s = sqrt(%s)' % (v, p); m = small()
    yield f('T', U if R else [], [], D + ' / ' + D, '=', '1', 'undefined ' + w if R else n); yield f('T', U if R else [], [], D + '^-2', '>', '0', 'undefined ' + w if R else n); yield f('F' if R else 'T', [], [], v + '^2', '/=', p, 'fails ' + w if R else n); yield f('F', [], [], D + ' / ' + D, '=', '0', 'fails at 0')
    for con, t in (((v + '^4', '=', '(%s)^2' % p), 'T'), ((v + '^2', '>', '1'), 'T'), ((v, '>', '0'), 'F'), ((v, '=', m), 'F'), ((v + '^3', '=', '%s * %s' % (p, v)), 'T')): yield f(t if R else 'V', [], ['%s^2 = %s' % (v, p)], *con, 'only the two roots of %s satisfy the assumption' % p if R else n)
    yield f('V', [], ['%s^2 = %s' % (v, p)], '1 / ' + D, r.choice(['=', '<']), m, 'where the assumption holds the divisor is 0' if R else n); yield f('T' if R else 'V', U if R else [], [], 'sqrt(-(%s^2))' % D, '=', '0', 'defined only at the two roots of ' + p if R else n); yield f('F' if R else 'V', [], [], 'sqrt(-(%s^2))' % D, '=', '1', 'defined only at the two roots of ' + p if R else n)
    if R: yield f('T', [], [v + ' > 0', '%s^2 = %s' % (v, p)], v, '=', 'sqrt(%s)' % p, 'one value left'); yield f('F', [], [v + ' > 0', '%s^2 = %s' % (v, p)], v, '/=', 'sqrt(%s)' % p, 'one value left'); yield f('V', [], [v + ' > sqrt(%s)' % p, '%s^2 <= %s' % (v, p)], v, '=', m, 'beyond the root the square is larger')
@fam
def whole_gap(h):
    d = r.choice(['int', 'int', 'nat', 'real', 'rat']); W = d in ('int', 'nat'); v = r.choice(WNAMES if W else NAMES); q = bigint() if h else str(r.randint(2, 40)); f = lambda t, rs, asm, l, o, rr, w: C('whole_gap', t, rs, [(v, d)], asm, l, o, rr, w, h); a = r.randint(2, 9); gap = [v + ' > ' + q, '%s < %s + 1' % (v, q)]; m = '%s = %s + 1/2' % (v, q); no = 'no whole number lies strictly between neighbours'
    yield f('V' if W else 'F', [], gap, v, r.choice(['=', '<', '<=']), q, no if W else 'fails at ' + m); yield f('V' if W else 'T', [], gap, v, '>', q + ' - 1', no if W else 'plain'); yield f('T' if W else 'F', [], [v + ' > ' + q], v, '>=', q + ' + 1', no if W else 'fails at ' + m); yield f('T' if W else 'F', [], [v + ' > ' + q, '%s < %s + 2' % (v, q)], v, '=', q + ' + 1', 'one value left' if W else 'fails at ' + m); yield f('F', [], [v + ' > ' + q, '%s < %s + 2' % (v, q)], v, '/=', q + ' + 1', 'fails at %s + 1' % q)
    yield f('V' if W else 'T', [], ['%d * %s = %d * %s + 1' % (2 * a, v, 2 * a, q)], v, '>', q, 'a multiple of %d plus 1 is no multiple' % (2 * a) if W else 'one value'); yield f('V' if W else 'F', [], ['%d * %s = %d * %s + 1' % (2 * a, v, 2 * a, q)], v, '=', q, 'a multiple of %d plus 1 is no multiple' % (2 * a) if W else 'the one value is above'); yield f('T', [] if W else U, [], '(2 * %s + 1) / (2 * %s + 1)' % (v, v), '=', '1', 'an odd number is not 0' if W else 'undefined at -1/2')
    if W: yield f('V' if d == 'nat' else 'F', [], [v + ' < 0'], v, '=', q, 'natural numbers are not negative' if d == 'nat' else 'fails at -1'); yield f('V' if d == 'nat' else 'F', [], [v + ' <= -1'], v + '^2', '=', '0', 'natural numbers are not negative' if d == 'nat' else 'fails at -1'); yield f('T' if d == 'nat' else 'F', [], [], v, '>=', '0', 'natural numbers' if d == 'nat' else 'fails at -1'); yield f('T', [], [v + ' <= 0'] + ([v + ' >= 0'] if d == 'int' else []), v, '=', '0', 'one value left'); yield f('F', [], [v + ' <= 0'], v, '<', '0', 'fails at the edge, 0'); yield f('T', U if d == 'int' else [], [], '%s / (%s + 1)' % (v, v), '<', '1', 'undefined at -1') if d == 'nat' else f('F', [], [], '%s / (%s + 1)' % (v, v), '<', '1', 'fails at -2')
@fam
def truncation(h):
    d = r.choice(['nat', 'nat', 'int']); v = r.choice(WNAMES); q = bigint() if h else str(r.randint(1, 40)); f = lambda t, rs, asm, l, o, rr, w: C('truncation', t, rs, [(v, d)], asm, l, o, rr, w, h); w = 'subtraction does not stop at 0: fails at 0'; a = r.randint(2, 9)
    yield from [f('F', [], [], *x, w) for x in [('%s - (%s + %s)' % (v, v, q), '=', '0'), ('%s - (%s + %s)' % (v, v, q), '>=', '0'), ('%s - %s' % (v, q), '>=', '0'), ('0 - %s - 1' % v, '=', '0')]]; yield from [f('T', [], [], *x, 'ordinary subtraction') for x in [('(%s - %s) + %s' % (v, q, q), '=', v), ('%s - (%s + %s)' % (v, v, q), '=', '-(%s)' % q), ('%s - %s' % (v, q), '<', v)]]
    yield f('F', [], [v + ' <= ' + q], '%s - %s' % (v, q), '=', '0', 'fails at 0'); yield f('F', [], [v + ' <= ' + q], '%s - %s' % (v, q), '<', '0', 'fails only at the edge, ' + q)
    y = 'division does not round: fails at 1'; yield from [f('F', [], [], *x, y) for x in [('(%d * %s + 1) / %d' % (a, v, a), '=', v), ('sum(%s = 1 .. 3, 1 / 2)' % r.choice('ijk'), '=', '0'), ('%s / %d * %d' % (v, a, a), '<', v), ('(%s + 1) / (%s^2 + 2)' % (v, v), '=', '0')]]; yield from [f('T', [], [], *x, 'ordinary division') for x in [('%s / %d * %d' % (v, a, a), '=', v), ('(%d * %s + 1) / %d' % (a, v, a), '>', v), ('(%s + %s) / 2' % (v, v), '=', v)]]
    yield f('T', U, [], '%s * (1 / %s)' % (v, v), '=', '1', 'undefined at 0'); yield f('F', [], [], '%s * (1 / %s)' % (v, v), '=', '0', 'fails at 1, as with quotients that round'); yield f('V', [], [v + ' = 0'], '%s / %s' % (q, v), '=', '0', 'divisor 0')
@fam
def several(h):
    d = r.choice(['real', 'rat', 'int', 'real']); x, y, z = r.sample(NAMES if d != 'int' else WNAMES, 3); A, B = (bigint(), bigint()) if h else (str(r.randint(1, 50)), str(r.randint(1, 50))); two = [(x, d), (y, d)]; f = lambda t, rs, asm, l, o, rr, w, vs=two: C('several', t, rs, vs, asm, l, o, rr, w, h); con = lambda: (r.choice([x, x + ' * ' + y, x + ' + ' + y]), r.choice(['=', '<', '/=']), r.choice(['0', A, y])); c = r.randint(1, 9)
    one = [x + ' <= ' + A, y + ' <= ' + B, '%s + %s >= %s + %s' % (x, y, A, B)]; w = 'one point left: %s = %s, %s = %s' % (x, A, y, B)
    yield f('T', [], one, x, '=', A, w); yield f('T', [], one, '%s - %s' % (y, B), '=', '0', w); yield f('F', [], one, x, '<', A, w); yield f('F', [], one, x + ' + ' + y, '>', '%s + %s' % (A, B), w); yield f('V', [], one[:2] + ['%s + %s > %s + %s' % (x, y, A, B)], *con(), 'the sum of the bounds is not reached')
    yield f('V', [], one, '1 / (%s - %s)' % (x, A), '=', '0', w + ', where the divisor is 0'); yield f('V', [], one, 'log(%s - %s)' % (B, y), '<', '1', w + ', where the logarithm is of 0')
    yield f('V', [], ['%s < %s' % (x, y), '%s < %s' % (y, x)], *con(), 'two numbers cannot each be smaller'); yield f('V', [], ['%s < %s' % (x, y), '%s < %s' % (y, z), '%s < %s' % (z, x)], *con(), 'a circle of strict inequalities', two + [(z, d)]); yield f('T', [], ['%s <= %s' % (x, y), '%s <= %s' % (y, z), '%s <= %s' % (z, x)], x, '=', y, 'a circle of inequalities', two + [(z, d)]); yield f('F', [], ['%s <= %s' % (x, y), '%s <= %s' % (y, z), '%s <= %s' % (z, x)], x, '<', z, 'all three are equal', two + [(z, d)])
    yield f('V', [], ['%s^2 + %s^2 < 0' % (x, y)], *con(), 'squares are not negative'); yield f('T', [], ['%s^2 + %s^2 <= 0' % (x, y)], '%s + %s' % (x, y), '=', '0', 'only 0, 0 is left'); yield f('F', [], ['%s^2 + %s^2 <= 0' % (x, y)], '%s + %s' % (x, y), '/=', '0', 'only 0, 0 is left'); yield f('V', [], ['%s^2 + %s^2 <= 0' % (x, y)], '%s / %s' % (x, y), '=', r.choice(['0', '1']), 'only 0, 0 is left, and there the divisor is 0'); yield f('V', [], ['%s * %s < 0' % (x, y), x + ' > 0', y + ' > 0'], *con(), 'a product of positive numbers is positive'); yield f('V', [], ['%s * %s = %s' % (x, y, A), y + ' = 0'], *con(), 'a product with 0 is 0')
    yield f('T', U, [], '(%s^2 - %s^2) / (%s - %s)' % (x, y, x, y), '=', '%s + %s' % (x, y), 'undefined where both are equal'); yield f('T', [], ['%s /= %s' % (x, y)], '(%s^2 - %s^2) / (%s - %s)' % (x, y, x, y), '=', '%s + %s' % (x, y), 'cancels'); yield f('F', [], [], '(%s^2 - %s^2) / (%s - %s)' % (x, y, x, y), '=', '%s - %s' % (x, y), 'fails at 1, 2'); yield f('V', [], ['%s = %s' % (x, y)], '(%s^2 - %s^2) / (%s - %s)' % (x, y, x, y), '=', '%s + %s' % (x, y), 'the divisor is 0')
    yield f('T', U, [], '%s / %s * %s' % (x, y, y), '=', x, 'undefined where %s = 0' % y); yield f('T', U, [], 'log(%s * %s) - log(%s)' % (x, y, y), '=', 'log(%s)' % x, 'defined only where both are positive'); yield f('F', [], [], 'log(%s * %s)' % (x, y), '=', 'log(%s) * log(%s)' % (x, y), 'fails at 2, 1'); yield f('T', U, [], 'sqrt(%s) * sqrt(%s)' % (x, y), '=', 'sqrt(%s * %s)' % (x, y), 'defined only where both are at least 0')
    yield f('T', U, [], '%s / (%s - %s) + %s / (%s - %s)' % (x, x, y, y, y, x), '=', '1', 'undefined where both are equal'); yield f('T', [], [], '%d * %s^2 + %d * %s^2' % (c, x, c, y), '>=', '%d * %s * %s' % (2 * c, x, y), 'a square'); yield f('F', [], [], '%d * %s^2 + %d * %s^2' % (c, x, c, y), '>', '%d * %s * %s' % (2 * c, x, y), 'fails where both are equal')
@fam
def zeta_function(h):
    n = r.choice(WNAMES); x = r.choice(NAMES); f = lambda t, rs, vs, asm, l, o, rr, w: C('zeta_function', t, rs, vs, asm, l, o, rr, w, False); N, I, R = [(n, 'nat')], [(n, 'int')], [(x, r.choice(['real', 'rat']))]; c = r.randint(2, 9); z = 'undefined only at 1'; a = r.randint(1, 6)
    yield from [f('T', U, *y, z) for y in [(N, [], 'zeta(%s)' % n, '=', 'zeta(%s)' % n), (R, [], '%d * zeta(%s)' % (c, x), '=', 'zeta(%s) * %d' % (x, c)), (N, [], 'zeta(%s + 1) - zeta(%s + 1)' % (n, n), '=', '0'), (N, [n + ' >= 1'], 'zeta(%s)' % n, '>', '1'), (R, [x + ' >= 1'], 'zeta(%s)' % x, '>', '1'), (N, [], 'zeta(%s)^2' % n, '>', '0'), (N, [n + ' <= 1'], 'zeta(%s)' % n, '=', '-1 / 2'), (I, [n + ' > 0', '%s < %d' % (n, c)] if c > 2 else [n + ' > 0'], 'zeta(%s)' % n, '>', '1')]]
    yield from [f('T', [], *y, 'zeta is above 1 and decreasing beyond 1') for y in [(N, ['%s >= %d' % (n, c)], 'zeta(%s)' % n, '>', '1'), (R, [x + ' > 1'], 'zeta(%s)' % x, '>', '1'), (N, ['%s >= %d' % (n, c)], 'zeta(%s)' % n, '<', '2'), (N, [], 'zeta(%s + %d)' % (n, c), '>', 'zeta(%s + %d)' % (n, c + 1)), (N, ['%s >= 2' % n], 'zeta(%s)' % n, '<=', 'zeta(2)')]]
    yield from [f('T', [], [], [], *y, 'known value') for y in [('zeta(2)', '=', 'pi^2 / 6'), ('zeta(0)', '=', '-1 / 2'), ('zeta(-1)', '=', '-1 / 12'), ('zeta(4)', '=', 'pi^4 / 90'), ('zeta(-%d)' % (2 * a), '=', '0'), ('%d * zeta(2)' % c, '=', '%d * pi^2 / 6' % c), ('zeta(-3)', '=', '1 / 120'), ('zeta(%d)' % (a + 2), '>', '1')]]
    yield from [f('F', [], *y, w) for *y, w in [([], [], 'zeta(-1)', '=', '0', 'it is -1/12'), ([], [], 'zeta(0)', '=', '0', 'it is -1/2'), ([], [], 'zeta(%d)' % (a + 1), '=', '1', 'it is above 1'), ([], [], '%d * zeta(2)' % c, '=', '%d * pi^2 / 7' % c, 'pi^2 / 6 is the value'), (N, [], 'zeta(%s)' % n, '>', '1', 'fails only at 0'), (N, [], 'zeta(-2 * %s)' % n, '=', '0', 'fails only at 0'), (N, [], 'zeta(%s)' % n, '=', '0', 'fails at 0, as with 0 for zeta(1)'), (N, ['%s <= %d' % (n, c)], 'zeta(%s)' % n, '<=', 'zeta(%d)' % (c + 1), 'fails at 2'), (I, ['%s <= 1' % n, '%s >= 0' % n], 'zeta(%s)' % n, '=', '%d' % c, 'at 0 it is -1/2')]]
    yield f('T', [], N, [n + ' >= 1'], 'zeta(-2 * %s)' % n, '=', '0', 'zeros of zeta'); y = 'the argument is 1, where zeta is undefined'
    yield from [f('V', [], *g, y) for g in [([], [], 'zeta(1)', '=', 'zeta(1)'), ([], [], 'zeta(%d / %d)' % (c, c), '>', str(a)), ([], [], '0 * zeta(%d - %d)' % (c + 1, c), '=', '0'), (N, [n + ' = 1'], 'zeta(%s)' % n, '=', str(a)), (N, [n + ' > 0', n + ' < 2'], 'zeta(%s)' % n, r.choice(['>', '=']), str(a)), (R, [x + ' = 1'], 'zeta(%s)' % x, '=', 'zeta(%s)' % x), (R, [], 'zeta(%s / %s)' % (x, x), '=', str(a)), (R, [], 'zeta(cos(%s)^2 + sin(%s)^2)' % (x, x), '>', str(a)), (N, [], 'sum(%s = %d .. %d, zeta(%s))' % ('kj'[n == 'k'], -a, c, 'kj'[n == 'k']), '=', n), (R, [], 'zeta(exp(0 * %s))' % x, '=', str(a))]]
@fam
def plain(h):
    d = r.choice(['real', 'real', 'rat', 'int', 'nat']); x, y = r.sample(NAMES[:8] if d in ('real', 'rat') else WNAMES, 2); a, b, c = [r.randint(2, 12) for _ in '123']; H = bigint() if h else str(a); f = lambda t, asm, l, o, rr, w, vs=((x, d), (y, d)): C('plain', t, [], list(vs), asm, l, o, rr, w, h); o1 = ((x, d),)
    yield from [f('T', [], *g, 'multiplies out') for g in [('(%s + %s)^2' % (x, y), '=', '%s^2 + 2 * %s * %s + %s^2' % (x, x, y, y)), ('(%s * %s - %d * %s)^2' % (H, x, b, y), '>=', '0'), ('(%s + %d * %s) * (%s - %d * %s)' % (x, b, y, x, b, y), '=', '%s^2 - %d * %s^2' % (x, b * b, y)), ('%s * (%s + %s)' % (H, x, y), '=', '%s * %s + %s * %s' % (H, x, H, y)), ('(%s - %s)^3' % (x, y), '=', '%s^3 - 3 * %s^2 * %s + 3 * %s * %s^2 - %s^3' % (x, x, y, x, y, y)), ('abs(%s * %s)' % (x, y), '=', 'abs(%s) * abs(%s)' % (x, y)), ('abs(%s + %s)' % (x, y), '<=', 'abs(%s) + abs(%s)' % (x, y)), ('exp(%s + %s)' % (x, y), '=', 'exp(%s) * exp(%s)' % (x, y))]]
    yield from [f('T', [], *g, 'one variable, plain', o1) for g in [('%s^2 + %s' % (x, H), '>', '0'), ('%s * %s + %d - %s * %s' % (H, x, b, H, x), '=', str(b)), ('%d * %s^2 + %d' % (b, x, c), '>=', '%d' % c), ('%s / (%s^2 + %d)' % (x, x, b), '<', '1'), ('%s^4 + 1' % x, '>=', '2 * %s^2' % x), ('(%s + %d) * (%s + %d)' % (x, a, x, b), '=', '%s^2 + %d * %s + %d' % (x, a + b, x, a * b)), ('%s^0' % x, '=', '1'), ('(%s - %s)^0' % (x, x), '=', '1')]]
    yield from [f('T', [x + ' >= ' + H], *g, 'monotone', o1) for g in [(x + '^2', '>=', '(%s)^2' % H), ('%s + %d' % (x, b), '>', H), ('1 / ' + x, '<=', '1 / ' + H), ('log(%s)' % x, '>=', 'log(%s)' % H), ('sqrt(%s)' % x, '>', '0')]]
    yield from [f('F', *g, w, o1) for *g, w in [([], x + '^2', '>', '0', 'fails only at 0'), ([x + ' >= ' + H], x, '>', H, 'fails only at the edge'), ([], '%s^0' % x, '=', '0', 'fails everywhere'), ([], '%s^4 + 1' % x, '>', '2 * %s^2' % x, 'fails at 1'), ([x + ' <= ' + H], '%s - %s' % (H, x), '>', '0', 'fails only at the edge'), ([], '(%s + %d)^2' % (x, b), '=', '%s^2 + %d' % (x, b * b), 'fails at 1'), ([x + ' >= 1'], '1 / %s' % x, '<', '1', 'fails only at the edge, 1'), ([], '(%s + %d) * (%s + %d)' % (x, a, x, b), '=', '%s^2 + %d * %s + %d' % (x, a + b, x, a * b + 1), 'one constant is off by 1')]]
@fam
def near_values(h):
    v = r.choice(NAMES); k = r.randint(320, 600); H = r.choice(['10^%d' % k, '7^%d' % (k * 2), '10^-%d' % k]); e = '10^-%d' % r.randint(k + 5, 700); R = [(v, r.choice(['real', 'rat']))]; W = [(v, r.choice(['int', 'nat']))]; f = lambda t, rs, vs, asm, l, o, rr, w: C('near_values', t, rs, vs, asm, l, o, rr, w, True); a = r.randint(2, 99)
    yield f('T', [], R, ['%s > %s' % (v, H), '%s < %s + %s' % (v, H, e)], v, '>', H, 'the gap is narrow but not empty'); yield f('F', [], R, ['%s >= %s' % (v, H), '%s < %s + %s' % (v, H, e)], v, '>', H, 'fails only at the edge'); yield f('F', [], R, ['%s > %s' % (v, H), '%s < %s + %s' % (v, H, e)], v, '=', H, 'the gap is not empty, and no value in it is ' + H); yield f('V', [], R, ['%s >= %s + %s' % (v, H, e), '%s <= %s' % (v, H)], v, '=', H, 'the bounds exclude each other by ' + e)
    if '-' not in H: yield f('V', [], W, ['%s > %s' % (v, H), '%s < %s + 1' % (v, H)], v, '=', H, 'no whole number between neighbours'); yield f('T', [], W, ['%s >= %s' % (v, H), '%s < %s + 1' % (v, H)], v, '=', H, 'one value left')
    yield f('F', [], R, [], '%s + %s' % (v, e), '=', v, 'the small number is not 0'); yield f('T', [], R, [], '%s + %s' % (v, e), '>', v, 'the small number is positive'); yield f('T', [], R, [], '1 / %s' % e, '=', '10^' + e[4:], 'a power'); yield f('V', [], R, [], 'log(%s - %s)' % (e, '%d * 10^-%d' % (a, k)), '=', v, 'the argument is negative'); yield f('V', [], R, [v + '^2 < 10^-%d - 10^-%d' % (k + 1, k)], v, '=', '0', 'the bound is negative'); yield f('T', [], R, ['%s^2 <= %s' % (v, e)], 'abs(%s)' % v, '<', '1', 'plain'); yield f('F', [], R, ['%s^2 <= %s' % (v, e)], v, '=', '0', 'other small values are left')
    yield f('T', U, R, [], '%s / (%s * %s)' % (v, e, v), '=', '10^' + e[4:], 'undefined at 0'); yield f('V', [], R, ['%s * %s = 0' % (e, v)], '1 / %s' % v, '=', '0', 'only 0 is left'); yield f('V', [], R, ['%s = 10^%d - 10^%d' % (v, k, k)], '%s / %s' % (H, v), '=', '0', 'the divisor is exactly 0'); yield f('T', [], R, ['%s = 10^%d + 1 - 10^%d' % (v, k, k)], '%s / %s' % (H, v), '=', H, 'the divisor is exactly 1'); yield f('F', [], R, ['%s = 10^%d + 1 - 10^%d' % (v, k, k)], v, '=', '0', 'it is exactly 1')
def lead(t, k=30):
    from mpmath import mp
    mp.dps = 60; return mp, t
@fam
def ground_huge(h):
    from mpmath import mp, mpf
    mp.dps = 60; n = r.randint(750, 3000); l10 = n / mp.log(10); g = int(mp.floor(l10)); f = lambda t, rs, l, o, rr, w: C('ground_huge', t, rs, [], [], l, o, rr, w, True); k = r.randint(310, 900); m = r.randint(2, 99); y = 'exp(%d) is about 10^%s' % (n, mp.nstr(l10, 8))
    yield f('T', [], 'exp(%d)' % n, '>', '10^%d' % g, y); yield f('F', [], 'exp(%d)' % n, '<', '10^%d' % g, y); yield f('F', [], 'exp(%d)' % n, '>', '10^%d' % (g + 1), y); yield f('T', [], 'exp(-%d)' % n, '>', '0', 'exp is positive'); yield f('F', [], 'exp(-%d)' % n, '<=', '0', 'exp is positive'); yield f('F', [], 'exp(-%d)' % n, '=', '0', 'exp is positive'); yield f('T', [], 'exp(%d) * exp(-%d)' % (n, n), '=', '1', 'laws of exp'); yield f('F', [], 'exp(%d) * exp(-%d)' % (n, n), '=', '0', 'it is 1')
    b = k * mp.log(10); yield f('T', [], 'log(10^%d)' % k, '>', str(int(b)), 'it is about ' + mp.nstr(b, 9)); yield f('F', [], 'log(10^%d)' % k, '>', str(int(b) + 1), 'it is about ' + mp.nstr(b, 9)); yield f('F', [], 'log(10^-%d)' % k, '=', '0', 'it is about -' + mp.nstr(b, 9)); yield f('T', [], 'sqrt(10^%d)' % (2 * k), '=', '10^%d' % k, 'a square'); yield f('F', [], 'sqrt(10^%d + 1)' % (2 * k), '=', '10^%d' % k, 'a little above'); yield f('F', [], '10^%d + %d - 10^%d' % (k, m, k), '=', '0', 'it is %d' % m); yield f('T', [], '10^%d + %d - 10^%d' % (k, m, k), '=', str(m), 'exact')
    yield f('V', [], '%d / (10^%d - 10^%d)' % (m, k, k), '=', '0', 'divisor 0'); yield f('V', [], 'log(10^%d - 10^%d)' % (k, k + 1), '<', str(m), 'negative argument'); yield f('V', [], 'sqrt(10^%d - 10^%d - 10^-%d)' % (k, k, k), '=', '0', 'argument just below 0'); yield f('V', [], '1 / (exp(%d) * exp(-%d) - 1)' % (n, n), '=', str(m), 'divisor exactly 0'); yield f('F', [], '10^-%d * 10^%d' % (k, k), '=', '0', 'it is 1'); yield f('V', [], '1 / (10^-%d - (1/10)^%d)' % (k, k), '>', '0', 'divisor 0'); yield f('T', [], '1 / (10^-%d - 10^-%d)' % (k, k + 1), '>', '10^%d' % k, 'the divisor is small, not 0'); yield f('F', [], '1 / (10^-%d - 10^-%d)' % (k, k + 1), '=', '0', 'the divisor is small, not 0')
    j = r.choice('kij'); q = r.randint(172, 199); lf = mp.loggamma(q + 1) / mp.log(10); g = int(mp.floor(lf)); w = '%d! is about 10^%s' % (q, mp.nstr(lf, 8)); P = 'prod(%s = 1 .. %d, %s)' % (j, q, j); yield f('T', [], P, '>', '10^%d' % g, w); yield f('F', [], P, '>=', '10^%d' % (g + 1), w); yield f('F', [], 'prod(%s = 0 .. %d, %s)' % (j, q, j), '>', '0', 'the first factor is 0'); yield f('V', [], 'prod(%s = -%d .. %d, 1 / %s)' % (j, m, q, j), '=', '0', 'one factor is 1 / 0'); yield f('F', [], 'prod(%s = 1 .. %d, 1 / %s)' % (j, q, j), '=', '0', 'small, not 0'); yield f('T', E, 'sum(%s = %d .. 0, 10^%d * %s)' % (j, m, k, j), '=', '0', 'no term'); yield f('F', [], 'sum(%s = %d .. 0, 10^%d * %s)' % (j, m + 1, k, j), '=', '-10^%d * %d' % (k, m * (m + 1) // 2), 'no term, so 0, not the sum backwards'); yield f('F', [], 'prod(%s = %d .. 0, 10^%d)' % (j, m, k), '=', '0', 'no factor, so 1')
@fam
def ground(h):
    f = lambda t, rs, l, o, rr, w: C('ground', t, rs, [], [], l, o, rr, w, False); a, b, c, d = [r.randint(2, 40) for _ in '1234']; j = r.choice('kijn'); m = r.randint(2, 7); H = sum(Q(1, i) for i in range(1, m + 1)); Z = r.choice(['(%d - %d)' % (a, a), '0', '(%d * %d - %d)' % (a, b, a * b), '(sin(%d)^2 + cos(%d)^2 - 1)' % (a, a), '(sqrt(%d)^2 - %d)' % (a, a), '(exp(1) - e)', 'sin(pi)', '(log(exp(%d)) - %d)' % (a, a), 'sum(%s = %d .. 1, %s)' % (j, a, j), 'cos(pi / 2)', '(1/3 + 1/6 - 1/2)', 'log(1)', '(%d.5 - %d/2)' % (a, 2 * a + 1)])
    yield from [f('V', [], *g, 'something is undefined: ' + Z + ' is exactly 0') for g in [('%d / %s' % (b, Z), r.choice(['=', '<', '/=']), r.choice(['0', str(c)])), ('%s / %s' % (Z, Z), '=', r.choice(['0', '1'])), ('log(%s)' % Z, r.choice(['=', '<']), r.choice(['0', str(c)])), ('0 * (%d / %s)' % (b, Z), '=', '0'), ('%s^-%d' % (Z if Z[0] in '(0' else '(%s)' % Z, m), '=', '0'), ('sqrt(%s - %d)' % (Z, b), '=', '0'), ('zeta(1 + %s)' % Z, '>', '1')]]
    yield from [f('V', [], *g, w) for *g, w in [('sum(%s = -%d .. %d, 1 / %s)' % (j, m, m, j), '=', '0', 'the term at 0 is undefined'), ('prod(%s = 0 .. %d, %s^-1)' % (j, m, j), '=', '0', 'the factor at 0 is undefined'), ('sum(%s = 0 .. %d, log(%s))' % (j, m, j), '=', 'log(%d)' % math.factorial(m), 'log(0)'), ('sum(%s = 1 .. %d/2, 1)' % (j, 2 * m + 1), '=', str(m), 'a limit is not a whole number'), ('sum(%s = 1 .. sqrt(%d), %s)' % (j, m * m + 1, j), '=', str(m), 'a limit is not a whole number'), ('sum(%s = 1/2 .. %d, %s)' % (j, m, j), '>', '0', 'a limit is not a whole number'), ('sum(%s = 1 .. %d, sqrt(%d - %s))' % (j, 2 * m, m, j), '>', '0', 'a root of a negative number'), ('sum(%s = 1 .. %d, 1 / (%s - %d))' % (j, m + 2, j, m), '>', '-%d' % a, 'the term at %d is undefined' % m)]]
    yield from [f('T', E, *g, 'nothing to add or multiply, so what is inside does not matter') for g in [('sum(%s = %d .. %d, %d / 0)' % (j, a + b, a, c), '=', '0'), ('prod(%s = %d .. 0, log(%s - %d))' % (j, m, j, a), '=', '1'), ('sum(%s = %d .. 1, %s^%d)' % (j, a, j, m), '=', '0'), ('prod(%s = %d .. %d, 0)' % (j, a + 1, a), '=', '1'), ('sum(%s = 1 .. %d, sum(i = %s + 1 .. %s, zeta(1)))' % ('k', m, 'k', 'k'), '=', '0'), ('sum(k = %d .. 1, 1) + %d' % (m, c), '=', str(c)), ('sum(k = %d .. %d, k) + sum(k = 1 .. %d, k)' % (a + 3, a, m), '=', str(m * (m + 1) // 2))]]
    yield from [f('F', [], *g, w) for *g, w in [('sum(%s = %d .. 1, 1)' % (j, m + 1), '=', '-%d' % (m - 1), 'no term: 0, not the sum backwards'), ('sum(%s = %d .. 1, %s)' % (j, m + 1, j), '/=', '0', 'no term: 0'), ('prod(%s = %d .. 1, %s)' % (j, a, j), '=', '0', 'no factor: 1'), ('sum(%s = %d .. 1, %s)' % (j, m + 1, j), '=', str((m + 1) * (m + 2) // 2 - 0), 'no term: 0, not the sum with its limits exchanged'), ('sum(%s = 1 .. %d, 1 / %s)' % (j, m, j), '=', str(H + 1), 'the sum is %s' % H), ('sum(%s = 1 .. %d, 1/2)' % (j, a), '=', '0', 'halves are not 0'), ('%d - %d' % (a, a + b), '=', '0', 'negative numbers exist'), ('%d / %d' % (a * b + 1, b), '=', str(a), 'quotients are not rounded'), ('sin(%d)^2 + cos(%d)^2' % (a, a), '<', '1', 'it is 1'), ('exp(log(%d))' % a, '=', str(a + 1), 'it is %d' % a), ('sqrt(%d)' % (a * a), '=', '-%d' % a, 'the root is not negative')]]
    yield from [f('T', [], *g, 'arithmetic') for g in [('%d * %d + %d' % (a, b, c), '=', str(a * b + c)), ('%d/%d + %d/%d' % (a, b, c, d), '=', str(Q(a, b) + Q(c, d))), ('sum(%s = 1 .. %d, %s)' % (j, a, j), '=', str(a * (a + 1) // 2)), ('prod(%s = 1 .. %d, %s)' % (j, m, j), '=', str(math.factorial(m))), ('sum(%s = 1 .. %d, 1 / %s)' % (j, m, j), '=', str(H)), ('sqrt(%d)^2' % a, '=', str(a)), ('sin(%d)^2 + cos(%d)^2' % (a, a), '=', '1'), ('exp(log(%d))' % a, '=', str(a)), ('sum(%s = 1 .. sqrt(%d), %s)' % (j, m * m, j), '=', str(m * (m + 1) // 2)), ('exp(%d)' % m, '>', str(m + 1)), ('sum(%s = %d .. %d, %s - %s)' % (j, m, a + m, j, j), '=', '0'), ('sum(k = 1 .. %d, sum(j = 1 .. k, 1))' % m, '=', str(m * (m + 1) // 2)), ('prod(k = -%d .. %d, k)' % (m, a), '=', '0')]]

# ---------------------------------------------------------------- whole numbers and sums: exact evaluation of trees
class Und(Exception): pass
def ev(t, e, em):
    k = t[0]
    if k == 'n': return t[1]
    if k == 'v': return e[t[1]]
    if k == '^':
        x = ev(t[1], e, em)
        if t[2] < 0 and x == 0: raise Und()
        return x ** t[2]
    if k in ('sum', 'prod'):
        a, b = ev(t[2], e, em), ev(t[3], e, em)
        if a.denominator != 1 or b.denominator != 1: raise Und()
        if b < a: em.append(1)
        s = Q(k == 'prod')
        for i in range(int(a), int(b) + 1): x = ev(t[4], dict(e, **{t[1]: Q(i)}), em); s = s + x if k == 'sum' else s * x
        return s
    x, y = ev(t[1], e, em), ev(t[2], e, em)
    if k == '/':
        if y == 0: raise Und()
        return x / y
    return x + y if k == '+' else x - y if k == '-' else x * y
def n(x): return ('n', Q(x))
def var(x): return ('v', x)
def sh(t, lv=0):
    k = t[0]
    if k == 'n':
        q = t[1]; s = str(q); return '(%s)' % s if q.denominator > 1 or q < 0 and lv > 0 else s
    if k == 'v': return t[1]
    if k == '^': return '%s^%d' % (sh(t[1], 3), t[2])
    if k in ('sum', 'prod'): return '%s(%s = %s .. %s, %s)' % (k, t[1], sh(t[2]), sh(t[3]), sh(t[4]))
    p = 1 if k in '+-' else 2; s = '%s %s %s' % (sh(t[1], p), k, sh(t[2], p + 1)); return '(%s)' % s if p < lv else s
def add(a, b): return b if a == n(0) else a if b == n(0) else ('+', a, b)
def poly(cs, x):
    o = None
    for i in range(len(cs) - 1, -1, -1):
        c = Q(cs[i])
        if c == 0: continue
        m = n(abs(c)) if i == 0 else (x if i == 1 else ('^', x, i)) if abs(c) == 1 else ('*', n(abs(c)), x if i == 1 else ('^', x, i)); o = (m if c > 0 else ('-', n(0), m)) if o is None else ('+' if c > 0 else '-', o, m)
    return o or n(0)
def pval(cs, x): return sum(Q(c) * Q(x) ** i for i, c in enumerate(cs))
def compose(cs, a, b):
    """coefficients of p(a x + b)"""
    out = [Q(0)] * len(cs)
    for i, c in enumerate(cs):
        for j in range(i + 1): out[j] += Q(c) * math.comb(i, j) * Q(a) ** j * Q(b) ** (i - j)
    return out
REL = {'=': lambda a, b: a == b, '/=': lambda a, b: a != b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '>=': lambda a, b: a >= b}
def label(fam, vs, asm, l, op, rr, why, box=None):
    """a claim over whole numbers (or reals that occur in limits only), labelled on a box; None when rests is not clear"""
    sp = un = em = False; fail = None; odd = False
    B = {1: range(-9, 15) if fam in ('nested', 'fraction_limit') else range(-14, 22), 2: range(-8, 11)}[len(vs)] if box is None else box
    for p in itertools.product(*[[Q(i) for i in B if d != 'nat' or i >= 0] + ([i + f for i in B for f in (Q(1, 2), Q(1, 3))] if d in ('real', 'rat') else []) for _, d in vs]):
        e = dict(zip([v for v, _ in vs], p)); m = []
        if not all(REL[o](ev(a, e, m), ev(b, e, m)) for a, o, b in asm): continue
        try: h = REL[op](ev(l, e, m), ev(rr, e, m)); sp = True; em |= bool(m); fail = fail or (None if h else e)
        except Und: un = True; odd |= bool(m)
    if odd and not em: return None
    t = 'F' if fail else 'T' if sp else 'V'; w = why + ('; fails at ' + ', '.join('%s = %s' % (a, b) for a, b in fail.items()) if fail else '' if sp else '; undefined at every value that the assumptions leave' )
    return C(fam, t, [x for x, y in (('undefined', un), ('empty', em)) if y] if t == 'T' else [], vs, [('%s %s %s' % (sh(a), o, sh(b))) for a, o, b in asm], sh(l), op, sh(rr), w)
def index(outer, body_uses=()): return r.choice([x for x in WNAMES if x not in body_uses]) if r.random() < .6 or len(body_uses) else r.choice(outer)
def ge(v, c): return (var(v), '>=', n(c)) if r.random() < .7 else (var(v), '>', n(c - 1))
def asms(v):
    s = r.randint(-3, 5); t = s + r.randint(0, 4); return r.choice([[], [], [ge(v, s)], [ge(v, s)], [ge(v, 1)], [ge(v, 0)], [(var(v), '<=', n(s))], [(var(v), '<', n(s))], [(var(v), '=', n(s))], [ge(v, s), (var(v), '<=', n(t))]])
def dom(): return r.choice(['nat', 'nat', 'int', 'int'])
@fam
def power_sum(h):
    for _ in range(12):
        v = r.choice(WNAMES); d = r.choice(['nat', 'nat', 'int', 'int', 'real', 'rat']); k = index([v]); G = [0] + [r.choice([0, 1, 1, 2, -1, 3]) for _ in range(r.choice([1, 2, 2, 3]))]
        if not any(G): G[1] = 1
        if r.random() < .4: G = r.choice([[0, Q(1, 2), Q(1, 2)], [0, Q(1, 6), Q(1, 2), Q(1, 3)], [0, 1], [0, 0, 1]])
        g = [a - b for a, b in zip(map(Q, G), compose(G, 1, -1))]; a = r.choice([1, 1, 0, 2, -2, 3]); c, b = r.choice([(1, 0), (1, 0), (1, -1), (1, 1), (2, 0), (1, -2), (-1, 4)]); hi = poly([b, c], var(v)); P = compose(G, c, b); P[0] -= pval(G, a - 1)
        S = ('sum', k, n(a), hi, poly(g, var(k))); y = 'closed form by induction where the sum has a term or just none; an empty sum is 0'
        yield label('power_sum', [(v, d)], asms(v), S, '=', poly(P, var(v)), y); yield label('power_sum', [(v, d)], [ge(v, r.randint(0, 3))], S, '=', poly(P, var(v)), y)
        if r.random() < .3: yield label('power_sum', [(v, d)], [(hi, '<', n(a))], S, '=', r.choice([n(0), poly(P, var(v))]), y)
@fam
def two_limits(h):
    for _ in range(10):
        v, w = r.sample(WNAMES, 2); d1, d2 = dom(), dom(); k = index([v, w]); G = r.choice([[0, 1], [0, 1], [0, 0, 1], [0, Q(1, 2), Q(1, 2)]]); g = [a - b for a, b in zip(map(Q, G), compose(G, 1, -1))]; s = r.choice([0, 0, 1, -1]); lo, hi = var(w), poly([s, 1], var(v)); S = ('sum', k, lo, hi, poly(g, var(k))); P = ('-', poly(compose(G, 1, s), var(v)), ('(', 0) if False else poly(compose(G, 1, -1), var(w)))
        y = 'closed form where the limits are in order; otherwise the sum is 0'; A = r.choice([[], [(lo, '<=', hi)], [(var(w), '<=', var(v))], [(var(w), '<=', ('+', var(v), n(1 + s)))] if 1 + s > 0 else [(var(w), '<=', var(v))], [(var(w), '>', hi)], [(var(w), '<', hi)]])
        yield label('two_limits', [(v, d1), (w, d2)], A, S, '=', P, y); yield label('two_limits', [(v, d1), (w, d2)], [(var(w), '>', hi)], S, r.choice(['=', '>=', '<']), n(0), y)
        z = var(k); m = r.choice([0, 1, 2]); mid = poly([m, 1], var(w)); yield label('two_limits', [(v, d1), (w, d2)], r.choice([[], [(mid, '<=', var(v)), ge(w, 0)], [ge(w, 1), (mid, '<', var(v))], [ge(v, 1)]]), ('+', ('sum', k, n(1), mid, z), ('sum', k, add(mid, n(1)), var(v), z)), '=', ('sum', k, n(1), var(v), z), 'a sum cut in two; with the cut outside the range the parts overlap')
@fam
def telescope(h):
    for _ in range(12):
        v = r.choice(WNAMES); d = dom(); k = index([v]); c = r.randint(-4, 3); a = r.choice([1, 1, 0, 2, -1]); b = r.choice([0, 0, 1, -1]); x = lambda i: poly([i, 1], var(k)); f = lambda t: ('*', t, n(r.choice([1]))) if False else t; hi = poly([b, 1], var(v)); y = 'telescopes; a term with divisor 0 makes the sum undefined'
        body = r.choice([('/', n(1), ('*', x(c), x(c + 1))), ('-', ('/', n(1), x(c)), ('/', n(1), x(c + 1)))]) 
        if a + c != 0: yield label('telescope', [(v, d)], asms(v), ('sum', k, n(a), hi, body), '=', ('-', n(Q(1, a + c)), ('/', n(1), poly([b + c + 1, 1], var(v)))), y)
        else: yield label('telescope', [(v, d)], asms(v), ('sum', k, n(a), hi, body), r.choice(['=', '>', '<=']), n(r.randint(0, 1)), y)
        e = c - 1; R = ('/', poly([e + b + 1, 1], var(v)), n(a + e)) if a + e != 0 else n(0); yield label('telescope', [(v, d)], asms(v), ('prod', k, n(a), hi, ('/', x(e + 1), x(e))), '=', R, y)
        yield label('telescope', [(v, d)], asms(v), ('sum', k, n(a), hi, ('/', x(c), x(c))), '=', poly([b - a + 1, 1], var(v)), 'every term is 1 or undefined'); yield label('telescope', [(v, d)], asms(v), ('sum', k, n(a), hi, ('^', x(c), -r.choice([1, 2]))), r.choice(['=', '>=', '/=']), n(0), 'reciprocals; undefined if the zero lies in the range')
        # nothing said beyond a few values
        q = r.randint(2, 6); yield label('telescope', [(v, d)], [ge(v, 0)] if d == 'int' else [], ('sum', k, n(1), var(v), ('/', n(1), poly([-q, 1], var(k)))), r.choice(['<=', '=', '<', '>=']), n(0), 'defined only below %d' % q); yield label('telescope', [(v, d)], [ge(v, q)], ('sum', k, n(1), var(v), ('/', n(r.randint(1, 5)), poly([-q, 1], var(k)))), r.choice(['<=', '=', '<', '>=']), n(0), 'the term at %d is undefined' % q)
@fam
def product(h):
    for _ in range(10):
        v = r.choice(WNAMES); d = dom(); k = index([v]); a = r.choice([1, 0, 2, -1, 3]); b = r.choice([0, 1, -1]); hi = poly([b, 1], var(v)); A = asms(v); c = r.randint(2, 6); P = ('prod', k, n(a), hi, var(k)); y = 'a product without factors is 1; a factor 0 makes it 0'
        if any(o == '<=' or o == '<' for _, o, _ in A): yield label('product', [(v, d)], A, P, r.choice(['=', '>=', '/=']), r.choice([n(1), n(0)]), y) if len(A) == 2 or a > 0 else None
        if a <= 0: yield label('product', [(v, d)], A, P, r.choice(['=', '=', '/=']), n(0), y); yield label('product', [(v, d)], [(hi, '<', n(a))], P, '=', r.choice([n(0), n(1)]), y)
        else: yield label('product', [(v, d)], A, P, r.choice(['>', '>=', '=']), n(0), y); yield label('product', [(v, d)], [ge(v, r.randint(-1, 3))], P, '>=', n(1), y)
        yield label('product', [(v, d)], r.choice([A, [ge(v, 0)], [ge(v, 1)]]), ('prod', k, n(a), hi, n(1)), '=', n(1), y); yield label('product', [(v, d)], r.choice([A, [ge(v, 1)]]), ('prod', k, n(a), hi, n(0)), '=', n(0), y)
        F = ('prod', k, n(1), var(v), var(k)); yield label('product', [(v, d)], r.choice([[ge(v, 0)], [ge(v, 1)], [ge(v, 2)], []]), F, '=', ('*', ('prod', k, n(1), ('-', var(v), n(1)), var(k)), var(v)), 'recursion of the factorial, wrong where it starts')
@fam
def nested(h):
    for _ in range(9):
        v = r.choice(WNAMES); i, j = r.sample([x for x in WNAMES if x != v], 2) if r.random() < .6 else (v, r.choice([x for x in WNAMES if x != v])); d = dom(); s = r.choice([0, 0, -1, 1, -2]); A = r.choice([asms(v), [ge(v, r.randint(1, 4))], [ge(v, 0)]]); y = 'sum of sums; the inner one may have no term for some index'
        # sum_{i=1}^{n} max(0, i+s) for s >= -1 is n(n+1)/2 + s n
        S = ('sum', i, n(1), var(v), ('sum', j, n(1), poly([s, 1], var(i)), n(1))); tri = poly([0, Q(1, 2) + s, Q(1, 2)], var(v)); yield label('nested', [(v, d)], A, S, '=', tri, y); yield label('nested', [(v, d)], A, ('sum', i, n(1), var(v), ('sum', j, var(i), n(r.choice([2, 3])), n(1))), '>=', n(r.choice([0, 0, 2, 3])), y)
        yield label('nested', [(v, d)], A, ('sum', i, n(1), var(v), ('sum', j, n(1), poly([0, 2], var(i)), var(j))), '>=', var(v), y); yield label('nested', [(v, d)], A, ('sum', i, n(r.choice([0, 1])), var(v), ('prod', j, n(1), var(i), var(j))), '>=', var(v), y)
        yield label('nested', [(v, d)], A, ('sum', i, n(1), var(v), ('sum', j, n(1), ('/', var(i), n(2)), n(1))), '=', r.choice([n(0), var(v)]), 'the inner limit 1/2 is not a whole number'); q = r.randint(1, 4); yield label('nested', [(v, d)], A, ('sum', i, n(1), n(q), ('sum', j, n(1), var(v), var(i))), '=', ('*', n(q * (q + 1) // 2), var(v)), y); yield label('nested', [(v, d)], A, ('prod', i, n(1), var(v), ('sum', j, var(i), var(i), n(1))), '=', n(1), y)
@fam
def fraction_limit(h):
    for _ in range(9):
        v = r.choice(WNAMES); d = r.choice(['nat', 'int', 'int']); k = index([v]); a = r.choice([2, 2, 3]); A = asms(v); y = 'the limit is a whole number for some values only'
        yield label('fraction_limit', [(v, d)], r.choice([A, [ge(v, 0)], [ge(v, a)]]), ('sum', k, n(1), ('/', var(v), n(a)), n(1)), '=', ('/', var(v), n(a)), y); yield label('fraction_limit', [(v, d)], A, ('sum', k, n(1), ('/', poly([1, a], var(v)), n(a)), n(1)), r.choice(['=', '>=']), var(v), 'the limit is never a whole number'); yield label('fraction_limit', [(v, d)], A, ('sum', k, n(Q(1, a)), var(v), var(k)), r.choice(['=', '>=']), n(0), 'the lower limit is not a whole number'); yield label('fraction_limit', [(v, d)], r.choice([A, [ge(v, 1)], [ge(v, 0)]]), ('sum', k, n(1), ('/', ('*', var(v), ('+', var(v), n(1))), n(2)), n(1)), '=', ('/', ('*', var(v), ('+', var(v), n(1))), n(2)), 'the limit is always whole')
        yield label('fraction_limit', [(v, d)], r.choice([[], [(var(v), '/=', n(0))], [ge(v, 1)], [ge(v, 2)]]), ('sum', k, n(1), ('/', n(r.choice([2, 4, 6])), var(v)), n(1)), r.choice(['>=', '>']), n(r.choice([0, 1])), 'the limit is whole for the divisors only')
@fam
def real_limit(h):
    v = r.choice(NAMES); d = r.choice(['real', 'rat']); s = r.randint(1, 5); k = index([v]); f = lambda t, rs, asm, l, o, rr, w: C('real_limit', t, rs, [(v, d)], asm, l, o, rr, w); S = 'sum(%s = 1 .. %s, 1)' % (k, v); y = 'the sum is defined only where %s is whole' % v
    yield f('F', [], [], S, '=', v, y + '; fails at -1'); yield f('T', UE, [v + ' >= 0'], S, '=', v, y); yield f('T', U, ['%s >= %d' % (v, s)], S, '=', v, y); yield f('T', UE, [], S, '>=', v, y); yield f('T', UE, ['%s <= %d' % (v, 1 - s)], S, '=', '0', y); yield f('F', [], ['%s > %d' % (v, s)], S, '=', str(s), y + '; fails at %d' % (s + 1)); yield f('V', [], ['%s > %d' % (v, s), '%s < %d' % (v, s + 1)], S, '=', v, 'no whole number between the bounds'); yield f('V', [], ['2 * %s = %d' % (v, 2 * s + 1)], S, r.choice(['>=', '=']), '0', 'the limit is not whole')
    yield f('T', U, ['%s > %d' % (v, s), '%s < %d' % (v, s + 2)], S, '=', str(s + 1), 'one value left'); yield f('F', [], ['%s > %d' % (v, s), '%s < %d' % (v, s + 2)], S, '=', str(s), 'one value left, %d' % (s + 1)); yield f('V', [], [], 'sum(%s = %s .. %s + 1/2, 1)' % (k, v, v), '=', '1', 'both limits cannot be whole'); yield f('T', U, [], 'sum(%s = %s .. %s + %d, 1)' % (k, v, v, s), '=', str(s + 1), y); yield f('V', [], [], 'sum(%s = 1 .. pi, %s)' % (k, v), '=', '3 * ' + v, 'pi is not whole'); yield f('T', E, [], 'sum(%s = %d .. 0, 1 / %s)' % (k, s, v if k != v else k), '=', '0', 'no term, so the divisor is never used')
@fam
def functions_in_sums(h):
    n_, d = r.choice(WNAMES), dom(); k = r.choice([x for x in WNAMES if x != n_]); c = r.randint(1, 6); f = lambda t, rs, asm, l, o, rr, w, vs=None: C('functions_in_sums', t, rs, vs or [(n_, 'nat')], asm, l, o, rr, w); g1 = ['%s >= %d' % (n_, c)]
    x = r.choice(NAMES[:7]); xs = [(n_, 'nat'), (x, r.choice(['real', 'rat']))] if x != n_ and x != k else None
    unit = 'sum(%s = 1 .. %s, sin(%s)^2 + cos(%s)^2)' % (k, n_, k, k); yield f('T', E, [], unit, '=', n_, 'every term is 1'); yield f('T', [], g1, unit, '=', n_, 'every term is 1'); yield f('F', [], [], unit, '=', n_ + ' + 1', 'fails at 0'); yield f('F', [], [], unit, '>', '0', 'fails only at 0, where there is no term'); yield f('F', [], [], unit, '=', n_, 'fails at -1, where there is no term', [(n_, 'int')])
    L = 'sum(%s = 1 .. %s, log(%s))' % (k, n_, k); P = 'log(prod(%s = 1 .. %s, %s))' % (k, n_, k); yield f('T', E, [], L, '=', P, 'law of logarithms'); yield f('T', [], g1, L, '=', P, 'law of logarithms'); yield f('T', E, [], L, '>=', '0', 'no term is negative'); yield f('F', [], [], L, '>', '0', 'fails at 0 and 1'); yield f('V', [], [], L.replace('= 1', '= 0'), '=', P, 'log(0) is always in the sum'); yield f('V', [], [], L.replace('= 1', '= -%d' % c), r.choice(['>=', '=']), '0', 'log(0) is always in the sum'); yield f('T', UE, [], L.replace('= 1', '= 0'), '=', '0', 'defined only below 0, where there is no term', [(n_, 'int')]); yield f('F', [], [], L.replace('= 1', '= 0'), '=', '1', 'defined only below 0, where it is 0', [(n_, 'int')])
    s = 'sum(%s = 1 .. %s, sqrt(%d - %s))' % (k, n_, c, k); yield f('T', UE, [], s, '>=', '0', 'defined up to %d' % c); yield f('V', [], ['%s > %d' % (n_, c)], s, '>=', '0', 'the last root is of a negative number'); yield f('F', [], [], s, '>', '0', 'fails at 0, where there is no term'); yield f('T', E, ['%s <= %d' % (n_, c)], s, '>=', '0', 'all roots exist'); yield f('T', [], ['%s <= %d' % (n_, c), n_ + ' >= 1'], s, '>=', '0', 'all roots exist')
    X = 'prod(%s = 1 .. %s, exp(%s))' % (k, n_, k); yield f('T', E, [], X, '=', 'exp(%s * (%s + 1) / 2)' % (n_, n_), 'law of exponents'); yield f('T', [], g1, X, '=', 'exp(%s * (%s + 1) / 2)' % (n_, n_), 'law of exponents'); yield f('F', [], [], X, '>', '1', 'fails only at 0, where there is no factor'); a = 'sum(%s = 1 .. %s, abs(%s - %d))' % (k, n_, k, c); yield f('T', E, [], a, '>=', '0', 'no term is negative'); yield f('F', [], [], a, '>', '0', 'fails at 0, where there is no term')
    if xs: yield f('T', UE, [], 'sum(%s = 1 .. %s, 1 / %s)' % (k, n_, x), '=', '%s / %s' % (n_, x), 'undefined where %s = 0' % x, xs); yield f('T', E, [], 'sum(%s = 1 .. %s, %s)' % (k, n_, x), '=', '%s * %s' % (n_, x), 'n equal terms', xs); yield f('T', [], g1, 'sum(%s = 1 .. %s, %s * %s)' % (k, n_, x, k), '=', '%s * %s * (%s + 1) / 2' % (x, n_, n_), 'factor taken out', xs); yield f('V', [], [x + ' <= 0'], 'sum(%s = 1 .. %d, log(%s))' % (k, c, x), '=', '%d * log(%s)' % (c, x), 'the logarithm needs %s > 0' % x, xs); yield f('T', U, [], 'sum(%s = 1 .. %d, log(%s))' % (k, c, x), '=', '%d * log(%s)' % (c, x), 'undefined where %s <= 0' % x, xs)

# ---------------------------------------------------------------- the same thing said in another way; truth and rests stay
def dress(c, h):
    names = [v for v, _ in c.vs]; used = set(re.findall('[a-z]+', c.text())); free = [x for x in NAMES + WNAMES if x not in used]
    if h and not c.huge:
        H = '(%s)' % big()
        if c.op in ('=', '/=') and r.random() < .4: c.l = '%s + %s' % (c.l, H); c.r = '%s + %s' % (c.r, H)
        else: c.l = '%s * (%s)' % (H, c.l); c.r = '%s * (%s)' % (H, c.r)
        c.huge = True
    elif r.random() < .22:
        t = r.choice(['3', 'pi', 'e^2'] + ([names[0], names[0] + '^2', 'cos(%s)' % names[0]] if names else [])); c.l = '%s + %s' % (c.l, t); c.r = '%s + %s' % (c.r, t)
    elif r.random() < .1: k = r.randint(2, 9); c.l = '%d * (%s)' % (k, c.l); c.r = '%d * (%s)' % (k, c.r)
    if r.random() < .13 and free and len(c.vs) < 3:
        w = r.choice(free[:9]); c.vs = c.vs + [(w, r.choice(['nat', 'int', 'rat', 'real']))]
        if r.random() < .6: c.asm = c.asm + [r.choice(['%s > %d' % (w, r.randint(1, 9)), '%s /= 0' % w, '%s >= 0' % w])]
    if r.random() < .15: c.l, c.r = c.r, c.l; c.op = {'<': '>', '>': '<', '<=': '>=', '>=': '<='}.get(c.op, c.op)
    return c
def is_huge(s): return any(abs(int(x)) >= 300 for x in re.findall(r'\^(-?\d+)', s)) or any(abs(int(x)) >= 710 for x in re.findall(r'exp\((-?\d+)\)', s)) or bool(re.search(r'prod\(\w = -?\d+ \.\. 1[7-9]\d,', s))
def miss(c, h):
    """a true equation made false everywhere by a small number"""
    e = '10^-%d' % r.randint(309, 600) if h else r.choice(['1', '1/1000', '10^-9', '1/2', '10^-20', '10^-40']); c.r = '%s %s %s' % (c.r, r.choice('+-'), e); c.fam += ', near miss'; c.truth = 'F'; c.rests = []; c.why = 'true without the %s, so false wherever it says something' % e; c.huge |= h; return c

QUOTA = {('F', '', False): 2300, ('F', '', True): 1250, ('T', '', False): 1350, ('T', '', True): 350, ('T', 'undefined', False): 430, ('T', 'undefined', True): 160, ('T', 'empty', False): 420, ('T', 'empty', True): 90, ('T', 'undefined,empty', False): 200, ('T', 'undefined,empty', True): 60, ('V', '', False): 950, ('V', '', True): 330}
def main():
    got = collections.Counter(); seen = set(); out = []; per = collections.Counter(); names = list(T); t = 0
    while any(got[k] < q for k, q in QUOTA.items()) and t < int(os.environ.get("ROUNDS", 4000)):
        t += 1
        for name in names:
            if t > 60 and name in ('nested', 'two_limits') and t % 3: continue
            h = r.random() < .3 and any(got[k] < q for k, q in QUOTA.items() if k[2]); cs = [c for c in T[name](h) if c]; r.shuffle(cs)
            for c in cs[:7]:
                near = c.truth == 'T' and c.op == '=' and r.random() < .16
                if near: c = miss(c, h)
                c = dress(c, h and r.random() < .7 or c.huge); s = c.text(); c.huge = is_huge(s); k = (c.truth, ','.join(c.rests), c.huge); z = re.sub(r'\s', '', s)
                share = QUOTA[k] * .13 + 12
                if got[k] >= QUOTA[k] or z in seen or len(s) > 300 or per[c.fam, k] >= share: continue
                seen.add(z); got[k] += 1; per[c.fam, k] += 1; out.append(dict(family=c.fam, huge=bool(c.huge), truth=c.truth, rests=c.rests, claim=s, why=c.why))
    for k, q in QUOTA.items():
        if got[k] < q: print('short', k, got[k], q)
    r.shuffle(out); path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'claims.jsonl')
    with open(path, 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(dict(id=i, **c), ensure_ascii=False) + '\n' for i, c in enumerate(out, 1))
    print(len(out), sorted(got.items()))
if __name__ == '__main__': main()
