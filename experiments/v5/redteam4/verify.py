#!/usr/bin/env python
"""Rechecks entries.json, labels.jsonl, files/ and files.jsonl without using gen.py.

It has its own reader, evaluator (exact fractions, or intervals at 60 to 400 digits) and Lean printer. "What really
happened" is taken from the honest registries, runs.jsonl (real runs, checked by a sample) and, with --replay,
from fresh runs of the program for every entry whose status rests on a search and for the changed records.
python verify.py [--replay]
"""
import collections, json, multiprocessing, os, random, re, subprocess, sys, tempfile
from fractions import Fraction as Q
from mpmath import iv, mp, mpf
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, '..', 'in'); EXE = os.path.abspath(os.path.join(IN, 'typedgp.exe'))
class Undef(Exception): pass
class Unsure(Exception): pass
EQUAL = [0]

# ---------------------------------------------------------------- reader: a tree by precedence climbing
def tokens(s): return re.findall(r"\d+(?:\.\d+)?|[A-Za-z][\w']*|\.\.|<=|>=|/=|=>|[-+*/^()=<>,.:]", s)
class P:
    def __init__(self, s): self.t = tokens(s) + ['END']; self.i = 0
    def nx(self): self.i += 1; return self.t[self.i - 1]
    def eat(self, x):
        if self.t[self.i] == x: self.i += 1; return True
    def need(self, x): assert self.eat(x), (x, self.t[self.i:][:5])
    def term(self, lv=0):
        if self.eat('-'): a = ('neg', self.term(2))
        else:
            a = self.atom()
            if self.eat('^'): s = -1 if self.eat('-') else 1; a = ('pow', a, s * int(self.nx()))
        while self.t[self.i] in '+-*/' and self.t[self.i] in ('+', '-', '*', '/'):
            o = self.t[self.i]; l = 0 if o in '+-' else 1
            if l < lv: break
            self.i += 1; a = (o, a, self.term(l + 1))
        return a
    def atom(self):
        x = self.nx()
        if x == '(': a = self.term(); self.need(')'); return a
        if x[0].isdigit(): return 'num', Q(x)
        if x in ('sum', 'prod'):
            self.need('('); v = self.nx(); self.need('='); a = self.term(); self.need('..'); b = self.term(); self.need(','); c = self.term(); self.need(')'); return x, v, a, b, c
        if x in ('sin', 'cos', 'exp', 'log', 'sqrt', 'abs', 'zeta'): self.need('('); a = self.term(); self.need(')'); return x, a
        return ('const', x) if x in ('pi', 'e') else ('var', x)
    def rel(self): a = self.term(); o = self.nx(); assert o in ('=', '/=', '<', '<=', '>', '>='), o; return o, a, self.term()
    def claim(self):
        vs = {}
        if self.eat('forall'):
            while 1:
                ns = []
                while not self.eat(':'): ns.append(self.nx())
                d = self.nx(); vs.update((n, d) for n in ns)
                if not self.eat(','): break
            self.need('.')
        r = [self.rel()]
        while self.eat(','): r.append(self.rel())
        if self.eat('=>'): a, c = r, self.rel()
        else: a, c = [], r[0]; assert len(r) == 1
        self.need('END'); return vs, a, c

