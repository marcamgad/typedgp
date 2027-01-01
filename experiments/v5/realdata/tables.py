"""The tables of the real-data study, from the downloaded files. Rules: docs/REAL_DATA_STUDY.md. Nothing here fits or plots anything.
A table: id, part, names, X (rows), y, blocks [(kind, held-out rows)], limit (seconds), law (what the accepted law needs)."""
import io, math, os, re, zipfile
from decimal import Decimal, getcontext
import numpy as np
from splits import blocks, groups
SEED = 20270101; getcontext().prec = 50  # computed columns are worked out in 50 digits and rounded once
# The accepted laws as the headers of the NIST files give them; the last three of Misra1 are NIST's other models for the same measurements.
# Whole numbers belong to the form (see judge.py), so -0.5 is written as a root and as a half.
LAWS = {
 'Bennett5': ['b1*(b2+x1)**(-1/b3)'], 'Chwirut1': ['exp(-b1*x1)/(b2+b3*x1)'], 'Chwirut2': ['exp(-b1*x1)/(b2+b3*x1)'],
 'ENSO': ['b1 + b2*cos(2*pi*x1/12) + b3*sin(2*pi*x1/12) + b5*cos(2*pi*x1/b4) + b6*sin(2*pi*x1/b4) + b8*cos(2*pi*x1/b7) + b9*sin(2*pi*x1/b7)'],
 'Eckerle4': ['(b1/b2)*exp(-((x1-b3)/b2)**2/2)'], 'Hahn1': ['(b1+b2*x1+b3*x1**2+b4*x1**3)/(1+b5*x1+b6*x1**2+b7*x1**3)'],
 'Kirby2': ['(b1+b2*x1+b3*x1**2)/(1+b4*x1+b5*x1**2)'],
 'Misra1': ['b1*(1-exp(-b2*x1))', 'b1*(1-(1+b2*x1/2)**(-2))', 'b1*(1-1/sqrt(1+2*b2*x1))', 'b1*b2*x1*((1+b2*x1)**(-1))'],
 'Nelson': ['b1 - b2*x1*exp(-b3*x2)'], 'Rat43': ['b1/((1+exp(b2-b3*x1))**(1/b4))'], 'Roszman1': ['b1 - b2*x1 - atan(b3/(x1-b4))/pi'],
 'Thurber': ['(b1+b2*x1+b3*x1**2+b4*x1**3)/(1+b5*x1+b6*x1**2+b7*x1**3)']}
ACCEL = 1e6 / 3.0856775814913673e19 * 1e10  # (km/s)^2/kpc in 1e-10 m/s^2
KPC = Decimal('3.0856775814913673e19')
G0 = 1.20  # McGaugh, Lelli and Schombert (2016), 1e-10 m/s^2

def nist(path):
    """Rows as written (y first), the starting values [start 1, start 2, certified], and the certified residual deviation."""
    lines = open(path, encoding='latin-1').read().splitlines(); head = '\n'.join(lines[:60])
    a, b = map(int, re.search(r'Data\s+\(lines\s+(\d+)\s+to\s+(\d+)\)', head).groups()); n = int(re.search(r'Number of Observations:\s+(\d+)', head).group(1))
    rows = [[float(t) for t in l.split()] for l in lines[a - 1:b] if l.strip()]
    if len(rows) != n or len({len(r) for r in rows}) != 1: raise ValueError(f'{path}: {len(rows)} rows, {n} promised')
    starts = [[float(t) for t in m.groups()] for m in re.finditer(r'^\s*b\d+\s*=\s*(\S+)\s+(\S+)\s+(\S+)\s+\S+\s*$', head, re.M)]
    return rows, [list(s) for s in zip(*starts)], float(re.search(r'Residual Standard Deviation:\s+(\S+)', head).group(1))

def rotation(data, number=float):
    """R, V_obs, its error, V_gas, V_disk, V_bulge of each row of a _rotmod.dat file."""
    return [[number(t) for t in l.split()[:6]] for l in data.decode('latin-1').splitlines() if l.strip() and not l.startswith('#')]

def galaxies(path):
    """Name -> inclination, luminosity, hydrogen mass, flat speed, quality. Columns as the file describes them; they are cut at blanks,
    because the file's rows are longer than its own description, and names hold no blank."""
    lines = open(path, encoding='latin-1').read().splitlines(); start = max(i for i, l in enumerate(lines) if l.startswith('-----')) + 1; out = {}
    for l in lines[start:]:
        t = l.split()
        if t: out[t[0]] = dict(inc=Decimal(t[5]), lum=Decimal(t[7]), mhi=Decimal(t[13]), vflat=Decimal(t[15]), q=int(t[17]))
    return out

