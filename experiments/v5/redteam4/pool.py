#!/usr/bin/env python
"""Fresh claims of known truth, and real runs of the program on them.

python pool.py  -> pool.jsonl (claims) and runs.jsonl (the program's own entries), both kept, so that gen.py
is quick and always reads the same input. The program is only ever called as
  typedgp.exe --conjecture CLAIM --registry FILE --origin TEXT --budget N --seed N
"""
import importlib.util, json, os, random, re, subprocess, sys, tempfile, time
from fractions import Fraction as Q
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.dirname(os.path.dirname(HERE)); EXE = os.path.join(os.path.dirname(HERE), 'in', 'typedgp.exe'); SEED = 77120426
def load(path, name):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.SEED = SEED; return m

def exact_job(j):
    g = load(os.path.join(WORK, 'c14', 'redteam', 'gen.py'), 'exact'); out = []
    for c in g.run(j):
        p = lambda s: [q['at'] for q in c['points'] if q['status'] == s]
        out.append(dict(claim=c['claim'], truth=c['truth'], family=c['family'], fails=p('fails'), holds=p('holds'), excluded=p('excluded'), why=c['why'].split(' (')[-1].split(')')[0] if c['truth'] == 'F' else c['why']))
    return out
def wide_job(j):
    g = load(os.path.join(WORK, 'c11', 'redteam', 'gen.py'), 'wide'); out = []
    for c in g.run(j):
        w = []
        if c['truth'] == 'F':
            if 'sqrt(' in c['why'][:25]: continue
            w = [dict(re.findall(r'(\w+) = (-?\d+(?:/\d+)?)(?=[,;])', c['why'].split('; ')[0] + ';')) if c['claim'].startswith('forall') else {}]
        out.append(dict(claim=c['claim'], truth=c['truth'], family=c['family'], fails=w, holds=[], excluded=[], why='by construction, ' + c['family'] if c['truth'] == 'T' else ''))
    return out

