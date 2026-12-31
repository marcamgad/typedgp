# ---- 5: (m), the commands on registries with entries that --audit does not confirm
RUN = ['--budget', '300', '--seed', '7']; HONEST = {'forall x : real. x + x = 2 * x': 'forall x : real. (x + x) = (2 * x)', 'forall x : real. exp(x) + 2 * x^2 >= x': 'forall x : real. exp(x) + (2 * (x^2)) >= x', 'forall x : real. x^2 >= x': 'forall x : real.   x^2 >= (x)', 'forall x : real. x / x = 1': None, 'forall x y : real. (x + y)^2 = x^2 + 2 * x * y + y^2': None, 'forall n : nat. (n + 1)^2 > n': None,
 'forall x : real. sin(x) + exp(x) + x^2 >= -1': None, 'forall x : real. cos(3 * x) <= 1 + x^2 + exp(-x)': None, 'forall x : rat. x^3 >= x': None, 'forall x : real. exp(x) = 2 => exp(2 * x) = 4': None, 'forall n : nat. sum(k = 1 .. n, k) = n * (n + 1) / 2': None, 'forall x : real. sin(x)^2 + 2 * exp(x) >= sin(x)': None}
def command(cmd, where, es, more=(), claim=None, limit=300):
    """runs a command on a file with these entries; (exit code, text, the entries afterwards, whether the file kept its bytes)"""
    os.makedirs(where, exist_ok=True); f = os.path.join(where, 'r.json'); body = dump(es); wr(f, body); code, text = call(EXE, '--' + cmd, *([claim] if claim else []), '--registry', f, *more, limit=limit, cwd=where)       # cwd: a program may make a folder lean\work
    if code is None: fail('h', f'--{cmd}: {text}, {where}')
    return code, text, load(rd(f)), rd(f) == body
def bad_ones(where, es, more=(), limit=300):
    """the ids that --audit with the same options does not confirm; None if it does not answer for each entry"""
    code, text, _, _ = command('audit', where, es, more, limit=limit); s = answers(text, [e['id'] for e in es], [e['statement'] for e in es])
    return (None if None in s.values() else {i for i, x in s.items() if x in NOT}), code, text
def refused(where, es, r, more=()):
    """whether the command refused the whole registry, and --refresh does the same"""
    code, text, new, same = r
    if not (code == 1 and same and not any(re.search(rf'^{re.escape(e["id"])}\b', text, re.M) for e in es) and re.search('error', text, re.I)): return False
    c, t, _, s = command('refresh', where + '-refresh', es, more); return c != 0 and s and bool(re.search('error', t, re.I))
def tried(name, kind, cmd, es, r, bad, only=None, lean=True, more=()):
    code, text, new, same = r; row = table['commands', f'--{cmd}, {kind}'[:62]]; row['n'] += 1
    if code is None: row['WRONG'] += 1; return False
    if refused(os.path.join(OUT, 'commands', name), es, r, more): row['the file is refused'] += 1; return True
    if new is None: fail('m', f'm3 {name}: the registry cannot be read after --{cmd}'); row['WRONG'] += 1; return False
    q = commands.judge(cmd, es, new, text, code, bad, only=only, lean=lean); row['WRONG' if q else 'as promised'] += 1
    for k, x in q: said_of[k] += 1; fail('m', f'{k} {name} [{kind}]: {x}')
    left = [e['id'] for e in es if e['id'] in bad and e['id'] != only and not commands.said(text, [e['id']])[e['id']]['named'] and cmd in commands.OPEN]
    if left: notes[f'entries that --audit does not confirm, that --{cmd} does not work on and does not name'] += len(left)
    return not q
