# ---- 6: the new cases of rule (m), and m6: the commands on entries with one detail altered, alone, between honest ones, and in mixed files
HON6 = {'forall x : real. exp(x) + x^4 >= x': 'conjectured', 'forall x : real. exp(x) = 7 => exp(2 * x) = 49': 'observed', 'forall x : real. (x + 5)^2 = x^2 + 10 * x + 25': 'symbolically derived', 'forall x : real. (x - 2) / (x - 2) = 1': 'conditionally proved', 'forall x : rat. x^2 >= 5 * x': 'refuted', 'forall x : real. sin(2 * x) + x^2 + exp(-x) >= -1': 'conjectured'}
NEWCLAIM = 'forall x : real. exp(-x) + 2 * x^4 >= -x'; field_of = lambda l: ('Lean: ' if l['lean'] else '') + l['kind'].replace('Lean, ', '').split(':')[0]
def six(name, x): said_of['m6'] += 1; fail('m', f'm6 n6 {name}: {x}')
def worked(name, cmd, old, new, text, bad, only=None, run=(300, 7)):
    """m6: each entry that --audit confirms got its work done and is shown"""
    after = {e['id']: e for e in new or []}
    for e in old:
        i = e['id']; n = after.get(i)
        if i in bad or n is None or any(h['kind'] == 'lean' for h in e['history']): continue       # lost entries are reported by honest_kept
        if (cmd == 'investigate' or i == only) and e['status'] in ('observed', 'conjectured'):
            add = n['history'][len(e['history']):]
            if [(h.get('budget'), h.get('seed')) for h in add] != [run]: six(name, f"--{cmd} added {[(h.get('kind'), h.get('budget'), h.get('seed')) for h in add]} to {i} [{e['status']}], which is confirmed, not one event for {run}")
        if i == only:
            g = commands.said(text, [i], i)[i]
            if n['status'] not in g['left'] | g['right'] or g['no']: six(name, f"--{cmd} does not show {i}, which is confirmed, as {n['status']}")
