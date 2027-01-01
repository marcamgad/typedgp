"""The failures of the second attack (redteam13), files beside them, and random printed tables. python attack2.py TYPEDGP.exe
want: rows; REFUSE; or (rows, words the notes must hold)."""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp(); NO = 'REFUSE'; R = [[1,2,3.5],[4,5,6]]; T = '1 2 3.5\n4 5 6\n'
C = [
 # rule 1: names must match
 ('no name matches', 'y,x_1,x_2\n1,2,3\n', '--vars x1,x2', NO), ('all other names', 'M,V,E\n1,2,3\n', '--vars p,q', NO), ('names match', 'E,v,m\n3,2,1\n', '--vars m,v', ([[1,2,3]], 'First row')),
 # rule 2: comments
 ('A1', '# y [m]  x [s]  z [J]\n' + T, '--vars x,z', NO), ('A2', '# y x z\n# m s J\n' + T, '--vars x,z', NO), ('A2b', '# y x z\n# m s J\n' + T, '', NO), ('A3', '#Fields: y x z\n' + T, '--vars x,z', NO), ('A4', '# col 1 = y\n# col 2 = x\n# col 3 = z\n' + T, '--vars x,z', NO),
 ('A5', '# Y X Z\n' + T, '--vars x,z', NO), ('A6', '1 2 3.5\n# y x z\n4 5 6\n', '--vars x,z', NO), ('A7', '# 1:y 2:x 3:z\n' + T, '--vars x,z', NO), ('A8', '# y | x | z\n' + T, '--vars x,z', NO), ('A9', '# y/m x/s\n' + T, '--vars x,z', NO), ('A10', '# y, x, z (in SI)\n' + T, '--vars x,z', NO),
 ('unit in the name', '# y_m x_s z_J\n' + T, '--vars x,z', NO), ('names with a line below', '# x_1 x_2 y\n' + T, '--vars x_1,x_2', R), ('A11', '# second column: x\n' + T, '--vars x,z', NO), ('A12', '# target y, then x and z\n' + T, '--vars x,z', NO), ('A13', '1 2 3.5 # y x z\n4 5 6\n', '--vars x,z', NO), ('two lists', '# x z E\n# z x E\n' + T, '--vars x,z', NO),
 ('right list', '# made in May\n# x z E\n# m s J\n' + T, '--vars x,z', (R, 'made in May')), ('right list, units', '# x [m], z [s], E (J)\n' + T, '--vars x,z', R), ('list after a colon', '# Energy E = x z. Columns: x z E\n' + T, '--vars x,z', R), ('numbered', '# 1:x 2:z 3:E\n' + T, '--vars x,z', R), ('one name is another word there', '# time, prey, predators (made up)\n' + T, '--vars t,prey', R), ('and at another place', '# time, predators, prey\n' + T, '--vars t,prey', NO), ('an article', '# Taken from a book in May\n' + T, '--vars a,b', R), ('no names', '# measured on Monday\n' + T, '--vars p,q', (R, 'measured on Monday')),
 # rule 3: places
 ('C1', '   x  y [m]\n0  1.5    2.5\n1  3.5    4.5\n', '', NO), ('C2', '   flow rate    y\n0        1.5  2.5\n1        3.5  4.5\n', '', NO), ('unit alone', 'x y [m]\n1 1.5 2.5\n', '', NO), ('R row names', 'flow rate y\n1 1.5 2.5\n2 3.5 4.5\n', '', NO), ('R row names, said', 'flow rate y\n1 1.5 2.5\n2 3.5 4.5\n', '--skip 1 --names no,flow,y --vars flow --target-column y', [[1.5,2.5],[3.5,4.5]]),
 ('D1', '1.0  5.5\n2.0  6.5\n     7.5  0.3\n4.0  8.5\n', '--vars p', NO), ('D2', '12.1  13.2\n      14.2  15.3\n', '--vars p', NO), ('D3', '1  2  3\n   5  6  7\n8  9  1\n', '', NO), ('D4', '     a     y\n0  1.5\n1        2.5\n', '', NO), ('gap at the end', '1  2  3\n4  5     6\n', '', NO), ('two gaps', '1  2  3   \n4  5     6\n7     8  9\n', '', NO), ('gap with a header', 'a   b   c\n1   2   3   \n4   5       6\n', '', NO),
 ('right', '   1  2.50   3\n  10 12.50  33\n', '', NO), ('right, said', '   1  2.50   3\n  10 12.50  33\n', '--separator blanks --names a,b,c', [[1,2.5,3],[10,12.5,33]]), ('left', '1    2.50  3\n10   12.5  33\n', '', NO), ('left, said', '1    2.50  3\n10   12.5  33\n', '--separator blanks --names a,b,c', [[1,2.5,3],[10,12.5,33]]), ('one blank', '1 2.55 3\n10 2 33\n', '', [[1,2.55,3],[10,2,33]]), ('short names', 'a b y\n1.00    2.55     3.5\n10.0    2.00    33.5\n', '', NO), ('short names, said', 'a b y\n1.00    2.55     3.5\n10.0    2.00    33.5\n', '--skip 1 --separator blanks --names a,b,c', [[1,2.55,3.5],[10,2,33.5]]), ('no index', '   a    y\n 1.5  2.5\n10.5 22.5\n', '', NO), ('no index, said', '   a    y\n 1.5  2.5\n10.5 22.5\n', '--skip 1 --separator blanks --names a,y', [[1.5,2.5],[10.5,22.5]]),
 ('tab before a row', 'a b y\n\t1\t2\t3\n', '', NO), ('tabs in rows', 'a b y\n1\t2\t3\n', '', NO), ('tabs in rows, said', 'a b y\n1\t2\t3\n', '--skip 1 --separator blanks --names a,b,c', [[1,2,3]]), ('sign as a name', '% a b\n1 2 3\n', '', NO), ('equals', 'E = m\n1 2 3\n', '', NO),
 # rule 4: the first row
 ('B1', 'a;b;y\n1;2;3\n0,51;0,62;0,73\n0,84;0,95;0,16\n', '', NO), ('B2', 'x,x,y\n0,1,0\n0.51,0.62,0.73\n', '', NO), ('B3', 'a,b,y\n0,1,2\n0.5,0.6,0.7\n', '--vars b,a', NO), ('B4', 'n,a,b,y\n,1,2,3\nq,0.5,0.6,0.7\n', '--vars a,b --target-column y', NO), ('a first row of whole numbers', 'a,b,y\n1,2,3\n4,5,6.5\n', '', ([[1,2,3],[4,5,6.5]], 'a = 1.0, b = 2.0; target = 3.0')), ('codes', 'temp,flow,y\n00010,00060,00065\n0.51,0.62,0.73\n', '', NO), ('codes, no header', '010,060\n0.51,0.62\n', '--vars x', NO), ('from nothing', 't,h\n0,0\n0.1,0.05\n', '', [[0,0],[.1,.05]]), ('first row, no header', '7,8,9\n', '', ([[7,8,9]], 'x = 7.0, y = 8.0; target = 9.0')),
 # E: all columns are evidence
 ('E1', 'a,b,note\n12.500,2,"1.234,50 EUR"\n', '--vars a --target-column b', NO), ('E2', 'a;y;b\n1,234;5,5;1,234,567\n', '--vars a --target-column y', NO), ('E3', 'a,b,note\n1.250,2,"EUR 1.234.567"\n', '--vars a --target-column b', NO), ('E4', 'a,b,note\n1.250,2,"Smith, J."\n', '--vars a --target-column b', [[1.25,2]]),
]
def run(p, text, opts):
    open(p, 'wb').write(text.encode()); r = subprocess.run([exe, '--data', p, '--dump-data'] + opts.split(), capture_output=True, timeout=60)
    out, err = (x.decode('utf-8', 'replace').replace('\r', '') for x in (r.stdout, r.stderr))
    return ([[float(x) for x in l.split()] for l in out.splitlines() if l and l[0] != '#'], err) if r.returncode == 0 else (NO, out)
