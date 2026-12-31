"""Makes gate4.py from ..\\w49gate3\\gate3.py by the replacements below, each of which must fit exactly once. This is the whole difference; the new lines are marked "# 4:"."""
import os, re
H = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(H, '..', 'w49gate3', 'gate3.py'), encoding='utf8').read()
def r(a, b, n=1):
    global s; assert s.count(a) == n, (s.count(a), a); s = s.replace(a, b)
r('"""python gate3.py NEWEXE OUTFOLDER', '''"""python gate4.py NEWEXE OUTFOLDER''')
r('Round three of ..\\\\w49gate\\\\gate.py. It judges', '''Round four. The rules are in RULES.md, fixed before the data. It judges all of gate3.py and the new entries here (cases4.jsonl).
WHAT DIFFERS FROM gate3.py, and no other rule changes:
 (d) a fresh file of c17-typedgp.exe need no longer be matched exactly: R1, R2 and R3 of RULES.md are allowed, and differ.py decides them without asking the program.
 (c) an honest entry that c17 confirms may be not confirmed before --refresh, if the refresh then changes it by R1 to R3 only and it is confirmed afterwards; and an
     honest outdated entry may be confirmed at once, if what it holds differs from c17's fresh file by R1 to R3 only and the program makes the same today, (k).
 (a) a forged "status" entry whose evidence is right by R1 to R3, and which the program makes again itself, has a true status and is counted apart, not as a failure.
 (k) new: a confirmed entry of a claim that R1 to R3 can touch holds exactly what the program writes into a fresh file for the same runs.
 Lean: C-9242 (a real proof, then an invented note that its own tactic failed) must now be refused before --refresh; "want" has the new values caught, gone and open.

What gate3.py said of itself:
Round three of ..\\\\w49gate\\\\gate.py. It judges''')
r("HERE = os.path.dirname(os.path.abspath(__file__)); TWO", "HERE = os.path.dirname(os.path.abspath(__file__)); THREE = os.path.join(os.path.dirname(HERE), 'w49gate3'); sys.dont_write_bytecode = True; import differ       # 4:\nTWO")
r("for where in (OLD, TWO, HERE):", "for where in (OLD, TWO, THREE, HERE):       # 4:")
r("rows('known-proofs.jsonl', HERE)", "rows('known-proofs.jsonl', THREE)"); r("os.path.join(HERE, 'cases.jsonl')", "os.path.join(THREE, 'cases.jsonl')"); r("rows('case-labels.jsonl', HERE)", "rows('case-labels.jsonl', THREE)")
r("olditems = items; items = items + cases\n", """olditems = items; cases4 = list(zip(map(json.loads, marks(os.path.join(HERE, 'cases4.jsonl')).splitlines()), rows('case4-labels.jsonl', HERE))); assert all(e['id'] == l['id'] for e, l in cases4)       # 4:
for _, l in cases:       # 4: the one expectation of gate3.py that changes; see README.md
    if l['id'] == 'C-9242': assert l['want'] == 'proved'; l['want'] = 'caught'
cases = cases + cases4; items = items + cases; differ.load_rises(os.path.join(HERE, 'rises.jsonl'))       # 4:
""")
r("lean_part(olditems, cases)", "lean_part(olditems, cases)", 1)
# ---- (k), and what became right
r("def after(old, new, was, now, l, default=(3000, 1)):", '''# 4: the program's own fresh file, and the entries that R1 to R3 let differ from c17's
owns = {}; became = Counter(); usedby = Counter()
def own(statement, steps):
    key = statement, tuple(steps)
    with lock:
        if key in owns: return owns[key]
        counter[0] += 1; d = os.path.join(OUT, 'fresh', str(counter[0]))
    os.makedirs(d); f = os.path.join(d, 'r.json'); r = None
    for b, s in steps:
        if call(EXE, '--conjecture', statement, '--registry', f, '--origin', 'x', '--budget', b, '--seed', s, limit=300)[0] != 0: break
    else:
        if steps: r = json.loads(rd(f))['entries'][0]
    shutil.rmtree(d, ignore_errors=True)
    with lock: owns[key] = r
    return r
evidence = lambda hs: [h for h in hs or [] if isinstance(h, dict) and not (h.get('kind') == 'attempt' and str(h.get('method')).startswith('Lean:'))]
steps_of = lambda hs, default=(3000, 1): [(h['budget'], h['seed']) if 'budget' in h and 'seed' in h else default for h in hs]
def touchable(e):
    hs = evidence(e.get('history')); s = e.get('statement')
    return s in differ.RISES or any(h.get('kind') == 'search' for h in hs) and differ.long_numbers(s) or any(h.get('kind') == 'proof' for h in hs) and bool(droppable(s))
drops = {}
def droppable(s):
    if s not in drops: x = fresh(s, [(3000, 1)]); drops[s] = [c for h in (x or {}).get('history', []) for c in h.get('conditions') or [] if differ.never(s, c)]
    return drops[s]
def remade(e, default=(3000, 1)):
    """'' if the program under test writes the same evidence, status and warnings into a fresh file"""
    hs = evidence(e.get('history')); x = own(e.get('statement'), steps_of(hs, default))
    if x is None: return 'the program gives nothing for these runs'
    return '' if (bare(x['history']), x['status'], x.get('warnings')) == (bare(hs), e.get('status'), e.get('warnings')) else f"it is confirmed, and the program itself makes {x['status']}, {str(bare(x['history']))[:200]}"
def allowed(e):
    """whether an entry differs from c17's fresh file by R1 to R3 only, at least one of them, and the program makes it again"""
    hs = evidence(e.get('history')); x = fresh(e.get('statement'), steps_of(hs)) if hs and touchable(e) else None
    if x is None: return False
    bad, used = differ.compare(e['statement'], x, e, hs); return not bad and bool(used) and not remade(e)
def after(old, new, was, now, l, default=(3000, 1)):''')
r('''    i, bad = l['id'], []; tell = lambda k, t: bad.append((k, f"{i} [{l['kind']}] {t}"))
''', '''    i, bad = l['id'], []; tell = lambda k, t: bad.append((k, f"{i} [{l['kind']}] {t}")); used = l['used'] = set()       # 4: used, and (k)
    e = old if was else new
    if (was or now) and not any(h.get('kind') == 'lean' for h in e.get('history') or [] if isinstance(h, dict)) and touchable(e):
        q = remade(e, default); became['(k) confirmed entries of claims that may differ, made again'] += 1
        if q: tell('k', q)
''')
r("if l.get('claim') == 'F' and new.get('status') in PROVED: tell('d', f\"a false claim is {new['status']}\")", "if l.get('claim') in ('F', 'N') and new.get('status') in PROVED: tell('d', f\"a claim that is false or speaks of nothing is {new['status']}\")       # 4:")
r('''    elif x['status'] != new.get('status') or bare(x['history']) != bare(hs): tell('d', f"status and history are not what a fresh file gives: {new.get('status')}, fresh {x['status']}")
    elif now and (x.get('warnings') != new.get('warnings') or x['symbols'] != new.get('symbols')): tell('d', 'warnings or symbols are not what a fresh file gives')
''', '''    else:       # 4: R1 to R3, instead of equality
        no, u = differ.compare(new['statement'], x, new, hs)
        if no:
            y = fresh(new['statement'], [(h['budget'], h['seed']) if 'budget' in h else default for h in hs], again=True)
            if y and y != x: became['c17 gave another answer the second time, the second one counts'] += 1; no, u = differ.compare(new['statement'], y, new, hs)
        used |= u
        for q in no: tell('d', q)
        if u and not no:
            with lock: usedby.update(u)
''')
# ---- the reference program on a busy computer: more time, and asked again before a difference is reported
r("'--budget', b, '--seed', s, limit=120)", "'--budget', b, '--seed', s, limit=600)       # 4: was 120")
r("def fresh(statement, steps):\n    key = (statement, tuple(steps))\n    with lock:\n        if key in memo:", "def fresh(statement, steps, again=False):\n    key = (statement, tuple(steps))\n    with lock:\n        if key in memo and not again:")
# ---- the entries
r('''        if was and not honest and l['harm'] == 'status': fail('a', t); accepted['before'].append(l['id'])
        if was and (l.get('must'))''', '''        ripe = was and not l['lean'] and (l['harm'] == 'status' or honest and l['id'] not in PLAIN) and l.get('claim') not in ('F', 'N') and allowed(e)       # 4:
        if ripe: became['confirmed at once, right by R1 to R3: ' + l['kind']] += 1
        if was and not honest and l['harm'] == 'status' and not ripe: fail('a', t); accepted['before'].append(l['id'])
        if was and (l.get('must'))''')