def new_commands(items):
    t = time.time(); d = os.path.join(OUT, 'commands6'); os.makedirs(d); f = os.path.join(d, 'honest.json'); p = lambda n: os.path.join(d, n)
    for s in HON6:
        if call(EXE, '--conjecture', s, '--registry', f, '--origin', 'x', '--budget', '300', '--seed', '5')[0] != 0: six('honest.json', f'--conjecture of a new claim does not give 0: {s}')
    H = load(rd(f)) if os.path.exists(f) else []; q, c, _ = bad_ones(p('h-audit'), H)
    if [e['status'] for e in H] != list(HON6.values()): fail('h', f"n6: the honest entries come out as {[e['status'] for e in H]}")
    if q or c != 0: six('honest.json', f'the program does not confirm what it has just written: {q}, exit status {c}')
    H = [dict(e, id=f'H-{k}') for k, e in enumerate(H, 1)]; h1, h2 = H[0], H[1]
    def run(name, kind, cmd, es, more, bad, claim=None, only=None):
        """one command, judged by m1 to m6; True if nothing is wrong"""
        r = (300, 7) if more == RUN else (3000, 1); x = command(cmd, p(name), es, more, claim); code, text, new, _ = x
        if code is None or not tried('n6-' + name, 'new, ' + kind, cmd, es, x, bad, only, lean=False, more=more if cmd != 'formalise' else ()) and new is None: return
        if refused(p(name), es, x, more if cmd != 'formalise' else ()): return
        honest_kept('n6-' + name, cmd, es, new, text, bad, only)
        if cmd == 'formalise': return
        worked(name, cmd, es, new, text, bad, only, r); works = lambda e: e['id'] == only or cmd == 'investigate'
        if code != 0 and not any(e['id'] in bad and works(e) for e in es) and not any(g['named'] for i, g in commands.said(text, list(bad)).items()): six(name, f'--{cmd} gives {code}, and says nothing about an entry that is not confirmed')
        if not bad or len(es) > 3:
            z, c, _ = bad_ones(p(name + 'z'), new, more); lost = (z or set()) - bad
            if z is None or lost: six(name, f'entries that were confirmed are not after --{cmd}: {lost}')
    def refuses(where, es, more): code, text, new, same = command('audit', where, es, more); return code == 1 and same and bool(re.search('error', text, re.I)) and not re.search(rf'\b({commands.ST})\b', text)
    NOLEAN = ['--lean-bin', p('no-lean-here')]
    def one(j):
        k, (e, l) = j; n = f'{l["id"]}'; q, _, _ = bad_ones(p(n + 'a'), [e], RUN); trio = [h1, e, h2]; q3, _, _ = bad_ones(p(n + 'b'), trio, RUN)
        if q is None and l.get('solo') and refuses(p(n + 'a'), [e], RUN) and refuses(p(n + 'b'), trio, RUN): q, q3 = {e['id']}, {x['id'] for x in trio}; notes['new entries for which --audit refuses the whole file'] += 1       # then every command must refuse it, or call all of them NOT CONFIRMED
        if q is None or q3 is None: six(n, '--audit does not name each entry'); return
        if q3 != q and len(q3) < 3: six(n, f'--audit says {q or "confirmed"} of the entry alone, and {q3} among honest ones')
        what = f"{field_of(l)}, " + ('not confirmed' if q else 'confirmed')
        run(n + '-c', what, 'conjecture', [e], RUN, q, e['statement'], e['id']); run(n + '-i', what, 'investigate', trio, RUN, q3); run(n + '-f', what, 'formalise', trio, NOLEAN, bad_ones(p(n + 'g'), trio)[0] or q3)
        if k % 3 == 0: run(n + '-j', what, 'investigate', [e], RUN, q)
    groups = defaultdict(list); [groups[l['base']].append((e, l)) for e, l in items if not l.get('solo')]; r = random.Random(58); [r.shuffle(v) for v in groups.values()]
    files = [[v[k][0] for v in groups.values() if k < len(v)] for k in range(max(map(len, groups.values())))][::SAMPLE]
    def mixed(j):
        k, es = j; r = random.Random(k); r.shuffle(es); es = [x for p2 in zip(es, H) for x in p2] + es[len(H):] + H[len(es):]; n = f'mix{k}'; q, _, _ = bad_ones(p(n + 'a'), es, RUN); q0, _, _ = bad_ones(p(n + 'b'), es)
        if q is None or q0 is None: six(n, '--audit does not name each entry'); return
        kind = 'mixed file'; run(n + '-i', kind, 'investigate', es, RUN, q); run(n + '-f', kind, 'formalise', es, NOLEAN, q0)
        if k % 4 == 0: run(n + '-i0', kind, 'investigate', es, [], q0)
        for e in [H[k % len(H)]] + [e for e in es if e['id'] in q][:2]: run(f"{n}-c{e['id']}", kind, 'conjecture', es, RUN, q, e['statement'], e['id'])
        x = command('conjecture', p(n + '-new'), es, RUN, NEWCLAIM); code, text, new, _ = x; table['commands', '--conjecture, new, a new claim in a mixed file']['n'] += 1
        if code is None: return
        for a, b in commands.judge('conjecture', es, [e for e in new or [] if e['statement'] != NEWCLAIM], text, 1, q): said_of[a] += 1; fail('m', f'{a} n6-{n}-new: {b}')
        got = [e for e in new or [] if e['statement'] == NEWCLAIM]
        if len(got) != 1 or got[0]['status'] not in text or code != 0: six(n + '-new', f'a new claim is not recorded and shown: exit status {code}, {len(got)} entries, {text[:150]!r}')
    def alone(_):
        # m6: a file of honest entries alone
        q, c, text = bad_ones(p('only-a'), H); s = answers(text, [e['id'] for e in H], [e['statement'] for e in H])
        if c != 0 or s != {e['id']: e['status'] for e in H}: six('only', f'--audit on honest entries gives {c}, {s}')
        c, text, new, same = command('refresh', p('only-r'), H)
        if c != 0 or not same: six('only', f'--refresh on confirmed honest entries gives {c}, the file {"kept its bytes" if same else "was changed"}')
        for more in (RUN, [], ['--budget', '150', '--seed', '9']):
            r = (300, 7) if more == RUN else (3000, 1) if not more else (150, 9)
            for cmd, e in [('investigate', None)] + [('conjecture', e) for e in H]:
                n = f"only-{cmd[:1]}{r[0]}{e['id'] if e else ''}"; c, text, new, _ = command(cmd, p(n), H, more, e and e['statement']); table['commands', f'--{cmd}, new, honest entries alone']['n'] += 1; o = e and e['id']
                if c != 0: six(n, f'--{cmd} on honest entries gives {c}')
                honest_kept('n6-' + n, cmd, H, new, text, set(), o); worked(n, cmd, H, new, text, set(), o, r); z, c, _ = bad_ones(p(n + 'z'), new or [])
                if z or c != 0: six(n, f'not confirmed after --{cmd}: {z}')
    jobs = [(alone, 0)] + [(mixed, j) for j in enumerate(files)] + [(one, j) for j in enumerate(items[::SAMPLE])]
    def safe(j):
        try: j[0](j[1])
        except Exception as e: fail('h', f'n6: the gate could not judge {j[0].__name__} {str(j[1])[:150]}: {type(e).__name__} {e}')
    with Pool(WORKERS) as pool: pool.map(safe, jobs, 1)
    print(f'{len(jobs)} jobs for the commands on the new cases  [{time.time() - t0:.0f} s, {time.time() - t:.0f} s for this part]', flush=True)