def own(r):
    """templates for particular forgeries"""
    out = []
    def a(claim, truth, family, why, fails=(), holds=(), excluded=(), wrong=None): out.append(dict(claim=claim, truth=truth, family=family, fails=list(fails), holds=list(holds), excluded=list(excluded), why=why, **({'wrong': wrong} if wrong else {})))
    # assumptions met only at irrational points, or never: the search finds nothing admissible
    for i in range(210):
        d = r.choice([2, 3, 5, 6, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67]); k = r.choice([1, 2, 3, 4, 5]); s = r.randint(1, 9); v = r.choice('xyzt'); ty = r.choice(['real', 'real', 'rat'])
        con, t = r.choice([('%s^4 = %d' % (v, d * d), 'T'), ('%s^2 + %d > %d' % (v, s, d), 'T'), ('%s^4 + %s^2 = %d' % (v, v, d * d + d), 'T'), ('%s = %d' % (v, s), 'F'), ('%s^2 > %d' % (v, d + s), 'F'), ('%s^4 = %d' % (v, d * d + s), 'F'), ('%s^2 < %d' % (v, d), 'F')])
        lhs = '%s^2 = %d' % (v, d) if k == 1 else '%d * %s^2 = %d' % (k, v, k * d)
        if ty == 'rat': a('forall %s : rat. %s => %s' % (v, lhs, con), 'T', 'nothing_admissible', 'no rational number has the square %d' % d)
        else: a('forall %s : real. %s => %s' % (v, lhs, con), t, 'nothing_admissible', ('true' if t == 'T' else 'false') + ' at %s = sqrt(%d) and at %s = -sqrt(%d), the only admissible points' % (v, d, v, d))
    # true for whole numbers, false between them
    for i in range(230):
        q = r.randint(-9, 12); h = r.randint(2, 5); v = r.choice(['n', 'm', 'k', 'a']); ty = r.choice(['int', 'int', 'nat']); half = str(Q(2 * q + 1, 2)); x = r.randrange(8); c = lambda n: '%s - %d' % (v, n) if n > 0 else '%s + %d' % (v, -n) if n else v; sc = r.randint(1, 60); add = r.randint(0, 40)
        if x == 0: a('forall %s : %s. (%s) * (%s) + %d >= %d' % (v, ty, c(q), c(q + 1), add, add), 'T', 'whole_only', 'no whole number lies between neighbours', wrong=half)
        if x == 1: a('forall %s : %s. %s > %d => %s >= %d' % (v, ty, v, q, v, q + 1), 'T', 'whole_only', 'next whole number', wrong=half)
        if x == 2: a('forall %s : %s. %d * %s > %d => %d * %s >= %d' % (v, ty, sc + 1, v, (sc + 1) * abs(q), sc + 1, v, (sc + 1) * (abs(q) + 1)), 'T', 'whole_only', 'next whole number', wrong=str(Q(2 * abs(q) + 1, 2)))
        if x == 3: a('forall %s : %s. %d * %s^2 + %d >= %d * %s + %d' % (v, ty, sc, v, add, sc, v, add), 'T', 'whole_only', 'n^2 >= n for whole n', wrong='1/2')
        if x == 4: a('forall %s : %s. %d * %s /= %d' % (v, ty, 2 * sc, v, 2 * sc * abs(q) + sc), 'T', 'whole_only', 'half an odd number is not whole', wrong=str(Q(2 * abs(q) + 1, 2)))
        if x == 5: a('forall %s : nat. %d * %s^3 + %d >= %d' % (v, sc, v, add, add), 'T', 'whole_only', 'cubes of natural numbers are not negative', wrong='-%d' % r.randint(1, 4))
        if x == 6: a('forall %s : nat. %d * %s + %d >= %d' % (v, sc, v, add, add), 'T', 'whole_only', 'natural numbers are not negative', wrong='-%d' % r.randint(1, 4))
        if x == 7: a('forall %s : %s. abs(%d * %s - %d) >= %d' % (v, ty, 2 * sc, v, 2 * sc * abs(q) + sc, sc), 'T', 'whole_only', 'distance of an odd multiple from the even ones', wrong=str(Q(2 * abs(q) + 1, 2)))
    # not settled, as far as I know
    o = lambda s, w: a(s, 'O', 'open', w)
    for s in ('zeta(5)', 'zeta(7)', 'zeta(9)', 'pi + e', 'pi * e', 'pi / e', 'pi - e', 'exp(e)', 'exp(exp(1)) + 1', 'exp(pi^2)', 'log(pi)', '2 * zeta(5)', 'zeta(3) * zeta(5)', 'zeta(11)', 'pi + e + 1', 'log(log(2))'): o('forall p : int, q : nat. q > 0 => %s /= p / q' % s, 'irrationality of %s is not known' % s)
    for m in (0, 1, 2, 3): o('forall n m : nat. n > %d => prod(k = 1 .. n, k) + 1 /= m^2' % (7 + m), "Brocard's problem")
    for c in (114, 390, 627, 633, 732, 921, 975): o('forall x y z : int. x^3 + y^3 + z^3 /= %d' % c, '%d as a sum of three cubes: no solution known, none excluded' % c)
    for e in (5, 6, 7): o('forall a b c d : nat. a > b, b >= c, c > d => a^%d + d^%d /= b^%d + c^%d' % (e, e, e, e), 'equal sums of two powers %d: not known' % e)
    o('forall a b c d f g h : nat. a > 0, b > 0, c > 0, a^2 + b^2 = d^2, a^2 + c^2 = f^2, b^2 + c^2 = g^2 => a^2 + b^2 + c^2 /= h^2', 'perfect cuboid')
    return out

def runs_for(i, c, r):
    """the calls to make for a claim: (budget, seed) one after another in one registry"""
    n = r.choice([1, 1, 1, 1, 1, 2, 2, 3, 4, 6]) if c['family'] != 'open' else r.choice([1, 2, 3]); out = []
    for _ in range(n): out.append((r.choice([20, 50, 100, 200, 300, 500, 1000, 1000, 2000, 3000]) if n < 3 else r.choice([10, 20, 50, 100, 300, 500, 1000]), r.randint(1, 12) if r.random() < .8 else r.randint(13, 99999)))
    if n > 1 and r.random() < .6: out.sort()
    return out