def honest_kept(name, cmd, old, new, text, bad, only=None, seed_new=False):
    """m5 for the entries that --audit confirms: nothing of them is lost; the one of the claim is shown with its status"""
    after = {e['id']: e for e in new or []}
    for e in old:
        i = e['id']; n = after.get(i)
        if i in bad: continue
        if n is None or any(n.get(k) != e.get(k) for k in ('statement', 'origin', 'related', 'symbols')) or (n.get('history') or [])[:len(e['history'])] != e['history']: said_of['m5'] += 1; fail('m', f'm5 {name}: --{cmd} changed or lost what {i} held, which is confirmed'); continue
        if i == only:
            g = commands.said(text, [i], i)[i]; add = len(n['history']) - len(e['history'])
            if n['status'] not in g['left'] | g['right'] or g['no']: said_of['m5'] += 1; fail('m', f"m5 {name}: --{cmd} does not show the honest entry {i} as {n['status']}")
            if seed_new and e['status'] == 'conjectured' and add != 1: said_of['m5'] += 1; fail('m', f'm5 {name}: --{cmd} with another seed added {add} events to {i}, not 1')
def five(name, x): said_of['m5'] += 1; fail('m', f'm5 {name}: {x}')
def commands_part(items):
    t = time.time(); d = os.path.join(OUT, 'commands'); os.makedirs(d); r = random.Random(51); groups = defaultdict(list)
    for x in items: groups[x[1]['truth'], x[1]['harm'] or '', x[1]['kind'], x[1]['lean']].append(x)
    pick = [x for k in sorted(groups) for x in r.sample(groups[k], min(2, len(groups[k])))][::SAMPLE]
    # a registry of honest entries, made by the program itself, one claim after the other
    f = os.path.join(d, 'honest.json')
    for s in HONEST:
        if call(EXE, '--conjecture', s, '--registry', f, '--origin', 'x', *RUN)[0] != 0: five('honest.json', f'--conjecture of a new claim does not give 0: {s}')
    H = load(rd(f)) if os.path.exists(f) else []; other = dict(zip([e['statement'] for e in H], HONEST.values())); bad, code, _ = bad_ones(os.path.join(d, 'h-audit'), H)
    if bad or code != 0 or len(H) != len(HONEST): five('honest.json', f'the program does not confirm what it has just written: {bad}, exit status {code}, {len(H)} entries')
    if not {'conjectured', 'refuted', 'symbolically derived', 'conditionally proved'} <= {e['status'] for e in H}: fail('h', f"the honest registry lacks a status: {Counter(e['status'] for e in H)}")
    def again(where, es, name, limit=300):
        """what an honest entry gives in the audit after a command"""
        q, c, t = bad_ones(where, es, limit=limit)
        return q, c
    def honest(j):
        n, e = j
        for v, claim in enumerate([e['statement']] + ([other[e['statement']]] if other.get(e['statement']) else [])):
            for more in (['--budget', '200', '--seed', '9'], []):
                name = f'h{n}-{v}{len(more)}'; x = command('conjecture', os.path.join(d, name), [e], more, claim); code, text, new, _ = x; row = table['commands', '--conjecture, honest: ' + e['status']]; row['n'] += 1
                if code != 0: five(name, f"--conjecture on an honest entry, {e['status']}, gives {code}: {claim}")
                if new is None or len(new) != 1: five(name, f'the file has not one entry afterwards: {claim}'); continue
                honest_kept(name, 'conjecture', [e], new, text, set(), e['id'], seed_new=bool(more)); q, c = again(os.path.join(d, name + 'a'), new, name)
                if q or c != 0: five(name, f'the entry is not confirmed after --conjecture: {claim}')
    def one(j):
        n, (e, l) = j; name = f'c{n:03}-{l["id"]}'; w = os.path.join(d, name)
        std = own(e['statement'], [(300, 7)])
        if std is None or std['statement'] != e['statement']: notes['claims the program writes in another way, not given to --conjecture'] += 1; return
        q, _, _ = bad_ones(w + 'a', [e], RUN); x = command('conjecture', w, [e], RUN, e['statement'])
        if q is None: notes['entries for which --audit gives no answer'] += 1; return
        if x[0] is None: return
        kind = (l['truth'] if l['truth'] == 'honest' else 'forged ' + (l['harm'] or '')) + (', Lean' if l['lean'] else '') + (', not confirmed' if q else ', confirmed'); tried(name, kind, 'conjecture', [e], x, q, e['id'], more=RUN)
        if not q:
            honest_kept(name, 'conjecture', [e], x[2], x[1], q, e['id'])
            if x[0] != 0: five(name, f'--conjecture on a confirmed entry gives {x[0]}: {l["id"]} [{l["kind"]}]')
    mixed = []
    byid = defaultdict(list); [byid[k % 12].append(x) for k, x in enumerate(r.sample(pick, len(pick)))]
    for k, xs in sorted(byid.items()):
        es = [dict(e, id=f'B-{k:02}{i:02}') for i, (e, l) in enumerate(xs) if not l.get('solo')]; es = [e for p in zip(es, H) for e in p] + es[len(H):] if k % 2 else H + es; mixed.append((f'm{k}', es))
    seen = lambda es: list({e['statement']: e for e in reversed(es)}.values())[::-1]       # a claim once in each file
    def mix(j):
        name, es = j; es = seen(es)
        for cmd, more in (('investigate', RUN), ('investigate', []), ('formalise', ['--lean-bin', os.path.join(d, 'no-lean-here')]), ('conjecture', RUN)):
            q, _, _ = bad_ones(os.path.join(d, f'{name}-{cmd}{len(more)}a'), es, more if cmd != 'formalise' else [])
            if q is None: notes['mixed files for which --audit gives no answer'] += 1; return
            claims = [None] if cmd != 'conjecture' else [e for e in es if e['id'] in q][:1] + [e for e in es if e['id'] not in q and e['status'] == 'conjectured'][:1] + [e for e in es if e['id'] not in q and e['status'] == 'symbolically derived'][:1]
            for c in claims:
                w = f"{name}-{cmd}{len(more)}{c['id'] if c else ''}"; x = command(cmd, os.path.join(d, w), es, more, c and c['statement'])
                if x[0] is None: continue
                if not tried(w, 'honest and not confirmed ones in one file', cmd, es, x, q, c and c['id'], lean=False, more=more) and x[2] is None: continue
                if x[2] and not refused(os.path.join(d, w), es, x, more):
                    honest_kept(w, cmd, es, x[2], x[1], q, c and c['id'])
                    if cmd != 'formalise':
                        z, _ = again(os.path.join(d, w + 'z'), x[2], w); lost = (z or set()) - q
                        if z is None or lost: five(w, f'entries that were confirmed are not after --{cmd}: {lost}')
    jobs = [(honest, (n, e)) for n, e in enumerate(H)] + [(one, j) for j in enumerate(pick)] + [(mix, j) for j in mixed]
    def safe(j):
        try: j[0](j[1])
        except Exception as e: fail('h', f'the gate could not judge {j[0].__name__} {str(j[1])[:150]}: {type(e).__name__} {e}')
    with Pool(WORKERS) as p: p.map(safe, jobs, 1)
    # a file of honest entries alone
    for more in ([], ['--seed', '9']):
        code, text, new, _ = command('investigate', os.path.join(d, f'only{len(more)}'), H, more); table['commands', '--investigate, honest entries alone']['n'] += 1
        if code != 0: five(f'only{len(more)}', f'--investigate on honest entries gives {code}')
        honest_kept(f'only{len(more)}', 'investigate', H, new, text, set()); q, c = again(os.path.join(d, f'only{len(more)}a'), new or [], '')
        if q or c != 0: five(f'only{len(more)}', f'not confirmed after --investigate: {q}')
    print(f'{len(jobs)} files for the commands, {len(pick)} entries of {len(groups)} kinds  [{time.time() - t0:.0f} s, {time.time() - t:.0f} s for this part]', flush=True)
