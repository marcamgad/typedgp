"""The judge of the real-data study. Frozen with docs/REAL_DATA_STUDY.md. The same for every program.
It sees formulas as text and never which program wrote them."""
import ast, math, warnings
import numpy as np
from scipy.optimize import least_squares
from scipy.stats import binomtest
F = dict(sin=np.sin, cos=np.cos, tan=np.tan, exp=np.exp, log=np.log, ln=np.log, sqrt=np.sqrt, abs=np.abs, tanh=np.tanh, sinh=np.sinh, cosh=np.cosh,
         atan=np.arctan, square=np.square, cube=lambda a: a ** 3, max=np.maximum, min=np.minimum, pow=np.power, neg=np.negative, inv=lambda a: 1 / a)
O = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}

class Formula:
    """A formula with its numbers taken out. Whole exponents are part of the form; every other number is free.
    In an accepted law (law=True) a number written without a point, as the 1 in b1*(1 - exp(-b2*x)), is part of the form too."""
    def __init__(self, text, names, law=False):
        self.law = law
        self.names = list(names); self.c0 = []; self.size = 0
        self.tree = self.walk(ast.parse(text.strip().replace('^', '**'), mode='eval').body, False)
    def walk(self, n, exponent):
        self.size += 1
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            if isinstance(n.operand, ast.Constant):
                self.size -= 1; return self.walk(ast.Constant(-n.operand.value if isinstance(n.op, ast.USub) else n.operand.value), exponent)
            a = self.walk(n.operand, False); return (np.negative if isinstance(n.op, ast.USub) else np.positive, a)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            if exponent and float(n.value).is_integer() or self.law and type(n.value) is int: return ('k', float(n.value))
            self.c0.append(float(n.value)); return ('c', len(self.c0) - 1)
        if isinstance(n, ast.Name) and n.id in self.names: return ('x', n.id)
        if isinstance(n, ast.Name) and n.id == 'pi': return ('k', math.pi)
        if isinstance(n, ast.BinOp) and type(n.op) in O: return (O[type(n.op)], self.walk(n.left, False), self.walk(n.right, isinstance(n.op, ast.Pow)))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in F: return (F[n.func.id], *[self.walk(a, False) for a in n.args])
        raise ValueError('cannot read ' + ast.dump(n)[:80])
    def __call__(self, X, c=None):
        c = self.c0 if c is None else c
        def go(t):
            if t[0] == 'k': return t[1]
            if t[0] == 'c': return c[t[1]]
            if t[0] == 'x': return X[t[1]]
            return t[0](*[go(a) for a in t[1:]])
        n = len(next(iter(X.values())))
        with np.errstate(all='ignore'): return np.broadcast_to(np.asarray(go(self.tree), float), (n,)).copy()

def predict(text, names, X, mean):
    """Values on held-out rows. A missing or unreadable formula, and every row without a finite value, count as the training mean.
    Returns the values and the number of rows so replaced."""
    n = len(next(iter(X.values())))
    try: p = Formula(text, names)(X)
    except Exception: return np.full(n, mean), n
    bad = ~np.isfinite(p) | (np.abs(p) > 1e100); p[bad] = mean
    return p, int(bad.sum())

def rmse(residuals): return float(np.sqrt(np.mean(np.square(np.concatenate(residuals)))))

def compare(ours, theirs, tie=1.05):
    """One number for each unit (its error). Less is better; within 5% is a tie. Exact two-sided sign test without the ties."""
    ours, theirs = np.asarray(ours, float), np.asarray(theirs, float)
    # Two errors of zero are a tie.
    w = int(np.sum(ours * tie < theirs)); l = int(np.sum(theirs * tie < ours)); r = np.where((ours == 0) & (theirs == 0), 1.0, ours / np.maximum(theirs, 1e-300))
    return dict(wins=w, losses=l, ties=len(ours) - w - l, p=float(binomtest(w, w + l).pvalue) if w + l else 1.0, median_ratio=float(np.median(r)))

def lost(ours, regression):
    """For the stop rule: the units where the regression's error is more than 5% lower than ours."""
    return int(np.sum(np.asarray(regression, float) < 0.95 * np.asarray(ours, float)))

def holm(ps, alpha=0.05):
    out, order = [False] * len(ps), sorted(range(len(ps)), key=lambda i: ps[i])
    for k, i in enumerate(order):
        if ps[i] > alpha / (len(ps) - k): break
        out[i] = True
    return out

def fit(f, X, y, starts, seed):
    """The least relative error with which the form f can follow the values y."""
    scale = max(float(np.std(y)), 1e-300); g = lambda c: np.nan_to_num((f(X, c) - y) / scale, nan=1e6, posinf=1e6, neginf=-1e6)
    if not f.c0: return float(np.sqrt(np.mean(g([]) ** 2)))
    rnd = np.random.default_rng(seed); best = math.inf; s0 = [np.asarray(s, float) for s in starts]
    tries = s0 + [s * np.exp(rnd.normal(0, 1, len(s))) for s in s0 for _ in range(12)] + [s0[0] * rnd.choice([-1, 1], len(s0[0])) for _ in range(6)]
    for s in tries:
        try:
            with warnings.catch_warnings(): warnings.simplefilter('ignore'); r = least_squares(g, s, x_scale=np.maximum(np.abs(s), 1e-8), max_nfev=400, xtol=1e-15, ftol=1e-15, gtol=1e-15)
        except Exception: continue
        best = min(best, float(np.sqrt(np.mean(r.fun ** 2))))
        if best < 1e-9: break
    return best

def form(answer, accepted, names, X, noise, seed=1):
    """Is the answer of the accepted form? Both ways round, so that nobody's extra terms are forgiven unseen.
    X: 200 points on the range of the data. noise: the accepted model's own residual, relative to the spread.
    SAME          each form can follow the other to 1e-6
    SAME + SMALL  the answer's form holds the accepted one, and what it adds is less than a tenth of the noise
    CONTAINS      the answer's form holds the accepted one, and adds more than that
    DIFFERENT     the answer's form cannot follow the accepted law"""
    try: a = Formula(answer, names)
    except Exception: return 'DIFFERENT'
    t = Formula(accepted, names, law=True); ya, yt = a(X), t(X)
    if not np.all(np.isfinite(ya)): return 'DIFFERENT'
    if fit(a, X, yt, [a.c0], seed) > 1e-6: return 'DIFFERENT'
    back = fit(t, X, ya, [t.c0], seed + 1)
    return 'SAME' if back <= 1e-6 else 'SAME + SMALL' if back <= noise / 10 else 'CONTAINS'
