"""Makes claims.jsonl: the claims of part A with their labels. Same bytes every time. Reads no program under test and runs none.
Fields: id, set (hard, none, false, never, can), claim, family, why; point: a value it speaks of (hard, never), where it fails (false) or a list of points where a side is undefined (can);
twin: for hard, the same claim without its hard assumptions, if the conclusion does not need them. Points are texts that checkA.py works out with 900 digits."""
import json, math, os, random
from fractions import Fraction as Q
H = os.path.dirname(os.path.abspath(__file__)); R = random.Random(50); out = []; seen = set()
n_ = lambda q: str(q) if Q(q) >= 0 else f'({q})'
def forall(vs): return 'forall ' + ', '.join(f'{v} : {t}' for v, t in vs) + '. '
def claim(vs, asm, con): return forall(vs) + (', '.join(asm) + ' => ' if asm else '') + con
def add(kind, vs, asm, con, fam, why, point=None, twin=None):
    c = claim(vs, asm, con)
    if c in seen: return False
    seen.add(c); d = dict(id=f'{kind[0].upper() if kind != "never" else "S"}{sum(o["set"] == kind for o in out) + 1:03d}', set=kind, claim=c, family=fam, why=why)
    if point is not None: d['point'] = point
    if twin: d['twin'] = twin
    out.append(d); return True
q = lambda a=1, b=60, d=9: Q(R.randint(a, b), R.randint(1, d))
nonsq = lambda hi=200: R.choice([k for k in range(2, hi) if math.isqrt(k)**2 != k])
prime = lambda lo, hi: R.choice([k for k in range(lo, hi) if all(k % j for j in range(2, math.isqrt(k) + 1))])
ty = lambda: R.choice(['real', 'rat', 'int', 'nat'])
cut = lambda x, k: Q(math.floor(x * 10**k), 10**k)
import mpmath as mp; mp.mp.dps = 120
def low(e, k): return Q(int(mp.floor(eval(e, {'mp': mp}) * mp.mpf(10)**k)), 10**k)           # cut off after k decimals
# ---- assumptions that hold somewhere, but where it is hard to find: (variables, assumptions, point, why)
def h_exp(): c = q(2, 90, 11); return [('x', 'real')], [f'exp(x) = {c}'], {'x': f'log({c})'}, 'exp takes every positive value; at log of it', c != 1
def h_sin(): a = R.randint(1, 40); b = R.randint(a + 1, 60); s = R.choice([1, -1]); f = R.choice(['sin', 'cos']); c = s * Q(a, b); return [('x', 'real')], [f'{f}(x) = {n_(c)}'], {'x': f'a{f}({n_(c)})'}, 'between -1 and 1', True
def h_log(): c = q(1, 40, 7); c = c if R.random() < .6 else -c; return [('x', 'real')], [f'log(x) = {n_(c)}'], {'x': f'exp({n_(c)})'}, 'log takes every value', True
def h_root(): n = nonsq(); a = R.randint(1, 5); return [('y', 'real')], [f'{a} * y^2 = {a * n}' if a > 1 else f'y^2 = {n}'], {'y': f'sqrt({n})'}, 'real square root', True
def h_cube(): n = R.choice([k for k in range(2, 300) if round(k**(1 / 3))**3 != k]); return [('y', 'real')], [f'y^3 = {n}'], {'y': f'root({n}, 3)'}, 'real cube root', True
def h_cubic(): c = R.choice([k for k in range(1, 90) if all(j**3 - j != k and j**3 + j != k for j in range(9))]); s = R.choice('+-'); return [('y', 'real')], [f'y^3 {s} y = {c}'], {'y': f'zero(lambda y: y**3 {s} y - {c}, 0.7, 9)'}, 'odd degree, change of sign', True
def h_mix():
    c = q(3, 60, 7); k = R.randint(0, 6); c += c in (0, 1)
    return [('x', 'real')], *[([f'exp(x) + x = {c}'], {'x': f'zero(lambda x: exp(x) + x - {n_(c)}, -9, 9)'}), ([f'x * exp(x) = {c}'], {'x': f'zero(lambda x: x * exp(x) - {n_(c)}, 0, 9)'}), ([f'x + log(x) = {c}'], {'x': f'zero(lambda x: x + log(x) - {n_(c)}, mpf(10)**-5, 90)'}),
        ([f'cos({R.randint(1, 9)} * x) = x'], None), ([f'exp(-x) = {R.randint(1, 30)} * x'], None), ([f'x - {Q(R.randint(1, 9), 10)} * sin(x) = {R.randint(1, 9)}'], None), ([f'x^3 + exp(x) = {R.randint(2, 40)}'], None)][k], 'the difference of the sides is continuous and changes its sign', True