def visible(r): return r[3] * abs(r[3]) + 0.5 * r[4] ** 2 + 0.7 * r[5] ** 2

def build(root):
    """All tables in a fixed order."""
    N, G, L, Z = [], [], [], []
    for name in LAWS:
        rows, starts, noise = nist(os.path.join(root, 'nist', ('Misra1a' if name == 'Misra1' else name) + '.dat')); y = [r[0] for r in rows]; X = [r[1:] for r in rows]
        law = dict(forms=LAWS[name], starts=[starts], noise=noise)
        if name == 'Misra1':
            for other in 'bcd':
                more = nist(os.path.join(root, 'nist', f'Misra1{other}.dat'))
                if sorted(more[0]) != sorted(rows): raise ValueError('the four Misra1 files differ')
                law['starts'].append(more[1])
        if name == 'Nelson': y = [float(Decimal(repr(v)).ln()) for v in y]
        b = groups([repr(r) for r in X]) if name == 'Nelson' else blocks([r[0] for r in X])
        N.append(dict(id='N.' + name, part='N', names=[f'x{i + 1}' for i in range(len(X[0]))], X=X, y=y, blocks=b, limit=300, law=law))
    z = zipfile.ZipFile(os.path.join(root, 'sparc', 'Rotmod_LTG.zip')); info = galaxies(os.path.join(root, 'sparc', 'SPARC_Lelli2016c.mrt')); curves = {}
    for f in sorted(z.namelist()):
        if f.endswith('_rotmod.dat'): curves[os.path.basename(f)[:-len('_rotmod.dat')]] = rotation(z.read(f)), rotation(z.read(f), Decimal)
    left = dict(no_visible=0, no_speed=0, error=0); l1, l2 = [], []
    for g, (rows, exact) in curves.items():
        if len(rows) >= 20:
            bulge = any(r[5] != 0 for r in rows); X = [[r[0], r[3], r[4]] + ([r[5]] if bulge else []) for r in rows]
            G.append(dict(id='G.' + g, part='G', names=[f'x{i + 1}' for i in range(len(X[0]))], X=X, y=[r[1] for r in rows], blocks=blocks([r[0] for r in rows]), limit=60,
                          law=dict(speed=[[r[0], visible(r)] for r in rows])))
        i = info[g]
        if i['q'] > 2 or i['inc'] < 30: continue
        for r in exact:
            mass = r[3] * abs(r[3]) + Decimal('0.5') * r[4] ** 2 + Decimal('0.7') * r[5] ** 2
            if mass <= 0: left['no_visible'] += 1
            elif r[1] <= 0: left['no_speed'] += 1
            elif r[2] / r[1] > Decimal('0.1'): left['error'] += 1
            else: l1.append((g, float(mass / r[0] / KPC * 10 ** 16), float((r[1] ** 2 / r[0] / KPC * 10 ** 16).log10())))
        if i['vflat'] > 0: l2.append((g, float((Decimal('0.5') * i['lum'] + Decimal('1.33') * i['mhi']).log10()), float(i['vflat'].log10())))
    for name, rows in (('acceleration', l1), ('mass', l2)):
        L.append(dict(id='L.' + name, part='L', names=['x1'], X=[[r[1]] for r in rows], y=[r[2] for r in rows], blocks=groups([r[0] for r in rows]), limit=300,
                      law=dict(acceleration=name == 'acceleration'), left_out=left if name == 'acceleration' else {}))
    rnd = np.random.default_rng(SEED)
    for t in N:
        for k in range(3):
            p = rnd.permutation(len(t['y'])); Z.append(dict(id=f"Z.{t['id'][2:]}.{k + 1}", part='Z', names=t['names'], X=t['X'], y=[t['y'][i] for i in p], blocks=[t['blocks'][2]], limit=300, law=None))
    for n in (40, 80, 120, 160, 200):
        for k in range(4):
            x, y = (np.cumsum(rnd.standard_normal(n)).tolist() for _ in range(2)); Z.append(dict(id=f'Z.walk{n}.{k + 1}', part='Z', names=['x1'], X=[[v] for v in x], y=y, blocks=[blocks(x)[2]], limit=300, law=None))
    return N + G + L + Z

def split(table, block):
    """Training rows in the order of the file, and the held-out ones."""
    held = table['blocks'][block][1]; s = set(held); return [i for i in range(len(table['y'])) if i not in s], held