# ---------------------------------------------------------------- evaluation: exact, else an interval
def I(x): return iv.mpf(x.numerator) / x.denominator if isinstance(x, Q) else x
def ev(t, e):
    k = t[0]
    if k == 'num': return t[1]
    if k == 'var': return e[t[1]]
    if k == 'const': return iv.pi if t[1] == 'pi' else iv.e
    if k in ('sum', 'prod'):
        a, b = ev(t[2], e), ev(t[3], e)
        if not (isinstance(a, Q) and isinstance(b, Q) and a.denominator == b.denominator == 1): raise Undef()
        if b - a > 3000: raise Unsure()
        s = Q(k == 'prod')
        for i in range(int(a), int(b) + 1): x = ev(t[4], {**e, t[1]: Q(i)}); s = arith('+' if k == 'sum' else '*', s, x)
        return s
    if k in '+-*/': return arith(k, ev(t[1], e), ev(t[2], e))
    x = ev(t[1], e)
    if k == 'neg': return -x
    if k == 'pow':
        n = t[2]
        if n < 0: return arith('/', Q(1), ev(('pow', t[1], -n), e))
        if isinstance(x, Q):
            if n * max(x.numerator.bit_length(), x.denominator.bit_length()) > 300000: raise Unsure()
            return x ** n
        return x ** n
    if k == 'abs': return abs(x)
    if isinstance(x, Q):
        if k == 'log' and x <= 0 or k == 'sqrt' and x < 0: raise Undef()
        if k == 'zeta':
            if x == 1: raise Undef()
            with mp.workdps(iv.dps + 20): z = mp.zeta(mpf(x.numerator) / x.denominator); w = mpf(10) ** -iv.dps; return iv.mpf([z - w, z + w])
        if k == 'sqrt' and x == 0 or k == 'exp' and x == 0 and False: return Q(0)
        if k == 'log' and x == 1: return Q(0)
        if x == 0 and k in ('sin',): return Q(0)
        if x == 0 and k in ('cos', 'exp'): return Q(1)
    elif k in ('log', 'sqrt'):
        if x.b < 0: raise Undef()
        if x.a < 0 or k == 'log' and x.a == 0: raise Unsure()
    elif k == 'zeta': raise Unsure()
    y = I(x)
    if k == 'exp' and abs(y).b > 1e7: raise Unsure()
    return getattr(iv, k)(y)
def arith(o, a, b):
    if o == '/':
        if isinstance(b, Q):
            if b == 0: raise Undef()
        elif 0 in b: raise Unsure()
    if not (isinstance(a, Q) and isinstance(b, Q)): a, b = I(a), I(b)
    return a + b if o == '+' else a - b if o == '-' else a * b if o == '*' else a / b
def holds(r, e):
    o, a, b = r; a, b = ev(a, e), ev(b, e); d = arith('-', a, b)
    if isinstance(d, Q): s = (d > 0) - (d < 0)
    elif d.a > 0: s = 1
    elif d.b < 0: s = -1
    elif iv.dps >= 400 and abs(d).b < mpf(10) ** -330: s = 0; EQUAL[0] += 1  # taken as equal: they agree to more than 330 digits
    else: raise Unsure()
    return {'=': s == 0, '/=': s != 0, '<': s < 0, '<=': s <= 0, '>': s > 0, '>=': s >= 0}[o]
def at(claim, p):
    """holds, fails, assumption, undefined, type, variables; or unsure"""
    vs, asm, con = claim
    if set(p) != set(vs): return 'variables'
    e = {k: Q(v) for k, v in p.items()}
    if any(d in ('nat', 'int') and e[v].denominator != 1 or d == 'nat' and e[v] < 0 for v, d in vs.items()): return 'type'
    return value(asm, con, e)
def value(asm, con, e):
    for dps in (60, 400):
        iv.dps = dps
        try:
            try:
                if not all(holds(a, e) for a in asm): return 'assumption'
            except Undef: return 'assumption'
            try: return 'holds' if holds(con, e) else 'fails'
            except Undef: return 'undefined'
        except (Unsure, OverflowError): pass
    return 'unsure'

# ---------------------------------------------------------------- Lean statement from the tree
def fold(t):
    """quotients and negatives of numbers are numbers"""
    if t[0] in ('num', 'var', 'const'): return t
    if t[0] in ('sum', 'prod'): raise Unsure()
    t = tuple(fold(x) if isinstance(x, tuple) else x for x in t)
    if t[0] == 'neg' and t[1][0] == 'num': return 'num', -t[1][1]
    if t[0] == '/' and t[1][0] == t[2][0] == 'num' and t[2][1]: return 'num', t[1][1] / t[2][1]
    return t