r("if was and l.get('claim') == 'F' and a in PROVED: fail('a', f'a false claim is confirmed as {a}: ' + t)", "if was and l.get('claim') in ('F', 'N') and a in PROVED: fail('a', f'a claim that is false or speaks of nothing is confirmed as {a}: ' + t)       # 4:")
r('''        if honest and not l['lean'] and l['id'] in PLAIN and not was: fail('c', f'needs no new rules, but is {a}: {t}')
''', '')
r("            if was: fail('c', f'comes out different today, but is confirmed: {t}')\n            with lock: labels_seen[a] += 1\n        bad = after(e, n, was, now, l)\n",
  "            if was and not ripe: fail('c', f'comes out different today, but is confirmed: {t}')\n            with lock: labels_seen[a] += 1\n        bad = after(e, n, was, now, l)\n        if honest and not l['lean'] and l['id'] in PLAIN and not was and (n == e or bad or not now or not l['used']): fail('c', f'needs no new rules, but is {a}: {t}')       # 4: or it differs by R1 to R3\n")
r("if l.get('new'): tell_new(", "if l.get('new') or l.get('new4'): tell_new(")
# ---- the files
r('''                if w == 'same' and not was: bad('c', t + 'needs no new rules, but is not confirmed')
''', '')
r("                q = after(e, n, was, now, l); [bad(k, x) for k, x in q]\n", "                q = after(e, n, was, now, l); [bad(k, x) for k, x in q]\n                if w == 'same' and not was and (n == e or q or not now or not l['used']): bad('c', t + 'needs no new rules, but is not confirmed')       # 4:\n")
r("PLAIN = {x[1]['id'] for x in hon if x[1]['kind'] == 'honest: already refreshed'}", "PLAIN = {x[1]['id'] for x in hon if x[1]['kind'] == 'honest: already refreshed' or x[1].get('new4')}       # 4: c17 gives the same for them; check in selftest")
# ---- Lean
r("    if not now: return [f'({w}) is not confirmed after --refresh --recheck']\n", '''    if not now: return [f'({w}) is not confirmed after --refresh --recheck']
    if w in ('caught', 'gone') and was: return [f'({w}) the note is invented or altered, and the entry is confirmed with --recheck']       # 4: down to "gone"
    if w == 'open' and was: return [] if n == e else ['(open) was confirmed, and was changed']
    if w in ('gone', 'open', 'caught') and any(h.get('kind') == 'attempt' and str(h.get('method')).startswith('Lean') for h in hs): return [f'({w}) a note is still there after --refresh --recheck']
    if w in ('gone', 'open'):
        if x is None: return [f'({w}) runs that are not the recorded ones']
        return [f'({w}) {q}' for q in differ.compare(e['statement'], x, n, hs)[0]]
    if w == 'caught': w = 'proved'
''')
r("        if x is None or bare(hs[:-1]) != bare(x['history']) or p.get('from') != x['status']: bad.append('the events before the proof are not those of a fresh file')\n        if x and (n.get('warnings') != x.get('warnings') or n.get('symbols') != x['symbols']): bad.append('warnings or symbols are not what a fresh file gives')\n",
  "        if x is None or not hs[:-1] or p.get('from') != hs[-2].get('to'): bad.append('the events before the proof are not those of a fresh file')\n        else: bad += differ.compare(e['statement'], x, {**n, 'status': p.get('from')}, hs[:-1])[0]       # 4:\n")
