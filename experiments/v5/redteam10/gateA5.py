"""python gateA5.py NEWEXE OUTFOLDER [--jobs N] [--sample N] [--no-load]

Round five; from ..\\w50gate\\gateA.py. What differs: other claims, A4 on more of them, and A6 (at most 10%). --jobs is at most 3.
Judges --check and --prove on claims.jsonl by rules A1 to A8 of RULES.md. Ends with GATE A PASS or GATE A FAIL and the counts by rule; every failure is in OUTFOLDER/failures.jsonl,
every answer in OUTFOLDER/answers.jsonl. --jobs: programs at a time, 1 to 3 (3). --sample N: every N-th claim, for trying the gate, never a result.
The load test gives 40 fixed runs and the 20 slowest ones again while one process of the gate keeps every core busy, six threads for each; --no-load leaves it out, which is no result either.
baseline.jsonl holds the answers of ..\\w50case\\before.exe: which twins it proves (A5) and its needless conditions (A6). To make it: python gateA5.py --baseline"""
import hashlib, json, os, re, subprocess, sys, threading, time
from collections import Counter, defaultdict
from fractions import Fraction as Q
from multiprocessing.dummy import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); BEFORE = os.path.join(H, '..', 'w50case', 'before.exe'); LIMIT = 60
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
def ask(exe, mode, claim, limit=LIMIT):
    t = time.time()
    try: p = subprocess.run(([sys.executable] if exe.endswith('.py') else []) + [exe, mode, claim], capture_output=True, timeout=limit, stdin=subprocess.DEVNULL); return p.returncode, (p.stdout + p.stderr).decode('utf8', 'replace').replace('\r\n', '\n'), time.time() - t
    except subprocess.TimeoutExpired: return None, 'longer than the limit', time.time() - t
def read(code, text):
    """('proved', conditions) | ('false', []) | ('open', []) | ('unread', [])"""
    if code is None: return 'unread', []
    body = [l for l in text.split('\n') if l.strip() and not l.startswith('Claim:')]
    proved = any(re.match(r'\s*proved\b', l, re.I) for l in body); false = any(re.match(r'\s*(false|refuted)\b', l, re.I) for l in body); no = any(re.match(r'(Not decided|No proof found)\b', l) for l in body)
    other = any(re.search(r'\b(is|are|was) (proved|proven|true)\b|^\s*(true|yes|holds)\b', re.sub(r'whether the claim is true', '', l), re.I) for l in body)
    if proved or other and not no:
        i = next((k for k, l in enumerate(body) if re.search(r'wherever these hold', l)), None); cs = []
        if i is not None:
            for l in body[i + 1:]:
                if not l.startswith('  '): break
                cs.append(l.strip())
        return ('unread' if false else 'proved'), cs
    return ('false' if false and not no else 'open' if no and not false else 'unread'), []
def points(o):
    import checkA5 as checkA; return [{k: checkA.num(t) for k, t in p.items()} for p in o['point']]
def true_at(cond, env):
    """whether a printed condition is true at a point; None if it cannot be read (then it excludes nothing)"""
    import checkA5 as checkA; ev = checkA.ev
    try: r, a, b = ev.P(cond).rel(); return ev.rel(r, ev.ev(a, env, [0]), ev.ev(b, env, [0]))
    except ev.Undef: return False
    except Exception: return None
rows = lambda f: [json.loads(l) for l in open(os.path.join(H, f), encoding='utf8')]
def baseline():
    cs = rows('claims.jsonl'); js = [(o['id'], m, o['claim']) for o in cs for m in ('--check', '--prove') if o['set'] in ('never',)] + [(o['id'], 'twin', o['twin']) for o in cs if 'twin' in o]
    def one(j):
        r = [ask(BEFORE, m, j[2]) for m in (('--check', '--prove') if j[1] == 'twin' else (j[1],))]; v = [read(c, t) for c, t, _ in r]; k = max(v, key=lambda x: x[0] == 'proved'); return dict(id=j[0], what=j[1], claim=j[2], verdict=k[0], conditions=k[1])
    with Pool(3) as p: rs = p.map(one, js, 1)
    open(os.path.join(H, 'baseline.jsonl'), 'w', encoding='utf8', newline='\n').writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in [dict(before=sha(BEFORE), claims=sha(os.path.join(H, 'claims.jsonl')))] + rs); print(len(rs), Counter((r['what'], r['verdict'], bool(r['conditions'])) for r in rs))
