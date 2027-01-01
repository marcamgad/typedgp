"""The seven programs of the real-data study. Each worker is one process that answers one job at a time: python programs.py light|pysr|operon [typedgp.exe]
A job is one line of JSON: program, names, X, y (training rows only), limit, seed; the last four programs also get the inputs of the held-out rows (Xh), never their targets.
The answer: formula, or values on the held-out rows; seconds (wall); note; a hash of the numbers it received."""
import hashlib, json, math, os, re, struct, subprocess, sys, tempfile, time, traceback, warnings
HARD = 1.5

def fingerprint(X, y): return hashlib.sha256(b''.join(struct.pack('<d', v) for r in X for v in r) + b'|' + b''.join(struct.pack('<d', v) for v in y)).hexdigest()

# ------------------------------------------------------------- TypedGP
def write_table(path, names, X, y):
    with open(path, 'w', newline='\n') as f: f.write(','.join([*names, 'y']) + '\n' + ''.join(','.join(repr(float(v)) for v in [*r, t]) + '\n' for r, t in zip(X, y)))
def read_args(path, names):
    """Everything about the file is said, so the reader has nothing to guess."""
    return ['--data', path, '--skip', '1', '--names', ','.join([*names, 'y']), '--vars', ','.join(names), '--target-column', 'y', '--separator', 'comma', '--decimal', 'point']
def typedgp(j, exe):
    """One default search. Then a first set of repeated searches in a quarter of the time left, and a second, as large as fits. A set that has to be stopped counts for nothing."""
    start = time.time(); left = lambda: j['limit'] - (time.time() - start)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'table.csv'); write_table(path, j['names'], j['X'], j['y']); base = [exe, *read_args(path, j['names']), '--weights', 'zeta=0, gamma=0', '--seed', str(j['seed']), '--quiet']
        def call(more, limit):
            try: return subprocess.run([*base, *more, '+RTS', '-N1'], capture_output=True, text=True, encoding='utf-8', timeout=max(limit, 0.05), stdin=subprocess.DEVNULL).stdout
            except subprocess.TimeoutExpired: return None
        out = call([], j['limit'] * HARD)
        if out is None: return dict(formula=None, note='timeout')
        m = re.search(r'^Best formula : (.*)$', out, re.M)
        if not m: return dict(formula=None, note='no answer: ' + out[-300:])
        answer = dict(formula=m.group(1).strip(), note='1 search', silent='NO RELIABLE LAW' in out, first=out); each = time.time() - start
        for share in (0.25, 0.85):
            k = min(1000, int(share * left() / each))
            if k < 2: continue
            t = time.time(); out = call(['--consensus', str(k)], left()); m = out and re.search(r'^\s*1\. (.*)$', out, re.M)
            if not m: answer['note'] += f'; {k} stopped'; break
            answer.update(formula=m.group(1).strip(), note=f'{k} searches', repeated=out); each = (time.time() - t) / k
        return answer

# ------------------------------------------------------------- PySR
def pysr_model(limit, seed):
    """As in the comparison of version 4: the author's tuning page, without turbo."""
    from pysr import PySRRegressor
    inner = {f: 0 for f in ['sin', 'cos', 'exp', 'log', 'tanh']}
    return PySRRegressor(binary_operators=['+', '-', '*', '/', '^'], unary_operators=['sin', 'cos', 'exp', 'log', 'sqrt', 'tanh', 'abs'], niterations=10 ** 7, timeout_in_seconds=limit,
        parallelism='serial', random_state=seed, progress=False, verbosity=0, temp_equation_file=True, delete_tempfiles=True, input_stream='devnull',
        weight_optimize=0.001, adaptive_parsimony_scaling=1000.0, constraints={'^': (9, 1)}, nested_constraints={f: dict(inner) for f in inner})