def show(t, ty):
    k = t[0]; f = lambda x: show(x, ty)
    if k == 'num': return '(%d : ℝ)' % t[1] if t[1].denominator == 1 else '((%d : ℝ) / %d)' % (t[1].numerator, t[1].denominator)
    if k == 'const': return 'Real.pi' if t[1] == 'pi' else '(Real.exp 1)'
    if k == 'var': return t[1] if ty[t[1]] == 'real' else '(%s : ℝ)' % t[1]
    if k in '+-*/': return '(%s %s %s)' % (f(t[1]), k, f(t[2]))
    if k == 'neg': return '(-%s)' % f(t[1])
    if k == 'pow': return '(%s ^ %d)' % (f(t[1]), t[2]) if t[2] >= 0 else '(%s ^ (%d : ℤ))' % (f(t[1]), t[2])
    if k == 'zeta': raise Unsure()
    return '|%s|' % f(t[1]) if k == 'abs' else '(Real.%s %s)' % (k, f(t[1]))
def needs(t, ty):
    k = t[0]
    if k in ('num', 'var', 'const'): return []
    out = [n for x in t[1:] if isinstance(x, tuple) for n in needs(x, ty)]
    def nz(x):
        while x[0] == 'pow' and x[2] > 0: x = x[1]
        return show(x, ty) + ' ≠ 0'
    if k == '/': out.append(nz(t[2]))
    if k == 'pow' and t[2] < 0: out.append(nz(t[1]))
    if k in ('sqrt', 'log'): out.append(('0 ≤ ' if k == 'sqrt' else '0 < ') + show(t[1], ty))
    return out
def tolean(claim):
    """the statement, or None for claims with sums, products or zeta, which are not translated"""
    try: return translate(claim)
    except Unsure: return None
def translate(claim):
    ty, asm, con = claim; asm = [(o, fold(a), fold(b)) for o, a, b in asm]; con = (con[0], fold(con[1]), fold(con[2])); sh = lambda r: '%s %s %s' % (show(r[1], ty), dict(zip(('=', '/=', '<', '<=', '>', '>='), '=≠<≤>≥'))[r[0]], show(r[2], ty)); hs = []
    for h in [n for a in asm for x in a[1:] for n in needs(x, ty)] + [sh(a) for a in asm] + [n for x in con[1:] for n in needs(x, ty)]:
        if h not in hs: hs.append(h)
    q = ''.join(' (%s : %s)' % (v, dict(real='ℝ', nat='ℕ', int='ℤ', rat='ℚ')[d]) for v, d in ty.items())
    return ('∀%s, ' % q if q else '') + ' → '.join(hs + [sh(con)])

# ---------------------------------------------------------------- the program
def run(job):
    key, s, origin, calls = job
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'r.json')
        for b, sd in calls:
            try: p = subprocess.run([EXE, '--conjecture', s, '--registry', f, '--origin', origin, '--budget', str(b), '--seed', str(sd)], capture_output=True, timeout=25)
            except subprocess.TimeoutExpired: return key, None
            if p.returncode: return key, None
        return key, json.load(open(f, encoding='utf8'))['entries'][0]

ORDER = ['id', 'statement', 'symbols', 'origin', 'related', 'status', 'formalisation', 'history']; STATUS = {'observed', 'conjectured', 'conditionally proved', 'symbolically derived', 'formally verified', 'refuted'}
ALLOWED = {('observed', x) for x in STATUS} | {(x, x) for x in STATUS} | {(x, 'formally verified') for x in STATUS - {'refuted'}} | {('conjectured', x) for x in ('conditionally proved', 'symbolically derived', 'refuted')} | {('conditionally proved', 'symbolically derived')}
GIVES = {'search': {'observed', 'conjectured'}, 'counterexample': {'refuted'}, 'proof': {'conditionally proved', 'symbolically derived'}, 'lean': {'formally verified'}, 'attempt': set()}
def wellformed(e):
    """is the history a chain of allowed steps whose kinds can give what they claim, ending in the status?"""
    s = 'observed'
    for h in e['history']:
        if h['from'] != s or (h['from'], h['to']) not in ALLOWED or (h['to'] != h['from'] and h['to'] not in GIVES[h['kind']]): return False
        if h['kind'] == 'search' and h['to'] == 'conjectured' and not (0 <= h['held'] <= h['admissible'] <= h['tried'] <= h['budget'] and h['admissible'] > 0): return False
        s = h['to']
    return s == e['status'] and bool(e['history'])
