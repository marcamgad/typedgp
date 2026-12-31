"""python survey.py: every condition that c17-typedgp.exe prints for any claim of part B, rounds one to five: needless by differ5.never, or failing at a point I find where the assumptions and the other
conditions hold, or neither. The last sort goes to survey-open.txt, to be decided by hand: a gate that says "I do not know" there would call a right program wrong (VERDICT.md, 1)."""
import json, os, random, subprocess, sys, tempfile, glob
from fractions import Fraction as Q
from multiprocessing import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); import differ5 as D, checkA5 as K
C17 = os.path.join(W, 'c17', 'c17-typedgp.exe'); ev = D.ev
def claims():
    s = set()
    for f in ('w49gate/entries.jsonl', 'w49gate3/cases.jsonl', 'w50gate/cases4.jsonl', 'w51gate/cases5.jsonl'): s |= {json.loads(l)['statement'] for l in open(os.path.join(W, f), encoding='utf8')}
    for f in glob.glob(os.path.join(W, 'w49gate*', 'files', '*.json')):
        try: s |= {e['statement'] for e in json.loads(open(f, 'rb').read().decode('utf8'))['entries']}
        except Exception: pass
    return sorted(x for x in s if isinstance(x, str) and '\0' not in x and len(x) < 8000)
def fails(vs, asm, cond, others, rr):
    """a point where the assumptions and the other conditions hold, and this one does not"""
    def ok(rel, env):
        try: r, a, b = rel; return ev.rel(r, ev.ev(a, env, [0]), ev.ev(b, env, [0]))
        except ev.Undef: return False
        except Exception: return None
    small = {'nat': range(0, 40), 'int': range(-40, 41)}
    for k in range(4000):
        env = {}
        for v, t in vs.items():
            if t in small: env[v] = Q(rr.choice(small[t])) if k % 3 else Q(rr.randint(0 if t == 'nat' else -400, 400))
            else: env[v] = Q(rr.randint(-60, 60), rr.choice([1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 20, 25])) if k % 5 else Q(rr.randint(-1000, 1000), rr.randint(1, 60))
        # solve for one variable in which the condition is linear
        for v, t in vs.items():
            if k % 2:
                try:
                    f = lambda x: (lambda e: ev.ev(cond[1], e, [0]) - ev.ev(cond[2], e, [0]))({**env, v: x}); a, b = f(Q(0)), f(Q(1))
                    if isinstance(a, Q) and isinstance(b, Q) and a != b:
                        x = -a / (b - a)
                        if t in ('real', 'rat') or x.denominator == 1 and (t == 'int' or x >= 0): env[v] = x; break
                except Exception: pass
        if ok(cond, env) is False and all(ok(a, env) is True for a in asm) and all(ok(o, env) is True for o in others): return {k: str(v) for k, v in env.items()}
def one(s):
    try:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'r.json')
            if subprocess.run([C17, '--conjecture', s, '--registry', f, '--budget', '0'], capture_output=True, timeout=120).returncode: return []
            hs = json.load(open(f, encoding='utf8'))['entries'][0]['history']
    except Exception as x: return [(s, repr(x)[:60], 'error')]
    out = []
    for h in hs:
        cs = h.get('conditions') or []
        for i, c in enumerate(cs):
            o = cs[:i] + cs[i + 1:]
            if D.never(s, c, o): out.append((s, c, 'needless')); continue
            try: vs, asm, _ = ev.read(s); rels = [ev.P(x).rel() for x in cs]; p = fails(vs, asm, rels[i], rels[:i] + rels[i + 1:], random.Random(s + c))
            except Exception as x: out.append((s, c, 'open', repr(x)[:80])); continue
            out.append((s, c, 'fails', str(p)) if p else (s, c, 'open', ''))
    return out
if __name__ == '__main__':
    from collections import Counter
    os.makedirs(os.path.join(H, 'scratch'), exist_ok=True)
    cl = claims(); print(len(cl), 'claims', flush=True); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(one, cl, 8): res += r
    print(Counter(r[2] for r in res)); open(os.path.join(H, 'survey-open.txt'), 'w', encoding='utf8').writelines(f'{r[1]}  |  {r[0]}  |  {r[3:]}\n' for r in sorted(res, key=lambda r: r[1]) if r[2] not in ('needless', 'fails')); json.dump(sorted(res), open(os.path.join(H, 'scratch', 'survey.json'), 'w'))