bad = 0
for name, text, opts, want in C:
    got, said = run(os.path.join(d, 'm.dat'), text, opts); rows, words = want if isinstance(want, tuple) else (want, '')
    if got != rows or words not in said: bad += 1; print('FAIL', name, repr(text)[:60], opts, '->', str(got)[:60], '|', said.strip().replace('\n', ' / ')[:170])
print(f'{len(C) - bad} of {len(C)}')
# Printed tables: fixed places, gaps anywhere, row numbers with or without a name, blanks in names. The truth is known, so a table is right, refused, or WRONG.
def table(i):
    g = random.Random(i); k = g.randint(2, 4); n = g.randint(2, 7); num = lambda: g.choice([f'{g.uniform(-99, 99):.{g.randint(1, 4)}f}', str(g.randint(1, 999)), f'{g.random():.3f}'])
    rows = [[num() for _ in range(k)] for _ in range(n)]; names = g.sample(['x', 'y', 'mass', 'flow rate', 'v [m]', 'E', 'T0'], k); gaps = g.random() < .5; index = g.random() < .4; head = g.random() < .6
    if gaps: rows = [[c if g.random() > .25 else '' for c in r] for r in rows]
    rows = [r for r in rows if any(r) or index]  # a blank line is no row
    if not head:  # a column that is empty throughout leaves no trace
        keep = [c for c in range(k) if any(r[c] for r in rows)]; rows = [[r[c] for c in keep] for r in rows]; names = [names[c] for c in keep]; k = len(keep)
    grid = [([str(j)] if index else []) + r for j, r in enumerate(rows, g.randint(0, 1))]; top = ([''] if index else []) + names
    lines = ([top] if head else []) + grid; w = [max(len(r[c]) for r in lines) + g.randint(0, 2) for c in range(len(top))]; left = g.random() < .5; sep = ' ' * g.randint(1, 3)
    out = [sep.join(c.ljust(m) if left else c.rjust(m) for c, m in zip(r, w)) for r in lines]
    if g.random() < .5: out = [l.rstrip() for l in out]
    size = max(2, g.choice([len(top), k, k - 1]))
    opts = '' if head else '--vars ' + ','.join('pqrst'[:size - 1])
    full = [[float(c) for c in r] for r in (rows if head else grid) if '' not in r] if all('' not in r for r in rows) else NO
    return '\n'.join(out) + '\n', opts, full, index
def one(i):
    text, opts, full, index = table(i); got, said = run(os.path.join(d, f'r{i}.dat'), text, opts)
    if got == NO: return 'refused, complete' if full != NO else 'refused, with gaps'
    return 'right' if got == full else 'WRONG'
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, range(2000)))
print({w: res.count(w) for w in sorted(set(res))}); wrong = [i for i, w in enumerate(res) if w == 'WRONG']
for i in wrong[:3]: text, opts, full, _ = table(i); print('--- WRONG', i, opts); print(text, '->', run(os.path.join(d, 'm.dat'), text, opts)[0], 'true:', full)
sys.exit(bool(bad or wrong))