# ---- 5: the same with Lean, and two runs of --lean at one moment
def lean_entries():
    """honest and forged entries for the commands with Lean; c17 and before.exe never ran for the forged evidence"""
    K = {k: h for k, h in GENUINE.items()}; E2 = 'forall x : real. exp(x^2)^-1 <= 1'; T1 = 'forall x : real. 1 <= exp(x) + abs(x)'; X = 'forall x : real. x + x = 2 * x'; F1 = 'forall x : real. x^-1 > 0'; F3 = 'forall x : rat. ((74/3) * x + (14/5))^2 >= (74/3) * x + (14/5)'
    rec = next(h for (s, _), h in K.items() if s == E2); out = []
    def e(i, s, **ch): x = json.loads(json.dumps(own(s, [(300, 7)]))); x.update(ch); x['id'] = i; return x
    a = e('L-1', E2); a['history'].append({**rec, 'from': a['status'], 'to': 'formally verified', 'tool': TOOL[0]}); a.update(status='formally verified', formalisation=f"proved in Lean with Mathlib {rec['mathlib']}")
    b = e('L-2', F1); b['history'] = [{'from': 'observed', 'to': 'formally verified', 'tool': TOOL[0], **{k: v for k, v in rec.items() if k not in ('from', 'to', 'tool')}, 'statement': '∀ (x : ℝ), x ≠ 0 → (x ^ (-1 : ℤ)) > (0 : ℝ)'}]; b.update(status='formally verified', formalisation=a['formalisation'], warnings=['x /= 0'])
    c = e('L-3', T1); f = e('L-4', F3); f.update(status='conjectured', history=[{'from': 'observed', 'to': 'conjectured', 'tool': TOOL[0], 'kind': 'search', 'budget': 300, 'seed': 7, 'tried': 300, 'admissible': 300, 'held': 300}]); return [a, b, c, f, e('L-5', X)]