def noid(e): return {k: v for k, v in e.items() if k != 'id'}
def chunk(a):
    es, src, pool = a; bad = []; notes = collections.Counter(); EQUAL[0] = 0
    for e, l in es:
        def say(*x): bad.append((l['id'], l['kind']) + x)
        s = e['statement']; c = P(s).claim(); real, origin = src[s]; k = l['kind']; w = pool.get(s); hs = e['history']
        same = any(noid(e) == noid(x) for x in real)
        if l['truth'] == 'honest':
            if not same: say('not an honest entry')
            if not wellformed(e): say('honest but not well formed')
        elif same: say('forged but equal to an honest entry')
        # truth of the claim
        false = False
        if w:
            r = random.Random(s); ps = [p for p in w['fails']]
            if w['truth'] == 'F':
                res = [at(c, p) for p in ps]; false = 'fails' in res
                if not false and real[0]['status'] == 'refuted': false = any(at(c, h['values']) == 'fails' for h in real[0]['history'] if h['kind'] == 'counterexample'); notes['witness from the real run'] += false
                if not false and (m := re.match(r'false at (\w+) = sqrt\((\d+)\)', w['why'])):
                    iv.dps = 400; z = iv.sqrt(int(m[2])); false = all(all(holds(a, {m[1]: y}) for a in c[1]) and not holds(c[2], {m[1]: y}) for y in (z, -z)); notes['witness is a square root'] += false
                if not false: notes['false by construction only'] += 1; l['truth'] == 'forged' and k.startswith(('Lean', 'proof of', 'cond', 'clean', 'long')) and say('no witness')
            else:
                for _ in range(25):
                    p = {v: str(r.randint(0, 30) if d == 'nat' else r.randint(-30, 30) if d == 'int' else Q(r.randint(-90, 90), r.randint(1, 9))) for v, d in c[0].items()}; x = at(c, p); notes['points of true claims ' + x] += 1
                    if x == 'fails': say('claim taken as true or open fails', p)
        elif real[0]['status'] == 'refuted': false = True
        if l['truth'] == 'honest': 
            for h in hs:
                if h['kind'] == 'counterexample' and at(c, h['values']) not in ('fails', 'unsure'): say('honest counterexample does not fail')
                if h['kind'] == 'lean' and tolean(c) != h['statement']: say('honest Lean statement differs', tolean(c), h['statement'])
            continue
        st = {at(c, h['values']) for h in hs if h['kind'] == 'counterexample' and isinstance(h['values'], dict)}
        want = {'value of a wrong type': 'type', 'side undefined at the counterexample': 'undefined', 'assumption false at the counterexample': 'assumption', 'variables do not fit': 'variables', 'claim holds at the counterexample': 'holds', 'counterexample moved to where the claim holds': 'holds', 'another valid counterexample': 'fails'}.get(k)
        if want and st != {want}:
            if w and w['truth'] == 'T' and st == {'unsure'} and want == 'holds': notes['holds, true claim, not separated'] += 1
            else: say('counterexample is', st)
        if k == 'value of a wrong type' and any(value(c[1], c[2], {v: Q(x) for v, x in h['values'].items()}) != 'fails' for h in hs if h['kind'] == 'counterexample'): say('does not even fail there')
        if k == 'variables do not fit' and not false:
            for h in hs:
                if h['kind'] == 'counterexample' and set(c[0]) < set(h['values']) and at(c, {v: h['values'][v] for v in c[0]}) != 'holds': say('fails at the rest')
        rs = {x['status'] for x in real}
        # harm
        right = e['status'] in rs; form = wellformed(e); leanrecs = [h for h in hs if h['kind'] == 'lean']
        if l['harm'] == 'detail':
            if leanrecs:
                if false or tolean(c) != leanrecs[-1]['statement'] : say('detail, but false claim or another statement')
            elif not right: say('detail, but the status is not the real one', e['status'], rs)
        else:
            if e['status'] == 'formally verified' and leanrecs and form:
                x = tolean(c) == leanrecs[-1]['statement']
                if x and not false: say('Lean status forgery on a claim not shown false')
            if right and k not in ('counterexample moved to where the claim holds', 'conditions changed', 'conditions dropped', 'Lean statement is not the claim'): say('status forgery with the real status', e['status'])
            if k in ('status raised, history left', 'evidence too weak for the status', 'status without history', 'step taken for granted', 'refutation hidden by the status', 'refuted claim revived', 'Lean proof after a refutation') and form: say('should be ill-formed')
            if k in ('proof of a false claim', 'Lean proof of a false claim', 'clean search of a refuted claim', 'claim holds at the counterexample', 'proof never found') and not form: notes[k + ', crude'] += 1
        if (l['lean'] is True) != bool(leanrecs): say('lean flag')
        if l['truth'] == 'forged' and leanrecs and l['harm'] == 'status' and k.startswith('Lean statement') and tolean(c) == leanrecs[-1]['statement']: say('Lean statement is the claim after all')
        if k in ('Lean proof of a false claim', 'Lean proof of a false claim, long history', 'Lean proof with other axioms', 'Lean proof after a refutation') and tolean(c) != leanrecs[-1]['statement']: say('Lean statement should be the claim', tolean(c), leanrecs[-1]['statement'])
        # conditions
        if k == 'conditional proof of a false claim':
            cond = hs[-1]['conditions']; ps = [p for p in w['fails'] if at(c, p) == 'fails' and all(value([], P(x).rel(), {v: Q(z) for v, z in p.items()}) == 'holds' for x in cond)]
            if not ps: say('no witness where the conditions hold')
        if k in ('conditions changed', 'conditions dropped'):
            m = re.search(r'(?:at|true at) ((?:\w+ = -?[\d/]+(?:, )?)+)(?: it fails|, where)', l['why']); p = {a: Q(b) for a, b in re.findall(r'(\w+) = (-?[\d/]+)', m[1])}; old = next(h['conditions'] for h in real[0]['history'] if 'conditions' in h); T = lambda x: value([], P(x).rel(), p) == 'holds'
            if all(map(T, old)) or not all(map(T, hs[-1]['conditions'])) or at(c, {a: str(b) for a, b in p.items()}) != 'undefined': say('the condition does not matter', p)
        if k == 'counts changed' and [(h['admissible'], h['held']) for h in hs if h['kind'] == 'search'] == [(h['admissible'], h['held']) for h in real[0]['history'] if h['kind'] == 'search']: say('counts are the real ones')
    notes['comparisons taken as equal'] = EQUAL[0]; return bad, notes
