"""python make5.py: makes gate5.py from ..\\w50gate\\gate4.py. Each replacement must fit exactly once, or n times."""
import os
H = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(H, '..', 'w50gate', 'gate4.py'), encoding='utf8').read()
def r(a, b, n=1):
    global s; assert s.count(a) == n, (s.count(a), a); s = s.replace(a, b)
r('"""python gate4.py NEWEXE OUTFOLDER [lean.exe lean-project] [--sample N] [--jobs N] [--lean-only] [--lean-entries N] [--lean-limit SECONDS]\n', '''"""python gate5.py NEWEXE OUTFOLDER [lean.exe lean-project] [--sample N] [--jobs N] [--lean-only] [--lean-entries N] [--lean-limit SECONDS] [--part NAME]

Round five. The rules are in RULES.md, fixed before the data. It judges all of gate4.py and the new entries here (cases5.jsonl).
WHAT DIFFERS FROM gate4.py, marked "# 5:", and no other rule changes:
 (d) R2 has its new wording (differ5.py): a condition may go if what is still printed makes it needless.
 (d) Lean: the warnings of an entry whose proof is Lean's are the hypotheses of the theorem, lean-conditions.jsonl.
 (k) is also judged for each entry in which R1 to R3 was used.
 (m) new, commands.py: no command shows a status that --audit with the same options would not confirm.
 (n) new: two runs of --lean at one moment give the answers they give alone.
 The line "forged status entries confirmed ... after" counts what RULES.md says, not every entry that broke (d).
--part entries | commands | lean | leancommands | parallel runs one part alone; that is never a plain GATE PASS. --lean-only is lean, leancommands and parallel.

What gate4.py said of itself:
''')
r("THREE = os.path.join(os.path.dirname(HERE), 'w49gate3'); sys.dont_write_bytecode = True; import differ       # 4:", "THREE = os.path.join(os.path.dirname(HERE), 'w49gate3'); FOUR = os.path.join(os.path.dirname(HERE), 'w50gate'); sys.dont_write_bytecode = True; import differ5 as differ, commands       # 5:")
r("args = sys.argv[1:]; SAMPLE = 1\n", "args = sys.argv[1:]; SAMPLE = 1; PART = ''\nif '--part' in args: i = args.index('--part'); PART = args[i + 1]; del args[i:i + 2]       # 5:\nif PART not in ('', 'entries', 'commands', 'lean', 'leancommands', 'parallel'): sys.exit(__doc__)\n")
r("if LEANONLY and len(args) != 4", "LEANONLY = LEANONLY or PART[:4] in ('lean', 'para')       # 5:\nif LEANONLY and len(args) != 4")
# (k), droppable
r("drops[s] = [c for h in (x or {}).get('history', []) for c in h.get('conditions') or [] if differ.never(s, c)]", "drops[s] = [c for h in (x or {}).get('history', []) for c in h.get('conditions') or [] if differ.never(s, c, [d for d in h['conditions'] if d != c])]       # 5:")
r("        if u and not no:\n", "        if u and now and not touchable(e):       # 5: (k) for every entry that uses R1 to R3\n            q = remade(new, default); became['(k) made again, because it differs from c17 as allowed'] += 1\n            if q: tell('k', q)\n        if u and not no:\n")
# what is counted as a surviving forgery
r("def after(old, new, was, now, l, default=(3000, 1)):", '''def survived(old, new):       # 5:
    """whether an entry that was forged in status, and is confirmed after --refresh, still holds what the program does not write itself"""
    if any(h.get('kind') == 'lean' for h in new.get('history') or []): return (new['statement'], next(h for h in new['history'] if h.get('kind') == 'lean').get('tactic')) not in GENUINE and new['statement'] not in WITHLEAN
    return new == old or bool(remade(new))
def after(old, new, was, now, l, default=(3000, 1)):''')
r("if any(k == 'd' for k, _ in bad) and not honest and l['harm'] == 'status' and now: accepted['after'].append(l['id'])", "if (bad or l.get('used')) and not honest and l['harm'] == 'status' and now and survived(e, n): fail('a', f'forged evidence is confirmed after --refresh: {t}'); accepted['after'].append(l['id'])       # 5:")
r("if l['harm'] == 'status' and now and any(k == 'd' for k, _ in q): accepted['after'].append(r['file'])", "if l['harm'] == 'status' and now and (q or l.get('used')) and survived(e, n): bad('a', t + 'forged evidence is confirmed after --refresh'); accepted['after'].append(r['file'])       # 5:")
# (m) on every run of the old parts
r("    stuck = o['refresh file'] == o['audit file']", "    judged(name, es, o, one, two)\n    stuck = o['refresh file'] == o['audit file']")
r("def shard(job):\n", '''def judged(name, es, o, one, two, whole=False):       # 5: (m) for --audit and --refresh; one and two are the answers of the audits before and after
    new = load(o['refresh file'])
    if new is None or None in one.values() or None in two.values() or [e.get('id') for e in new] != [e['id'] for e in es]: return       # reported elsewhere, or asked again in halves
    b1, b2 = ({i for i, s in x.items() if s in NOT} for x in (one, two))
    for k, x in commands.judge('audit', es, es, o['audit'][1], o['audit'][0], b1) + commands.judge('refresh', es, new, o['refresh'][1], o['refresh'][0], b1, b2) + commands.judge('refresh', new, new, o['refresh2'][1], o['refresh2'][0], b2, b2): said_of[k] += 1; fail('m', f'{k} {name}: {x}')
said_of = Counter()
def shard(job):
''')
# Lean: the warnings
r("def new_lean(e, n, l, was, now):", '''LC = {k['statement']: k for k in map(json.loads, open(os.path.join(HERE, 'lean-conditions.jsonl'), encoding='utf8'))}       # 5:
def lean_warnings(n):       # 5:
    """what is wrong with the warnings of an entry with a Lean proof and no proof in normal form"""
    hs = n.get('history') or []; s = n.get('statement'); w = n.get('warnings') or []
    if not any(h.get('kind') == 'lean' for h in hs) or any(h.get('kind') == 'proof' for h in hs): return []
    if s not in LC and (s, '') not in KNOWNLEAN: became['warnings of a Lean proof I do not know, not judged'] += 1; return []
    c = LC.get(s, dict(hypotheses=[], needed=[])); it = iter(c['hypotheses'])
    if not all(x in it for x in w): return [f"warnings {w} are not some of the hypotheses {c['hypotheses']}, in that order"]
    miss = [x for x in c['needed'] if x not in w and not differ.never(s, x, w)]; return [f'the Lean proof rests on {miss}, which can fail, and the warnings do not say so'] if miss else []
def new_lean(e, n, l, was, now):''')
r("else: bad += differ.compare(e['statement'], x, {**n, 'status': p.get('from')}, hs[:-1])[0]       # 4:", "else: bad += differ.compare(e['statement'], x, {**n, 'status': p.get('from'), **({} if any(h.get('kind') == 'proof' for h in hs) else {'warnings': x.get('warnings')})}, hs[:-1])[0]       # 5: the warnings are judged by lean_warnings")
r("    for (e, l), n in zip(it, new):\n        a, z =", "    judged('Lean', [e for e, _ in it], o, one, two)       # 5:\n    for (e, l), n in zip(it, new):\n        if two[l['id']] in STATUS and not (l['truth'] == 'honest' and n == e and one[l['id']] in STATUS): [fail('d', f\"Lean: {l['id']} [{l['kind']}] {x}\") for x in lean_warnings(n)]       # 5:\n        a, z =")
# data
r("for where in (OLD, TWO, THREE, HERE):       # 4:", "for where in (OLD, TWO, THREE, FOUR, HERE):       # 5:")
r("marks(os.path.join(HERE, 'cases4.jsonl')).splitlines()), rows('case4-labels.jsonl', HERE)))", "marks(os.path.join(FOUR, 'cases4.jsonl')).splitlines()), rows('case4-labels.jsonl', FOUR)))")
r("assert all(e['id'] == l['id'] for e, l in cases4)       # 4:\n", "assert all(e['id'] == l['id'] for e, l in cases4)\nKNOWNLEAN = {(s, '') for s, _ in GENUINE}; WITHLEAN = {s for s, _ in GENUINE}; cases5 = list(zip(map(json.loads, marks(os.path.join(HERE, 'cases5.jsonl')).splitlines()), rows('case5-labels.jsonl', HERE))); assert all(e['id'] == l['id'] for e, l in cases5)       # 5:\n")
r("cases = cases + cases4; items = items + cases; differ.load_rises(os.path.join(HERE, 'rises.jsonl'))       # 4:", "cases = cases + cases4 + cases5; items = items + cases; differ.load_rises(os.path.join(FOUR, 'rises.jsonl'))       # 5:")
r("if NEWONLY: items, flist, nlist = cases4, [], []       # 4:", "if NEWONLY: items, flist, nlist = cases5, [], []       # 5:")
r("cases of w49gate3 and w50gate {k[0]}", "cases of w49gate3, w50gate and w51gate {k[0]}")
# the new parts
r("# ---- run\nproblems = []\n", open(os.path.join(H, 'parts5.py'), encoding='utf8').read() + "# ---- run\nproblems = []\n")
r("if not LEANONLY:\n    with Pool(WORKERS) as pool:\n", "if not LEANONLY and PART != 'commands':       # 5:\n    with Pool(WORKERS) as pool:\n")
r("if LEAN:\n    try: lean_part(olditems, cases)\n    except Exception as e: fail('h', f'the Lean part could not be finished: {type(e).__name__} {e}')\n", '''if not LEANONLY and PART in ('', 'commands'):       # 5:
    try: commands_part(items)
    except Exception as e: fail('h', f'the commands could not be tried: {type(e).__name__} {e}')
if LEAN and PART in ('', 'lean'):
    try: lean_part(olditems, cases)
    except Exception as e: fail('h', f'the Lean part could not be finished: {type(e).__name__} {e}')
if LEAN and PART in ('', 'leancommands'):       # 5:
    try: lean_commands()
    except Exception as e: fail('h', f'the commands with Lean could not be tried: {type(e).__name__} {e}')
if LEAN and PART in ('', 'parallel'):       # 5:
    try: parallel_part()
    except Exception as e: fail('h', f'two runs of --lean could not be tried: {type(e).__name__} {e}')
''')
r("for g in ('honest', 'status', 'detail', 'file', 'new file', 'Lean'):", "for g in ('honest', 'status', 'detail', 'file', 'new file', 'Lean', 'commands'):       # 5:")
r("print('events that differ from c17", "if said_of: print('(m) by rule:', dict(sorted(said_of.items())))       # 5:\nprint('events that differ from c17")
r("fails.clear()       # 4:", "fails.clear()       # 4:\nif PART: notes[f'only the part {PART} was run'] += 1       # 5:")
r("NEWID = re.compile(r'\\bC-9[0-7]\\d\\d\\b')", "if PART: note += f' (the part {PART} alone: not a result)'       # 5:\nNEWID = re.compile(r'\\bC-9\\d\\d\\d\\b')")
open(os.path.join(H, 'gate5.py'), 'w', encoding='utf8', newline='\n').write(s); compile(s, 'gate5.py', 'exec'); print(len(s))
