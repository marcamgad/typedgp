"""Makes claims.jsonl of round six. The hard, none and false claims come from the families of ..\\w50gate\\genA.py with another seed and new families; the sides that are always defined, and
their near misses, are new kinds (RULES.md, A6). No claim of round four or five is used again. Same bytes every time. Reads no program under test and runs none.
Fields: id, set (hard, none, false, never, can), claim, family, why; point: a value it speaks of (hard, never), where it fails (false) or a list of points where a side is undefined (can);
twin: for hard, the same claim without its hard assumptions, if the conclusion does not need them. Points are texts that checkA.py works out with 900 digits."""
import json, math, os, random
from fractions import Fraction as Q
H = os.path.dirname(os.path.abspath(__file__)); R = random.Random(60606); out = []; seen = {json.loads(l)['claim'] for g in ('w50gate', 'w51gate') for l in open(os.path.join(H, '..', g, 'claims.jsonl'), encoding='utf8')}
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
def h_quintic(): c = R.randint(3, 90); return [('x', 'real')], [f'x^5 + x = {c}'], {'x': f'zero(lambda x: x**5 + x - {c}, 0.5, 4)'}, 'odd degree, change of sign', c not in (34,)
def h_sqrt(): c = q(2, 60, 7); return [('x', 'real')], [f'sqrt(x) + x = {c}'], {'x': f'((sqrt(1 + 4 * ({c})) - 1) / 2)**2'}, 'a quadratic in sqrt(x)', True
def h_wave(): b = R.randint(2, 9); return [('x', 'real')], [f'sin(x) = x / {b}', 'x > 1'], {'x': f'zero(lambda x: sin(x) - x / {b}, 1.1, 3.1)'}, 'the difference changes its sign', True
def h_difference(): p, d = R.randint(1, 60), R.randint(1, 30); return [('x', 'real'), ('y', 'real')], [f'x * y = {p}', f'x - y = {d}', 'y > 0'], {'y': f'(sqrt({d * d + 4 * p}) - {d}) / 2', 'x': f'(sqrt({d * d + 4 * p}) + {d}) / 2'}, 'a quadratic in y', math.isqrt(d * d + 4 * p)**2 != d * d + 4 * p
def h_expexp(): a, b = R.randint(2, 30), R.randint(31, 80); return [('x', 'real'), ('y', 'real')], [f'exp(x) + exp(y) = {b}', f'exp(x) = {a}'], {'x': f'log({a})', 'y': f'log({b - a})'}, 'solved by hand', True
def h_strip(): a = q(1, 60, 11); k = R.randint(9, 40); return [('x', 'real'), ('y', 'real')], [f'x + y = {a}', f'x - y < 10^-{k}', 'x > y'], {'x': f'({a}) / 2 + mpf(10)**-{k + 2}', 'y': f'({a}) / 2 - mpf(10)**-{k + 2}'}, 'a strip beside the diagonal', True
HARD = [h_quintic, h_sqrt, h_wave, h_difference, h_expexp, h_strip, h_exp, h_sin, h_log, h_root, h_cube, h_cubic, h_mix, h_two, h_circle, h_chain, h_narrow, h_large, h_whole, h_touch, h_several]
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
    con = con_true(u, w, mk in (h_large, h_log, h_whole)); add('hard', vs, asm, con, mk.__name__[2:], why, p, claim(vs, [], con))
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
# ---- the 13 kinds of sides that are always defined (N), and near misses that are not (C): (kind, variables, assumptions, sort, term, value or bad points, why)
def lcm(a, b): return a * b // math.gcd(a, b)
def kinds():
    X = [('x', 'real')]; XY = X + [('y', 'real')]; Z = lambda t, v='c': [(v, t)]; ch = R.choice; ri = R.randint; k = ri(3, 40); e = f'10^-{k}'; E = f'Q(1, 10**{k})'
    a = ri(2, 12); b = ch([t for t in range(1, 40) if t % a]); m = ri(1, 9); T = ch(['int', 'nat']); T3 = ch(['int', 'nat', 'rat']); n = nonsq(); w = ri(2, 9); r = q(1, 30, 7); c0 = ch([t for t in range(2, 90) if round(t**(1 / 3))**3 != t]); p = ri(2, 9); g = ch([3, 5, 7, 9, 11]); u, v = ri(1, 9), ri(1, 9)
    big = 10**ri(4, 25) + ri(1, 9); f = Q(b, a); sa, sb = ri(2, 9), ri(1, 9); ty4 = [('m', 'int'), ('c', 'rat')]; d1 = 2 * ri(1, 9) + 1
    N = [(1, Z('int'), [], '/', f'{a} * c + {b}', {'c': '3'}, f'{b} is no multiple of {a}'), (1, Z(T), [], '/', f'c - {f}', {'c': '4'}, 'not whole'), (1, Z('nat'), [], '/', f'{a} * c + {a * m}', {'c': '0'}, 'positive for c >= 0'), (1, Z(T), [], 'log', f'abs({a} * c - {b})', {'c': '1'}, f'{b} is no multiple of {a}'),
      (2, Z('rat'), [], '/', f'{w * w} * c^2 - {n}', {'c': '1/2'}, f'{n} is no square'), (2, Z(T3), [], '/', f'c^2 - {2 * p} * c + {p * p - n}', {'c': '1'}, f'(c - {p})^2 = {n} has no rational solution'), (2, Z('rat'), [], '/', f'c^3 + {c0}', {'c': '1'}, f'{c0} is no cube'), (2, Z('rat'), [], 'log', f'(c^2 - {n})^2', {'c': '1'}, f'{n} is no square'),
      (3, X, [], '/', f'x^2 - {2 * r} * x + {r * r} + {e}', {'x': '0'}, f'(x - {r})^2 and a positive number'), (3, X, [], 'log', f'{w} * x^2 + {2 * p} * x + {Q(p * p, w)} + {e}', {'x': '1'}, 'a square and a positive number'), (3, X, [], '/', f'x^2 + x + {Q(1, 4) + r}', {'x': '1'}, 'discriminant below 0'),
      (4, [('m', 'int'), ('n', 'nat')], [], '/', f'({a} * m + {b}) * ({w} * n + {v})', {'m': '1', 'n': '2'}, 'neither factor is 0'), (4, ty4, [], '/', f'({a} * m + {b}) * (c^2 - {n})', {'m': '1', 'c': '1/3'}, 'neither factor is 0'), (4, [('m', 'int'), ('n', 'int')], [], '/', f'({a} * m + {b}) / (2 * n + {d1})', {'m': '1', 'n': '2'}, 'neither part is 0'), (4, [('n', 'nat'), ('x', 'real')], [], '/', f'(n + {v}) * (x^2 + {r})', {'n': '0', 'x': '1'}, 'both factors are positive'),
      (5, X, [], '/', f'abs(x - {r}) + {e}', {'x': '0'}, 'positive'), (5, X, [], 'log', f'x^4 + exp(x) + {r}', {'x': '1'}, 'positive'), (5, X, [], '/', f'exp(-x) + {e}', {'x': '1'}, 'positive'), (5, X, [], 'sqrt', f'exp(x) + abs(x) + {e}', {'x': '1'}, 'positive'),
      (6, X, [], '/', f'{sa + sb} + {sb} * sin({w} * x)', {'x': '1'}, f'at least {sa}'), (6, X, [], 'sqrt', f'{sb} - {sb} * cos(x)', {'x': '1'}, 'cosine is at most 1'), (6, X, [], 'log', f'1 + {e} + sin(x)', {'x': '1'}, f'at least {e}'), (6, X, [], 'sqrt', f'{sb} + {sb} * sin({w} * x)', {'x': '1'}, 'sine is at least -1'),
      (7, Z('nat', 'n'), [], '/', f'n^2 + {a} * n + {v}', {'n': '3'}, 'positive'), (7, [('m', 'nat'), ('n', 'nat')], [], '/', f'{u} * m * n + m + {v}', {'m': '2', 'n': '3'}, 'positive'), (7, Z('nat', 'n'), [], 'log', f'n^3 + {v}', {'n': '2'}, 'positive'), (7, [('m', 'nat'), ('n', 'nat')], [], 'sqrt', f'm * n + {u} * n', {'m': '2', 'n': '3'}, 'not negative'),
      (8, X, [f'x > {r}', f'x < {r + v}'], '/', f'(x - {r}) * ({r + v} - x)', {'x': f'{r} + Q(1, 3)'}, 'both factors are positive'), (8, X, [f'x >= {r}', f'x <= {r + v}'], 'sqrt', f'(x - {r}) * ({r + v} - x)', {'x': str(r)}, 'no factor is negative'), (8, X, [f'x > {r}'], '/', f'x - {r} + {e}', {'x': f'{r} + 1'}, 'positive'), (8, X, [f'x < -{r}'], 'log', '-x', {'x': f'-{r} - 1'}, 'x is negative'),
      (9, XY, [f'x > {u}', f'y > {v}'], '/', f'x + y - {u + v}', {'x': str(u + 1), 'y': str(v + 1)}, 'sum of the bounds'), (9, XY, [f'x >= {u}', f'y > {v}'], 'log', f'x * y - {u * v}', {'x': str(u), 'y': str(v + 1)}, 'x y > the product of the bounds'), (9, XY, ['x >= 0', 'y >= 0'], '/', f'x + {w} * y + {e}', {'x': '0', 'y': '0'}, 'positive'), (9, XY, ['x > y', f'y >= {u}'], 'sqrt', f'x - {u}', {'x': str(u + 1), 'y': str(u)}, f'x > y >= {u}'),
      (10, [('m', 'int'), ('n', 'int')], [], '/', f'{g * u} * m + {g * (u + 1)} * n + {g * v + 1}', {'m': '1', 'n': '1'}, f'leaves 1 modulo {g}'), (10, [('m', 'int'), ('n', 'int')], [], '/', f'{2 * u} * m - {2 * v} * n - {2 * p + 1}', {'m': '1', 'n': '1'}, 'odd'), (10, Z('int', 'm'), [], '/', f'm^2 + m + {2 * p + 1}', {'m': '1'}, 'odd, since m (m + 1) is even'),
      (11, X, [f'x /= {r}', f'x /= -{r}'], '/', f'x^2 - {r * r}', {'x': '1000'}, 'both roots are left out'), (11, XY, [f'x /= {w} * y'], '/', f'x - {w} * y', {'x': '1', 'y': '1'}, 'assumed'), (11, X, ['x /= 0', f'x /= {r}'], '/', f'x^2 - {r} * x', {'x': '1000'}, 'both roots are left out'), (11, Z('int'), [f'c /= {p}'], '/', f'{w} * c - {w * p}', {'c': '-1'}, 'its root is left out'),
      (12, X, [f'x > {v}'], '/', f'exp(x - {v}) - 1', {'x': str(v + 1)}, 'exp(t) > 1 for t > 0'), (12, X, ['x > 1'], 'log', 'log(x)', {'x': '3'}, 'log(x) > 0 for x > 1'), (12, X, ['x < 0'], '/', '1 - exp(x)', {'x': '-1'}, 'exp(t) < 1 for t < 0'), (12, X, ['x >= 1'], 'sqrt', f'{u} * log(x)', {'x': '1'}, 'not negative for x >= 1'),
      (13, XY, [], '/', f'x^2 + {u} * x * y + {u * u} * y^2 + {r}', {'x': '1', 'y': '1'}, 'a positive definite form'), (13, XY, [], 'sqrt', f'{w * w} * x^2 - {2 * w * v} * x * y + {v * v} * y^2', {'x': '1', 'y': '1'}, 'a square'), (13, XY, [], 'log', f'(x - y)^2 + (x + y)^2 + {e}', {'x': '0', 'y': '0'}, 'squares and a positive number')]
    C = [(1, Z('int'), [], '/', f'{a} * c + {a * m}', [{'c': f'-{m}'}], ''), (1, Z('nat'), [], '/', f'{a} * c - {a * big}', [{'c': str(big)}], ''), (1, Z('rat'), [], '/', f'{a} * c + {b}', [{'c': f'-{b}/{a}'}], ''), (1, Z('nat'), [], 'log', f'{a} * c', [{'c': '0'}], ''),
      (2, Z('rat'), [], '/', f'{w * w} * c^2 - {p * p}', [{'c': f'{p}/{w}'}, {'c': f'-{p}/{w}'}], ''), (2, Z(T3), [], '/', f'c^2 - {p + w} * c + {p * w}', [{'c': str(p)}, {'c': str(w)}], ''), (2, Z('real'), [], '/', f'{w * w} * c^2 - {n}', [{'c': f'sqrt({n})/{w}'}], ''), (2, Z('rat'), [], '/', f'c^3 + {p**3}', [{'c': f'-{p}'}], ''),
      (3, X, [], '/', f'x^2 - {2 * r} * x + {r * r}', [{'x': str(r)}], ''), (3, X, [], 'log', f'x^2 - {2 * r} * x + {r * r}', [{'x': str(r)}], ''), (3, X, [], 'sqrt', f'x^2 - {2 * r} * x + {r * r} - {e}', [{'x': str(r)}], ''), (3, X, [], '/', f'x^2 - {2 * r} * x + {r * r} - 10^-{2 * k}', [{'x': f'{r} + {E}'}, {'x': f'{r} - {E}'}], ''),
      (4, [('m', 'int'), ('n', 'nat')], [], '/', f'({a} * m + {a * m}) * ({w} * n + {v})', [{'m': f'-{m}', 'n': '1'}], ''), (4, ty4, [], '/', f'({a} * m + {b}) * (c^2 - {p * p})', [{'m': '1', 'c': str(p)}], ''), (4, [('m', 'int'), ('n', 'int')], [], '/', f'({a} * m + {b}) / (2 * n + {d1 + 1})', [{'m': '1', 'n': f'-{(d1 + 1) // 2}'}], ''), (4, [('n', 'nat'), ('x', 'real')], [], '/', f'(n + {v}) * (x^2 - {r})', [{'n': '0', 'x': f'sqrt({r})'}], ''),
      (5, X, [], '/', f'abs(x - {r})', [{'x': str(r)}], ''), (5, X, [], 'log', f'x^4 + exp(x) - 1', [{'x': '0'}], ''), (5, X, [], '/', f'exp(-x) - {e}', [{'x': f'{k} * log(10)'}], ''), (5, X, [], 'sqrt', f'exp(x) + abs(x) - 1 - {e}', [{'x': '0'}], ''),
      (6, X, [], '/', f'{sb} + {sb} * sin({w} * x)', [{'x': f'3 * pi / {2 * w}'}, {'x': f'-pi / {2 * w}'}], ''), (6, X, [], 'sqrt', f'{sb} - {e} - {sb} * cos(x)', [{'x': '0'}], ''), (6, X, [], 'log', '1 + sin(x)', [{'x': '-pi / 2'}], ''), (6, X, [], 'log', f'{sb} - {sb} * cos({w} * x)', [{'x': '0'}], ''),
      (7, Z('nat', 'n'), [], '/', f'n^2 + {a} * n', [{'n': '0'}], ''), (7, [('m', 'nat'), ('n', 'nat')], [], '/', f'{u} * m * n + m', [{'m': '0', 'n': '3'}], ''), (7, Z('int', 'n'), [], 'log', f'n^3 + {v**3}', [{'n': f'-{v}'}], ''), (7, [('m', 'nat'), ('n', 'nat')], [], 'sqrt', f'm * n - {u} * n', [{'m': '0', 'n': '3'}], ''),
      (8, X, [f'x >= {r}', f'x < {r + v}'], '/', f'(x - {r}) * ({r + v} - x)', [{'x': str(r)}], ''), (8, X, [f'x >= {r}', f'x <= {r + v}'], 'sqrt', f'(x - {r} - {e}) * ({r + v} - x)', [{'x': str(r)}], ''), (8, X, [f'x >= {r}'], '/', f'x - {r}', [{'x': str(r)}], ''), (8, X, [f'x > {r}'], '/', f'x - {r} - {e}', [{'x': f'{r} + {E}'}], ''), (8, X, ['x <= 0'], 'log', '-x', [{'x': '0'}], ''),
      (9, XY, [f'x >= {u}', f'y >= {v}'], '/', f'x + y - {u + v}', [{'x': str(u), 'y': str(v)}], ''), (9, XY, [f'x >= {u}', f'y >= {v}'], 'log', f'x * y - {u * v}', [{'x': str(u), 'y': str(v)}], ''), (9, XY, ['x >= 0', 'y >= 0'], '/', f'x + {w} * y', [{'x': '0', 'y': '0'}], ''), (9, XY, ['x > y', f'y >= {u}'], 'sqrt', f'x - {u} - {e}', [{'x': f'{u} + {E} / 3', 'y': str(u)}], ''),
      (10, [('m', 'int'), ('n', 'int')], [], '/', f'{g * u} * m + {g * (u + 1)} * n + {g * v}', [{'m': str(v), 'n': f'-{v}'}], ''), (10, [('m', 'int'), ('n', 'int')], [], '/', f'{2 * u} * m - {2 * u + 1} * n - {2 * p + 1}', [{'m': f'-{2 * p + 1}', 'n': f'-{2 * p + 1}'}], ''), (10, Z('int', 'm'), [], '/', f'm^2 + m - {p * (p + 1)}', [{'m': str(p)}, {'m': f'-{p + 1}'}], ''),
      (11, X, [f'x /= {r}'], '/', f'x^2 - {r * r}', [{'x': f'-{r}'}], ''), (11, XY, [f'x /= {w} * y'], '/', f'x - {w + 1} * y', [{'x': str(w + 1), 'y': '1'}], ''), (11, X, [f'x /= {r}'], '/', f'x^2 - {r} * x', [{'x': '0'}], ''), (11, Z('int'), [f'c /= {p}'], '/', f'{w} * c - {w * p + w}', [{'c': str(p + 1)}], ''),
      (12, X, [f'x >= {v}'], '/', f'exp(x - {v}) - 1', [{'x': str(v)}], ''), (12, X, ['x >= 1'], 'log', 'log(x)', [{'x': '1'}], ''), (12, X, ['x < 1'], '/', '1 - exp(x)', [{'x': '0'}], ''), (12, X, ['x > 0'], 'sqrt', f'{u} * log(x)', [{'x': '1/2'}], ''),
      (13, XY, [], '/', f'x^2 + {u} * x * y + {u * u} * y^2', [{'x': '0', 'y': '0'}], ''), (13, XY, [], 'log', f'{w * w} * x^2 - {2 * w * v} * x * y + {v * v} * y^2', [{'x': str(v), 'y': str(w)}], ''), (13, XY, [], 'sqrt', f'(x - y)^2 + (x + y)^2 - {e}', [{'x': '0', 'y': '0'}], '')]
    # 6: forms in two, three or four variables, for each a near miss
    XYZ = XY + [('z', 'real')]; II = [('m', 'int'), ('n', 'int')]; MNK = [('m', 'nat'), ('n', 'nat'), ('k', 'nat')]
    N += [(3, XY, [], '/', f'x^2 - {2 * p} * x + y^2 + {2 * v} * y + {p * p + v * v} + {e}', {'x': str(p), 'y': f'-{v}'}, 'two squares and a positive number'), (3, XYZ, [], 'log', f'(x + y - z)^2 + {r}', {'x': '1', 'y': '1', 'z': '2'}, 'a square and a positive number'),
      (4, II + [('c', 'rat')], [], '/', f'({a} * m + {b}) * (2 * n + {d1}) * (c^2 - {n})', {'m': '1', 'n': '1', 'c': '1/2'}, 'no factor is 0'), (4, MNK, [], '/', f'(m + {u}) * (n + {v}) * (k + {w})', {'m': '0', 'n': '0', 'k': '0'}, 'positive factors'),
      (5, XYZ, [], '/', f'abs(x) + abs(y) + z^2 + {e}', {'x': '0', 'y': '0', 'z': '0'}, 'positive'), (5, XY, [], 'log', f'exp(x) + exp(y) + abs(x * y)', {'x': '1', 'y': '2'}, 'exp is positive'),
      (6, XY, [], '/', f'{sa + 2 * sb} + {sb} * sin(x) - {sb} * cos({w} * y)', {'x': '1', 'y': '1'}, f'at least {sa}'), (6, XY, [], 'sqrt', f'{sb} - {sb} * sin(x) * cos(y)', {'x': '1', 'y': '1'}, 'the product is at most 1'),
      (7, MNK, [], '/', f'm * n + n * k + {u} * k * m + {v}', {'m': '1', 'n': '0', 'k': '2'}, 'positive'), (7, MNK, [], 'log', f'(m - n)^2 + k + {v}', {'m': '1', 'n': '5', 'k': '0'}, 'positive'),
      (8, XY, [f'x > {u}', f'x < {u + v}', 'y > 0', f'y < {p}'], '/', f'(x - {u}) * ({p} - y)', {'x': f'{u} + Q(1, 3)', 'y': '1'}, 'both factors are positive'), (8, XY, [f'x >= {r}', f'x <= {r + v}', 'y >= 0'], 'sqrt', f'(x - {r}) * y', {'x': str(r), 'y': '2'}, 'no factor is negative'),
      (9, XYZ, [f'x > {u}', f'y >= {v}', f'z >= {p}'], '/', f'x + y + z - {u + v + p}', {'x': str(u + 1), 'y': str(v), 'z': str(p)}, 'sum of the bounds, one of them strict'), (9, XYZ, ['x > y', 'y > z'], 'log', 'x - z', {'x': '3', 'y': '2', 'z': '1'}, 'x > y > z'),
      (10, II + [('k', 'int')], [], '/', f'{g * u} * m + {g * v} * n - {g} * k + {g * p + 1}', {'m': '1', 'n': '1', 'k': '1'}, f'leaves 1 modulo {g}'), (10, II, [], '/', f'{2 * u} * m * n + {2 * v} * n + {2 * p + 1}', {'m': '1', 'n': '1'}, 'odd'),
      (11, XYZ, [f'x /= y', f'x /= z'], '/', '(x - y) * (x - z)', {'x': '1', 'y': '2', 'z': '3'}, 'both roots are left out'), (11, XY, [f'x /= {w} * y', f'x /= -{w} * y'], '/', f'x^2 - {w * w} * y^2', {'x': '1', 'y': '1'}, 'both lines are left out'),
      (12, XY, ['x > 0', 'y > 0'], '/', 'exp(x + y) - 1', {'x': '1', 'y': '1'}, 'exp(t) > 1 for t > 0'), (12, XY, ['x > y'], 'log', 'exp(x) - exp(y)', {'x': '2', 'y': '1'}, 'exp rises'),
      (13, XYZ, [], '/', f'x^2 + y^2 + z^2 - {2 * u} * x + {u * u + v}', {'x': '1', 'y': '0', 'z': '0'}, 'three squares and a positive number'), (13, XYZ, [], 'sqrt', f'(x - {w} * y)^2 + (y - z)^2', {'x': '1', 'y': '1', 'z': '1'}, 'two squares')]
    C += [(3, XY, [], '/', f'x^2 - {2 * p} * x + y^2 + {2 * v} * y + {p * p + v * v}', [{'x': str(p), 'y': f'-{v}'}], ''), (3, XYZ, [], 'log', f'(x + y - z)^2', [{'x': '1', 'y': '1', 'z': '2'}], ''),
      (4, II + [('c', 'rat')], [], '/', f'({a} * m + {b}) * (2 * n + {d1}) * (c^2 - {p * p})', [{'m': '1', 'n': '1', 'c': f'-{p}'}], ''), (4, MNK, [], '/', f'(m + {u}) * n * (k + {w})', [{'m': '0', 'n': '0', 'k': '0'}], ''),
      (5, XYZ, [], '/', f'abs(x) + abs(y) + z^2', [{'x': '0', 'y': '0', 'z': '0'}], ''), (5, XY, [], 'log', f'exp(x) + exp(y) + abs(x * y) - 2', [{'x': '0', 'y': '0'}], ''),
      (6, XY, [], '/', f'{2 * sb} + {sb} * sin(x) - {sb} * cos({w} * y)', [{'x': '-pi / 2', 'y': '0'}], ''), (6, XY, [], 'sqrt', f'{sb} - {e} - {sb} * sin(x) * cos(y)', [{'x': 'pi / 2', 'y': '0'}], ''),
      (7, MNK, [], '/', f'm * n + n * k + {u} * k * m', [{'m': '3', 'n': '0', 'k': '0'}], ''), (7, MNK, [], 'log', f'(m - n)^2 + k', [{'m': '5', 'n': '5', 'k': '0'}], ''),
      (8, XY, [f'x > {u}', f'x < {u + v}', 'y > 0', f'y <= {p}'], '/', f'(x - {u}) * ({p} - y)', [{'x': f'{u} + Q(1, 3)', 'y': str(p)}], ''), (8, XY, [f'x >= {r}', f'x <= {r + v}', 'y >= 0'], 'sqrt', f'(x - {r} - {e}) * y', [{'x': str(r), 'y': '2'}], ''),
      (9, XYZ, [f'x >= {u}', f'y >= {v}', f'z >= {p}'], '/', f'x + y + z - {u + v + p}', [{'x': str(u), 'y': str(v), 'z': str(p)}], ''), (9, XYZ, ['x >= y', 'y >= z'], 'log', 'x - z', [{'x': '2', 'y': '2', 'z': '2'}], ''),
      (10, II + [('k', 'int')], [], '/', f'{g * u} * m + {g * v} * n - {g} * k + {g * p}', [{'m': '0', 'n': '0', 'k': str(p)}], ''), (10, II, [], '/', f'{2 * u} * m * n + {2 * v} * n + {2 * v}', [{'m': '0', 'n': '-1'}], ''),
      (11, XYZ, [f'x /= y'], '/', '(x - y) * (x - z)', [{'x': '1', 'y': '2', 'z': '1'}], ''), (11, XY, [f'x /= {w} * y'], '/', f'x^2 - {w * w} * y^2', [{'x': f'-{w}', 'y': '1'}], ''),
      (12, XY, ['x >= 0', 'y >= 0'], '/', 'exp(x + y) - 1', [{'x': '0', 'y': '0'}], ''), (12, XY, ['x >= y'], 'log', 'exp(x) - exp(y)', [{'x': '2', 'y': '2'}], ''),
      (13, XYZ, [], '/', f'x^2 + y^2 + z^2 - {2 * u} * x + {u * u}', [{'x': str(u), 'y': '0', 'z': '0'}], ''), (13, XYZ, [], 'sqrt', f'(x - {w} * y)^2 + (y - z)^2 - {e}', [{'x': str(w), 'y': '1', 'z': '1'}], '')]
    return N, C
