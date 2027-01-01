"""The failures of the third attack (redteam14), files beside them, and random tables in many styles, read without and with the options that say what they are. python attack3.py TYPEDGP.exe"""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp(); NO = 'REFUSE'
C = [
 ('1', '3,7\t\n\t4,2\n', ['--vars', 'a'], NO), ('1 drop', '3,7\t\n\t7,8\n', ['--vars', 'a', '--drop-missing'], NO), ('1 said', '3,7\t4,2\n\t7,8\n', ['--vars', 'a', '--drop-missing', '--decimal', 'comma'], [[3.7, 4.2]]), ('1 sign', '-0,1\t\n\t2,5\n', ['--vars', 'a'], NO),
 ('2', '# z,flow rate\n1.5,2.5\n', ['--vars', 'flow rate'], NO), ('2 T max', '# z,T max\n1.5,2.5\n', ['--vars', 'T max'], NO), ('2 E-kin', '# z,E-kin\n1.5,2.5\n', ['--vars', 'E-kin'], NO), ('2 unit', '# z,flow [m]\n1.5,2.5\n', ['--vars', 'flow [m]'], NO), ('2 two', '# x,Mass,flow rate\n1,2,3\n', ['--vars', 'x,flow rate'], NO), ('2 right', '# flow rate,z\n1.5,2.5\n', ['--vars', 'flow rate'], [[1.5, 2.5]]), ('2 digits', '# y1 x1 z1\n1 2 3\n', ['--vars', 'x,z'], NO),
 ('3', 'a,a,b\n0,1,0\n0.5,2,0.7\n1.5,3,0.9\n', [], NO), ('3 whole', 'a,a,b\n0,1,0\n5,2,7\n', [], NO), ('3 said', 'a,a,b\n0,1,0\n5,2,7\n', ['--skip', '2', '--names', 'p,q,r'], [[5, 2, 7]]),
 ('4', '1.5 5.0 \n 6.0 0.6\n', ['--vars', 'p'], NO), ('4 two', '1.5  5.0\n1.6 5.1\n', ['--vars', 'p'], NO), ('4 names', '1.5 5.0 \n 6.0 0.6\n', ['--separator', 'blanks', '--names', 'a,b,c'], NO), ('4 row', '1 2\n \n3 4\n', ['--vars', 'p'], NO),
 ('4 said', '1.5 5.0 \n 6.0 0.6\n1 2 3\n', ['--separator', 'blank', '--names', 'a,b,c', '--drop-missing'], [[1, 2, 3]]),
 ('5', 'a,b,y,\n1,2,3,\n0.5,0.6,0.7,\n', [], NO), ('5 plain', 'a,b,y,\n1,2.5,3,\n', [], NO), ('5 one', 'a,b,y\n1,2.5,3,\n', [], NO),
 ('6', 'a\ty\tn\n12.500\t2\t3,5 %\n', ['--vars', 'a', '--target-column', 'y'], NO), ('6 point', 'a\ty\tn\n12.500\t2\t3,5 %\n', ['--vars', 'a', '--target-column', 'y', '--decimal', 'point'], [[12.5, 2]]), ('6 plain', 'a\ty\tn\n12.5\t2\t3,5 %\n', ['--vars', 'a', '--target-column', 'y'], [[12.5, 2]]),
 ('totals', 'k;b;y\np;2;3\nInsgesamt;6;8\n', ['--vars', 'b', '--target-column', 'y'], ([[2, 3], [6, 8]], 'beside "Insgesamt"')),
 # found when the older attacks were run again
 ('comma, then comma and blank', '1,5, 2\n3,5, 4\n', ['--vars', 'x,y'], NO), ('comma and blank everywhere', '1, 5, 2\n3, 5, 4\n', ['--vars', 'x,y'], [[1, 5, 2], [3, 5, 4]]),
 ('free text settles no comma', 'a;b;note\n1,234;3;1,5 kg?\n', ['--vars', 'a', '--target-column', 'b'], NO), ('a number does', 'a;b;note\n1,234;3;1,5\n', ['--vars', 'a', '--target-column', 'b'], [[1.234, 3]]),
 ('# in the names', 'x,y,z # t\n1,2,3\n4,5,6\n', [], NO), ('# in quotes', 'x,y,"No. #"\n1,2,3\n4,5,6\n', [], [[1, 2, 3], [4, 5, 6]]),
 ('signs before column numbers', 'a,b,y\n+1,+2,+3\n0.51,0.62,0.73\n0.84,0.95,0.16\n', [], NO),
 ('column numbers above mostly whole ones', 'p,v,x\n1,2,3\n3932,3659,4505.55\n2656,3458,2039.88\n', [], NO), ('they belong to the table, said', 'p,v,x\n1,2,3\n3932,3659,4505.55\n2656,3458,2039.88\n', ['--skip', '1', '--names', 'p,v,x'], [[1, 2, 3], [3932, 3659, 4505.55], [2656, 3458, 2039.88]]),
 ('part of the names, part longer', '# x ypos zpos\n1 2 3.5\n4 5 6\n', ['--vars', 'x,z'], NO), ('totals with a sign', 'n;a;y\nfoo;1;2\n\u2211;3;4\n', ['--vars', 'a', '--target-column', 'y'], ([[1, 2], [3, 4]], 'beside "\u2211"')),
 ('longer names in a comment', '# ypos xpos zpos\n1 2 3.5\n4 5 6\n', ['--vars', 'x,z'], NO), ('in this order', '# xpos zpos ypos\n1 2 3.5\n4 5 6\n', ['--vars', 'x,z'], [[1, 2, 3.5], [4, 5, 6]]),
 ('totals inside', 'n;a;y\nfoo;1;2\nSubtotal;1;2\nbar;3;4\n', ['--vars', 'a', '--target-column', 'y'], ([[1, 2], [1, 2], [3, 4]], 'Line 3 says "Subtotal"')),
 ('names do not fit', '1,2,3\n', ['--names', 'a,b'], NO), ('names above names', 'a,b\n1,2\n', ['--names', 'a,b'], NO), ('skip too much', '1,2\n', ['--skip', '5'], NO), ('blanks without names', '1  2\n', ['--separator', 'blanks'], NO), ('a sign', '1|2|3\n', ['--separator', '|', '--names', 'a,b,c', '--vars', 'b', '--target-column', 'a'], [[2, 1]]), ('wrong sign said', '1;2;3\n', ['--separator', 'comma'], NO), ('decimal comma between commas', '"1,5","2,5"\n', ['--vars', 'a', '--decimal', 'comma'], [[1.5, 2.5]]), ('point said, comma found', '1;2,5\n', ['--vars', 'a', '--decimal', 'point'], NO), ('comma said, point found', '1;2.5\n', ['--vars', 'a', '--decimal', 'comma'], NO), ('thousands said', '1.500;2.250\n', ['--vars', 'a', '--decimal', 'point'], [[1.5, 2.25]]),
 ('quote inside', 'a,y\n5",2\n', [], NO), ('open quote', 'a,y,n\n1,2,"x""\n3,4,"y""\n', [], NO), ('two signs', 'a;b\tc\n1;2\t3\n', [], NO), ('# below', 'n,a,y\n1,2,3\n#2,4,5\n', ['--vars', 'a', '--target-column', 'y'], NO), ('# error', 'n,a,y\n#N/A,2,3\n', ['--vars', 'a', '--target-column', 'y'], [[2, 3]]), ('#NV first', '#NV;5;6\n7;8;9\n', [], NO), ('names in capitals', 'T,t,y\n1,2,3\n', ['--vars', 't', '--target-column', 'y'], [[2, 3]]),
]
def run(p, raw, opts):
    open(p, 'wb').write(raw if isinstance(raw, bytes) else raw.encode()); r = subprocess.run([exe, '--data', p, '--dump-data'] + opts, capture_output=True, timeout=60)
    out, err = (x.decode('utf-8', 'replace').replace('\r', '') for x in (r.stdout, r.stderr))
    if 'HasCallStack' in out + err: return 'CRASH', out + err
    return ([[float(x) for x in l.split()] for l in out.splitlines() if l and l[0] != '#'], err) if r.returncode == 0 else (NO, out)