def pysr(j):
    import numpy as np
    X = np.array(j['X']); m = pysr_model(j['limit'], j['seed']); m.fit(X, np.array(j['y']), variable_names=[f'v{i}' for i in range(len(j['names']))])
    text = str(m.get_best()['equation'])
    # PySR means (-2.0) ^ x where Python would read -(2.0 ^ x).
    text = re.sub(r'(?<![\w.)])-(\d[\d.]*(?:e[-+]?\d+)?)(?=\s*\^)', r'(-\1)', text); text = re.sub(r'\bv(\d+)\b', lambda k: j['names'][int(k.group(1))], text)
    return dict(formula=text, note='ok', own=[float(v) for v in np.asarray(m.predict(X), float)])

# ------------------------------------------------------------- Operon
def operon(j):
    """The settings of the example in its repository (example/operon-sklearn.py), its estimate of the noise included. Changed as the rules say: the operators, one thread, the time limit,
    and no limit on generations or evaluations."""
    import numpy as np
    from pyoperon.sklearn import SymbolicRegressor
    from sklearn.ensemble import RandomForestRegressor
    X, y, t = np.array(j['X']), np.array(j['y']), time.time()
    noise = float(np.sqrt(np.mean((RandomForestRegressor(n_estimators=100, random_state=j['seed']).fit(X, y).predict(X) - y) ** 2)))
    m = SymbolicRegressor(allowed_symbols='add,sub,mul,div,pow,sin,cos,exp,log,sqrt,tanh,abs,constant,variable', brood_size=10, comparison_factor=0, crossover_internal_probability=0.9, crossover_probability=1.0,
        epsilon=1e-05, female_selector='tournament', generations=10 ** 9, initialization_max_depth=5, initialization_max_length=10, initialization_method='btc', irregularity_bias=0.0,
        local_search_probability=1.0, lamarckian_probability=1.0, optimizer_iterations=1, optimizer='lm', male_selector='tournament', max_depth=10, max_evaluations=10 ** 12, max_length=50,
        max_selection_pressure=100, model_selection_criterion='minimum_description_length', mutation_probability=0.25, n_threads=1, objectives=['r2', 'length'], offspring_generator='os', pool_size=1000,
        population_size=1000, random_state=j['seed'], reinserter='keep-best', max_time=max(1, int(j['limit'] - (time.time() - t))), tournament_size=3, uncertainty=[noise],
        add_model_intercept_term=True, add_model_scale_term=True).fit(X, y)
    return dict(formula=m.get_model_string(m.model_, 17, list(j['names'])), note=f"{m.stats_['generations']} generations, {m.stats_['residual_evaluations']} evaluations", own=[float(v) for v in m.predict(X)])

# ------------------------------------------------------------- baselines
def features(X, T):
    """The terms of the expanded regression. T: the training rows, which decide what is defined."""
    import numpy as np
    S = []
    for k in range(X.shape[1]):
        x, t = X[:, k], T[:, k]; f = [x, x ** 2, x ** 3]
        if (t > 0).all(): f += [np.sqrt(x), np.log(x)]
        if (t > 0).all() or (t < 0).all(): f += [1 / x]
        S.append(f)
    return np.column_stack([a for f in S for a in f] + [a * b for i in range(len(S)) for k in range(i + 1, len(S)) for a in S[i] for b in S[k]])
def regression(j):
    import numpy as np
    from sklearn.linear_model import LassoCV
    from splits import even
    X, y, H = np.array(j['X'], float), np.array(j['y']), np.array(j['Xh'], float); o = np.argsort(X[:, 0], kind='stable'); X, y = X[o], y[o]
    p = even(list(range(len(y)))); cv = [([i for q in p if q is not h for i in q], h) for h in p]
    with np.errstate(all='ignore'): F, E = features(X, X), features(H, X)
    mean, spread = F.mean(0), F.std(0); spread[spread == 0] = 1
    m = LassoCV(eps=1e-6, alphas=200, max_iter=20000, cv=cv).fit((F - mean) / spread, y); used = m.coef_ != 0
    with np.errstate(all='ignore'): v = m.intercept_ + ((E[:, used] - mean[used]) / spread[used]) @ m.coef_[used]
    return dict(values=v.tolist(), note=f'{int(used.sum())} of {len(used)} terms')
