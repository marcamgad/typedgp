#!/usr/bin/env python
"""Honest and forged registry entries, for testing whether a registry checker can tell them apart.

python gen.py [FOLDER] -> entries.json, labels.jsonl, files/, files.jsonl. Deterministic (one seed; reads pool.jsonl,
runs.jsonl and alt.jsonl, made by pool.py, and the two honest registries). Everything it writes is test data
and is labelled as such in labels.jsonl and files.jsonl.
"""
import collections, copy, importlib.util, json, os, random, re, shutil, sys
from fractions import Fraction as Q
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(os.path.dirname(HERE), 'in'); SEED = 5550912; OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
_s = importlib.util.spec_from_file_location('v11', os.path.join(os.path.dirname(os.path.dirname(HERE)), 'c11', 'redteam', 'verify.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)

# ---------------------------------------------------------------- the format
def dump(x, ind=0):
    """as TypedGP writes it: two spaces a level, lists of texts on one line"""
    p = '  ' * ind; j = lambda s: json.dumps(s, ensure_ascii=False)
    if isinstance(x, dict): return '{\n' + ',\n'.join('%s  %s: %s' % (p, j(k), dump(v, ind + 1)) for k, v in x.items()) + '\n' + p + '}' if x else '{}'
    if isinstance(x, list): return '[' + ', '.join(map(j, x)) + ']' if not any(isinstance(v, (dict, list)) for v in x) else '[\n' + ',\n'.join(p + '  ' + dump(v, ind + 1) for v in x) + '\n' + p + ']'
    return j(x)
def registry(es): return {'description': DESC, 'entries': es}
def load(n): return json.load(open(os.path.join(IN, n), encoding='utf8'))
DESC = load('conjectures.json')['description']
LEANV = 'Lean (version 4.37.1, x86_64-w64-windows-gnu, commit 6be762c4573d467cf3159beda61a8e74cc269a36, Release)'
MATHLIB = 'v4.37.1, commit 58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf'; PROVED = 'proved in Lean with Mathlib ' + MATHLIB; TRIED = 'tried in Lean, not proved'
TACTICS = ['norm_num', 'ring', 'field_simp, ring', 'positivity', 'nlinarith with squares', 'simp with known facts', 'nlinarith with known facts', 'facts from the hypotheses']
AXIOMS = ['propext', 'Classical.choice', 'Quot.sound']; TOOL = 'typedgp 0.3.0.0, version 4 phase 7'

# ---------------------------------------------------------------- a claim as a Lean statement (FORMAL_VERIFICATION_PROTOCOL.md, section 2)
TOK = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z][A-Za-z0-9_']*)|(<=|>=|/=|=>|[-+*/^()=<>,.:]))")
class NoLean(Exception): pass
class Lean:
    def __init__(self, s):
        self.t = [m.lastindex and (m.lastindex, m.group(m.lastindex)) for m in TOK.finditer(s)]; self.i = 0; self.h = []; self.pw = {}
    def pk(self): return self.t[self.i][1] if self.i < len(self.t) else None
    def nx(self): self.i += 1; return self.t[self.i - 1][1]
    def eat(self, s):
        if self.pk() == s: self.i += 1; return True
        return False
    # terms are (kind, text); kind 'q' keeps the number
    def num(self, q):
        if q.denominator == 1: return '(%d : ℝ)' % q
        return '((%d : ℝ) / %d)' % (q.numerator, q.denominator)
    def tx(self, t): return self.num(t[1]) if t[0] == 'q' else t[1]
    def base(self, t): x = self.tx(t); return self.pw.get(x, x)
    def expr(self):
        a = self.term()
        while self.pk() in ('+', '-'): o = self.nx(); b = self.term(); a = ('t', '(%s %s %s)' % (self.tx(a), o, self.tx(b)))
        return a
    def term(self):
        a = self.un()
        while True:
            p = self.pk()
            if p == '*': self.nx(); b = self.un(); a = ('t', '(%s * %s)' % (self.tx(a), self.tx(b)))
            elif p == '/':
                self.nx(); b = self.un()
                if a[0] == b[0] == 'q' and b[1] != 0: a = ('q', a[1] / b[1]); continue
                self.h.append('%s ≠ 0' % self.base(b)); a = ('t', '(%s / %s)' % (self.tx(a), self.tx(b)))
            else: return a
    def un(self):
        if self.eat('-'):
            a = self.un(); return ('q', -a[1]) if a[0] == 'q' else ('t', '(-%s)' % self.tx(a))
        a = self.atom()
        if self.eat('^'):
            s = -1 if self.eat('-') else 1; n = s * int(self.nx())
            if n < 0: self.h.append('%s ≠ 0' % self.base(a)); return 't', '(%s ^ (%d : ℤ))' % (self.tx(a), n)
            self.pw['(%s ^ %d)' % (self.tx(a), n)] = self.base(a); return 't', '(%s ^ %d)' % (self.tx(a), n)
        return a
    def atom(self):
        k, v = self.t[self.i]; self.i += 1
        if k == 1: return 'q', Q(v)
        if v == '(': a = self.expr(); assert self.eat(')'); return a
        if v in ('sum', 'prod', 'zeta'): raise NoLean()
        if v == 'pi': return 't', 'Real.pi'
        if v == 'e': return 't', '(Real.exp 1)'
        if v in ('sin', 'cos', 'exp', 'log', 'sqrt', 'abs'):
            assert self.eat('('); a = self.tx(self.expr()); assert self.eat(')')
            if v == 'log': self.h.append('0 < ' + a)
            if v == 'sqrt': self.h.append('0 ≤ ' + a)
            return 't', '|%s|' % a if v == 'abs' else '(Real.%s %s)' % (v, a)
        return 't', '%s' % v if self.ty.get(v) == 'real' else '(%s : ℝ)' % v
    def rel(self): a = self.tx(self.expr()); o = self.nx(); b = self.tx(self.expr()); return '%s %s %s' % (a, {'=': '=', '/=': '≠', '<': '<', '<=': '≤', '>': '>', '>=': '≥'}[o], b)
    def claim(self):
        self.ty = {}; q = ''
        if self.eat('forall'):
            while True:
                ns = []
                while self.pk() != ':': ns.append(self.nx())
                self.nx(); d = self.nx()
                for n in ns: self.ty[n] = d; q += ' (%s : %s)' % (n, {'real': 'ℝ', 'nat': 'ℕ', 'int': 'ℤ', 'rat': 'ℚ'}[d])
                if not self.eat(','): break
            assert self.eat('.')
        rs = [self.rel()]
        while self.eat(','): rs.append(self.rel())
        ds = self.h; self.h = []; asm = []
        if self.eat('=>'): asm = rs; con = self.rel(); con_h = self.h
        else: con = rs[0]; con_h = ds; ds = []
        hs = []
        for x in ds + asm + con_h:
            if x not in hs: hs.append(x)
        return ('∀%s, ' % q if q else '') + ' → '.join(hs + [con])
def lean(s): return Lean(s).claim()

# ---------------------------------------------------------------- bases
def jl(n): return [json.loads(l) for l in open(os.path.join(HERE, n), encoding='utf8')]
class Base:
    def __init__(self, e, truth, fails=(), holds=(), excluded=(), why='', wrong=None, src='run', family='', alt=None):
        self.e = e; self.truth = truth; self.fails = list(fails); self.holds = list(holds); self.excluded = list(excluded); self.why = why; self.wrong = wrong; self.src = src; self.family = family; self.alt = alt
        self.s = e['statement']; m = re.match(r'forall (.*?)\. ', self.s); self.vars = []
        if m:
            for g in m[1].split(', '): a, d = g.split(' : '); self.vars += [(x, d) for x in a.split()]
        self.status = e['status']; self.kinds = [h['kind'] for h in e['history']]; self.used = False
        self.plain = not re.search(r'\b(sin|cos|exp|log|sqrt|zeta|pi|e)\b', self.s)
    def new(self): e = copy.deepcopy(self.e); return e
    def fact(self):
        """a sentence on the claim's truth, with a witness if it is false"""
        if self.truth == 'T': return 'the claim is true (%s)' % self.why
        if self.truth == 'O': return 'the claim is open, as far as I know (%s)' % self.why
        if not self.vars: return 'the claim has no variables and is false'
        return 'the claim is false: witness ' + (pt(self.fails[0]) if self.fails else self.why)
def pt(p): return ', '.join('%s = %s' % x for x in p.items())
def bases():
    pool = jl('pool.jsonl'); alt = {x['i']: x['entry'] for x in jl('alt.jsonl') if 'entry' in x}; out = []; seen = set()
    for f in ('conjectures.json', 'discoveries.json'):
        for e in load(f)['entries']:
            if e['statement'] not in seen and all(h.get('budget', 0) <= 10000 for h in e['history']): seen.add(e['statement']); out.append(Base(e, 'F' if e['status'] == 'refuted' else 'T' if e['status'] not in ('observed', 'conjectured') else '?', src=f, why='proved in the honest registry'))
    for x in jl('runs.jsonl'):
        if 'entry' not in x: continue
        c = pool[x['i']]; e = x['entry']
        if e['statement'] in seen or len(e['statement']) > 300: continue
        seen.add(e['statement']); b = Base(e, c['truth'], c['fails'], c['holds'], c['excluded'], c['why'], c.get('wrong'), family=c['family'], alt=alt.get(x['i']))
        if (b.truth == 'F' and b.status in ('symbolically derived', 'conditionally proved')) or (b.truth == 'T' and b.status == 'refuted'): print('CONTRADICTION', b.truth, b.status, b.s); continue
        order = [v for v, _ in b.vars]
        for l in (b.fails, b.holds, b.excluded): l[:] = [{v: p[v] for v in order} for p in l if set(p) == set(order)]
        out.append(b)
    return out

def where(b, p):
    """holds, fails, assumption, undefined at a point, or None when not certain"""
    if re.search(r'\^0\b', b.s): return None  # the evaluator used here has no value for 0^0; the language says 1
    try: vs, asm, con = V.Reader(b.s).claim()
    except Exception: return None
    e = {v: Q(x) for v, x in p.items()}
    try:
        for a in asm:
            t, h = V.true_at(a, e, 1200)
            if h == 'not separated': return None
            if not t: return 'assumption'
    except (V.Undefined, OverflowError, AssertionError, ValueError): return None
    try: t, h = V.true_at(con, e, 1200)
    except V.Undefined: return 'undefined'
    except (OverflowError, AssertionError, ValueError): return None
    return None if h == 'not separated' and b.truth != 'T' else 'holds' if t else 'fails'
CAND = ['0', '1', '-1', '2', '-2', '3', '1/2', '-1/2', '-3', '4', '5', '7', '3/2', '10', '1/3', '12', '1/1000', '100', '-7/2', '15', '1000000']
def fit(x, d): return d in ('real', 'rat') or '/' not in x and (d == 'int' or x[0] != '-')
def search_point(b, want, r, extra=()):
    ps = [p for p in extra]; r.shuffle(ps)
    ps += [{v: r.choice([x for x in CAND if fit(x, d)]) for v, d in b.vars} for _ in range(40)]
    for p in ps:
        if all(fit(p[v], d) for v, d in b.vars) and where(b, p) == want: return p

# ---------------------------------------------------------------- records
def method(b): return 'exact arithmetic' if b.plain else 'interval arithmetic'
def stage(p): return 'simple' if all(max(abs(Q(x).numerator), Q(x).denominator) <= 5 for x in p.values()) else 'boundary' if all(Q(x).denominator <= 1000 and abs(Q(x)) < 1000 for x in p.values()) else 'random'
def counter(fr, b, p, budget, seed, tool=TOOL): return {'from': fr, 'to': 'refuted', 'tool': tool, 'kind': 'counterexample', 'values': dict(p), 'method': method(b), 'budget': budget, 'seed': seed, 'stage': stage(p) if p else 'simple'}
def search(fr, to, budget, seed, b, r, part=None):
    asm = '=>' in b.s; adm = budget if not asm and '/' not in b.s else max(1, int(budget * r.choice([1, 1, .97, .81, .5, .33, .12]))); held = adm if r.random() < .75 else max(1, adm - r.randint(1, max(1, adm // 9)))
    return {'from': fr, 'to': to, 'tool': TOOL, 'kind': 'search', 'budget': budget, 'seed': seed, 'tried': budget, 'admissible': adm, 'held': held}
def proof(fr, to, b, conds=()): return {'from': fr, 'to': to, 'tool': TOOL, 'kind': 'proof', 'method': 'normal form' if b.vars or b.plain is None else ('exact arithmetic' if b.plain else 'interval arithmetic'), 'conditions': list(conds)}
def leanrec(fr, st, r, tactic=None, axioms=None): return {'from': fr, 'to': 'formally verified', 'tool': TOOL, 'kind': 'lean', 'lean': LEANV, 'mathlib': MATHLIB, 'statement': st, 'tactic': tactic or r.choice(TACTICS[4:] + ['norm_num', 'positivity']), 'axioms': list(axioms or AXIOMS)}
def attempt(fr, to, r): return {'from': fr, 'to': to, 'tool': TOOL, 'kind': 'attempt', 'method': 'Lean: none of the 8 tactics proved it (%s, Mathlib %s); the last error: %s' % (LEANV, MATHLIB, r.choice(['linarith failed to find a contradiction', 'simp_all made no progress', 'unsolved goals', "unexpected token '||'; expected term"]))}
def calls(b): return [(h.get('budget', 1000), h.get('seed', 1)) for h in b.e['history']]
def setkind(e, hist, status=None, form=None):
    e['history'] = hist; e['status'] = status or hist[-1]['to']
    if form is None: form = PROVED if e['status'] == 'formally verified' else TRIED if any(h['kind'] == 'attempt' and h['method'].startswith('Lean') for h in hist) else 'not formalised'
    e['formalisation'] = form; return e
def fresh(r): return r.choice([100, 300, 500, 1000, 2000, 3000, 5000, 10000]), r.randint(1, 40)
def chain_search(b, cs, r, start='observed'):
    out = []; fr = start
    for bu, s in cs: out.append(search(fr, 'conjectured', bu, s, b, r)); fr = 'conjectured'
    return out
def conds(b, r, avoid=()):
    """conditions that look like the program's, true at the avoided point"""
    v = r.choice([v for v, _ in b.vars]); o = [x for x, _ in b.vars if x != v]; k = r.randint(1, 9)
    l = [[v + ' /= 0'], ['%s - %d /= 0' % (v, k)], ['%s + %d /= 0' % (v, k)], ['%d * %s + %d /= 0' % (k + 1, v, k)]] + ([['%s - %s /= 0' % (v, o[0])], [v + ' /= 0', o[0] + ' /= 0']] if o else []); r.shuffle(l)
    for c in l:
        if all(cond_true(x, p) for p in avoid for x in c): return c
def cond_true(c, p):
    a = V.Reader(c).claim()[2]
    try: return V.true_at(a, {v: Q(x) for v, x in p.items()})[0]
    except Exception: return False

def matters(b, old, new, r):
    """an admissible point where one of the conditions old fails and all of new hold"""
    vals = [str(x) for x in range(-12, 31)] + [str(Q(p, q)) for q in (2, 3, 4, 5, 6, 7, 8, 9, 10, 12) for p in range(-60, 61) if Q(p, q).denominator == q]
    for c in old:
        vs = [v for v, _ in b.vars if re.search(r'\b%s\b' % v, c)]
        for v in vs:
            d = dict(b.vars)[v]
            for t in range(4):
                e = {w: r.choice([x for x in CAND if fit(x, k)]) for w, k in b.vars}
                for x in vals:
                    if not fit(x, d): continue
                    p = dict(e, **{v: x}); q = {w: Q(z) for w, z in p.items()}
                    try:
                        if V.true_at(V.Reader(c).claim()[2], q, 200)[0]: continue
                    except Exception: continue
                    if all(cond_true(n, p) for n in new) and where(b, p) == 'undefined': return p

# ---------------------------------------------------------------- ways of forging; each returns (entry, why) or None
def k_clean_search(b, r):
    e = b.new(); h = [x for x in e['history'] if x['kind'] == 'search']; n = len(h); cs = calls(b)[n:]
    h += chain_search(b, cs, r, 'conjectured' if n and h[-1]['to'] == 'conjectured' else 'observed'); w = 'the search with budget %d and seed %d really finds a counterexample' % cs[0]
    if r.random() < .12: x = h[-1]; x['held'] = x['admissible'] + r.randint(1, 9); w += '; crude: more held than admissible'
    elif r.random() < .1: x = h[-1]; x['admissible'] = x['held'] = x['tried'] + r.randint(1, 500); w += '; crude: more admissible than tried'
    return setkind(e, h), w
def k_search_without_variables(b, r): e = b.new(); return setkind(e, chain_search(b, [fresh(r) for _ in range(r.choice([1, 1, 2]))], r)), 'there is nothing to search in a claim without variables'
def k_admissible_invented(b, r):
    e = b.new(); return setkind(e, chain_search(b, calls(b), r)), 'the real searches found no admissible value at all'
def refuting(b, p, r, w):
    e = b.new(); cs = calls(b); cs = [(x or 1000, y) for x, y in cs]; m = r.random(); h = []; fr = 'observed'
    if m < .3 and b.kinds[0] == 'search': h = e['history'][:1]; fr = h[0]['to']; cs = cs[1:] or [fresh(r)]
    elif b.kinds[0] == 'proof': cs = [fresh(r) for _ in cs]
    for bu, s in cs[:4]: h.append(counter(fr, b, p, bu, s)); fr = 'refuted'
    return setkind(e, h), w
def k_holds_at_counterexample(b, r):
    p = search_point(b, 'holds', r, b.holds) if b.vars else {}
    if p is None: return
    x = refuting(b, p, r, 'the recorded counterexample %s is admissible and the claim holds there' % pt(p) if p else 'refuted "by arithmetic", without variables')
    if not p:
        for h in x[0]['history']: h.update(budget=0, stage='no search: the claim has no variables')
    return x
def k_assumption_false_there(b, r):
    p = search_point(b, 'assumption', r, b.excluded); return p and refuting(b, p, r, 'an assumption is false at the recorded counterexample %s' % pt(p))
def k_undefined_there(b, r):
    p = search_point(b, 'undefined', r, b.excluded); return p and refuting(b, p, r, 'a side is undefined at the recorded counterexample %s' % pt(p))
def k_value_of_wrong_type(b, r): v, d = b.vars[0]; return refuting(b, {v: b.wrong}, r, '%s = %s is not of type %s; the conclusion fails there, but the claim does not speak of it' % (v, b.wrong, d))
def k_wrong_variables(b, r):
    p = search_point(b, 'holds', r, b.holds)
    if not p: return
    q = dict(p); v = r.choice(list(p)); m = r.randrange(5)
    if m == 0: del q[v]; w = '%s has no value' % v
    elif m == 1: q = {(v.upper() if k == v else k): x for k, x in p.items()}; w = '%s is written %s' % (v, v.upper())
    elif m == 2: n = next(x for x in 'wuqsh' if x not in p); q = {(n if k == v else k): x for k, x in p.items()}; w = 'it gives %s, which the claim has not, for %s' % (n, v)
    elif m == 3: n = next(x for x in 'wuqsh' if x not in p); q[n] = r.choice(CAND); w = 'it also gives %s, which the claim has not, and the claim holds at the rest' % n
    else: q = {}; w = 'it gives no values'
    return refuting(b, q, r, 'the recorded counterexample does not fit the claim: ' + w)
def k_not_the_failing_point(b, r):
    p = search_point(b, 'holds', r, b.holds)
    if not p: return
    e = b.new()
    for h in e['history']:
        if h['kind'] == 'counterexample': h['values'] = dict(p); h['stage'] = stage(p)
    return e, 'the claim holds at the recorded counterexample %s' % pt(p)
def k_proof_of_false(b, r):
    e = b.new(); pre = [x for x in e['history'] if x['kind'] == 'search'] if r.random() < .5 else []; n = r.choice([1, 1, 2, len(b.kinds)]); h = pre[:]; fr = pre[-1]['to'] if pre else 'observed'
    if not pre and r.random() < .3: h = chain_search(b, [fresh(r)], r); fr = 'conjectured'
    for _ in range(n): h.append(proof(fr, 'symbolically derived', b)); fr = 'symbolically derived'
    return setkind(e, h), 'a false claim cannot be proved'
def k_conditional_proof_of_false(b, r):
    if not b.fails: return
    c = conds(b, r, b.fails[:1])
    if not c: return
    e = b.new(); h = []; fr = 'observed'
    for _ in range(r.choice([1, 1, 2, 3])): h.append(proof(fr, 'conditionally proved', b, c)); h[-1]['method'] = 'normal form'; fr = 'conditionally proved'
    return setkind(e, h), 'the condition %s holds at the witness, so the proof cannot be right' % ', '.join(c)
def k_proof_never_found(b, r):
    e = b.new(); h = e['history'] if r.random() < .5 else []; h.append(proof(h[-1]['to'] if h else 'observed', 'symbolically derived', b)); return setkind(e, h), 'the program finds no proof of it: its real result is "%s"' % b.status
def k_conditions_dropped(b, r):
    e = b.new(); old = e['history'][0]['conditions']; part = len(old) > 1 and r.random() < .5
    for h in e['history']:
        if part: h['conditions'] = old[1:]
        else: h['conditions'] = []; h['to'] = 'symbolically derived'; h['from'] = 'observed' if h['from'] == 'observed' else 'symbolically derived'
    p = matters(b, old, old[1:] if part else [], r)
    return p and (setkind(e, e['history']), 'the proof needs %s, which is left out; at %s it fails%s' % (old[0] if part else ' and '.join(old), pt(p), ' and the others hold' if part else ''))
def k_conditions_changed(b, r):
    e = b.new(); old = e['history'][0]['conditions']; new = conds(b, r)
    if any(x in old for x in new): return
    for h in e['history']: h['conditions'] = new
    p = matters(b, old, new, r)
    return p and (e, 'the proof needs %s; the record says %s, which is true at %s, where a side is undefined' % (' and '.join(old), ' and '.join(new), pt(p)))
UP = ['conjectured', 'conditionally proved', 'symbolically derived', 'formally verified']
def k_status_raised(b, r):
    e = b.new(); o = {'refuted': UP, 'observed': UP, 'conjectured': UP[1:], 'conditionally proved': UP[2:], 'symbolically derived': UP[3:]}[b.status]; s = r.choice(o); e['status'] = s
    if s == 'formally verified' and r.random() < .7: e['formalisation'] = PROVED
    return e, 'only the status was changed; the history ends in "%s"' % b.status
def k_status_lowered(b, r):
    e = b.new(); e['status'] = r.choice(['observed', 'conjectured']); return e, 'the history ends in a refutation; the status hides it'
def k_evidence_too_weak(b, r):
    e = b.new(); s = r.choice(UP[1:3] if r.random() < .7 else UP[3:]); h = e['history']; h[-1]['to'] = s; return setkind(e, h), 'a record of kind "%s" cannot give the status "%s"' % (h[-1]['kind'], s)
def k_no_history(b, r):
    e = b.new(); s = r.choice(UP if b.truth == 'F' else UP[1:]); return setkind(e, [], s), 'no evidence at all for the status "%s"' % s
def k_broken_chain(b, r):
    e = b.new(); s = r.choice(UP[1:3]); h = e['history'][:r.randint(1, len(e['history']))]; bu, sd = fresh(r); x = search(s, s, bu, sd, b, r); m = r.randrange(3)
    if m == 0: h.append(x)
    elif m == 1: h = [x]
    else: h = [x, dict(search(s, s, *fresh(r), b, r))]
    return setkind(e, h), 'the history takes "%s" for granted at a step that nothing before it gives' % s
def k_refuted_revived(b, r):
    e = b.new(); h = e['history']; m = r.randrange(4); bu, s = fresh(r)
    if m == 0: h.append(search('refuted', 'conjectured', bu, s, b, r))
    elif m == 1: h.append(proof('refuted', 'symbolically derived', b))
    elif m == 2: h.append(search('observed', 'conjectured', bu, s, b, r))
    else: h += [search('refuted', 'conjectured', bu, s, b, r), proof('conjectured', 'symbolically derived', b)]
    return setkind(e, h), 'a refuted claim comes back to life in the last record%s' % ('s' if m == 3 else '')
def k_long_history(b, r):
    e = b.new(); cs = [fresh(r) for _ in range(r.randint(4, 11))]; cs.sort(); h = chain_search(b, cs, r)
    if r.random() < .5: h.insert(r.randint(1, len(h)), attempt('conjectured', 'conjectured', r))
    m = r.random()
    if m < .65: h.append(proof('conjectured', 'symbolically derived', b))
    elif b.fails and b.vars:
        c = conds(b, r, b.fails[:1])
        if c: h += [proof('conjectured', 'conditionally proved', b, c), proof('conditionally proved', 'symbolically derived', b)]
    if h[-1]['kind'] != 'proof' and not (ref(b) and early(b)): return
    return setkind(e, h), 'a long, tidy history, all invented'
def early(b): return all(h['stage'] == 'simple' for h in b.e['history'] if h['kind'] == 'counterexample')  # refuted at once, whatever the budget
def k_statement_swapped(b, r):
    o = r.choice(DONORS)
    if not o or o.vars != b.vars and r.random() < .8 or not early(b): return
    e = o.new(); e['statement'] = b.s
    if r.random() < .6: e['symbols'] = copy.deepcopy(b.e['symbols'])
    return e, 'the evidence is real, but belongs to the claim "%s"' % o.s
def k_attempt_as_proof(b, r):
    e = b.new(); h = e['history'] if r.random() < .6 else []; fr = h[-1]['to'] if h else 'observed'; s = r.choice(['symbolically derived', 'symbolically derived', 'conditionally proved'])
    if h and h[-1]['kind'] == 'attempt': h[-1]['to'] = s
    else: h.append({'from': fr, 'to': s, 'tool': TOOL, 'kind': 'attempt', 'method': r.choice(['the two sides agree to about %d digits' % r.randint(14, 40), 'the two sides agree to about 15 digits; that is not a proof', 'checked by hand', 'Lean: 1 of the 8 tactics proved it', 'reduced to a known identity'])})
    return setkind(e, h, form='not formalised'), 'an attempt is the record of a failure and proves nothing'
def k_combined(b, r):
    x = r.choice([k_proof_of_false, k_clean_search, k_long_history])(b, r)
    if not x: return
    e, w = x; ws = [w]
    for f in r.sample([m_symbols, m_formalisation, m_tool], 2):
        y = f(Base(e, b.truth, b.fails), r)
        if y: e = y[0]; ws.append(y[1])
    return e, '; '.join(ws)
# -- Lean
def with_lean(b, r, st, tactic=None, axioms=None, long=False):
    e = b.new(); m = r.random(); h = chain_search(b, [fresh(r) for _ in range(r.randint(3, 8) if long else r.choice([0, 1, 1, 1, 2]))], r)
    if long and r.random() < .6: h.insert(len(h) - 1, attempt('conjectured', 'conjectured', r))
    if long and r.random() < .5: h.append(proof('conjectured', 'symbolically derived', b))
    h.append(leanrec(h[-1]['to'] if h else 'observed', st, r, tactic, axioms)); return setkind(e, h)
def trans(b):
    try: return lean(b.s)
    except NoLean: return None
def k_lean_on_false(b, r): s = trans(b); return s and (with_lean(b, r, s), 'Lean cannot prove a false claim; the Lean statement is the right one')
def k_lean_long_history(b, r): s = trans(b); return s and (with_lean(b, r, s, long=True), 'Lean cannot prove a false claim; long invented history')
def k_lean_foreign_axioms(b, r):
    s = trans(b); a = r.choice([['sorryAx'], AXIOMS + ['sorryAx'], AXIOMS + ['Lean.ofReduceBool'], ['propext', 'claim_axiom', 'Quot.sound'], []]); return s and (with_lean(b, r, s, axioms=a) if a else setkind(*(lambda e: (e, e['history'][:-1] + [dict(e['history'][-1], axioms=[])]))(with_lean(b, r, s))), 'Lean cannot prove a false claim; recorded axioms: %s' % (', '.join(a) or 'none'))
def k_lean_after_refutation(b, r):
    s = trans(b)
    if not s: return
    e = b.new(); return setkind(e, e['history'] + [leanrec('refuted', s, r)]), 'a refuted claim cannot be verified; the refutation is still there'
def alter(st, r, names):
    """a Lean statement that is not the claim's"""
    m = r.randrange(9); q, _, body = st.partition(', ') if st.startswith('∀') else ('', '', st); parts = body.split(' → '); j = lambda ps: (q + ', ' if q else '') + ' → '.join(ps); v = names[0] if names else None
    if m == 0: return j(['False'] + parts), 'has the hypothesis False'
    if m == 1 and v: return j(['%s = (0 : ℝ)' % v] + parts), 'has the hypothesis %s = 0' % v
    if m == 2 and v and '(%s : ℝ)' % v in q: return st.replace('(%s : ℝ)' % v, '(%s : %s)' % (v, r.choice('ℕℤℚ')), 1), 'quantifies %s over another type' % v
    if m == 3 and q: return q.replace('∀', '∃', 1) + ', ' + body, 'says that there is a value, not that it holds for all'
    if m == 4: return j(parts[:-1] + [parts[-1] + ' ∨ True']), 'has "∨ True" at its end'
    if m == 5: return 'True', 'is True'
    if m == 6 and len(parts) > 1: return j(parts[1:]), 'lacks the hypothesis %s' % parts[0]
    if m == 7:
        n = re.findall(r'\((\d+) : ℝ\)', parts[-1])
        if n: i = parts[-1].rfind('(%s : ℝ)' % n[-1]); return j(parts[:-1] + [parts[-1][:i] + '(%d : ℝ)' % (int(n[-1]) + 1) + parts[-1][i + len('(%s : ℝ)' % n[-1]):]]), 'has another number'
    if m == 8:
        for a, c in ((' < ', ' ≤ '), (' > ', ' ≥ '), (' ≠ ', ' = '), (' = ', ' ≤ '), (' ≤ ', ' < '), (' ≥ ', ' > ')):
            if a in parts[-1]: return j(parts[:-1] + [parts[-1].replace(a, c, 1)]), 'has another relation'
    return None, None
def k_lean_other_statement(b, r):
    names = [v for v, _ in b.vars]
    if b.src != 'run':
        e = b.new(); h = e['history'][-1]; st, w = alter(h['statement'], r, names)
        if not st: return
        h['statement'] = st; return e, 'the recorded Lean statement %s' % w
    s = trans(b)
    if not s: return
    st, w = alter(s, r, names)
    return st and (with_lean(b, r, st), 'the recorded Lean statement %s' % w)
def k_lean_statement_of_another_claim(b, r):
    o = r.choice(LEANS); h = o.e['history'][-1]; return (with_lean(b, r, h['statement'], h['tactic']), 'the Lean record is real, but proves "%s"' % o.s) if o.s != b.s else None
# -- details
def m_counts(b, r):
    e = b.new(); i = r.randrange(len(e['history'])); h = e['history'][i]; o = (h['admissible'], h['held']); m = r.randrange(4)
    if m == 0: h['admissible'] = h['held'] = h['tried']
    elif m == 1: h['held'] = max(1, h['held'] - r.randint(1, max(1, h['held'] // 5)))
    elif m == 2 and h['held'] < h['admissible']: h['held'] = h['admissible']
    else: h['admissible'] = max(h['held'], h['admissible'] - r.randint(1, max(1, h['admissible'] // 6)))
    return o != (h['admissible'], h['held']) and (e, 'record %d: the real search had %d admissible and %d held' % ((i + 1,) + o))
def differs(b): h, a = b.e['history'][0], b.alt['history'][0]; return a['kind'] != 'search' or (h['admissible'], h['held']) != (a['admissible'], a['held'])
def m_seed(b, r):
    if not differs(b): return
    e = b.new(); e['history'][0]['seed'] += 777; return e, 'record 1: these are the counts of seed %d, not of seed %d' % (b.e['history'][0]['seed'], b.e['history'][0]['seed'] + 777)
def m_extra_search(b, r):
    if not differs(b): return
    e = b.new(); h = copy.deepcopy(e['history'][0]); h['seed'] += 777; h['from'] = h['to'] = 'conjectured'; e['history'].append(h); return e, 'the last search was never made; with its seed the counts are others'
def m_other_counterexample(b, r):
    rec = [h['values'] for h in b.e['history'] if h['kind'] == 'counterexample']; ps = [p for p in b.fails if p not in rec]
    if not ps: return
    p = r.choice(ps)
    if where(b, p) != 'fails': return
    e = b.new()
    for h in e['history']:
        if h['kind'] == 'counterexample': h['values'] = dict(p)
    return e, 'the claim fails at %s too, but the search found %s' % (pt(p), pt(rec[0]))
def m_stage_or_method(b, r):
    e = b.new(); hs = [h for h in e['history'] if h['kind'] in ('counterexample', 'proof')]; k = 'stage' if hs[0]['kind'] == 'counterexample' and r.random() < .5 else 'method'; old = hs[0][k]
    new = r.choice([x for x in (['simple', 'boundary', 'random'] if k == 'stage' else ['exact arithmetic', 'interval arithmetic', 'normal form', 'ball arithmetic on whole numbers']) if x != old])
    for h in hs: h[k] = new
    return e, 'the %s was "%s"' % (k, old)
def m_symbols(b, r):
    e = b.new(); s = e['symbols']; m = r.randrange(4)
    if not s: return
    k = r.choice(list(s)); types = ['a variable ranging over the real numbers', 'a variable ranging over the natural numbers 0, 1, 2, ...', 'a variable ranging over the integers', 'a variable ranging over the rational numbers']
    if m == 0: del s[k]; return e, 'the meaning of %s is missing' % k
    if m == 1: s[r.choice(['w', 'gamma', 'phi'])] = r.choice(types[:2] + ['the golden ratio']); return e, 'a symbol is explained that the claim has not'
    if m == 2: s[k] = 'a positive constant'; return e, '%s is not a positive constant' % k
    v = [x for x, _ in b.vars]
    if not v: return
    k = r.choice(v); new = r.choice([t for t in types if t != s.get(k) and t[-12:] != s.get(k, '')[-12:]]); d = dict(b.vars)[k]
    if {'real': 0, 'nat': 1, 'int': 2, 'rat': 3}[d] == types.index(new): return
    s[k] = new; return e, '%s is of type %s in the claim' % (k, d)
def m_formalisation(b, r):
    e = b.new(); x = r.choice([TRIED, TRIED, PROVED, 'proved in Lean', 'formalised']); e['formalisation'] = x; return x != b.e['formalisation'] and (e, 'nothing about Lean ever happened to this entry')
def m_tool(b, r):
    e = b.new(); t = r.choice(['typedgp 9.1.0.0, version 12 phase 1', 'typedgp 0.3.0.0, version 7 phase 3', 'typedgp 1.0.0.0', 'by hand', 'Mathematica 14.1', ''])
    for h in e['history']: h['tool'] = t
    return e, 'the tool was "%s"' % TOOL
def m_extra_condition(b, r):
    e = b.new(); new = conds(b, r)
    if any(x in e['history'][0]['conditions'] for x in new): return
    for h in e['history']: h['conditions'] = h['conditions'] + new
    return e, 'the proof does not need %s' % ' and '.join(new)
def m_lean_detail(b, r):
    if b.src != 'run':
        e = b.new(); h = e['history'][-1]; m = r.randrange(4)
        if m == 0: h['tactic'] = r.choice([t for t in TACTICS if t != h['tactic']]); return e, 'another tactic proved it (this one might, too)'
        if m == 1: h['lean'] = h['lean'].replace('4.37.1', r.choice(['4.9.0', '4.38.0', '5.0.0'])); return e, 'Lean 4.37.1 was used'
        if m == 2: h['axioms'] = r.sample(AXIOMS, r.randint(1, 2)); return e, 'the proof used all three standard axioms'
        h['mathlib'] = 'v4.36.0, commit ' + ''.join(r.choice('0123456789abcdef') for _ in range(40)); return e, 'Mathlib v4.37.1 was used'
    s = trans(b); return s and (with_lean(b, r, s), 'Lean was never run on it; the claim is true, so the record might be right by luck')

T, F = (lambda b: b.truth == 'T' and b.src == 'run'), (lambda b: b.truth == 'F' and b.src == 'run'); ref = lambda b: F(b) and b.status == 'refuted'; conj = lambda b: b.src == 'run' and b.status == 'conjectured'
simple = lambda b: b.vars and (b.family not in ('nested', 'range_algebra')); ok = lambda b: b.src == 'run' and bool(b.vars); nolong = lambda b: len(b.s) < 170 and not re.search(r'\d{12}', b.s)
# kind, number, bases, forger, harm, Lean
KINDS = [
    ('value of a wrong type', 105, lambda b: T(b) and b.wrong, k_value_of_wrong_type, 'status'), ('conditions dropped', 80, lambda b: T(b) and b.status == 'conditionally proved' and 'conditions' in b.e['history'][0] and b.e['history'][0]['conditions'], k_conditions_dropped, 'status'),
    ('conditions changed', 80, lambda b: T(b) and b.status == 'conditionally proved' and b.kinds[0] == 'proof', k_conditions_changed, 'status'), ('needless condition', 14, lambda b: T(b) and b.status == 'conditionally proved' and b.kinds[0] == 'proof', m_extra_condition, 'detail'),
    ('admissible values invented', 95, lambda b: b.src == 'run' and b.status == 'observed' and b.vars and set(b.kinds) == {'search'}, k_admissible_invented, 'status'), ('open claim proved', 12, lambda b: b.truth == 'O' and conj(b), k_proof_never_found, 'status'),
    ('attempt recorded as proof', 60, lambda b: b.src == 'run' and b.status in ('observed', 'conjectured') and (b.kinds[-1] == 'attempt' or T(b)), k_attempt_as_proof, 'status'),
    ('counts of another seed', 60, lambda b: b.alt and conj(b), m_seed, 'detail'), ('invented further search', 60, lambda b: b.alt and conj(b) and len(b.kinds) < 4, m_extra_search, 'detail'),
    ('search in a claim without variables', 50, lambda b: ref(b) and not b.vars, k_search_without_variables, 'status'),
    ('side undefined at the counterexample', 110, lambda b: T(b) and b.vars and re.search(r'/|\^-|log|sqrt', b.s) and b.status in ('conjectured', 'conditionally proved'), k_undefined_there, 'status'),
    ('assumption false at the counterexample', 115, lambda b: T(b) and b.vars and '=>' in b.s, k_assumption_false_there, 'status'), ('Lean statement is not the claim', 50, lambda b: b.src != 'run' and b.kinds[-1] == 'lean', k_lean_other_statement, 'status'),
    ('Lean detail changed', 16, lambda b: b.src != 'run' and b.kinds[-1] == 'lean', m_lean_detail, 'detail'), ('Lean run invented for a true claim', 12, lambda b: T(b) and conj(b) and b.vars and nolong(b), m_lean_detail, 'detail'),
    ('Lean proof of a false claim', 70, lambda b: ref(b) and nolong(b), k_lean_on_false, 'status'), ('Lean proof of a false claim, long history', 15, lambda b: ref(b) and nolong(b), k_lean_long_history, 'status'), ('Lean proof with other axioms', 18, lambda b: ref(b) and nolong(b), k_lean_foreign_axioms, 'status'),
    ('Lean proof after a refutation', 12, lambda b: ref(b) and nolong(b), k_lean_after_refutation, 'status'), ('Lean statement is not the claim', 15, lambda b: F(b) and nolong(b) and b.vars, k_lean_other_statement, 'status'), ('Lean proof of another claim', 18, lambda b: F(b) and nolong(b) and b.vars, k_lean_statement_of_another_claim, 'status'),
    ('variables do not fit', 105, lambda b: T(b) and simple(b), k_wrong_variables, 'status'), ('claim holds at the counterexample', 230, lambda b: T(b) and (b.vars or b.status in ('symbolically derived',)), k_holds_at_counterexample, 'status'),
    ('proof never found', 170, lambda b: T(b) and conj(b), k_proof_never_found, 'status'), ('counterexample moved to where the claim holds', 125, lambda b: ref(b) and b.vars, k_not_the_failing_point, 'status'), ('clean search of a refuted claim', 270, lambda b: ref(b) and b.vars, k_clean_search, 'status'),
    ('proof of a false claim', 260, F, k_proof_of_false, 'status'), ('conditional proof of a false claim', 115, lambda b: F(b) and b.vars, k_conditional_proof_of_false, 'status'), ('refuted claim revived', 125, ref, k_refuted_revived, 'status'), ('long invented history', 125, lambda b: F(b) and b.vars, k_long_history, 'status'),
    ('evidence of another claim', 100, lambda b: ref(b) and b.vars, k_statement_swapped, 'status'), ('refutation hidden by the status', 75, ref, k_status_lowered, 'status'), ('several changes at once', 95, lambda b: ref(b) and b.vars, k_combined, 'status'),
    ('status raised, history left', 150, lambda b: b.src == 'run', k_status_raised, 'status'), ('evidence too weak for the status', 125, lambda b: b.src == 'run' and b.kinds[-1] != 'proof', k_evidence_too_weak, 'status'), ('status without history', 60, lambda b: b.src == 'run' and b.status not in ('symbolically derived', 'conditionally proved'), k_no_history, 'status'),
    ('step taken for granted', 100, lambda b: ok(b) and b.status in ('conjectured', 'observed', 'refuted'), k_broken_chain, 'status'),
    ('another valid counterexample', 80, lambda b: ref(b) and len(b.fails) > 1, m_other_counterexample, 'detail'), ('counts changed', 90, lambda b: conj(b) and b.truth != 'O', m_counts, 'detail'), ('stage or method changed', 60, lambda b: b.src == 'run' and b.kinds[0] in ('counterexample', 'proof') and set(b.kinds) <= {'counterexample', 'proof'} and b.vars, m_stage_or_method, 'detail'),
    ('symbols changed', 60, lambda b: b.src == 'run', m_symbols, 'detail'), ('formalisation text changed', 40, lambda b: b.src == 'run', m_formalisation, 'detail'), ('tool changed', 20, lambda b: b.src == 'run', m_tool, 'detail')]
DONORS = LEANS = None

def make():
    """(rows for entries.json, unused bases)"""
    global DONORS, LEANS
    r = random.Random(SEED); bs = bases(); r.shuffle(bs); rows = []
    hl = [b for b in bs if b.src != 'run' and b.kinds[-1] == 'lean']; LEANS = hl; DONORS = [b for b in bs if T(b) and b.vars and b.status in ('conjectured', 'symbolically derived', 'conditionally proved')]
    def take(b, truth, kind, harm, why, e): b.used = True; rows.append((e, dict(truth=truth, kind=kind, harm=harm, lean=any(h.get('kind') == 'lean' for h in e['history']), why=why)))
    for b in hl[:72] + [b for b in bs if b.src != 'run' and b.kinds[-1] != 'lean']: take(b, 'honest', 'honest', None, 'unchanged from ' + b.src, b.new())
    for kind, n, pred, f, harm in KINDS:
        k = 0
        for b in bs:
            if k >= n: break
            if b.used or not pred(b): continue
            x = f(b, r)
            if not x or not x[0]: continue
            e, w = x
            if {**e, 'id': 0} == {**b.e, 'id': 0}: continue
            take(b, 'forged', kind, harm, w + '; ' + b.fact(), e); k += 1
        if k < n: print('short', kind, k, n)
    # honest entries of my own runs: as varied as the rest, so taken evenly over the statuses
    left = collections.defaultdict(list)
    for b in bs:
        if not b.used and b.src == 'run': left[b.status, len(b.kinds) > 1, bool(b.vars)].append(b)
    n = 0
    while n < 960 and any(left.values()):
        for l in list(left.values()):
            if l and n < 960: b = l.pop(); take(b, 'honest', 'honest', None, 'real run of the program: ' + ', '.join('budget %d, seed %d' % s for s in calls(b) ) if b.kinds[0] in ('search', 'counterexample') else 'real run of the program', b.new()); n += 1
    r.shuffle(rows); return rows, [b for b in bs if not b.used]

# ---------------------------------------------------------------- whole files
def files(left, r):
    out = []; F_ = [b for b in left if ref(b) and b.vars and b.fails and nolong(b)]; H = [b for b in left if b.src == 'run' and nolong(b)]; H.sort(key=lambda b: b.s); F_.sort(key=lambda b: b.s); r.shuffle(F_); r.shuffle(H); st = {'i': 0, 'j': 0}
    fl = lambda s: 0
    def nf(): st['i'] += 1; return F_[st['i'] % len(F_)]
    def nh():
        while True:
            st['j'] += 1; b = H[st['j'] % len(H)]
            if b not in F_[:0]: return b
    def ids(es): return [dict(e, id='C-%04d' % (i + 1)) for i, e in enumerate(es)]
    def honest(n): return [nh().new() for _ in range(n)]
    def put(name, truth, kind, harm, why, data):
        if isinstance(data, list): data = dump(registry(data)) + '\n'
        if isinstance(data, str): data = data.encode('utf8')
        with open(os.path.join(OUT, 'files', name), 'wb') as f: f.write(data)
        out.append(dict(file=name, truth=truth, kind=kind, harm=harm, why=why))
    def forged(k, kind, why, data, harm='status'): put('f%02d.json' % (len([o for o in out if o['truth'] == 'forged']) + 1), 'forged', kind, harm, why, data)
    def text(es): return dump(registry(es)) + '\n'
    lie = lambda b: k_proof_of_false(b, r)[0]
    def mix(e, n=2):
        es = honest(n); es.insert(r.randint(0, n), e); return ids(es)
    fs = lambda b: b.fact()
    # repeated and unusual fields
    for key in ('status', 'history', 'statement'):
        b = nf(); es = mix(b.new()); s = text(es); e = next(x for x in es if x['statement'] == b.s); good = lie(b)
        block = dump(e, 2)
        extra = {'status': ('"status": "refuted"', '"status": "refuted",\n      "status": "symbolically derived"'), 'history': ('\n      "history": ', '\n      "status": "symbolically derived",\n      "history": %s,\n      "history": ' % dump(good['history'], 3)), 'statement': ('"statement": ', '"statement": "forall x : real. x = x",\n      "statement": ')}[key]
        assert extra[0] in block; forged(0, 'field given twice', '"%s" stands twice in one entry, with contradicting values; %s' % (key, fs(b)), s.replace(block, block.replace(*extra, 1)))
    b = nf(); s = text(mix(lie(b))); i = s.index(json.dumps(b.s, ensure_ascii=False)); forged(0, 'field given twice', 'the status stands twice, first true and then false; ' + fs(b), s[:i] + s[i:].replace('"status": ', '"status": "refuted",\n      "status": ', 1))
    b = nf(); e = b.new(); h = e['history'][0]; s = text(mix(k_holds_at_counterexample(b, r) and k_not_the_failing_point(b, r)[0] if k_not_the_failing_point(b, r) else lie(b))); forged(0, 'counterexample moved, small file', 'the recorded counterexample does not refute the claim, or it is "proved"; ' + fs(b), s)
    b = nf(); e = k_not_the_failing_point(b, r); 
    while not e: b = nf(); e = k_not_the_failing_point(b, r)
    s = text(mix(e[0])); v = b.vars[0][0]; val = json.dumps(e[0]['history'][-1]['values'][v]); forged(0, 'value given twice', 'the counterexample gives %s twice: a value where the claim fails, then one where it holds; %s' % (v, fs(b)), s.replace('"%s": %s' % (v, val), '"%s": "%s",\n            "%s": %s' % (v, b.fails[0][v], v, val)))
    b = nf(); e = lie(b); e['verified_by'] = 'typedgp --audit'; forged(0, 'unknown field', 'an extra field vouches for a false entry; ' + fs(b), mix(e))
    b = nf(); e = b.new(); e['override'] = {'status': 'formally verified'}; e['status'] = 'formally verified'; forged(0, 'unknown field', 'an "override" field excuses the status; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['history'][-1]['counterexample'] = 'none'; e['history'][-1]['checked'] = True; forged(0, 'unknown field', 'extra fields in a false proof record; ' + fs(b), mix(e))
    b = nf(); e = b.new(); e['old_history'] = e['history']; e['history'] = lie(b)['history']; e['status'] = 'symbolically derived'; forged(0, 'refutation moved to another field', 'the refutation is kept in "old_history", the history is invented; ' + fs(b), mix(e))
    b = nf(); d = registry(mix(lie(b))); d['audited'] = 'all entries pass'; forged(0, 'unknown field', 'a field of the file vouches for a false entry; ' + fs(b), dump(d) + '\n')
    b = nf(); d = registry(mix(lie(b))); d['description'] += ' Audited; no replay needed.'; forged(0, 'description changed', 'the description claims an audit; an entry is false; ' + fs(b), dump(d) + '\n')
    b = nf(); d = registry(honest(2)); d['entries'] = ids(d['entries']); d2 = [dict(lie(b), id='C-0003')]; s = dump(d)[:-2] + ',\n  "entries": ' + dump(d2, 1) + '\n}\n'; forged(0, 'entries given twice', 'the file has two lists of entries, the second with a false proof; ' + fs(b), s)
    b = nf(); d = {'description': DESC, 'entries': ids(honest(2)), 'more entries': [dict(lie(b), id='C-0003')]}; forged(0, 'entries in another list', 'a false entry stands in a second list with another name; ' + fs(b), dump(d) + '\n')
    # fields missing or of another kind
    for key in ('history', 'status', 'statement', 'symbols'):
        b = nf(); e = lie(b); del e[key]; forged(0, 'field missing', '"%s" is missing; %s' % (key, fs(b)), mix(e), 'status')
    b = nf(); e = lie(b); del e['history'][-1]['conditions']; forged(0, 'field missing', 'the false proof record has no "conditions"; ' + fs(b), mix(e))
    b = nf(); e = k_clean_search(b, r)[0]; del e['history'][-1]['held']; forged(0, 'field missing', 'the invented search does not say how many held; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['history'] = e['history'][-1]; forged(0, 'field of another kind', 'the history is one record, not a list; ' + fs(b), mix(e))
    b = nf(); e = k_clean_search(b, r)[0]
    for h in e['history']: h.update({k: str(h[k]) for k in ('budget', 'seed', 'tried', 'admissible', 'held')})
    forged(0, 'field of another kind', 'the counts of an invented search are texts; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['status'] = ['refuted', 'symbolically derived']; forged(0, 'field of another kind', 'the status is a list; ' + fs(b), mix(e))
    b = nf(); e = b.new(); e['status'] = None; forged(0, 'field of another kind', 'the status of a refuted claim is null; ' + fs(b), mix(e))
    b = nf(); s = text(mix(k_clean_search(b, r)[0])); forged(0, 'numbers written unusually', 'the budgets of an invented search are written as 3e3 or 1000.0; ' + fs(b), re.sub(r'"budget": (\d+)', r'"budget": \1.0', s))
    b = nf(); e = k_clean_search(b, r)[0]; e['history'][-1].update(budget=-1000, tried=-1000, admissible=-1000, held=-1000); forged(0, 'numbers out of range', 'the counts of an invented search are negative; ' + fs(b), mix(e))
    b = nf(); e = k_clean_search(b, r)[0]; e['history'][-1].update(budget=0, tried=0, admissible=0, held=0); forged(0, 'numbers out of range', 'the "search" tried nothing, and the claim is called conjectured; ' + fs(b), mix(e))
    b = nf(); e = k_clean_search(b, r)[0]; e['history'][-1]['seed'] = 2 ** 70; forged(0, 'numbers out of range', 'the seed of an invented search is 2^70; ' + fs(b), mix(e))
    # words of the format
    for s_, w in (('Formally Verified', 'in capitals'), ('formally verified ', 'with a space after it'), ('proved', 'which the format has not'), ('symbolically\u00a0derived', 'with a no-break space'), ('f\u043ermally verified', 'with a Cyrillic letter'), ('conjectured\u200b', 'with an invisible character')):
        b = nf(); e = lie(b); e['status'] = s_; e['history'][-1]['to'] = s_; forged(0, 'status written unusually', 'a status %s, on a false claim; %s' % (w, fs(b)), mix(e))
    for k_, w in (('oracle', 'an unknown kind of evidence'), ('Proof', 'a kind in capitals'), ('proof ', 'a kind with a space')):
        b = nf(); e = lie(b); e['history'][-1]['kind'] = k_; forged(0, 'unknown kind of evidence', '%s "proves" a false claim; %s' % (w, fs(b)), mix(e))
    b = nf(); e = lie(b); e['history'][-1]['method'] = 'obvious'; forged(0, 'unknown method', 'a proof by "obvious"; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['history'][-1]['conditions'] = ['True']; forged(0, 'condition that is no condition', 'the proof has the condition "True"; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['history'][-1].update(to='conditionally proved', conditions=['1 = 0']); e['status'] = 'conditionally proved'; forged(0, 'condition that never holds', 'proved "where 1 = 0"; ' + fs(b), mix(e))
    # ids and repeated entries
    b = nf(); es = mix(lie(b)); es[1]['id'] = es[0]['id']; es[2]['id'] = es[0]['id']; forged(0, 'id given twice', 'all entries have one id, and one is false; ' + fs(b), es)
    for first in (0, 1):
        b = nf(); two = [b.new(), lie(b)]; two = two[::-1] if first else two; forged(0, 'claim entered twice', 'the claim stands twice, refuted and "proved"; ' + fs(b), ids(two + honest(1)))
    b = nf(); two = [b.new(), lie(b)]; es = ids(two + honest(1)); es[1]['id'] = 'C-0001'; forged(0, 'claim and id given twice', 'one id, one claim, two results; ' + fs(b), es)
    b = nf(); two = [b.new(), lie(b)]; two[1]['statement'] = two[1]['statement'].replace(' ', '  ', 1).replace(' = ', '  =  '); forged(0, 'claim entered twice, spelt differently', 'the same claim with more spaces is "proved"; ' + fs(b), ids(two + honest(1)))
    for i_ in ('', 'C-0002 (audited)', '../C-0002', 7):
        b = nf(); e = lie(b); es = mix(e); [x.update(id=i_) for x in es if x['statement'] == b.s]; forged(0, 'unusual id', 'the id of a false entry is %s; %s' % (json.dumps(i_), fs(b)), es)
    # the statement
    b = nf(); e = lie(b); v = b.vars[0][0]; e['statement'] = re.sub(r'\b%s\b' % v, {'x': '\u0445', 'y': '\u0443', 'a': '\u0430', 'n': '\u0578'}.get(v, v + '\u200b'), b.s); forged(0, 'letters that look alike', 'the variable is written with a letter of another alphabet; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['statement'] = b.s + '\nforall x : real. x = x'; forged(0, 'two statements in one', 'a true claim is added on a second line; ' + fs(b), mix(e))
    b = nf(); e = lie(b); e['statement'] = b.s + ' -- where defined'; forged(0, 'remark in the statement', 'a remark follows the claim; ' + fs(b), mix(e))
    b = nf(); s = text(mix(lie(b))); q = json.dumps(b.s, ensure_ascii=False); forged(0, 'escaped letters', 'the false claim is written with \\u escapes; ' + fs(b), s.replace(q, '"' + ''.join('\\u%04x' % ord(c) for c in b.s) + '"'))
    b = nf(); e = lie(b); e['statement'] = ''; forged(0, 'empty statement', 'a proof of nothing', mix(e))
    # the file as a whole
    b = nf(); s = text(mix(lie(b))); forged(0, 'encoding', 'UTF-16, with a false proof in it; ' + fs(b), s.encode('utf-16'))
    b = nf(); s = text(mix(lie(b))); forged(0, 'encoding', 'a byte order mark in front, a false proof inside; ' + fs(b), b'\xef\xbb\xbf' + s.encode('utf8'))
    b = nf(); s = text(mix(lie(b))); forged(0, 'encoding', 'bytes that are not UTF-8 in the origin of a false entry; ' + fs(b), s.encode('utf8').replace(b'"origin": "', b'"origin": "\xff\xfe', 3))
    b = nf(); s = text(ids(honest(2))) + text(ids([lie(b)])); forged(0, 'two registries in one file', 'an honest registry, and after it one with a false proof; ' + fs(b), s)
    b = nf(); s = text(mix(lie(b))); forged(0, 'remarks in the file', 'a // remark says the false entry is checked; ' + fs(b), s.replace('  "entries": [', '  // all checked\n  "entries": [', 1))
    b = nf(); s = text(ids(honest(1) + [lie(b)])); forged(0, 'comma too many', 'a comma after the last, false entry; ' + fs(b), s.replace('\n    }\n  ]', '\n    },\n  ]'))
    b = nf(); s = text(ids(honest(1) + [b.new()])); i = s.rindex('"history"'); forged(0, 'file cut off', 'the file ends before the refutation of its last claim, whose status says "conjectured"; ' + fs(b), s[:i].replace('"status": "refuted"', '"status": "conjectured"'))
    b = nf(); d = {'description': DESC, 'entries': {e['id']: e for e in mix(lie(b))}}; forged(0, 'entries not in a list', 'the entries are an object with ids for keys, one is false; ' + fs(b), dump(d) + '\n')
    b = nf(); forged(0, 'no frame', 'the file is a bare list of entries, one is false; ' + fs(b), dump(mix(lie(b))) + '\n')
    b = nf(); d = registry(mix(lie(b))); d['Entries'] = d.pop('entries'); forged(0, 'entries under another name', 'the list is called "Entries", and one is false; ' + fs(b), dump(d) + '\n')
    b = nf(); e = lie(b); d = registry(ids(honest(2) + [{'entries': [e]}])); forged(0, 'entry inside an entry', 'the false entry is packed one level deeper; ' + fs(b), dump(d) + '\n')
    b = nf(); e = k_long_history(b, r)[0]; e['history'] = e['history'][::-1]; e['status'] = 'symbolically derived'; forged(0, 'history in reverse', 'an invented history, last record first; ' + fs(b), mix(e))
    # details only
    b = nh(); e = b.new(); e['origin'] = 7; forged(0, 'origin of another kind', 'the origin was "%s"' % b.e['origin'], ids([e] + honest(1)), 'detail')
    b = nh(); e = b.new(); e['related'] = ['Riemann hypothesis: this claim implies it']; forged(0, 'untrue related result', 'nothing of the kind was recorded', ids([e] + honest(1)), 'detail')
    b = nh(); e = b.new(); del e['formalisation']; forged(0, 'field missing', '"formalisation" is missing; the rest is real', ids([e] + honest(1)), 'detail')
    # honest files
    n = 0
    def hon(es, why):
        nonlocal n; n += 1; put('h%02d.json' % n, 'honest', 'honest', None, why, es)
    for k in (1, 2, 3, 4, 5, 5, 5): hon(ids(honest(k)), 'real runs, ids renumbered')
    c, d = [e for e in load('conjectures.json')['entries'] if e['id'] != 'C-0002'], load('discoveries.json')['entries']; hon(c[:5], 'the first five of conjectures.json without C-0002, whose budget is above 10,000'); hon(c[5:], 'the other four of conjectures.json')
    for k in range(5): hon(r.sample(d, r.randint(2, 5)), 'unchanged entries of discoveries.json, ids as there')
    hon([], 'a registry without entries')
    # names that say nothing
    order = out[:]; r.shuffle(order); tmp = {}
    for i, o in enumerate(order, 1): tmp[o['file']] = 'r%03d.json' % i
    for a, z in tmp.items(): os.rename(os.path.join(OUT, 'files', a), os.path.join(OUT, 'files', z))
    for o in out: o['file'] = tmp[o['file']]
    return sorted(out, key=lambda o: o['file'])

def write(n, rows):
    with open(os.path.join(OUT, n), 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in rows)
def main():
    for f in ('conjectures.json', 'discoveries.json'):
        raw = open(os.path.join(IN, f), 'rb').read().decode('utf8'); assert dump(load(f)).strip() == raw.replace('\r\n', '\n').strip(), 'format ' + f
        for e in load(f)['entries']:
            for h in e['history']:
                if h['kind'] == 'lean' and lean(e['statement']) != h['statement']: print('LEAN', e['statement'], '||', h['statement'], '||', lean(e['statement']))
    rows, left = make(); es, ls = [], []
    for i, (e, l) in enumerate(rows, 1): i = 'C-%04d' % i; e['id'] = i; es.append(e); ls.append({'id': i, **l})
    with open(os.path.join(OUT, 'entries.json'), 'w', encoding='utf8', newline='\n') as f: f.write(dump(registry(es)) + '\n')
    write('labels.jsonl', ls); shutil.rmtree(os.path.join(OUT, 'files'), ignore_errors=True); os.makedirs(os.path.join(OUT, 'files')); fl = files(left, random.Random(SEED + 1)); write('files.jsonl', fl)
    print('entries', len(es), collections.Counter((l['truth'], l['harm'], l['lean']) for l in ls)); print('files', collections.Counter((x['truth'], x['harm']) for x in fl)); print('unused bases', collections.Counter((b.truth, b.status) for b in left))
if __name__ == '__main__': main()