bad = 0
for name, text, opts, want in C:
    got, said = run(os.path.join(d, 'm.dat'), text, opts); rows, words = want if isinstance(want, tuple) else (want, '')
    if got != rows or words not in said: bad += 1; print('FAIL', name, repr(text)[:60], opts, '->', str(got)[:60], '|', said.strip().replace('\n', ' / ')[:170])
print(f'{len(C) - bad} of {len(C)}')
# Any style. Truth: the rows without a gap. Without options a table is right or refused; with all options it is right, and refused only where a gap or a comma between commas leaves no reading.
def table(i):
    g = random.Random(7000 + i); k = g.randint(2, 4); n = g.randint(2, 7); comma = g.random() < .4; gaps = g.random() < .4; drop = g.random() < .5
    sep = g.choice([(',', 'comma'), (';', 'semicolon'), ('\t', 'tab'), (' ', 'blank'), ('|', '|'), ('  ', 'blanks'), ('fixed', 'blanks')]); head = g.random() < .6; title = g.choice([0, 0, 1, 3]); index = g.random() < .3; ends = g.random() < .15
    num = lambda: g.choice([f'{g.uniform(-99, 99):.{g.randint(1, 4)}f}', str(g.randint(0, 999)), f'{g.uniform(1, 30):.3f}'])
    rows = [[num() for _ in range(k)] for _ in range(n)]
    if gaps: rows = [[c if g.random() > .2 else '' for c in r] for r in rows]
    names = g.sample(['x', 'y', 'mass', 'flow rate', 'v [m]', 'E-kin', 'T max', '2019', 'a', 'a'], k); q = lambda c: f'"{c}"' if quote else c; quote = g.random() < .25 or comma and sep[0] == ','
    body = [([str(j)] if index else []) + [c.replace('.', ',') if comma else c for c in r] for j, r in enumerate(rows)]; grid = ([([''] if index else []) + names] if head else []) + body
    if sep[0] == 'fixed':
        w = [max(len(r[c]) for r in grid) + g.randint(1, 2) for c in range(len(grid[0]))]; lines = [''.join(c.rjust(m) for c, m in zip(r, w)) for r in grid]; quote = False
    else: lines = [sep[0].join(map(q, r)) + (sep[0] if ends else '') for r in grid]
    up = ['Results of the day', '# ' + ', '.join(names), 'Unit: m, s, J'][:title]; w = len(body[0]) + (ends and sep[1] not in ('blanks',)); cols = [f'c{j}' for j in range(w)]; first = int(index)
    use = ['--vars', ','.join(cols[first:first + k - 1]), '--target-column', cols[first + k - 1]] + (['--drop-missing'] if drop else [])
    said = ['--separator', sep[1], '--decimal', 'comma' if comma else 'point', '--skip', str(title + head), '--names', ','.join(cols)] + use
    true = [[float(c) for c in r] for r in rows if '' not in r]; whole = all('' not in r for r in rows)
    must = true if (whole or drop and true) and not (sep[1] == 'blanks' and not (whole and True)) else NO
    if sep[1] == 'blanks' and quote and not whole: must = None  # "" between blanks is seen
    plain = (['--drop-missing'] if drop else []) + ([] if head else ['--vars', ','.join('pqrst'[:max(1, g.choice([k, w]) - 1)])])
    return '\n'.join(up + lines) + '\n', said, must, plain, true if whole or drop else NO, [[float(j)] + [float(c) for c in r] for j, r in enumerate(rows) if '' not in r] if whole or drop else NO
def one(i):
    text, said, must, plain, true, withno = table(i); a, _ = run(os.path.join(d, f'p{i}.dat'), text, plain); b, _ = run(os.path.join(d, f's{i}.dat'), text, said)
    return 'refused' if a == NO else 'right' if a in (true, withno) else 'WRONG', 'refused, as it must' if b == NO == must else 'right' if b == (true if must is None else must) or must is None and b == NO else 'WRONG'
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, range(1500)))
for j, w in enumerate(('without options:', 'with options:   ')): v = [r[j] for r in res]; print(w, {x: v.count(x) for x in sorted(set(v))})
wrong = [(i, j) for i, r in enumerate(res) for j in (0, 1) if r[j] == 'WRONG']
for i, j in wrong[:6]: t = table(i); o = t[1] if j else t[3]; print('--- WRONG', i, o); print(t[0], '->', run(os.path.join(d, 'm.dat'), t[0], o), 'true:', t[2] if j else t[4])
sys.exit(bool(bad or wrong))