def boosting(j):
    from sklearn.ensemble import GradientBoostingRegressor
    return dict(values=GradientBoostingRegressor(random_state=j['seed']).fit(j['X'], j['y']).predict(j['Xh']).tolist(), note='ok')
def mean(j): return dict(values=[math.fsum(j['y']) / len(j['y'])] * len(j['Xh']), note='ok')
def law(j):
    """NIST: the accepted model fitted to the training rows, from NIST's two starts and its certified values; with several models the one that fits these rows best.
    SPARC: McGaugh, Lelli and Schombert (2016), nothing fitted."""
    import numpy as np
    from scipy.optimize import least_squares
    from judge import Formula
    from tables import ACCEL, G0
    L = j['law']
    if L is None: return dict(values=None, note='no law')
    if 'speed' in L or 'acceleration' in L:
        if 'acceleration' in L and not L['acceleration']: return dict(values=None, note='no law')
        g = np.array([v / r * ACCEL for r, v in L['speed']] if 'speed' in L else [r[0] for r in j['Xh']])
        with np.errstate(all='ignore'): seen = g / (1 - np.exp(-np.sqrt(g / G0))); v = np.sqrt(seen / ACCEL * np.array([r for r, _ in L['speed']])) if 'speed' in L else np.log10(seen)
        return dict(values=v.tolist(), note='nothing fitted')
    X, H = ({n: np.array([r[i] for r in A], float) for i, n in enumerate(j['names'])} for A in (j['X'], j['Xh'])); y, best = np.array(j['y']), None
    for text, starts in zip(L['forms'], L['starts']):
        k = len(starts[0]); f = lambda b, D: Formula(re.sub(r'\bb(\d)\b', lambda m: f'({b[int(m.group(1)) - 1]!r})', text), j['names'])(D)
        for s in starts:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                try: r = least_squares(lambda b: np.nan_to_num(f(list(map(float, b)), X) - y, nan=1e10, posinf=1e10, neginf=-1e10), s, x_scale=np.maximum(np.abs(s), 1e-12), max_nfev=2000, xtol=1e-14, ftol=1e-14, gtol=1e-14)
                except Exception: continue
            if best is None or r.cost < best[0]: best = (r.cost, f(list(map(float, r.x)), H), text)
    if best is None: return dict(values=None, note='no fit')
    return dict(values=best[1].tolist(), note=best[2])

NAMES = dict(light=['typedgp', 'regression', 'boosting', 'mean', 'law'], pysr=['pysr'], operon=['operon'])
def main():
    kind = sys.argv[1]; warnings.filterwarnings('ignore'); out = os.fdopen(os.dup(1), 'w', encoding='utf-8'); os.dup2(2, 1)  # whatever a library prints goes to the log
    say = lambda a: (out.write(json.dumps(a) + '\n'), out.flush())
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    call = lambda j: typedgp(j, sys.argv[2]) if j['program'] == 'typedgp' else globals()[j['program']](j)
    for p in NAMES[kind]:  # load and compile before any clock starts, on a made-up table
        X = [[1 + (i * 37 % 100) / 25, 1 + (i * 61 % 100) / 25] for i in range(100)]
        call(dict(program=p, names=['x1', 'x2'], X=X, y=[a * b + a for a, b in X], Xh=X[:3], limit=5, seed=0, law=dict(forms=['b1*x1*x2+b2*x1'], starts=[[[2., 2.]]])))
    boot = open('/proc/sys/kernel/random/boot_id').read().strip() if os.path.exists('/proc/sys/kernel/random/boot_id') else ''
    say(dict(ready=kind, pid=os.getpid(), boot=boot))
    for line in sys.stdin:
        j = json.loads(line); t = time.time()
        if j.get('echo'): say(dict(received=fingerprint(j['X'], j['y']))); continue  # for check.py: nothing is run
        try: a = call(j)
        except Exception: a = dict(formula=None, values=None, note='error: ' + traceback.format_exc()[-600:])
        say(dict(a, seconds=round(time.time() - t, 2), received=fingerprint(j['X'], j['y'])))
if __name__ == '__main__': main()
