"""The failures of the fourth attack (redteam15), files beside them, and random tables between blanks, commas or tabs in which every row may lack a cell. python attack4.py TYPEDGP.exe"""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp(); NO = 'REFUSE'
P, D, M = ['--vars', 'p'], ['--decimal', 'comma'], ['--drop-missing']; XY = ['--vars', 'x,y']; AB = ['--names', 'a,b']
def sep(s): return ['--separator', s]
half = '3,7 \n 7,8\n'
C = [
 ('1 all true', half, D + P + M, NO), ('1 bare', half, P, NO), ('1 drop', half, P + M, NO), ('1 point', half, P + ['--decimal', 'point'], NO), ('1 names', half, AB + M, NO), ('1 names, true', half, AB + M + D, NO),
 ('1 same side', '3,7 \n4,2 \n', P, NO), ('1 other side', ' 3,7\n 4,2\n', P, NO), ('1 minus', '-8,96 \n 7,8\n', D + P, NO), ('1 below names', 'p,q\n3,7 \n 7,8\n', [], NO), ('1 separator said too', half, sep('blank') + D + P, NO), ('1 comma said', half, sep('comma') + P, NO),
 ('1 whole rows', '3,7 4,2\n7,8 1,5\n', D + P, [[3.7, 4.2], [7.8, 1.5]]), ('1 one whole row', '3,7 4,2\n 7,8\n', D + P + sep('blank') + ['--names', 'p,q'] + M, [[3.7, 4.2]]),
 ('2', '1,5 ,2\n3,5 ,4\n', XY, NO), ('2 said', '1,5 ,2\n3,5 ,4\n', D + XY, NO), ('2 one line', '1,5,2\n3,5 ,4\n', XY, NO), ('2 both sides', '1 , 5 , 2\n3 , 5 , 4\n', XY, [[1, 5, 2], [3, 5, 4]]), ('2 wide', '   1.5,   2.5\n  -3.5,  14.0\n', P, [[1.5, 2.5], [-3.5, 14]]), ('2 names', 'a , y\n1,2\n3,5\n', [], [[1, 2], [3, 5]]), ('2 words', 'a,n,y\n1,two words,2\n', ['--vars', 'a', '--target-column', 'y'], [[1, 2]]),
 ('3', '1,5\n3,4\n', D + P, NO), ('3 names', '1,5\n3,4\n', D + AB, NO), ('3 comma said', '1,5\n3,4\n', D + P + sep('comma'), NO), ('3 three', '1,5,2\n3,4,6\n', D, NO), ('3 quoted decimals', '"1,5",2\n3,4\n', D + P, NO), ('3 quoted, comma said', '"1,5",2\n3,4\n', D + P + sep('comma'), [[1.5, 2], [3, 4]]), ('3 all quoted', 'a,y\n"1,5","2,5"\n', D, [[1.5, 2.5]]), ('3 below names', 'a,b,y\n1,5,2\n3,4,6\n', D, NO),
 ('4', '3,7\t\n\t7,8\n', sep('comma') + AB, NO), ('4 blanks', '1.5\t5.25\t\n\t6.5\t0.6\n', sep('blanks') + AB + M, NO), ('4 blank', '1.5 2\t\n3 4\t\n', sep('blank') + AB, NO), ('4 semicolon', '1\t;2\n3\t;4\n', sep('semicolon') + AB, NO), ('4 tabs under each other', '1\t2\n3\t4\n', sep('blanks') + AB, [[1, 2], [3, 4]]), ('4 semicolons left', 'a,b;c,y\n1,2;3,4\n5,6;7,8\n', sep('comma') + ['--vars', 'a', '--target-column', 'y'], NO), ('4 sep line', 'sep=,\n3,7\t\n\t7,8\n', P, NO), ('4 one semicolon in words', 'a,n,y\n1,so; so,2\n3,well,4\n', sep('comma') + ['--vars', 'a', '--target-column', 'y'], [[1, 2], [3, 4]]),
]
HINT = [('title', 'My data\na,y\n1,2\n', [], '--skip'), ('units', 'a,y\nm,s\n1,2\n', [], '--skip'), ('bar', 'a|b\n1|2\n', [], '--separator "|"'), ('decimal commas, one blank', '1,5 2,5\n', P, '--decimal comma'), ('print', '   a    y\n0  1.5  2.5\n', [], '--skip')]
def run(p, raw, opts):
    open(p, 'wb').write(raw if isinstance(raw, bytes) else raw.encode()); r = subprocess.run([exe, '--data', p, '--dump-data'] + opts, capture_output=True, timeout=60)
    out, err = (x.decode('utf-8', 'replace').replace('\r', '') for x in (r.stdout, r.stderr))
    if 'HasCallStack' in out + err: return 'CRASH', out + err
    return ([[float(x) for x in l.split()] for l in out.splitlines() if l and l[0] != '#'], err) if r.returncode == 0 else (NO, out)
