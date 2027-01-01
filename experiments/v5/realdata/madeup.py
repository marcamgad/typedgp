"""Made-up tables of every kind in the study, to try the run script and the report. No real number in here."""
import math, random
from splits import blocks, groups
from tables import ACCEL, G0
def build(limit):
    r = random.Random(3); T = []; n = lambda s: r.gauss(0, s)
    def add(id, X, y, b, law): T.append(dict(id=id, part=id[0], names=[f'x{i + 1}' for i in range(len(X[0]))], X=X, y=y, blocks=b, limit=limit, law=law))
    x = [round(0.5 + i * 0.5, 3) for i in range(40)]
    add('N.decay', [[v] for v in x], [3.1 * math.exp(-0.3 * v) + 1.2 + n(0.02) for v in x], blocks(x), dict(forms=['b1*exp(-b2*x1)+b3'], starts=[[[1., 1., 1.], [3., 0.2, 1.], [3.1, 0.3, 1.2]]], noise=0.02))
    add('N.two', [[a, b] for a in (1., 2., 4., 8.) for b in (180., 225., 250.) for _ in range(3)], [], [], dict(forms=['b1 - b2*x1*exp(-b3*x2)'], starts=[[[2., 1e-3, -0.01], [2.5, 5e-3, -0.02], [2.6, 6e-3, -0.015]]], noise=0.05))
    t = T[-1]; t['y'] = [2.6 - 6e-3 * a * math.exp(0.015 * b) + n(0.05) for a, b in t['X']]; t['blocks'] = groups([repr(v) for v in t['X']])
    for k, rows in enumerate((22, 30)):
        R = [round(0.4 * (i + 1), 2) for i in range(rows)]; X = [[q, 40 * q / (q + 6), 90 * q / (q + 2)] + ([120 / (1 + q)] if k else []) for q in R]
        v = [[q, c[1] ** 2 + 0.5 * c[2] ** 2 + 0.7 * (c[3] if k else 0) ** 2] for q, c in zip(R, X)]; f = lambda q, s: math.sqrt(s / (1 - math.exp(-math.sqrt(s / q * ACCEL / G0))))
        add(f'G.made{k + 1}', X, [f(q, s) + n(2) for q, s in v], blocks(R), dict(speed=v))
    g = [10 ** r.uniform(-2, 2) for _ in range(200)]; add('L.acceleration', [[v] for v in g], [math.log10(v / (1 - math.exp(-math.sqrt(v / G0)))) + n(0.05) for v in g], groups([f'g{i // 10}' for i in range(200)]), dict(acceleration=True))
    for id in ('Z.decay.1', 'Z.walk40.1'):
        if 'walk' in id:
            a = b = 0; W = []
            for _ in range(40): a += n(1); b += n(1); W.append((a, b))
            add(id, [[a] for a, _ in W], [b for _, b in W], [blocks([a for a, _ in W])[2]], None)
        else: y = T[0]['y'][:]; r.shuffle(y); add(id, T[0]['X'], y, [T[0]['blocks'][2]], None)
    return T
