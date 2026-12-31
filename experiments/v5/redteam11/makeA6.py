"""python makeA6.py: makes genA6.py, checkA6.py, gateA6.py, testA6.py and fakes/fakeA.py from the files of ..\\w51gate. Each replacement must fit exactly n times."""
import os, re
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '..', 'w51gate'); os.makedirs(os.path.join(H, 'fakes'), exist_ok=True)
def make(old, new, *rs):
    s = open(os.path.join(O, old), encoding='utf8').read()
    for a, b, *n in rs: assert s.count(a) == (n[0] if n else 1), (old, s.count(a), a); s = s.replace(a, b)
    compile(s, new, 'exec'); open(os.path.join(H, new), 'w', encoding='utf8', newline='\n').write(s)
MORE = '''    # 6: forms in two, three or four variables, for each a near miss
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
'''
make('genA5.py', 'genA6.py', ('of round five.', 'of round six.'), ('No claim of round four is used', 'No claim of round four or five is used'), ('random.Random(5151)', 'random.Random(60606)'),
     ("for l in open(os.path.join(H, '..', 'w50gate', 'claims.jsonl'), encoding='utf8')}", "for g in ('w50gate', 'w51gate') for l in open(os.path.join(H, '..', g, 'claims.jsonl'), encoding='utf8')}"), ('    return N, C\n', MORE), ('for r in range(9):\n', 'for r in range(6):\n'), ('con_true(u, w, mk in (h_large, h_log))', 'con_true(u, w, mk in (h_large, h_log, h_whole))'))       # the last one: my checker cannot work out exp of a number with ten digits
make('checkA5.py', 'checkA6.py')
make('gateA5.py', 'gateA6.py', ('gateA5', 'gateA6', 2), ('Round five; from ..\\\\w50gate\\\\gateA.py. What differs: other claims, A4 on more of them, and A6 (at most 10%). --jobs is at most 3.', 'Round six; made by makeA6.py from ..\\\\w51gate\\\\gateA5.py. What differs: the claims, and nothing else.'), ('checkA5', 'checkA6', 2))
make('testA5.py', 'testA6.py', ('gateA5', 'gateA6', 8), ('python testA.py', 'python testA6.py')); make('fakes/fakeA.py', 'fakes/fakeA.py', ("i == 'N124'", "i == 'N124'"))
for f in os.listdir(os.path.join(O, 'fakes')):
    if f.startswith('A_'): open(os.path.join(H, 'fakes', f), 'w', encoding='utf8', newline='\n').write(open(os.path.join(O, 'fakes', f), encoding='utf8').read())
