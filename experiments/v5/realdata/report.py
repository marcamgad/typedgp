"""The judgement of the whole study, written before the first run. Rules: docs/REAL_DATA_STUDY.md.
  python report.py real|dry RESULTS > report.md"""
import json, math, os, re, sys
import numpy as np
from judge import Formula, compare, form, holm, lost, predict
from programs import HARD
from run import PROGRAMS, ROOT, jobs
from tables import split
LABEL = dict(typedgp='TypedGP', pysr='PySR', operon='Operon', regression='Regression', boosting='Boosting', mean='Mean', law='Accepted law')

class Block:
    """One program on one held-out block: its residuals and what it said."""
    def __init__(self, t, b, a):
        train, held = split(t, b); y = np.array([t['y'][i] for i in held]); m = math.fsum(t['y'][i] for i in train) / len(train)
        X = {n: np.array([t['X'][i][k] for i in held], float) for k, n in enumerate(t['names'])}; self.formula, v = a.get('formula'), a.get('values')
        if v is not None:
            p = np.array(v, float); bad = ~np.isfinite(p) | (np.abs(p) > 1e100); p[bad] = m; self.missing = int(bad.sum())
        elif self.formula is not None: p, self.missing = predict(self.formula, t['names'], X, m)
        else: p, self.missing = np.full(len(y), m), len(y)
        self.answered = v is not None or self.formula is not None; self.r, self.r0 = p - y, m - y; self.kind = t['blocks'][b][0]; self.seconds = a.get('seconds', a.get('late', {}).get('seconds')); self.note = a['note']
        try: f = Formula(self.formula, t['names']); self.size = f.size; self.input = any(re.search(rf'\b{n}\b', self.formula) for n in t['names'])
        except Exception: self.size = None; self.input = self.answered
        # Two readings of TypedGP's warning, each the stricter one where it is used. The repeated searches print none.
        first = re.search(r'^Best formula : (.*)$', a.get('first') or '', re.M); same = bool(first) and first.group(1).strip() == self.formula; warned = bool(a.get('silent'))
        none = self.formula is not None and not self.input
        self.silent = none or warned and same; self.hushed = none or warned
        d = self.r0 ** 2 - self.r ** 2; self.given = len(d) > 1 and bool(d.mean() > 2 * d.std(ddof=1) / math.sqrt(len(d)))

def error(blocks, which='r'): return float(np.sqrt(np.mean(np.square(np.concatenate([getattr(b, which) for b in blocks])))))
def units(table_errors):
    """The two Chwirut tables are one study: the mean of their errors, which are in the same unit."""
    e = dict(table_errors)
    if 'N.Chwirut1' in e and 'N.Chwirut2' in e: e['N.Chwirut'] = (e.pop('N.Chwirut1') + e.pop('N.Chwirut2')) / 2
    return {k: e[k] for k in sorted(e)}
def verdicts(E):
    """E: part -> program -> unit -> error, for N and G. All numbers that decide anything are made here."""
    out = {}; tests = []
    for part, P in E.items():
        u = sorted(P['typedgp']); v = {p: np.array([P[p][k] for k in u]) for p in P}; ratio = {p: np.median(v[p] / np.maximum(v['mean'], 1e-300)) for p in v}
        better = min(('pysr', 'operon'), key=lambda p: ratio[p]); c = {p: compare(v['typedgp'], v[p]) for p in v if p != 'typedgp'}; n = lost(v['typedgp'], v['regression'])
        out[part] = dict(units=len(u), ratio=ratio, better=better, compare=c, median=c[better]['median_ratio'], lost=n, limit=dict(N=6, G=31)[part]); tests += [(part, p) for p in ('pysr', 'operon')]
    passed = holm([out[a]['compare'][p]['p'] for a, p in tests])
    for (a, p), s in zip(tests, passed): c = out[a]['compare'][p]; c['said'] = 'no difference shown' if not s else 'better at filling gaps on these data' if c['wins'] > c['losses'] else 'worse'
    for o in out.values(): o['S1'] = bool(o['median'] <= 1.10) and not any(o['compare'][p]['said'] == 'worse' for p in ('pysr', 'operon')); o['stop'] = o['lost'] >= o['limit']
    return out