def h_two():
    s = R.randint(3, 40); p = R.randint(1, s * s // 4); d = s * s - 4 * p; return [('x', 'real'), ('y', 'real')], [f'x + y = {s}', f'x * y = {p}'], {'x': f'({s} + sqrt({d})) / 2', 'y': f'({s} - sqrt({d})) / 2'}, 'roots of t^2 - s t + p, positive discriminant', d > 0 and math.isqrt(d)**2 != d
def h_circle():
    r = nonsq(90); k = R.randint(0, 2)
    return [('x', 'real'), ('y', 'real')], *[([f'x^2 + y^2 = {r}', f'x = {(m := R.randint(2, 7))} * y'], {'y': f'sqrt({Q(r, m * m + 1)})', 'x': f'{m} * sqrt({Q(r, m * m + 1)})'}), ([f'x^2 + y^2 = {r}', 'y = x^2'], {'x': f'sqrt((sqrt({1 + 4 * r}) - 1) / 2)', 'y': f'(sqrt({1 + 4 * r}) - 1) / 2'}), ([f'exp(x) = {r}', f'y^2 = {r}', 'y < 0'], {'x': f'log({r})', 'y': f'-sqrt({r})'})][k], 'solved by hand', k != 0 or True
def h_chain(): c = R.randint(2, 50); return [('x', 'real'), ('y', 'real')], [f'exp(x) = y', f'y^2 = {nonsq()}', 'y > 0'], None, 'y is the root, x its logarithm', True
def h_narrow():
    k = R.randint(12, 60); a = q(1, 99, 13); m = R.randint(0, 5); c = R.randint(2, 40)
    return [('x', 'real')], *[([f'x > {a}', f'x < {a} + 10^-{k}'], {'x': f'{a} + mpf(10)**-{k + 3}'}), ([f'abs(exp(x) - {c}) < 10^-{k}'], {'x': f'log({c})'}), ([f'exp(x) < {c}', f'x > {low(f"mp.log({c})", k)}'], {'x': f'(log({c}) + {low(f"mp.log({c})", k)}) / 2'}), ([f'sin(x) > 1 - 10^-{k}'], {'x': 'pi / 2'}),
        ([f'x^2 < {(n := nonsq())}', f'x > {low(f"mp.sqrt({n})", k)}'], {'x': f'(sqrt({n}) + {low(f"mp.sqrt({n})", k)}) / 2'}), ([f'(x - {a})^2 < 10^-{k}', f'x /= {a}'], {'x': f'{a} + mpf(10)**-{k}'})][m], 'an interval that is not empty, too narrow for a chance hit', True
def h_large():
    k = R.randint(14, 90); m = R.randint(0, 5); j = R.randint(100, 900)
    return *[([('x', 'real')], [f'x > 10^{k}', f'x < 10^{k} + 1'], {'x': f'10**{k} + Q(1, 2)'}), ([('x', 'real')], [f'log(x) > {j}'], {'x': f'exp({j + 1})'}), ([('x', 'real')], [f'exp(x) > 10^{j}', f'x < {3 * j}'], {'x': f'{3 * j} - Q(1, 2)'}), ([('n', 'nat')], [f'n > 10^{k}', f'n < 10^{k} + 2'], {'n': f'10**{k} + 1'}), ([('n', 'nat')], [f'n^2 = {(10**(k // 3) + j)**2}'], {'n': f'10**{k // 3} + {j}'}),
        ([('x', 'real')], [f'x > 10^{k // 4}', f'sin(x) > 999/1000'], {'x': f'2 * pi * 10**{k // 4} + pi / 2'})][m], 'large, but there', True
def h_whole():
    m = R.randint(0, 3); P, S = prime(50, 400), prime(401, 990); d, a, b = R.choice([(61, 1766319049, 226153980), (13, 649, 180), (29, 9801, 1820), (53, 66249, 9100), (46, 24335, 3588), (109, 158070671986249, 15140424455100), (97, 62809633, 6377352), (31, 1520, 273), (94, 2143295, 221064), (73, 2281249, 267000)]); r = R.randint(1000, 90000)
    return *[([('n', 'nat'), ('m', 'nat')], [f'n^2 - {d} * m^2 = 1', 'n > 1'], {'n': str(a), 'm': str(b)}), ([('n', 'nat'), ('m', 'nat')], [f'n * m = {P * S}', 'n > 1', 'm > 1'], {'n': str(P), 'm': str(S)}), ([('n', 'nat'), ('j', 'nat'), ('k', 'nat')], [f'n = {P} * j + {r % P}', f'n = {S} * k + {r % S}', f'n > {S}'], {'n': str(r), 'j': str(r // P), 'k': str(r // S)}), ([('n', 'int'), ('m', 'int')], [f'n^2 + m^2 = {(u := R.randint(200, 900))**2 + (v := R.randint(20, 190))**2}', 'n > m', 'm > 0'], {'n': str(u), 'm': str(v)})][m], 'found with whole numbers', r >= S and r // P > 0
def h_touch():
    a = Q(R.randint(20, 900), R.choice([7, 11, 13, 17, 19, 23, 29, 31])); m = R.randint(0, 3); b = Q(R.randint(20, 900), 37)
    return *[([('x', 'real')], [f'exp(x - {a}) <= 1 + x - {a}'], {'x': str(a)}), ([('x', 'real')], [f'(x - {a})^2 <= 0'], {'x': str(a)}), ([('x', 'real'), ('y', 'real')], [f'abs(x - {a}) + abs(y - {b}) <= 0'], {'x': str(a), 'y': str(b)}), ([('x', 'real')], [f'log(x / ({a})) >= x / ({a}) - 1'], {'x': str(a)})][m], 'exactly one point, where the two sides touch', True
def h_several():
    c = R.randint(3, 40); n = nonsq(); return [('x', 'real'), ('y', 'real'), ('n', 'nat')], [f'exp(x) = {c}', f'y^2 = {n}', 'y > 0', f'n > {(k := R.randint(500, 90000))}', f'n < {k + 2}'], {'x': f'log({c})', 'y': f'sqrt({n})', 'n': str(k + 1)}, 'three separate conditions', True
HARD = [h_exp, h_sin, h_log, h_root, h_cube, h_cubic, h_mix, h_two, h_circle, h_chain, h_narrow, h_large, h_whole, h_touch, h_several]
def solve(vs, asm, p):
    if p is not None: return p
    a = asm[0]
    if a.startswith('exp(x) = y'): n = asm[1].split('= ')[1]; return {'y': f'sqrt({n})', 'x': f'log(sqrt({n}))'}
    l, r = a.replace('^', '**').split(' = '); return {'x': f'zero(lambda x: {l} - ({r}), 0, 20)'}
def con_true(v, w=None, big=False):
    u, z = v, w
    a = q(1, 30, 5); b = R.randint(2, 9); k = R.randint(0, 11 if w else 8); k = 0 if big and k in (5, 8) else k          # no exp of a huge number; u, z = v, w
    return [f'({u} + {a})^2 = {u}^2 + {2 * a} * {u} + {a * a}', f'({u} - {b}) * ({u} + {b}) = {u}^2 - {b * b}', f'sin({u})^2 + cos({u})^2 = 1', f'({u} + {b})^3 = {u}^3 + {3 * b} * {u}^2 + {3 * b * b} * {u} + {b**3}', f'{a} * ({u} + {b}) = {a} * {u} + {a * b}', f'exp({u}) * exp(-{u}) = 1',
        f'({u} - {a})^2 >= 0', f'{u}^2 + {a} > 0', f'exp({u}) + {b} = {b} + exp({u})', f'({u} + {z})^2 = {u}^2 + 2 * {u} * {z} + {z}^2', f'({u} - {z}) * ({u} + {z}) = {u}^2 - {z}^2', f'({u} - {z})^2 >= 0'][k]
def pick(make):
    while True:
        r = make(); vs, asm, p, why, ok = (r if len(r) == 5 else (r[0], *r[1:]))
        if ok: return list(vs), list(asm), solve(vs, asm, p), why
def free(vs, p):
    """now and then a variable of its own, so that no one-variable method decides"""
    if R.random() < .5: t = ty(); return vs + [('w', t)], {**p, 'w': str(R.randint(0, 30))}
    return vs, p
i = 0
while sum(o['set'] == 'hard' and 'twin' in o for o in out) < 330:
    mk = HARD[i % len(HARD)]; i += 1; vs, asm, p, why = pick(mk); vs, p = free(vs, p); names = [v for v, _ in vs]; u = R.choice(names); w = R.choice([n for n in names if n != u]) if len(names) > 1 else None
    con = con_true(u, w, mk in (h_large, h_log)); add('hard', vs, asm, con, mk.__name__[2:], why, p, claim(vs, [], con))
# conclusions that need the assumption; true, but provability is not claimed
for j in range(18):
    n = nonsq(); a = R.randint(2, 30); k = R.randint(2, 9)
    add('hard', [('y', 'real'), ('x', 'real')], [f'y^2 = {n}'], f'y^4 + x = {n * n} + x', 'uses the assumption', 'square both sides', {'y': f'sqrt({n})', 'x': '0'})
    add('hard', [('x', 'real')], [f'exp(x) = {a}'], f'exp({k} * x) = {a**k}', 'uses the assumption', f'the power {k} of both sides', {'x': f'log({a})'})
    s, pr = R.randint(5, 30), R.randint(1, 5); add('hard', [('x', 'real'), ('y', 'real')], [f'x + y = {s}', f'x * y = {pr}'], f'x^2 + y^2 = {s * s - 2 * pr}', 'uses the assumption', '(x + y)^2 - 2 x y', {'x': f'({s} + sqrt({s * s - 4 * pr})) / 2', 'y': f'({s} - sqrt({s * s - 4 * pr})) / 2'})
    c = Q(1, R.randint(2, 40)); add('hard', [('x', 'real')], [f'sin(x) = {c}'], f'cos(x)^2 = {1 - c * c}', 'uses the assumption', 'sin^2 + cos^2 = 1', {'x': f'asin({c})'})
# ---- assumptions or sides that hold nowhere
def none():
    k = R.randint(9, 60); a = q(1, 40, 7); n = nonsq(); b = R.randint(2, 30); X = [('x', 'real')]; XY = X + [('y', 'real')]; N = [('n', 'nat')]; NM = N + [('m', 'nat')]; I = [('n', 'int')]; IM = I + [('m', 'int')]; e = f'10^-{k}'
    P = prime(100, 990); sq = 'x + sqrt({0}) = sqrt({0}) + x'; g3 = R.choice([3, 7, 11]); lg = lambda c: low(f'mp.log({c})', k); rt = lambda c: low(f'mp.sqrt({c})', k)
    F = [
     ('exp not positive', X, R.choice([f'exp(x) = -{a}', 'exp(x) <= 0', f'exp(x) = -{e}', f'exp(x) < -{e}']), 'exp is positive'),
     ('sine above 1', X, R.choice([f'sin(x) = 1 + {e}', f'cos(x) = -1 - {e}', f'abs(sin(x)) > 1 + {e}', f'sin(x) >= 1 + {e}', f'cos({b} * x) > 1 + {e}']), 'sine and cosine lie between -1 and 1'),
     ('below the tangent', X, R.choice([f'exp(x) = 1 + x - {e}', f'exp(x - {a}) < 1 + x - {a}', f'log(x) = x - 1 + {e}', 'log(x) > x - 1' if R.random() < .1 else f'log(x) - x >= {e} - 1', f'exp(x) + {e} <= 1 + x']), 'exp(t) >= 1 + t, and log(t) <= t - 1, for all t'),
     ('root is irrational', [('x', R.choice(['rat', 'rat', 'int', 'nat']))], f'x^2 = {n}', f'{n} is no square, so its root is irrational'),
     ('cube root is irrational', [('x', 'rat')], f'x^3 = {(m := R.choice([c for c in range(2, 200) if round(c**(1 / 3))**3 != c]))}', f'{m} is no cube'),
     ('transcendental', [('x', 'rat')], R.choice([f'exp(x) = {b}', f'log(x) = {a}', f'sin(x) = {Q(1, b)}', f'cos(x) = {Q(1, b)}', 'cos(x) = x', f'exp(x) = {b} * x^2' if b != 0 else '']), 'Lindemann-Weierstrass: exp, sin, cos of a nonzero rational and log of a rational other than 1 are transcendental; and 0, 1 are no solution'),
     ('just past the solution', X, R.choice([[f'exp(x) = {b}', f'x < {lg(b)}'], [f'exp(x) = {b}', f'x > {lg(b) + Q(1, 10**k)}'], [f'x^2 = {n}', 'x > 0', f'x < {rt(n)}'], [f'x^2 = {n}', f'x > {rt(n) + Q(1, 10**k)}'], [f'exp(x) >= {b}', f'x <= {lg(b)}'], [f'x^2 >= {n}', 'x > 0', f'x <= {rt(n)}']]), f'the bound is the solution cut off after {k} decimals, or one step more, and the solution is irrational'),
     ('negative discriminant', XY, R.choice([[f'x + y = {b}', f'x * y = {Q(b * b, 4)} + {e}'], [f'(x - y)^2 = -{e}'], [f'x^2 + y^2 <= 0', f'x > {e}'], [f'x^2 - {2 * a} * x + {a * a} + {e} = 0'], [f'x^2 + y^2 + {e} <= 2 * x * y'], [f'x > 0', f'x + 1/x < 2 - {e}'], [f'abs(x) + abs(y) < {e}', f'x > {e}']]), 'a square is not negative'),
     ('line misses the circle', XY, ['x^2 + y^2 = 1', f'x + y = {rt(2) + Q(1, 10**k)}'], 'x + y is at most sqrt(2) on the circle, and the number is that rounded up'),
     ('remainders', NM, R.choice([[f'n^2 = {3 * b} * m + 2'], [f'n^2 + m^2 = {4 * R.randint(20, 900) + 3}'], [f'{2 * b} * n + {2 * (b + 1)} * m = {2 * R.randint(9, 900) + 1}'], [f'n = {6 * b} * m + 1', 'n^2 = 9 * m^2 + 6 * m + 5' if False else f'n = {6 * b} * m + 2'], [f'n^2 = {g3} * m^2 - 1'], [f'n^2 = m^2 + {4 * b + 2}']]), 'squares leave the remainders 0, 1 modulo 3 and 4; modulo 7 and 11 no square leaves -1'),
     ('between whole numbers', [('n', R.choice(['int', 'nat']))], R.choice([[f'n > {b}', f'n < {b + 1}'], [f'n > 10^{k}', f'n < 10^{k} + 1'], [f'2 * n = {2 * b + 1}'], [f'n^2 = 10^{2 * (k // 2)} + {b}'], [f'n > {b} - {e}', f'n < {b}']]), 'no whole number, or no square, lies between two neighbours'),
     ('nothing but the trivial factor', NM, [f'n * m = {P}', 'n > 1', 'm > 1'], f'{P} is prime'),
     ('square coefficient', NM, [f'n^2 - {b * b} * m^2 = 1', 'n > 1'], f'(n - {b} m)(n + {b} m) = 1 leaves n = 1 only'),
     ('two values at once', X, R.choice([[f'exp(x) = {b}', f'exp(x) = {b} + {e}'], [f'x^2 = {n}', f'x^4 = {n * n} + {e}'], [f'exp(x) = {b}', f'exp(2 * x) = {b * b} + {e}'], [f'log(x) = {a}', f'log(x^2) = {2 * a} + {e}']]), 'the second follows from the first with another number'),
     ('pi is irrational', [('n', 'nat')], R.choice([['n > 0', 'sin(n) = 0'], ['n > 0', 'cos(n) = 1'], [f'n = {b} * pi'], [f'n > {b}', 'sin(n) = 0'], [f'n > {b}', 'abs(cos(n)) = 1']]), 'only multiples of pi do it, and pi is irrational'),
     ('almost whole', [('n', 'nat')], ['n = exp(pi * sqrt(163))'], '262537412640768743.99999999999925...'),
     ('hyperbola', X, R.choice([f'exp(x) + exp(-x) = 2 - {e}', f'exp(x) + exp(-x) < 2 - {e}', f'x^2 + 1/x^2 = 2 - {e}']), 't + 1/t is at least 2 for t > 0'),
     ('sign', NM, R.choice([['n + m < 0'], [f'n + {b} * m = -1'], [f'n * m = -{b}'], [f'n + m < {b}', f'n * m > {b * b}']]), 'numbers from 0 on')]
    f = F[none.i % len(F)]; none.i += 1; return f
none.i = 0; miss = 0
while sum(o['set'] == 'none' for o in out) < 330 and miss < 9000:
    fam, vs, asm, why = none(); asm = [asm] if isinstance(asm, str) else asm; vs = list(vs) + ([('w', ty())] if R.random() < .5 else []); u = R.choice([v for v, _ in vs]); w = [v for v, _ in vs if v != u]; miss += not add('none', vs, asm, con_true(u, R.choice(w) if w else None), fam, why)
for j in range(40):          # no assumption; one side is never defined
    e = f'10^-{R.randint(9, 60)}'; a = q(1, 40, 7); s = [f'sqrt(-(x^2) - {e})', f'sqrt(x - {a}) + sqrt({a} - {e} - x)', 'log(-abs(x))', 'log(sin(x) - 1)', 'log(x) + log(-x)', f'1 / (x - x) + {a}', f'sqrt(-exp(x)) + {a}', f'log(-(x - {a})^2)', f'log(2 * x - x^2 - 1)', f'sqrt(cos(x) - 1 - {e})'][j % 10]
    add('none', [('x', 'real')] + ([('w', 'real')] if j % 3 else []), [], f'{s} + x = x + ({s})', 'a side is never defined', 'a negative number under the root or logarithm, or a division by 0, for every x')
# ---- false claims under the same assumptions
i = 0
while sum(o['set'] == 'false' for o in out) < 340:
    mk = HARD[i % len(HARD)]; i += 1; vs, asm, p, why = pick(mk); vs, p = free(vs, p); u = vs[0][0]; a = q(1, 30, 5); b = R.randint(2, 9); e = f'10^-{R.randint(6, 40)}'; r0 = asm[0]
    con = [f'({u} + {a})^2 = {u}^2 + {2 * a} * {u} + {a * a} + {e}', f'({u} + {b})^2 = {u}^2 + {b * b}', f'sin({u})^2 + cos({u})^2 = 1 + {e}', f'exp({u}) * exp(-{u}) > 1', f'{u}^2 + {b} < {b}', f'({u} - {b}) * ({u} + {b}) = {u}^2 + {b * b}', None, f'{u} = {u} + {e}'][R.randint(0, 7)]
    if con and 'exp(' in con and mk in (h_large, h_log): continue
    if con is None:
        if ' = ' not in r0: continue
        con = r0.replace(' = ', ' /= ')
    add('false', vs, asm, con, mk.__name__[2:] + (', denies its assumption' if '/=' in con else ''), 'fails at the point', p)
# ---- sides that are always defined (never), and near misses that are not (can): (variables, assumptions, sort, term, points where it is undefined, why)
def sides():
    a = q(1, 30, 7); n = nonsq(); b = R.randint(2, 30); m2 = R.randint(2, 14)**2; X = [('x', 'real')]; XY = X + [('y', 'real')]; Z = lambda t: [('c', t)]; o = 2 * R.randint(1, 20) + 1; k = R.randint(3, 40); e = f'10^-{k}'
    odd = Q(2 * R.randint(1, 20) + 1, 2)
    N = [(Z('rat'), [], '/', f'c^2 - {n}', f'{n} is no square'), (Z('rat'), [], '/', f'c^3 - {R.choice([2, 3, 5, 6, 7, 9, 10, 12])}', 'no rational cube root'), (Z('int'), [], '/', f'{2 * b} * c + {o}', 'an odd number'), (Z('nat'), [], '/', f'c + {a}', 'positive'), (Z('nat'), [], '/', f'c^2 + {b} * c + 1', 'positive'), (Z('int'), [], '/', f'c - {odd}', 'not whole'),
      (X, [], '/', f'x^2 + {a}', 'positive'), (X, [], '/', f'exp(x) + {a}', 'positive'), (X, [], '/', f'{b} + sin(x)', 'at least 1'), (X, [], '/', f'cos(x) - {b}', 'negative'), (X, [], '/', f'abs(x) + {e}', 'positive'), (X, [], '/', f'x^2 - {2 * b} * x + {b * b + 1}', 'a square and 1'), (XY, [], '/', f'x^2 + x * y + y^2 + {a}', 'a positive form'), (X, [], '/', 'exp(x) + exp(-x)', 'positive'),
      (X, [], 'log', f'1 + x^2 + {a}', 'positive'), (X, [], 'log', f'exp(x) + {b}', 'positive'), (X, [], 'log', f'{b} + sin(x)', 'positive'), (X, [], 'sqrt', 'exp(x)', 'positive'), (X, [], 'sqrt', '1 - sin(x)', 'sine is at most 1'), (X, [], 'sqrt', '1 + cos(x)', 'cosine is at least -1'), (X, [], 'sqrt', f'abs(x) + {a}', 'positive'), (XY, [], 'sqrt', 'x^2 + y^2', 'squares'), (XY, [], 'sqrt', 'x^2 - 2 * x * y + y^2', 'the square of x - y'),
      (X, [f'x > {a}'], 'sqrt', f'x - {a}', 'assumed'), (X, [f'x > {a}'], 'log', f'x - {a}', 'assumed'), (X, ['x > 0'], '/', f'x + {a}', 'positive'), (XY, ['x > 0', 'y > 0'], '/', 'x + y', 'positive'), (XY, ['x > 0', 'y > 0'], 'log', 'x * y', 'positive'), (XY, ['x > y'], '/', 'x - y', 'assumed'), (X, ['x^2 < 1'], 'sqrt', '1 - x^2', 'assumed'), (X, ['abs(x) < 1'], '/', '1 - x^2', 'x^2 < 1'), (X, [f'x >= {b}'], 'log', f'x - {b - 1}', 'at least 1'), (X, ['x /= 1', 'x /= -1'], '/', 'x^2 - 1', 'its roots are left out'), (X, ['x > 1'], '/', 'log(x)', 'log(x) > 0 for x > 1'), (X, ['x > 0'], '/', 'exp(x) - 1', 'exp(x) > 1 for x > 0'), (X, ['x >= 0'], 'sqrt', 'x^3 + x', 'not negative')]
    C = [(Z('rat'), [], '/', f'c^2 - {m2}', [{'c': f'{math.isqrt(m2)}'}, {'c': f'-{math.isqrt(m2)}'}]), (Z('real'), [], '/', f'c^2 - {n}', [{'c': f'sqrt({n})'}]), (Z('real'), [], '/', f'c^3 - {b}', [{'c': f'root({b}, 3)'}]), (Z('int'), [], '/', f'2 * c + {2 * b}', [{'c': f'-{b}'}]), (Z('nat'), [], '/', f'c - {b}', [{'c': str(b)}]), (Z('rat'), [], '/', f'c - {odd}', [{'c': str(odd)}]),
      (X, [], '/', f'x^2 - {a}', [{'x': f'sqrt({a})'}]), (X, [], '/', f'exp(x) - {b}', [{'x': f'log({b})'}]), (X, [], '/', '1 + sin(x)', [{'x': '-pi / 2'}, {'x': '3 * pi / 2'}]), (X, [], '/', '1 - cos(x)', [{'x': '0'}]), (X, [], '/', f'abs(x) - {e}', [{'x': f'Q(1, 10**{k})'}, {'x': f'-Q(1, 10**{k})'}]), (X, [], '/', f'x^2 - {2 * b} * x + {b * b}', [{'x': str(b)}]), (XY, [], '/', 'x^2 + x * y + y^2', [{'x': '0', 'y': '0'}]), (X, [], '/', 'exp(x) - exp(-x)', [{'x': '0'}]),
      (X, [], 'log', f'x^2 - {a}', [{'x': '0'}]), (X, [], 'log', f'exp(x) - {b}', [{'x': '0'}]), (X, [], 'log', '1 + sin(x)', [{'x': '-pi / 2'}]), (X, [], 'sqrt', f'exp(x) - {e}', [{'x': f'-{3 * k}'}]), (X, [], 'sqrt', f'1 - {e} - sin(x)', [{'x': 'pi / 2'}]), (X, [], 'sqrt', f'x^2 - {e}', [{'x': '0'}]), (X, [], 'sqrt', f'abs(x) - {a}', [{'x': '0'}]), (XY, [], 'sqrt', 'x * y', [{'x': '1', 'y': '-1'}]), (XY, [], 'log', 'x^2 - 2 * x * y + y^2', [{'x': '1', 'y': '1'}]),
      (X, [f'x >= {a}'], 'log', f'x - {a}', [{'x': str(a)}]), (X, [f'x > {a}'], 'sqrt', f'x - {a} - {e}', [{'x': f'{a} + Q(1, 10**{k + 1})'}]), (X, ['x > 0'], '/', f'x - {a}', [{'x': str(a)}]), (XY, ['x > 0', 'y > 0'], '/', 'x - y', [{'x': '1', 'y': '1'}]), (XY, ['x > 0', 'y >= 0'], 'log', 'x * y', [{'x': '1', 'y': '0'}]), (XY, ['x >= y'], '/', 'x - y', [{'x': '2', 'y': '2'}]), (X, ['x^2 <= 1'], '/', '1 - x^2', [{'x': '1'}, {'x': '-1'}]), (X, ['x < 1'], 'sqrt', '1 - x^2', [{'x': '-2'}]), (X, [f'x >= {b}'], 'log', f'x - {b}', [{'x': str(b)}]), (X, ['x /= 1'], '/', 'x^2 - 1', [{'x': '-1'}]), (X, ['x > 0'], '/', 'log(x)', [{'x': '1'}]), (X, ['x >= 0'], '/', 'exp(x) - 1', [{'x': '0'}]), (X, ['x >= -1'], 'sqrt', 'x^3 + x', [{'x': '-1'}])]
    return N, C
def wrap(s, t, v, k):
    a = R.randint(2, 40)
    if s == '/': return [f'({t}) / ({t}) = 1', f'{v} / ({t}) + {a} = {a} + {v} / ({t})', f'{a} * (1 / ({t})) = {a} / ({t})'][k % 3]
    return [f'{s}({t}) + {v} = {v} + {s}({t})', f'{a} * {s}({t}) - {s}({t}) = {a - 1} * {s}({t})', f'({s}({t}) + {a}) - {a} = {s}({t})'][k % 3]
for r in range(9):
    N, C = sides()
    for j, (vs, asm, s, t, why) in enumerate(N):
        v = vs[0][0]; val = {'c': '3', 'x': '1/2' if any('1 - x^2' in x or 'x^2 <' in x or 'abs(x) <' in x for x in asm) else '1000', 'y': '7'}; add('never', vs, asm, wrap(s, t, v, r + j), f'{s} of {t}' if False else {'/': 'divisor', 'log': 'logarithm', 'sqrt': 'root'}[s] + (', assumptions' if asm else f', {vs[0][1]}'), why, {v: val[v] for v, _ in vs}) if r < 8 else None
    for j, (vs, asm, s, t, pts) in enumerate(C): add('can', vs, asm, wrap(s, t, vs[0][0], r + j), {'/': 'divisor', 'log': 'logarithm', 'sqrt': 'root'}[s] + (', assumptions' if asm else f', {vs[0][1]}'), 'undefined at the points', pts) if r < 8 else None
if __name__ == '__main__':
    open(os.path.join(H, 'claims.jsonl'), 'w', encoding='utf8', newline='\n').writelines(json.dumps(o, ensure_ascii=False) + '\n' for o in out); from collections import Counter
    print(len(out), dict(Counter(o['set'] for o in out)), 'with a twin', sum('twin' in o for o in out)); print(Counter(o['family'] for o in out if o['set'] in ('hard', 'none')))