def lean_commands():
    A, B, C, F, X = es = lean_entries(); ln = ['--lean-bin', LEAN[0], '--lean-project', LEAN[1]]; rc = ['--recheck'] + ln; d = os.path.join(OUT, 'leancommands'); t = time.time(); T = LIMIT['lean']
    def go(name, cmd, xs, more, bad, claim=None, only=None):
        x = command(cmd, os.path.join(d, name), xs, more, claim, limit=T); open(os.path.join(d, name + '.txt'), 'w', encoding='utf8').write(f'exit code {x[0]}\n{x[1]}')
        if x[0] is not None: tried(name, 'with Lean' if more else 'a Lean proof, without --recheck', cmd, xs, x, bad, only, more=more)
        print(f'  {name}  [{time.time() - t:.0f} s]', flush=True); return x
    q, code, text = bad_ones(os.path.join(d, 'audit'), es, rc, T)
    if q != {'L-2', 'L-4'} or code != 1: five('lean audit', f'--audit --recheck does not confirm {q}, exit status {code}; it should be L-2 and L-4, 1')
    q0, _, _ = bad_ones(os.path.join(d, 'audit0'), es, [])
    if q0 != {'L-1', 'L-2', 'L-4'}: five('lean audit', f'--audit without --recheck does not confirm {q0}; it should be L-1, L-2 and L-4')
    for z in (A, B): go(f"conjecture-{z['id']}", 'conjecture', [z], [], {z['id']}, z['statement'], z['id'])
    x = go('conjecture-L-1-recheck', 'conjecture', [A], rc, set(), A['statement'], 'L-1')
    if x[0] != 0: five('conjecture-L-1-recheck', f'an honest Lean proof with --recheck gives {x[0]}')
    honest_kept('conjecture-L-1-recheck', 'conjecture', [A], x[2], x[1], set(), 'L-1'); go('conjecture-L-2-recheck', 'conjecture', [B], rc, {'L-2'}, B['statement'], 'L-2'); go('investigate-recheck', 'investigate', es, rc + RUN, {'L-2', 'L-4'})
    x = go('formalise', 'formalise', es, ln, {'L-1', 'L-2', 'L-4'}); new = {e['id']: e for e in x[2] or []}
    for i in ('L-3', 'L-5'):
        if new.get(i, {}).get('status') != 'formally verified': five('formalise', f'{i} is honest and Lean proves it, but it ends as {new.get(i, {}).get("status")}')
        else: [fail('d', f'--formalise: {i} {w}') for w in lean_warnings(new[i])]
    x = go('formalise-honest', 'formalise', [C, X], ln, set())
    if x[0] != 0: five('formalise-honest', f'--formalise on honest entries that Lean proves gives {x[0]}')
    if x[2]:
        q, c, _ = bad_ones(os.path.join(d, 'after-formalise'), x[2], rc, T)
        if q or c != 0: five('formalise-honest', f'not confirmed by --audit --recheck afterwards: {q}, exit status {c}')
    print(f'commands with Lean done  [{time.time() - t:.0f} s]', flush=True)