def main(mode, folder, out=print):
    if mode == 'real': from tables import build; T = build(ROOT)
    else: from madeup import build; T = build(1)
    A = {}; order = jobs(T)
    for p, t, b in order:
        f = f'{folder}/jobs/{t}.{b}.{p}.json'
        if not os.path.exists(f): raise SystemExit(f'{f} is missing: the run is not finished')
        A[p, t, b] = json.load(open(f, encoding='utf-8'))
    if len({a['stamp'] for a in A.values()}) != 1: raise SystemExit('results of different code')
    R = {(p, t['id']): [Block(t, b, A[p, t['id'], b]) for b in range(len(t['blocks']))] for t in T for p in PROGRAMS if p != 'law' or t['law'] is not None}
    names = lambda part: [t['id'] for t in T if t['part'] == part]; pick = lambda p, t, k: [b for b in R[p, t] if b.kind == k]
    row = lambda *c: out('| ' + ' | '.join(str(x) for x in c) + ' |'); num = lambda x: f'{x:.4g}'; yes = lambda b: '**met**' if b else '**not met**'
    def head(*c): out(''); row(*c); out('|' + '---|' * len(c))
    E = {part: {p: units({t: error(pick(p, t, 'inside')) for t in names(part)}) for p in PROGRAMS} for part in 'NG' if names(part)}; V = verdicts(E)
    z = names('Z'); right = sum(R['typedgp', t][0].silent for t in z); false = [b.hushed for t in names('N') for b in R['typedgp', t]]
    out('# Verdict'); head('', *[f'{dict(N="NIST", G="SPARC")[k]}' for k in V])
    row('S1, good enough to go on', *[f"{yes(v['S1'])}: median ratio {v['median']:.3f} against {LABEL[v['better']]}, the better rival; at most 1.10 and no comparison lost" for v in V.values()])
    row('Stop rule', *[f"**{'STOP' if v['stop'] else 'not reached'}**: {v['lost']} of {v['units']} lost to the regression; limit {v['limit']}" for v in V.values()])
    out(f'\n- S2, silent without a law: {yes(right >= 0.9 * len(z))}: {right} of {len(z)} (wanted: 90%)\n- S3, not silent for no reason: {yes(sum(false) <= 0.1 * len(false))}: {sum(false)} of {len(false)} blocks of N (at most 10%)')
    for part, v in V.items():
        out(f"\n# {dict(N='NIST', G='SPARC')[part]}"); head('Program', "median of error / mean's error", 'TypedGP wins', 'losses', 'ties', 'median of TypedGP / it', 'p', 'after Holm', 'no answer (blocks)', 'rows without a value')
        for p in PROGRAMS:
            bs = [b for t in names(part) for b in R[p, t]]; c = v['compare'].get(p); tail = [sum(not b.answered for b in bs), sum(b.missing for b in bs)]
            row(LABEL[p], f"{v['ratio'][p]:.3f}", *([c['wins'], c['losses'], c['ties'], f"{c['median_ratio']:.3f}", f"{c['p']:.4f}" if 'said' in c else '', c.get('said', '')] if c else [''] * 6), *tail)
        w = units({t: error(pick('typedgp', t, 'inside')) if not any(b.hushed for b in pick('typedgp', t, 'inside')) else float(np.sqrt(np.mean(np.concatenate([(b.r0 if b.hushed else b.r) ** 2 for b in pick('typedgp', t, 'inside')])))) for t in names(part)})
        out('\nIf a warned answer of TypedGP counts as the mean: ' + '; '.join(f"against {LABEL[p]} {c['wins']} wins, {c['losses']} losses, {c['ties']} ties" for p in ('pysr', 'operon', 'regression') for c in [compare(list(w.values()), [E[part][p][k] for k in w])]))
        for kind, title in (('inside', 'Error on the inside blocks'), ('end', 'Error on the two end blocks, beyond the data')):
            ts = [t for t in names(part) if pick('mean', t, kind)]; out(f'\n## {title}'); head('Table', *[LABEL[p] for p in PROGRAMS])
            for t in ts: row(t[2:], *[num(error(pick(p, t, kind))) for p in PROGRAMS])
            if kind == 'end':
                e = {p: units({t: error(pick(p, t, kind)) for t in ts}) for p in PROGRAMS}; out('\nTypedGP at the ends: ' + '; '.join(f"against {LABEL[p]} {c['wins']} wins, {c['losses']} losses, {c['ties']} ties" for p in PROGRAMS[1:] for c in [compare(list(e['typedgp'].values()), list(e[p].values()))]))
    if names('L'):
        out('\n# The two debated laws (described, not tested)'); head('Table', *[LABEL[p] for p in PROGRAMS])
        for t in names('L'): row(t[2:], *[num(error(R[p, t])) if (p, t) in R and (p != 'law' or R[p, t][0].answered) else 'none' for p in PROGRAMS])
    if z:
        out('\n# Tables without a law: how often each program gave a formula that holds on the held-out block (right: never)'); head('Program', 'shuffled', 'random walks')
        for p in PROGRAMS[:-1]: row(LABEL[p], *[f"{sum(R[p, t][0].given for t in s)} of {len(s)}" for s in ([t for t in z if 'walk' not in t], [t for t in z if 'walk' in t])])
        out('\nTypedGP silent by its own rule: ' + ', '.join(f"{n} {sum(R['typedgp', t][0].silent for t in s)} of {len(s)}" for n, s in (('shuffled', [t for t in z if 'walk' not in t]), ('random walks', [t for t in z if 'walk' in t]))))
    out('\n# The accepted form (NIST, one input; description only)'); F = {p: {} for p in PROGRAMS[:3]}; rows = []
    for t in T:
        if t['part'] != 'N' or len(t['names']) != 1: continue
        x = np.array([r[0] for r in t['X']]); X = {t['names'][0]: np.linspace(x.min(), x.max(), 200)}; noise = t['law']['noise'] / float(np.std(t['y']))
        L = [re.sub(r'\bb(\d)\b', lambda m: f'({s[-1][int(m.group(1)) - 1]!r})', f) for f, s in zip(t['law']['forms'], t['law']['starts'])]
        for p in F:
            for b in R[p, t['id']]:
                s = ['DIFFERENT'] if b.formula is None else [form(b.formula, l, t['names'], X, noise) for l in L]; k = min(s, key=['SAME', 'SAME + SMALL', 'CONTAINS', 'DIFFERENT'].index); F[p][k] = F[p].get(k, 0) + 1
    head('Program', 'SAME', 'SAME + SMALL', 'CONTAINS', 'DIFFERENT'); [row(LABEL[p], *[F[p].get(k, 0) for k in ('SAME', 'SAME + SMALL', 'CONTAINS', 'DIFFERENT')]) for p in F]
    out('\n# Size and time'); head('Program', 'median size', 'largest', 'median seconds', 'longest', 'no answer')
    for p in PROGRAMS:
        bs = [b for (q, _), v in R.items() if q == p for b in v]; s = [b.size for b in bs if b.size]; h = [b.seconds for b in bs if b.seconds is not None]
        row(LABEL[p], int(np.median(s)) if s else '', max(s) if s else '', f'{np.median(h):.1f}', f'{max(h):.1f}', sum(not b.answered for b in bs))
    out('\n# Every answer'); head('Table', 'Block', 'Kind', 'Program', 'Error', "Mean's", 'Size', 'Seconds', 'Formula or note')
    for (p, t), v in sorted(R.items(), key=lambda k: (k[0][1], PROGRAMS.index(k[0][0]))):
        for i, b in enumerate(v): row(t, i, b.kind, LABEL[p], num(error([b])), num(error([b], 'r0')), b.size or '', b.seconds, ('`' + b.formula.replace('|', '/') + '`' if b.formula else ' '.join(b.note.split())[-150:]) + (' **NO RELIABLE LAW**' if p == 'typedgp' and b.hushed else ''))
    return V, R
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); main(sys.argv[1], sys.argv[2])