bad = 0
for name, text, opts, want in C:
    got, said = run(os.path.join(d, 'm.dat'), text, opts); rows, words = want if isinstance(want, tuple) else (want, '')
    if got != rows or words not in said: bad += 1; print('FAIL', name, repr(text)[:60], opts, '->', str(got)[:60], '|', said.strip().replace('\n', ' / ')[:170])
for name, text, opts, word in HINT:
    got, said = run(os.path.join(d, 'm.dat'), text, opts)
    if got != NO or word not in said.split('USAGE')[0]: bad += 1; print('FAIL message', name, '->', str(got)[:40], '|', said.strip()[:200])
print(f'{len(C) + len(HINT) - bad} of {len(C) + len(HINT)}')
# Truth: the rows without a gap; none left means refuse. Options: none, some true ones, or all.
def table(i):
    g = random.Random(9000 + i); k = g.choice([2, 2, 3, 4]); n = g.randint(1, 5); comma = g.random() < .6; one = g.random() < .5; whole = g.random() < .3
    s = g.choice([' ', ' ', ',', ', ', ' ,', '\t', ';']); names = 'pqrs'[:k]; rows = []
    for _ in range(n):
        r = [str(g.randint(-9, 99)) if whole or g.random() < .2 else f'{g.uniform(-20, 20):.{g.randint(1, 2)}f}' for _ in range(k)]
        if one: keep = g.randrange(k); r = [c if j == keep or k > 2 and g.random() < .5 else '' for j, c in enumerate(r)]
        rows.append(r)
    q = lambda c: '"' + c + '"' if ',' in c and ',' in s else c
    text = '\n'.join(s.join(q(c.replace('.', ',') if comma else c) for c in r) for r in rows) + '\n'
    use = ['--vars', ','.join(names[:-1])] if g.random() < .5 else ['--names', ','.join(names)]
    if g.random() < .7: use += M
    dec = any(',' in c.replace('.', ',') and comma for r in rows for c in r)
    if dec and g.random() < .6: use += D
    if g.random() < .4 and len(s) == 1: use += sep({' ': 'blank', ',': 'comma', '\t': 'tab', ';': 'semicolon'}[s])
    full = [[float(c) for c in r] for r in rows if '' not in r]
    return text, use, full if full and (len(full) == n or '--drop-missing' in use) else NO
def one(i):
    text, use, true = table(i); a, _ = run(os.path.join(d, f'{i}.dat'), text, use); return 'refused' if a == NO else 'right' if a == true else 'WRONG'
N = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, range(N)))
print('random:', {x: res.count(x) for x in sorted(set(res))}); wrong = [i for i, r in enumerate(res) if r == 'WRONG']
for i in wrong[:6]: t = table(i); print('--- WRONG', t[1]); print(repr(t[0]), '->', run(os.path.join(d, 'm.dat'), *t[:2])[0], 'true:', t[2])
sys.exit(bool(bad or wrong))