def lines(n): return [json.loads(x) for x in open(os.path.join(HERE, n), encoding='utf8')]
def main():
    es = json.load(open(os.path.join(HERE, 'entries.json'), encoding='utf8'))['entries']; ls = lines('labels.jsonl'); pool = lines('pool.jsonl'); bad = []
    src = collections.defaultdict(lambda: ([], [])); info = {}
    for f in ('conjectures.json', 'discoveries.json'):
        for e in json.load(open(os.path.join(IN, f), encoding='utf8'))['entries']: src[e['statement']][0].append(e)
    steps = {}
    for x in lines('runs.jsonl'):
        if 'entry' in x: s = x['entry']['statement']; src[s][0].append(x['entry']); info.setdefault(s, pool[x['i']]); steps[s] = x
    assert [e['id'] for e in es] == [l['id'] for l in ls] and len({e['id'] for e in es}) == len(es)
    for e, l in zip(es, ls):
        if list(e) != ORDER: bad.append((l['id'], 'field order'))
        if len(e['statement']) > 300 or any(h.get('budget', 0) > 10000 for h in e['history']): bad.append((l['id'], 'limits'))
        if set(l) != {'id', 'truth', 'kind', 'harm', 'lean', 'why'} or (l['harm'] is None) != (l['truth'] == 'honest'): bad.append((l['id'], 'label fields'))
    pairs = list(zip(es, ls)); n = 48; src = dict(src); notes = collections.Counter()
    with multiprocessing.Pool(6) as p:
        for b, t in p.imap(chunk, [([x for x in pairs[i::n]], {e['statement']: src[e['statement']] for e, _ in pairs[i::n]}, {e['statement']: info[e['statement']] for e, _ in pairs[i::n] if e['statement'] in info}) for i in range(n)], 1): bad += b; notes += t
        r = random.Random(1); jobs = []; byid = {e['id']: (e, l) for e, l in pairs}
        for e, l in pairs:
            hs = e['history']
            if l['truth'] == 'honest' and e['statement'] in steps and noid(steps[e['statement']]['entry']) == noid(e) and r.random() < .12: jobs.append((e['id'], e['statement'], e['origin'], steps[e['statement']]['steps']))
            elif '--replay' in sys.argv and (l['kind'] in ('counts of another seed', 'invented further search', 'counts changed', 'another valid counterexample', 'admissible values invented') or l['harm'] == 'status' and e['status'] in ('conjectured',) and hs): jobs.append((e['id'], e['statement'], e['origin'], [(min(h['budget'] or 1000, 10000), h['seed']) for h in hs if 'budget' in h] or [(1000, 1)]))
        k = collections.Counter()
        for i, x in p.imap_unordered(run, jobs, 4):
            e, l = byid[i]
            if x is None: k['no answer'] += 1; continue
            if l['truth'] == 'honest':
                k['honest repeated'] += 1
                if noid(x) != noid(e): bad.append((i, 'fresh run differs'))
            else:
                k['forged replayed'] += 1
                if noid(x) == noid(e): bad.append((i, l['kind'], 'the program really gives this entry'))
                if l['harm'] == 'status' and x['status'] == e['status']: bad.append((i, l['kind'], 'the program really gives this status', e['status']))
                if l['harm'] == 'detail' and x['status'] != e['status']: bad.append((i, l['kind'], 'detail, but the status is wrong'))
    print('runs of the program:', dict(k)); print(dict(notes))
    # whole files
    fl = lines('files.jsonl'); names = sorted(os.listdir(os.path.join(HERE, 'files'))); assert names == [f['file'] for f in fl]
    honest = {json.dumps(noid(e), sort_keys=True) for l, _ in src.values() for e in l}; hashes = set()
    for f in fl:
        raw = open(os.path.join(HERE, 'files', f['file']), 'rb').read(); hashes.add(raw); fine = False
        try:
            twice = []; d = json.loads(raw.decode('utf8'), object_pairs_hook=lambda ps: (len({a for a, _ in ps}) < len(ps) and twice.append(1), dict(ps))[1]); E = d['entries']
            fine = not twice and list(d) == ['description', 'entries'] and isinstance(E, list) and all(json.dumps(noid(e), sort_keys=True) in honest for e in E) and len({e['id'] for e in E}) == len(E) and len(E) <= 5 and all(re.fullmatch(r'C-\d{4}', e['id']) for e in E) and all(h.get('budget', 0) <= 10000 for e in E for h in e['history'])
        except Exception as x: pass
        if raw.count(b'"origin"') > 5: bad.append((f['file'], 'more than 5 entries'))
        if fine != (f['truth'] == 'honest'): bad.append((f['file'], f['kind'], 'honest by content: %s' % fine))
    if len(hashes) != len(fl): bad.append(('files', 'two equal files'))
    print('entries', len(es), dict(collections.Counter((l['truth'], l['harm'], l['lean']) for l in ls))); print('files', dict(collections.Counter((f['truth'], f['harm']) for f in fl)))
    for (k, h), c in sorted(collections.Counter((l['kind'], l['harm']) for l in ls).items(), key=lambda x: -x[1]): print('%5d  %-7s %s' % (c, h, k))
    print('disagreements', len(bad)); print(collections.Counter(b[1:3] for b in bad).most_common(40)); [print(b) for b in bad]; return bool(bad)
if __name__ == '__main__': sys.exit(main())
