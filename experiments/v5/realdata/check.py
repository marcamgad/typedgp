"""Reads every input of the study back and compares each number exactly with the downloaded files. Nothing is fitted or plotted; no value is printed unless it differs.
  python check.py       exit code 1 if anything differs
1. tables.py against a second reading of the files, by decimal arithmetic. 2. What TypedGP reads from the files written for it (--dump-data: it prints the table and stops).
3. What the processes of PySR, Operon and the baselines receive: a hash, computed there. In the run itself every job is checked so again."""
import io, os, re, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D, getcontext
import run
from programs import fingerprint, read_args, write_table
from tables import build, split
getcontext().prec = 50; bad = []; n = dict(nist=0, sparc=0, derived=0, catalogue=0, typedgp=0, received=0)
def same(what, key, value, text):
    """The number used is the double nearest to the decimal in the file."""
    n[key] += 1; v = float(value)
    if v != float(D(text)) or abs(D(repr(v)) - D(text)) > abs(D(text)) * D('1e-15'): bad.append(f'{what}: {value!r} is not {text}')
def near(what, value, exact):
    n['derived'] += 1
    if value != float(exact): bad.append(f'{what}: {value!r} is not {exact}')
T = {t['id']: t for t in build(run.ROOT)}; NUMBER = re.compile(rb'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
def after(path, mark):
    """The numbers after the last line that holds the mark."""
    b = open(path, 'rb').read(); b = b[b.rindex(mark):]; return [[m.decode() for m in NUMBER.findall(l)] for l in b.split(b'\n')[1:] if l.strip()]
# 1. NIST: the rows stand after the last line beginning with "Data:".
for id, t in T.items():
    if t['part'] != 'N': continue
    for f in ['Misra1' + c for c in 'abcd'] if id == 'N.Misra1' else [id[2:]]:
        rows = after(f'{run.ROOT}/nist/{f}.dat', b'Data:'); rows = sorted(rows, key=lambda r: [D(v) for v in r]) if f != 'Misra1a' and 'Misra1' in f else rows
        mine = [[y, *x] for x, y in zip(t['X'], t['y'])]; mine = sorted(mine) if f != 'Misra1a' and 'Misra1' in f else mine
        if len(rows) != len(mine): bad.append(f'{f}: {len(rows)} rows, {len(mine)} used')
        for i, (a, b) in enumerate(zip(mine, rows)):
            if len(a) != len(b): bad.append(f'{f} row {i}: {len(b)} numbers'); continue
            for k, (v, s) in enumerate(zip(a, b)): near(f'{f} row {i}', v, D(s).ln()) if id == 'N.Nelson' and k == 0 else same(f'{f} row {i}', 'nist', v, s)
# SPARC: each galaxy's file, and the same numbers in the team's single table, cut at the bytes that the table states.
z, z2 = (zipfile.ZipFile(f'{run.ROOT}/sparc/{f}') for f in ('Rotmod_LTG.zip', 'sparc_database.zip')); twin = {os.path.basename(f): z2.read(f) for f in z2.namelist()}; curves, one = {}, {}
for l in open(f'{run.ROOT}/sparc/MassModels_Lelli2016c.mrt', encoding='latin-1').read().split('-' * 80)[-1].splitlines():
    if l.strip(): one.setdefault(l[:11].strip(), []).append([l[a:b].strip() for a, b in ((19, 25), (26, 32), (33, 38), (39, 45), (46, 52), (53, 59))])
for f in z.namelist():
    if z.read(f) != twin.get(os.path.basename(f)): bad.append(f'{f}: the two archives differ')
    g = os.path.basename(f).replace('_rotmod.dat', ''); curves[g] = [[m.decode() for m in NUMBER.findall(l)][:6] for l in z.read(f).split(b'\n') if l.strip() and l[:1] != b'#']
    if [[D(v) for v in r] for r in curves[g]] != [[D(v) for v in r] for r in one.get(g, [])]: bad.append(f'{g}: the single table differs')
if set(curves) != set(one) or len(curves) != 175: bad.append('not the same 175 galaxies')
if sorted('G.' + g for g, r in curves.items() if len(r) >= 20) != sorted(k for k in T if k[0] == 'G'): bad.append('not the same galaxies of 20 rows')
for id, t in T.items():
    if t['part'] != 'G': continue
    rows = curves[id[2:]]; bulge = any(D(r[5]) != 0 for r in rows)
    if len(rows) != len(t['y']) or len(t['names']) != 3 + bulge: bad.append(f'{id}: shape')
    for i, (r, x, y) in enumerate(zip(rows, t['X'], t['y'])):
        for v, s in zip([*x, y], [r[0], r[3], r[4], *([r[5]] if bulge else []), r[1]]): same(f'{id} row {i}', 'sparc', v, s)
# The two debated laws, worked out again in 50 digits from the words of the rules.
kpc = D('3.0856775814913673e19'); info = {}
for l in open(f'{run.ROOT}/sparc/SPARC_Lelli2016c.mrt', encoding='latin-1').read().split('-' * 80)[-1].splitlines():
    m = re.match(r'\s*(\S+)\s+(.*)', l)
    if m: info[m.group(1)] = [D(v) for v in m.group(2).split()[:17]]  # T D e_D f_D Inc e_Inc L e_L Reff SBeff Rdisk SBdisk MHI RHI Vflat e_Vflat Q
if set(info) != set(curves): bad.append('the catalogue names other galaxies')
l1, l2 = [], []
for g in sorted(curves, key=lambda g: sorted(z.namelist()).index(next(f for f in z.namelist() if os.path.basename(f) == g + '_rotmod.dat'))):
    i = info[g]; n['catalogue'] += 5
    if i[16] in (1, 2) and i[4] >= 30:
        for r in ([D(v) for v in r] for r in curves[g]):
            m = r[3] * abs(r[3]) + r[4] ** 2 / 2 + D('0.7') * r[5] ** 2
            if m > 0 and r[1] > 0 and r[2] * 10 <= r[1]: l1.append((m / r[0] * 10 ** 16 / kpc, (r[1] ** 2 / r[0] * 10 ** 16 / kpc).log10()))
        if i[14] > 0: l2.append(((i[6] / 2 + D('1.33') * i[12]).log10(), i[14].log10()))
for id, rows in (('L.acceleration', l1), ('L.mass', l2)):
    if len(rows) != len(T[id]['y']): bad.append(f"{id}: {len(rows)} rows, {len(T[id]['y'])} used")
    for i, (x, y, (a, b)) in enumerate(zip(T[id]['X'], T[id]['y'], rows)): near(f'{id} row {i}', x[0], a); near(f'{id} row {i}', y, b)
for id, t in T.items():
    if id[0] == 'Z' and 'walk' not in id and (t['X'] != T['N.' + id.split('.')[1]]['X'] or sorted(t['y']) != sorted(T['N.' + id.split('.')[1]]['y'])): bad.append(f'{id}: not a shuffle')
# 2. and 3.
every = [(t, b) for t in T.values() for b in range(len(t['blocks']))]
def dump(a):
    t, b = a; train, held = split(t, b); X, y = [t['X'][i] for i in train], [t['y'][i] for i in train]; out = []
    if sorted(train + held) != list(range(len(t['y']))): out.append('a row is lost or doubled')
    with tempfile.TemporaryDirectory() as d:
        write_table(d + '/table.csv', t['names'], X, y); r = subprocess.run([run.EXE, *read_args(d + '/table.csv', t['names']), '--dump-data'], capture_output=True, text=True)
    got = [l.split() for l in r.stdout[r.stdout.find('# '):].splitlines()]
    if r.returncode or got[:1] != [['#', *t['names'], 'target']] or [[float(v) for v in l] for l in got[1:]] != [[float(v) for v in [*a, c]] for a, c in zip(X, y)]: out.append('TypedGP reads something else: ' + r.stderr[:200])
    return len(y) * (len(t['names']) + 1), [f"{t['id']} block {b}: {o}" for o in out]
if __name__ == '__main__':
    with ThreadPoolExecutor(3) as p:
        for k, o in p.map(dump, every): n['typedgp'] += k; bad += o
    if '--received' in sys.argv:
        for kind in ('light', 'pysr', 'operon'):
            w = run.Worker(kind, os.devnull).ready()
            for t, b in every:
                j = run.job(kind, t, b); k = w.ask(dict(j, echo=True), 60, lambda: False)['received']; n['received'] += len(j['y']) * (len(j['names']) + 1)
                if k != fingerprint(j['X'], j['y']): bad.append(f"{t['id']} block {b}: {kind} receives something else")
            w.kill()
    print(f'{len(T)} tables, {len(every)} held-out blocks. Numbers compared: {n}'); [print('DIFFERS', b) for b in bad[:50]]; print(f'{len(bad)} differences'); sys.exit(bool(bad))