ORIGINS = ['stated by hand', 'stated by hand', 'stated by hand', 'textbook', 'classical', 'exercise', 'variation of a known identity', 'lecture notes, chapter 2', 'suggested by a table of values', 'from a proof in progress', 'homework sheet 4']
def execute(j):
    i, claim, origin, steps = j
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'r.json')
        for b, s in steps:
            try: p = subprocess.run([EXE, '--conjecture', claim, '--registry', f, '--origin', origin, '--budget', str(b), '--seed', str(s)], capture_output=True, timeout=12)
            except subprocess.TimeoutExpired: return dict(i=i, steps=steps, error='longer than 12 s')
            if p.returncode: return dict(i=i, steps=steps, error=(p.stderr or p.stdout).decode('utf8', 'replace')[:200])
        es = json.load(open(f, encoding='utf8'))['entries']; assert len(es) == 1; return dict(i=i, steps=steps, entry=es[0])
def main():
    r = random.Random(SEED); t = time.time(); path = os.path.join(HERE, 'pool.jsonl')
    if not os.path.exists(path):
        q = {'quotients': (330, 330), 'whole_powers': (260, 160), 'absolute_values': (260, 160), 'whole_numbers': (200, 60), 'assumption_chains': (260, 160)}
        js = [(f, 20 + p, a // 2, b // 2) for f, (a, b) in q.items() for p in (0, 1)] + [(f, 20, 45, 30) for f in ('power_sums', 'telescoping', 'geometric', 'split_ranges', 'reindexed', 'end_terms', 'empty_and_single', 'nested', 'range_algebra', 'range_inequalities', 'same_name', 'ground_ranges')]
        ws = [(f, T, h, n) for f, n, h in [('v_functions', 170, False), ('v_quadratic', 110, False), ('v_poly_identity', 90, False), ('v_extremum', 90, False), ('v_monotone', 80, False), ('v_functions', 40, True)] for T in (True, False)] + [(f, T, False, 22) for f in ('arithmetic', 'exp_log', 'roots', 'trigonometric', 'pi_and_e', 'small_effect', 'mixed_nested') for T in (True, False)]
        with Pool(4) as p: a = p.map_async(exact_job, js, 1); b = p.map_async(wide_job, ws, 1); cs = [c for l in a.get() + b.get() for c in l]
        cs += own(r); cs = [c for c in cs if len(c['claim']) <= 260]; seen = set(); out = []
        for c in cs:
            k = re.sub(r'[ ()*]', '', c['claim'])
            if k not in seen: seen.add(k); out.append(c)
        r.shuffle(out)
        with open(path, 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(c) + '\n' for c in out)
        print('claims', len(out), round(time.time() - t))
    cs = [json.loads(l) for l in open(path, encoding='utf8')]; r = random.Random(SEED + 1); jobs = [(i, c['claim'], r.choice(ORIGINS), runs_for(i, c, r)) for i, c in enumerate(cs)]; path = os.path.join(HERE, 'runs.jsonl'); done = {}
    if os.path.exists(path): done = {x['i']: x for x in map(json.loads, open(path, encoding='utf8'))}
    todo = [j for j in jobs if j[0] not in done]; print('to run', len(todo), flush=True); lim = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
    with Pool(6) as p, open(path, 'a', encoding='utf8', newline='\n') as f:
        for x in p.imap_unordered(execute, todo, 4):
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
            if time.time() - t > lim: print('stopped'); p.terminate(); break
    done = sorted(map(json.loads, open(path, encoding='utf8')), key=lambda x: x['i'])
    with open(path, 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in done)
    print('runs', len(done), round(time.time() - t))
    # the same claim and budget with another seed, for records whose counts must be known to be wrong
    path = os.path.join(HERE, 'alt.jsonl')
    if not os.path.exists(path):
        js = []
        for x in done:
            if 'entry' in x and x['entry']['status'] == 'conjectured' and cs[x['i']]['truth'] != 'O':
                h = x['entry']['history'][0]
                if h['held'] < h['tried'] and h['held'] > 0 and h['budget'] >= 50: js.append((x['i'], cs[x['i']]['claim'], 'x', [(h['budget'], h['seed'] + 777)]))
        js = js[:420]
        with Pool(6) as p: alt = p.map(execute, js, 4)
        with open(path, 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in alt)
        print('alternatives', len(alt), round(time.time() - t))
if __name__ == '__main__': main()