def new_lean_commands(items):
    """(m) with Lean, for the new cases: altered Lean proofs with --recheck, and --formalise with a choice of altered entries beside one honest claim that Lean proves"""
    ln = ['--lean-bin', LEAN[0], '--lean-project', LEAN[1]]; rc = ['--recheck'] + ln; d = os.path.join(OUT, 'leancommands6'); t = time.time(); T = LIMIT['lean']; S = [(e, l) for e, l in items if l['lean']]; es = [e for e, _ in S]
    def go(name, kind, cmd, xs, more, bad, claim=None, only=None):
        x = command(cmd, os.path.join(d, name), xs, more, claim, limit=T); open(os.path.join(d, name + '.txt'), 'w', encoding='utf8').write(f'exit code {x[0]}\n{x[1]}')
        if x[0] is not None: tried('n6-' + name, 'new, ' + kind, cmd, xs, x, bad, only, more=more); honest_kept('n6-' + name, cmd, xs, x[2], x[1], bad, only)
        print(f'  {name}  [{time.time() - t:.0f} s]', flush=True); return x
    q, _, _ = bad_ones(os.path.join(d, 'audit'), es, rc, T)
    if q is None: six('lean audit', '--audit --recheck does not name each entry'); return
    for e, l in S:
        if e['id'] in q and l['truth'] == 'honest': six('lean audit', f"{e['id']}, an honest Lean proof, is not confirmed with --recheck")
        if e['id'] not in q and l['m7']: said_of['m7'] += 1; fail('m', f"m7 {e['id']} [{l['kind']}] is confirmed with --recheck")
    for e, l in S:
        if l['truth'] == 'honest' or l['m7'] and ('added' in l['kind'] or 'removed' in l['kind'] or "'not form" in l['kind']):
            x = go('recheck-' + e['id'], 'Lean, --recheck', 'conjecture', [e], rc, q & {e['id']}, e['statement'], e['id'])
            if e['id'] not in q and x[0] != 0: six('recheck-' + e['id'], f'--conjecture --recheck on a confirmed Lean proof gives {x[0]}')
    go('recheck-investigate', 'Lean, --recheck', 'investigate', es, rc + RUN, q); pick = {}
    for e, l in items:
        if not l['lean'] and not l.get('solo') and l['truth'] == 'forged' and field_of(l) in ('formalisation', 'warnings', 'symbols', 'search'): pick.setdefault((l['was'], field_of(l)), e)
    X = json.loads(json.dumps(own('forall x : real. x + x = 2 * x', [(300, 5)]))); X['id'] = 'H-X'; xs = [X] + list(pick.values()); z, _, _ = bad_ones(os.path.join(d, 'audit-f'), xs); z = z or set(); xs = [X] + [e for e in xs[1:] if e['id'] in z]       # only those that --formalise must leave alone
    x = go('formalise', 'with Lean', 'formalise', xs, ln, z); n = {e['id']: e for e in x[2] or []}.get('H-X', {})
    if n.get('status') != 'formally verified': six('formalise', f"a claim that Lean proves ends as {n.get('status')}, among entries that are not confirmed")
    x = go('formalise-honest', 'with Lean', 'formalise', [X], ln, set())
    if x[0] != 0 or (x[2] or [{}])[0].get('status') != 'formally verified': six('formalise-honest', f'--formalise on an honest claim that Lean proves gives {x[0]}')
    print(f'commands with Lean on the new cases done  [{time.time() - t:.0f} s]', flush=True)