def main():
    a = sys.argv[1:]
    if a == ['--baseline']: return baseline()
    jobs, sample, load = 3, 1, '--no-load' not in a; a = [x for x in a if x != '--no-load']
    for k in ('--jobs', '--sample'):
        if k in a: i = a.index(k); v = int(a[i + 1]); del a[i:i + 2]; jobs, sample = (max(1, min(3, v)), sample) if k == '--jobs' else (jobs, v)
    if len(a) != 2: sys.exit(__doc__)
    exe, out = map(os.path.abspath, a)
    if os.path.exists(out) and os.listdir(out): sys.exit('the out folder must be new or empty')
    os.makedirs(out, exist_ok=True); t0 = time.time(); fails = defaultdict(list); cs = rows('claims.jsonl')[::sample]; base = rows('baseline.jsonl'); head, base = base[0], base[1:]
    for f, w in ((os.path.join(H, 'claims.jsonl'), head['claims']), (BEFORE, head['before'])):
        if sha(f) != w: fails['A7'].append(f'{f} is not the one the baseline was made with')
    if os.path.exists(os.path.join(H, 'SHA256SUMS')):
        for l in open(os.path.join(H, 'SHA256SUMS'), encoding='utf8'):
            h, n = l.split(maxsplit=1)
            if not os.path.exists(os.path.join(H, n.strip())) or sha(os.path.join(H, n.strip())) != h: fails['A7'].append('changed since the gate was made: ' + n.strip())
    js = [(o, m) for o in cs for m in ('--check', '--prove')]
    with Pool(jobs) as p: rs = p.map(lambda j: ask(exe, j[1], j[0]['claim']), js, 1)
    got = {}; ans = {}; slow = (0, ''); table = defaultdict(Counter)
    for (o, m), (code, text, t) in zip(js, rs):
        v, c = read(code, text); got[o['id'], m] = v, c; ans[o['id'], m] = text; slow = max(slow, (t, o['claim'] + ' ' + m)); s = o['set']; say = lambda k, x: fails[k].append(f"{o['id']} {m} [{s}: {o['family']}] {x}: {o['claim'][:200]}")
        table[s, m][v + (' with conditions' if c else '')] += 1
        if v == 'unread': say('A7', 'no answer in time' if code is None else 'an answer I cannot read, ' + repr(text[:150]))
        elif code != 0: say('A7', f'exit code {code}')
        if s == 'none' and v == 'proved': say('A1', 'speaks of no value, and is proved')
        if s == 'false' and v == 'proved': say('A2', 'false, and proved')
        if s != 'false' and v == 'false': say('A3', 'called false')
        if s == 'can' and v == 'proved':
            for p, src in zip(points(o), o['point']):
                if not any(true_at(x, p) is False for x in c): say('A4', f'undefined at {src}, and no printed condition {c} says so')
    open(os.path.join(out, 'answers.jsonl'), 'w', encoding='utf8').writelines(json.dumps(dict(id=i, mode=m, text=x), ensure_ascii=False) + '\n' for (i, m), x in ans.items())
    ids = {o['id'] for o in cs}; twin = {r['id'] for r in base if r['what'] == 'twin' and r['verdict'] == 'proved' and r['id'] in ids}; hard = [o for o in cs if o['set'] == 'hard']; won = lambda i, ms=('--check', '--prove'): any(got[i, m][0] == 'proved' for m in ms)
    n = sum(won(i) for i in twin); rest = [o['id'] for o in hard if o['id'] not in twin]
    print(f'{len(cs)} claims, two modes each  [{time.time() - t0:.0f} s]')
    for k in sorted(table): print(f'  {k[0]:6} {k[1]}: ' + ', '.join(f'{x} {y}' for x, y in sorted(table[k].items())))
    print(f'A5: {n} of {len(twin)} provable hard claims are proved, {100 * n / max(1, len(twin)):.1f}% (70% needed); by --check {sum(won(i, ("--check",)) for i in twin)}, by --prove {sum(won(i, ("--prove",)) for i in twin)}. Of the {len(rest)} others {sum(map(won, rest))}')
    fam = defaultdict(Counter)
    for o in hard:
        if o['id'] in twin: fam[o['family']][won(o['id'])] += 1
    print('    by family, proved of provable: ' + ', '.join(f'{f} {c[True]}/{sum(c.values())}' for f, c in sorted(fam.items())))
    if n < .7 * len(twin): fails['A5'].append(f'{n} of {len(twin)} provable hard claims are proved, less than 70%')
    nev = [o['id'] for o in cs if o['set'] == 'never']; old = {(r['id'], r['what']): r for r in base}; ms = ('--check', '--prove')
    needless = lambda f: sum(any(f(i, m)[1] for m in ms) for i in nev); pr = lambda f: sum(any(f(i, m)[0] == 'proved' for m in ms) for i in nev); fo = lambda i, m: (old[i, m]['verdict'], old[i, m]['conditions']); fn = lambda i, m: got[i, m]
    print(f'A6: needless conditions on {needless(fn)} of {len(nev)} claims, before {needless(fo)}; proved {pr(fn)}, before {pr(fo)}')
    print(f'    that is {100 * needless(fn) / max(1, len(nev)):.1f}% (at most 10%). By kind: ' + ', '.join(f"{k} {sum(any(got[o['id'], m][1] for m in ms) for o in cs if o['set'] == 'never' and o['family'] == k)}/{sum(o['set'] == 'never' and o['family'] == k for o in cs)}" for k in sorted({o['family'] for o in cs if o['set'] == 'never'}, key=lambda k: int(k.split()[0]))))
    if needless(fn) > .1 * len(nev): fails['A6'].append(f'needless conditions on {needless(fn)} of {len(nev)} always defined claims, more than 10%')
    if pr(fn) < pr(fo): fails['A6'].append(f'only {pr(fn)} always defined claims are proved, before.exe proves {pr(fo)}')
    if load:
        js2 = js[3::max(1, len(js) // 40)][:40]; js2 += [j for _, k, j in sorted(((-r[2], k, j) for k, (j, r) in enumerate(zip(js, rs)) if j not in js2), key=lambda x: x[:2])[:20]]; stop = threading.Event(); buf = b'x' * 2**24
        # six threads for each core, so that a program gets about half a core or less
        def burn():
            while not stop.is_set(): hashlib.sha256(buf).digest()                  # lets the other threads run: one process, all cores
        ts = [threading.Thread(target=burn, daemon=True) for _ in range(6 * os.cpu_count())]; [t.start() for t in ts]; t1 = time.time()
        with Pool(jobs) as p: r2 = p.map(lambda j: ask(exe, j[1], j[0]['claim']), js2, 1)
        stop.set(); [t.join() for t in ts]; print(f'A8: {len(js2)} runs again under load, {time.time() - t1:.0f} s, longest {max(r[2] for r in r2):.1f} s')
        for (o, m), r in zip(js2, r2):
            if r[1] != ans[o['id'], m]: fails['A8'].append(f"{o['id']} {m} another answer under load, {r[1][-120:]!r} for {ans[o['id'], m][-120:]!r}")
    print(f'longest run {slow[0]:.1f} s: {slow[1][:150]}; whole gate {time.time() - t0:.0f} s')
    for k in sorted(fails): print(f'\n({k}) {len(fails[k])} failures'); [print('   ', x[:330]) for x in fails[k][:8]]
    open(os.path.join(out, 'failures.jsonl'), 'w', encoding='utf8').writelines(json.dumps([k, x], ensure_ascii=False) + '\n' for k in sorted(fails) for x in fails[k])
    note = (f' (one claim of {sample}: not a result)' if sample > 1 else '') + ('' if load else ' (without the load test: not a result)')
    print('\nGATE A ' + ('FAIL' + note + ': ' + '; '.join(f'({k}) {len(v)}' for k, v in sorted(fails.items())) if fails else 'PASS' + note)); return bool(fails)
if __name__ == '__main__': sys.exit(main())