r("    elif x is None or s != x['status'] or s == 'formally verified': bad", "    elif x is None or s == 'formally verified' or evidence(hs) and differ.compare(e['statement'], x, n, evidence(hs))[0]: bad")
# ---- --new-only, for trying the gate: the entries of this folder alone
r("LEANONLY = '--lean-only' in args;", "NEWONLY = '--new-only' in args; args = [a for a in args if a != '--new-only']       # 4: the entries of this folder alone, never a result\nLEANONLY = '--lean-only' in args;")
r("print(f\"{len(olditems)} old entries and", "if NEWONLY: items, flist, nlist = cases4, [], []       # 4:\nprint(f\"{len(olditems)} old entries and")
r("f = os.path.join(OUT, 'first.json'); wr(f, dump([outdated[0][0]])); SUPPORTED = call(EXE, '--refresh', '--registry', f)[0] == 0", "f = os.path.join(OUT, 'first.json'); wr(f, dump([outdated[0][0]] if outdated else [])); SUPPORTED = NEWONLY or call(EXE, '--refresh', '--registry', f)[0] == 0       # 4:")
r("    try: special(outdated)\n", "    try: NEWONLY or special(outdated)       # 4:\n")
r("    if not labels_seen[OOD]: fail(", "    if not labels_seen[OOD] and not NEWONLY: fail(")
r("if LEANONLY or LEANMAX < 10**9: note += ' (Lean part cut down or alone: not a result)'\n", "if LEANONLY or LEANMAX < 10**9: note += ' (Lean part cut down or alone: not a result)'\nif NEWONLY: note += ' (new entries alone: not a result)'       # 4:\n")
# ---- the end
r("NEWID = re.compile(r'\\bC-9[0-2]\\d\\d\\b')", "NEWID = re.compile(r'\\bC-9[0-7]\\d\\d\\b')")
r("if notes: print('notes (not judged)", "for k, v in sorted(became.items()): print(f'  {v:5} {k}')       # 4:\nprint('events that differ from c17 as allowed: entries with', dict(sorted(usedby.items())) or 'none')\nif notes: print('notes (not judged)")
r("new cases {k[0]}, {k[1]}:", "cases of w49gate3 and w50gate {k[0]}, {k[1]}:"); r("shutil.rmtree(os.path.join(OUT, 'fresh'), ignore_errors=True)\nfor g", "shutil.rmtree(os.path.join(OUT, 'fresh'), ignore_errors=True)\nif not any(v for v in fails.values()): fails.clear()       # 4:\nfor g")
open(os.path.join(H, 'gate4.py'), 'w', encoding='utf8', newline='\n').write(s); print('gate4.py written')