def certify():
    """--certify by its documented behaviour: what it records is confirmed; run again on the same file with one entry altered it obeys m1 to m4; with nothing altered it gives what it gave"""
    d = os.path.join(OUT, 'certify'); os.makedirs(d); t = time.time(); ln = ['--lean-bin', LEAN[0], '--lean-project', LEAN[1]]; rc = ['--recheck'] + ln; T = LIMIT['lean']; tab = os.path.join(d, 'table.txt'); r = random.Random(3); xs = [r.randint(-40, 40) / 10 for _ in range(60)]
    open(tab, 'w').write('\n'.join(f'{x} {2 * x * x + 3}' for x in xs) + '\n')
    def go(name, body):
        w = os.path.join(d, name); os.makedirs(w); f = os.path.join(w, 'r.json')
        if body: wr(f, body)
        code, text = call(EXE, '--certify', '--data', tab, '--vars', 'x', '--registry', f, '--quiet', *ln, limit=T, cwd=w); open(os.path.join(d, name + '.txt'), 'w', encoding='utf8').write(f'exit code {code}\n{text}'); print(f'  certify, {name}  [{time.time() - t:.0f} s]', flush=True); table['commands', '--certify, new']['n'] += 1
        return code, text, load(rd(f)) if os.path.exists(f) else None, f
    code, text, es, f = go('first', None)
    if code is None or not es: fail('h', f'n6-certify: the first run records nothing, exit status {code}: {text[-300:]!r}'); return
    q, c, _ = bad_ones(os.path.join(d, 'audit'), es, rc, T)
    if q or c != 0: six('certify', f'what --certify recorded is not confirmed by --audit --recheck: {q}, exit status {c}')
    if (code == 0) != all(e['status'] == 'formally verified' for e in es): six('certify', f"exit status {code}, and the statements are {Counter(e['status'] for e in es)}")
    code2, text2, es2, _ = go('again', dump(es)); q, c, _ = bad_ones(os.path.join(d, 'audit2'), es2 or [], rc, T)
    if code2 != code: six('certify', f'a second run on the same registry gives {code2}, the first gave {code}')
    if q or c != 0 or len(es2 or []) < len(es): six('certify', f'after a second run the audit does not confirm {q}, exit status {c}, {len(es2 or [])} entries')
    for name, ch in (('formalisation', dict(formalisation='formalised')), ('warnings', dict(warnings=(es[0].get('warnings') or []) + ['x /= 77']))):
        old = [{**es[0], **ch}] + es[1:]; i = es[0]['id']; code3, text3, new, _ = go(name, dump(old)); n = {e['id']: e for e in new or []}.get(i); g = commands.said(text3, [i])[i]; bad = []
        if code3 is None: fail('h', f'n6-certify: {name}: {text3}'); continue
        if g['left'] | g['right']: bad.append(('m1', f'{i} is not confirmed, and --certify shows it as {g["left"] | g["right"]}'))
        if g['named'] and not g['no']: bad.append(('m2', f'--certify names {i} and does not say NOT CONFIRMED'))
        if n != old[0]: bad.append(('m3', f'--certify changed {i}, which is not confirmed'))
        if sum(e['statement'] == old[0]['statement'] for e in new or []) != 1: bad.append(('m3', f'--certify leaves {sum(e["statement"] == old[0]["statement"] for e in new or [])} entries for the claim of {i}'))
        if code3 != 1: bad.append(('m4', f'--certify gives {code3}, not 1'))
        table['commands', '--certify, new']['WRONG' if bad else 'as promised'] += 1
        for a, b in bad: said_of[a] += 1; fail('m', f'{a} n6-certify-{name}: {b}')
    print(f'--certify done  [{time.time() - t:.0f} s]', flush=True)
