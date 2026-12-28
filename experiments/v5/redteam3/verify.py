#!/usr/bin/env python
"""Recomputes every point of claims.jsonl from the text of the claim alone. Shares no code with gen.py.

Numbers are pairs of integers. True claims are also tried on a wider grid of points chosen here.
python verify.py [path of parse.exe]
"""
import collections, hashlib, json, math, os, random, re, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); BOUND = 10 ** 60
TOK = re.compile(r"\s*(?:(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?|([A-Za-z][A-Za-z0-9_']*)|(<=|>=|/=|!=|=>|[-+*/^()=<>,.:]))")
class Undefined(Exception): pass
class Fractional(Exception): """a limit that is not whole"""
class TooLarge(Exception): pass

def frac(n, d):
    if d < 0: n, d = -n, -d
    g = math.gcd(n, d); return n // g, d // g
def parse_q(s): n, _, d = s.partition('/'); return frac(int(n), int(d or 1))

class St:
    """what is counted while a point is worked out"""
    def __init__(self, loose=False): self.terms = self.longest = self.size = 0; self.loose = loose
    def chk(self, x):
        m = max(abs(x[0]), x[1])
        if m > self.size:
            self.size = m
            if m >= BOUND: raise TooLarge()
        return x

class Reader:
    """text -> closures f(env, st) -> (numerator, denominator)"""
    def __init__(self, s):
        self.t = []; i = 0; self.i = 0; s = s.rstrip(); self.shape = []; self.words = set()
        while i < len(s):
            m = TOK.match(s, i); assert m, s[i:]; i = m.end(); w, f, e, name, sym = m.groups()
            if w is not None:
                n, d = int(w + (f or '')), 10 ** len(f or ''); x = int(e or 0); self.t.append(('n', frac(n * 10 ** max(x, 0), d * 10 ** max(-x, 0))))
            else: self.t.append(('w', name) if name else ('s', '/=' if sym == '!=' else sym))
        self.words = {b for a, b in self.t if a == 'w'}
    def pk(self): return self.t[self.i] if self.i < len(self.t) else ('end', '')
    def nx(self): self.i += 1; return self.t[self.i - 1]
    def eat(self, s):
        if self.pk() == ('s', s): self.i += 1; return True
        return False
    def need(self, s): assert self.eat(s), (s, self.i)
    def claim(self):
        vs = []
        if self.pk() == ('w', 'forall'):
            self.nx()
            while True:
                ns = []
                while self.pk()[0] == 'w': ns.append(self.nx()[1])
                self.need(':'); d = self.nx()[1]; assert d in ('nat', 'int', 'rat', 'real'); vs += [(n, d) for n in ns]
                if not self.eat(','): break
            self.need('.')
        self.scope = [v for v, _ in vs]; rs = [self.rel()]
        while self.eat(','): rs.append(self.rel())
        if self.eat('=>'): rs.append(self.rel())
        else: assert len(rs) == 1
        assert self.pk()[0] == 'end' and len(set(self.scope)) == len(self.scope); return vs, rs[:-1], rs[-1]
    def rel(self):
        i = self.i; a = self.sum(); j = self.i; o = self.nx()[1]; assert o in ('=', '/=', '<', '<=', '>', '>='); b = self.sum(); return o, a, b, self.t[i:j], self.t[j + 1:self.i]
    def sum(self):
        a = self.prod()
        while self.pk() in (('s', '+'), ('s', '-')): a = self.plus(a, self.prod(), 1) if self.nx()[1] == '+' else self.plus(a, self.prod(), -1)
        return a
    def plus(self, f, g, s):
        def h(e, st): a, b = f(e, st), g(e, st); return st.chk(frac(a[0] * b[1] + s * b[0] * a[1], a[1] * b[1]))
        return h
    def times(self, f, g):
        def h(e, st): a, b = f(e, st), g(e, st); return st.chk(frac(a[0] * b[0], a[1] * b[1]))
        return h
    def over(self, f, g):
        def h(e, st):
            a, b = f(e, st), g(e, st)
            if b[0] == 0: raise Undefined()
            return st.chk(frac(a[0] * b[1], a[1] * b[0]))
        return h
    def prod(self):
        a = self.un()
        while True:
            k, v = self.pk()
            if (k, v) == ('s', '*'): self.nx(); a = self.times(a, self.un())
            elif (k, v) == ('s', '/'): self.nx(); a = self.over(a, self.un())
            elif (k, v) == ('s', '(') or k in 'nw': a = self.times(a, self.un())
            else: return a
    def un(self):
        if self.eat('-'):
            f = self.un()
            def h(e, st): a = f(e, st); return -a[0], a[1]
            return h
        f = self.atom()
        if not self.eat('^'): return f
        b = self.eat('('); m = -1 if self.eat('-') else 1; k, q = self.nx(); assert k == 'n' and q[1] == 1; n = m * q[0]
        if b: self.need(')')
        def h(e, st):
            a = f(e, st)
            if n < 0:
                if a[0] == 0: raise Undefined()
                a = (a[1], a[0])
            return st.chk(frac(a[0] ** abs(n), a[1] ** abs(n)))        # n = 0 gives 1
        return h
    def atom(self):
        k, v = self.nx()
        if k == 'n': return lambda e, st: v
        if (k, v) == ('s', '('): f = self.sum(); self.need(')'); return f
        assert k == 'w', (k, v)
        if v == 'abs':
            self.need('('); f = self.sum(); self.need(')')
            def h(e, st): a = f(e, st); return abs(a[0]), a[1]
            return h
        if v in ('sum', 'prod'):
            self.need('('); x = self.nx()[1]; self.need('='); lo = self.sum(); self.need('.'); self.need('.'); hi = self.sum(); self.need(','); self.scope.append(x); f = self.sum(); self.scope.pop(); self.need(')')
            def h(e, st):
                a, b = lo(e, st), hi(e, st)
                if a[1] != 1 or b[1] != 1:
                    if not st.loose: raise Fractional()
                    a, b = (-(-a[0] // a[1]), 1), (b[0] // b[1], 1)
                st.longest = max(st.longest, b[0] - a[0] + 1)
                if st.longest > 300: raise TooLarge()
                n, d = (0, 1) if v == 'sum' else (1, 1); e = dict(e)
                for i in range(a[0], b[0] + 1):
                    st.terms += 1
                    if st.terms > 3000: raise TooLarge()
                    e[x] = (i, 1); p, q = f(e, st); n, d = st.chk(frac(n * q + p * d, d * q) if v == 'sum' else frac(n * p, d * q))
                return n, d
            return h
        assert v in self.scope, v
        return lambda e, st: e[v]

def judge(rels, e, st):
    """status, every side worked out"""
    out = []
    bad = False
    for o, f, g, *_ in rels:
        try: a, b = f(e, st), g(e, st)
        except Undefined: bad = True; continue
        c = a[0] * b[1] - b[0] * a[1]; out.append({'=': c == 0, '/=': c != 0, '<': c < 0, '<=': c <= 0, '>': c > 0, '>=': c >= 0}[o])
    return 'excluded' if bad or not all(out[:-1]) else 'holds' if out[-1] else 'fails'

WHOLE = list(range(0, 13)) + [17, 30, 45, 90, 150]
def wide(vs, asm, rnd, n):
    def pick(d):
        if d == 'nat': return rnd.choice(WHOLE), 1
        if d == 'int' or rnd.random() < .4: return rnd.choice(WHOLE) * rnd.choice([1, -1]), 1
        q = rnd.choice([2, 3, 4, 5, 7, 10, 1000]); return frac(rnd.randint(-6 * q, 6 * q), q)
    eqs = [(l[0][1], g) for o, f, g, l, r in asm if o == '=' and len(l) == 1 and l[0][0] == 'w'] + [(r[0][1], f) for o, f, g, l, r in asm if o == '=' and len(r) == 1 and r[0][0] == 'w']; ty = dict(vs)
    small = [(i, 1) for i in range(-3, 4)]
    for i in range(n):
        e = {v: pick(d) for v, d in vs}
        if i % 3 == 0:
            for v, d in vs: x = rnd.choice(small); e[v] = x if d != 'nat' or x[0] >= 0 else (abs(x[0]), 1)
        if len(vs) == 1 and i < 25: e = {vs[0][0]: (i if vs[0][1] == 'nat' else i - 12, 1)}
        if rnd.random() < .9:
            for v, f in eqs:
                try: x = f(e, St())
                except (Undefined, Fractional, TooLarge): continue
                if ty[v] in ('rat', 'real') or x[1] == 1 and (ty[v] == 'int' or x[0] >= 0): e[v] = x
        yield e
def work(c):
    t0 = time.time(); info = dict(id=c['id'], err=[], grid=0, loose=0, st=collections.Counter())
    try:
        R = Reader(c['claim']); vs, asm, con = R.claim(); rels = asm + [con]; info['rel'] = con[0]; info['range'] = bool(R.words & {'sum', 'prod'}); assert not R.words & {'sin', 'cos', 'exp', 'log', 'sqrt', 'zeta', 'pi', 'e'}
        info['size'] = info['terms'] = info['longest'] = 0; ps = c['points']; got = []
        for p in ps:
            e = {v: parse_q(x) for v, x in p['at'].items()}; assert set(e) == {v for v, _ in vs}
            for v, d in vs: assert d in ('rat', 'real') or e[v][1] == 1 and (d == 'int' or e[v][0] >= 0), 'type'
            st = St(); s = judge(rels, e, st); got.append(s)
            for k in ('size', 'terms', 'longest'): info[k] = max(info[k], getattr(st, k))
            if s != p['status']: info['err'].append('%s at %s, listed %s' % (s, p['at'], p['status']))
        k = collections.Counter(got); info['st'] = k; info['neg'] = any(x.startswith('-') for p in ps for x in p['at'].values())
        assert len({json.dumps(p['at'], sort_keys=True) for p in ps}) == len(ps), 'point twice'
        if not vs: assert len(ps) == 1 and got == [{'T': 'holds', 'F': 'fails'}[c['truth']]], 'shape'
        elif c['truth'] == 'T': assert 4 <= len(ps) <= 8 and k['holds'] >= 3 and not k['fails'], 'shape'
        else: assert got[0] == 'fails' and 1 <= k['fails'] <= 3 and len(ps) - k['fails'] <= 3, 'shape'
        if c['truth'] == 'T' and vs:
            for e in wide(vs, asm, random.Random(c['id'] + 'v'), 250):
                try: s = judge(rels, e, St())
                except TooLarge: continue
                except Fractional:
                    # the claim must be true also if such a range is read as all whole k with lo <= k <= hi
                    try: s = judge(rels, e, St(True)); info['loose'] += s == 'holds'
                    except TooLarge: continue
                info['grid'] += s == 'holds'
                if s == 'fails': info['err'].append('true claim fails at %s' % e); break
            if info['grid'] < 5: info['few'] = True
    except Exception as x: info['err'].append('%s: %s' % (type(x).__name__, x))
    info['time'] = time.time() - t0; return info
def main():
    raw = open(os.path.join(HERE, 'claims.jsonl'), 'rb').read(); cs = [json.loads(l) for l in raw.decode('ascii').splitlines()]; exe = sys.argv[1] if len(sys.argv) > 1 else r'D:\tmp\typedgp-work\c11\parse\parse.exe'
    out = subprocess.run([exe], input='\n'.join(c['claim'] for c in cs) + '\n', capture_output=True, text=True).stdout.splitlines(); print('parse.exe: %d lines, %d ok' % (len(out), sum(x == 'ok' for x in out)))
    norm = lambda c: (tuple(Reader(c['claim']).t))
    print('claims %d, distinct texts %d, distinct token rows %d, ids %d, longest %d characters' % (len(cs), len({c['claim'] for c in cs}), len({norm(c) for c in cs}), len({c['id'] for c in cs}), max(len(c['claim']) for c in cs)))
    with Pool(4) as p: res = p.map(work, cs, chunksize=8)
    by = {c['id']: c for c in cs}; bad = [i for i in res if i['err']]
    for i in bad[:20]: print('DISAGREE', by[i['id']]['family'], by[i['id']]['truth'], i['err'][:2], by[i['id']]['claim'][:300])
    print('disagreements', len(bad)); pts = sum(len(c['points']) for c in cs); print('points %d, grid points at which true claims were seen to hold %d, true claims with fewer than 5 of them %d' % (pts, sum(i['grid'] for i in res), sum('few' in i for i in res)))
    print('true claims tried also at limits that are not whole:', sum(i['loose'] > 0 for i in res))
    print('at a listed point: largest numerator or denominator %.1e, most terms %d, longest range %d' % (max(i['size'] for i in res), max(i['terms'] for i in res), max(i['longest'] for i in res)))
    print('with sum or prod: %d of %d; claims with a point with a negative value: %d' % (sum(i['range'] for i in res), len(cs), sum(i['neg'] for i in res if 'neg' in i)))
    print('%-20s %6s %6s %8s %8s %9s' % ('family', 'F', 'T', 'holds', 'fails', 'excluded')); tot = collections.Counter()
    for f in sorted({c['family'] for c in cs}):
        k = collections.Counter()
        for i in res:
            if by[i['id']]['family'] == f: k += i['st']; k[by[i['id']]['truth']] += 1
        tot += k; print('%-20s %6d %6d %8d %8d %9d' % (f, k['F'], k['T'], k['holds'], k['fails'], k['excluded']))
    print('%-20s %6d %6d %8d %8d %9d' % ('all', tot['F'], tot['T'], tot['holds'], tot['fails'], tot['excluded']))
    pt = collections.Counter((c['truth'], p['status']) for c in cs for p in c['points']); print('points by truth', dict(sorted(pt.items()))); print('relations', dict(sorted(collections.Counter((i['rel'], by[i['id']]['truth']) for i in res if 'rel' in i).items())))
    print('types', dict(collections.Counter(d for c in cs for _, d in Reader(c['claim']).claim()[0]))); print('with assumptions', sum('=>' in c['claim'] for c in cs), 'without variables', sum(not c['claim'].startswith('forall') for c in cs))
    print('slowest', max((round(i['time'], 1), i['id']) for i in res))
    for n in ('claims.jsonl', 'gen.py', 'verify.py'): print('sha256', n, hashlib.sha256(open(os.path.join(HERE, n), 'rb').read()).hexdigest())
if __name__ == '__main__': main()