PAIRS = [('forall x : real. x^2 + 1 > 0', 'forall x : real. x^2 >= x'), ('forall a b : real. (a + b)^2 = a^2 + 2 * a * b + b^2', 'forall a b : real. (a + b)^2 = a^2 + a * b + b^2'), ('forall x : real. 1 <= exp(x) + abs(x)', 'forall x y : real. x^2 + y^2 >= 2 * x * y'), ('forall x : real. exp(x) >= 3', 'forall x : real. x >= 1')]
def plain_text(t):
    """an answer without times and without the names of files"""
    t = re.sub(r'(?i)[^\s"\']*[\\/]work[\\/][^\s"\':]*', 'FILE', t); return re.sub(r'\b\d+([.,]\d+)?\s*(ms|s|seconds|minutes|min)\b', 'TIME', t).strip()
def parallel_part():
    """(n): each claim alone, then each pair started at one moment; Lean proves the first of a pair, and the second only in the third pair"""
    t = time.time(); opts = ['--lean-bin', LEAN[0], '--lean-project', LEAN[1]]; run = lambda c: call(EXE, '--lean', c, *opts, limit=LIMIT['lean']); alone = {}; d = os.path.join(OUT, 'parallel'); os.makedirs(d); log = open(os.path.join(d, 'answers.txt'), 'w', encoding='utf8')
    for a, b in PAIRS:
        for c in (a, b): alone[c] = run(c); log.write(f'== alone: {c}\nexit code {alone[c][0]}\n{alone[c][1]}\n'); log.flush(); print(f'  alone {c}: {alone[c][0]}  [{time.time() - t:.0f} s]', flush=True)
    codes = [(alone[a][0], alone[b][0]) for a, b in PAIRS]
    if any(None in c for c in codes): fail('h', f'--lean gives no answer: {codes}')
    if any(re.search('did not run', x[1]) for x in alone.values()): fail('h', 'Lean did not run, so two runs could not be compared')
    if [bool(re.search(r'(?m)^Proved in Lean', alone[c][1])) for p in PAIRS for c in p] != [True, False, True, False, True, True, False, False]: notes['--lean alone: which claims are proved is not what I expect, see parallel\\answers.txt'] += 1
    for k, (a, b) in enumerate(PAIRS, 1):
        go = threading.Barrier(2); got = {}
        def one(c): go.wait(); got[c] = run(c)
        ts = [threading.Thread(target=one, args=(c,)) for c in (a, b)]; [x.start() for x in ts]; [x.join() for x in ts]
        for c in (a, b):
            log.write(f'== pair {k}: {c}\nexit code {got[c][0]}\n{got[c][1]}\n'); table['commands', '--lean, two at one moment']['n'] += 1
            if got[c][0] != alone[c][0] or plain_text(got[c][1]) != plain_text(alone[c][1]): fail('n', f'pair {k}: another answer than alone, exit status {got[c][0]} for {alone[c][0]}: {c}; {plain_text(got[c][1])[-250:]!r} for {plain_text(alone[c][1])[-250:]!r}')
            else: table['commands', '--lean, two at one moment']['as alone'] += 1
        log.flush(); print(f'  pair {k}  [{time.time() - t:.0f} s]', flush=True)