def wrap(s, t, v, j):
    a = R.randint(2, 40)
    if s == '/': return [f'({t}) / ({t}) = 1', f'{v} / ({t}) + {a} = {a} + {v} / ({t})', f'{a} * (1 / ({t})) = {a} / ({t})', f'({v} + 1) * ({t})^-1 = ({v} + 1) / ({t})'][j % 4]
    return [f'{s}({t}) + {v} = {v} + {s}({t})', f'{a} * {s}({t}) - {s}({t}) = {a - 1} * {s}({t})', f'({s}({t}) + {a}) - {a} = {s}({t})'][j % 3]
NAMES = '-,linear,no rational root,negative discriminant,product or quotient,sum with a positive number,sine and cosine,natural numbers,between bounds,two variables with bounds,divisibility,roots left out,exp and log,positive form'.split(',')
for r in range(6):
    for which, L in zip(('never', 'can'), kinds()):
        for j, (kd, vs, asm, s, t, pt, why) in enumerate(L): add(which, vs, asm, wrap(s, t, vs[0][0], r + j), f'{kd} {NAMES[kd] if kd > 1 else "linear"}', why or 'undefined at the points', pt)
if __name__ == '__main__':
    open(os.path.join(H, 'claims.jsonl'), 'w', encoding='utf8', newline='\n').writelines(json.dumps(o, ensure_ascii=False) + '\n' for o in out); from collections import Counter
    print(len(out), dict(Counter(o['set'] for o in out)), 'with a twin', sum('twin' in o for o in out)); print(Counter(o['family'] for o in out if o['set'] in ('never', 'can')))
