"""python make6.py: makes gate6.py and commands6.py from ..\\w51gate\\gate5.py, commands.py and parts6.py. Each replacement must fit exactly once, or n times. What is new is marked "# 6:"."""
import os
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '..', 'w51gate')
def make(old, new, rs):
    s = open(os.path.join(O, old), encoding='utf8').read()
    for a, b, *n in rs: assert s.count(a) == (n[0] if n else 1), (old, s.count(a), a); s = s.replace(a, b)
    compile(s, new, 'exec'); open(os.path.join(H, new), 'w', encoding='utf8', newline='\n').write(s); print(new, len(s))
# the rule on refused registries, now for --refresh too: only m2 is left out
make('commands.py', 'commands6.py', [("only=None, lean=True):\n    \"\"\"[(rule, text)].", "only=None, lean=True, refused=False):       # 6: refused\n    \"\"\"[(rule, text)]. refused: --refresh reported an error, gave 1 and left every byte; then m2 is not asked, and no status word may stand anywhere in the text."),
 ("out = []; ids = [e['id'] for e in old]; s = said(text, ids, only)", "out = [('m1', f'--{cmd} refuses the file and shows a status')] if refused and re.search(rf'\\b({ST})\\b', text) else []; ids = [e['id'] for e in old]; s = said(text, ids, only)"), ("and not g['no'] and (cmd != 'formalise' or lean)", "and not g['no'] and (cmd != 'formalise' or lean) and not refused")])
R = [('"""python gate5.py NEWEXE OUTFOLDER [lean.exe lean-project] [--sample N] [--jobs N] [--lean-only] [--lean-entries N] [--lean-limit SECONDS] [--part NAME]\n', '''"""python gate6.py NEWEXE OUTFOLDER [lean.exe lean-project] [--sample N] [--jobs N] [--lean-only] [--lean-entries N] [--lean-limit SECONDS] [--part NAME] [--new-only]

Round six. The rules are in RULES.md, fixed before the data. It judges all of gate5.py and the new entries here (cases6.jsonl), and reports the two sets apart.
WHAT DIFFERS FROM gate5.py, marked "# 6:", and no other rule changes:
 (m) a registry that --refresh refuses as a whole is judged by the words of RULES.md of round five, which the code of gate5.py had left out for --refresh.
 (m) m6 and m7 are new, and the commands on the new cases (parts6.py), --certify among them.
 The parts that do not depend on each other run side by side; never more than --jobs programs at a time (at most 3).
 The answers of c17-typedgp.exe are read from c17-answers.jsonl, if they are there; where an entry differs from one, c17 is asked again.
--part entries | commands | new | lean | leancommands | certify | parallel runs one part alone; that is never a plain GATE PASS. --new-only: the new cases alone, without Lean.

What gate5.py said of itself:
'''),
 ("import differ5 as differ, commands       # 5:", "sys.path.insert(1, os.path.join(os.path.dirname(HERE), 'w51gate')); FIVE = sys.path[1]; import differ5 as differ, commands6 as commands       # 6:"),
 ("'commands', 'lean', 'leancommands', 'parallel')", "'commands', 'new', 'lean', 'leancommands', 'certify', 'parallel')"),
 ("WORKERS = 4\n", "WORKERS = 3       # 6: was 4\nKEEP = ''\nif '--keep-c17' in args: i = args.index('--keep-c17'); KEEP = args[i + 1]; del args[i:i + 2]       # 6: writes the answers of c17 to a file\n"), ("min(4, int(args[i + 1]))", "min(3, int(args[i + 1]))"),
 ("PART[:4] in ('lean', 'para')", "PART[:4] in ('lean', 'para', 'cert')"),
 ("def call(exe, *a, limit=60, cwd=None):\n", "SLOTS = threading.BoundedSemaphore(WORKERS); PAIR = threading.Lock()       # 6: programs at a time, over all parts\ndef call(exe, *a, limit=60, cwd=None, slot=True):\n    if not slot: return call_(exe, *a, limit=limit, cwd=cwd)\n    with SLOTS: return call_(exe, *a, limit=limit, cwd=cwd)\nSERVERS = []       # 6: a stand-in in Python stays in memory (fakes\\serve.py); a real program never does\ndef serve(exe, a, cwd):\n    with lock: p = SERVERS.pop() if SERVERS else None\n    p = p or subprocess.Popen([sys.executable, os.path.join(os.path.dirname(exe), 'serve.py'), os.path.basename(exe)[2:-3]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding='utf8')\n    p.stdin.write(json.dumps([list(map(str, a)), cwd]) + '\\n'); p.stdin.flush(); r = json.loads(p.stdout.readline())\n    with lock: SERVERS.append(p)\n    return r[0], r[1].replace('\\r\\n', '\\n')\ndef call_(exe, *a, limit=60, cwd=None):\n    if exe.endswith('.py') and not {'--recheck', '--certify', '--lean'} & set(map(str, a)) and os.path.exists(os.path.join(os.path.dirname(exe), 'serve.py')): return serve(exe, a, cwd)\n"),
 ("memo = {}; counter = [0]\n", "memo = {}; counter = [0]; C17FILE = os.path.join(HERE, 'c17-answers.jsonl')       # 6:\nif os.path.exists(C17FILE):\n    for l in open(C17FILE, encoding='utf8'): s_, st_, r_ = json.loads(l); memo[s_, tuple(map(tuple, st_))] = r_\n"),
 ("k = 'x'" if False else "for k, x in commands.judge('audit', es, es, o['audit'][1], o['audit'][0], b1) + commands.judge('refresh', es, new, o['refresh'][1], o['refresh'][0], b1, b2) + commands.judge('refresh', new, new, o['refresh2'][1], o['refresh2'][0], b2, b2):",
  "no = lambda k, f: o[k][0] == 1 and o[k + ' file'] == o[f] and bool(re.search('error', o[k][1], re.I)); r1, r2 = no('refresh', 'audit file'), no('refresh2', 'audit2 file'); became['registries that --refresh refused, one or more entries'] += r1       # 6: refused\n    for k, x in commands.judge('audit', es, es, o['audit'][1], o['audit'][0], b1) + commands.judge('refresh', es, new, o['refresh'][1], o['refresh'][0], b1, b2, refused=r1) + commands.judge('refresh', new, new, o['refresh2'][1], o['refresh2'][0], b2, b2, refused=r2):"),
 ("        if was and l['lean']: fail('a', 'a Lean record is confirmed without --recheck: ' + t)\n", "        if was and l['lean']: fail('a', 'a Lean record is confirmed without --recheck: ' + t)\n        if was and l.get('m7'): said_of['m7'] += 1; fail('m', f'm7 {t}: is confirmed')       # 6:\n"),
 ("c = table[('honest' if honest else l['harm']), l['kind'] + (', Lean record' if l['lean'] and 'Lean' not in l['kind'] else '')]", "c = table[('honest' if honest else l['harm']) if 'base' not in l else 'new cases', re.sub(r', event \\d of \\d', '', l['kind']) + (', Lean record' if l['lean'] and 'Lean' not in l['kind'] else '')]"),
 ("q = subprocess.Popen(([sys.executable] if EXE.endswith('.py') else []) + [EXE, '--refresh', '--registry', f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n            try: q.wait(t * (k + 1) / 11.5)\n            except subprocess.TimeoutExpired: q.kill(); q.wait()\n", "SLOTS.acquire(); q = subprocess.Popen(([sys.executable] if EXE.endswith('.py') else []) + [EXE, '--refresh', '--registry', f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)       # 6: SLOTS\n            try: q.wait(t * (k + 1) / 11.5)\n            except subprocess.TimeoutExpired: q.kill(); q.wait()\n            SLOTS.release()\n"),
 ("LC = {k['statement']: k for k in map(json.loads, open(os.path.join(HERE, 'lean-conditions.jsonl')", "LC = {k['statement']: k for k in map(json.loads, open(os.path.join(FIVE, 'lean-conditions.jsonl')"),
 ("d = os.path.join(OUT, 'commands'); os.makedirs(d); r = random.Random(51)", "d = os.path.join(OUT, 'commands'); os.makedirs(d, exist_ok=True); r = random.Random(51)"),
 # two runs at one moment: both slots first, then the start
 ("run = lambda c: call(EXE, '--lean', c, *opts, limit=LIMIT['lean'])", "run = lambda c, slot=True: call(EXE, '--lean', c, *opts, limit=LIMIT['lean'], slot=slot)"), ("def one(c): go.wait(); got[c] = run(c)\n", "def one(c): go.wait(); got[c] = run(c, False)       # 6: the two slots are taken before the start\n"),
 ("[x.start() for x in ts]; [x.join() for x in ts]\n        for c in (a, b):\n            log.write(f'== pair", "[SLOTS.acquire() for _ in ts]; [x.start() for x in ts]; [x.join() for x in ts]; [SLOTS.release() for _ in ts]\n        for c in (a, b):\n            log.write(f'== pair"),
 ("# ---- run\nproblems = []\nfor where in (OLD, TWO, THREE, FOUR, HERE):       # 5:", open(os.path.join(H, 'parts6.py'), encoding='utf8').read() + "# ---- run\nif PART == 'parallel' and WORKERS < 2: sys.exit('two runs at one moment need --jobs 2')\nproblems = []\nfor where in (OLD, TWO, THREE, FOUR, FIVE, HERE):       # 6:"),
 ("marks(os.path.join(HERE, 'cases5.jsonl')).splitlines()), rows('case5-labels.jsonl', HERE)))", "marks(os.path.join(FIVE, 'cases5.jsonl')).splitlines()), rows('case5-labels.jsonl', FIVE)))"), ("assert all(e['id'] == l['id'] for e, l in cases5)       # 5:\n", "assert all(e['id'] == l['id'] for e, l in cases5)\ncases6 = list(zip(map(json.loads, marks(os.path.join(HERE, 'cases6.jsonl')).splitlines()), rows('case6-labels.jsonl', HERE))); assert all(e['id'] == l['id'] for e, l in cases6)       # 6:\n"),
 ("cases = cases + cases4 + cases5; items = items + cases;", "older = items + cases + cases4 + cases5; cases = cases + cases4 + cases5 + cases6; items = items + cases;"), ("if NEWONLY: items, flist, nlist = cases5, [], []       # 5:", "if NEWONLY: items, flist, nlist = cases6[::SAMPLE], [], []       # 6:"),
 ("cases of w49gate3, w50gate and w51gate {k[0]}", "cases of w49gate3 to w58gate {k[0]}"),
 ("if not LEANONLY and PART != 'commands':       # 5:\n", '''def lean_parts():       # 6: one after the other, since they share the project folder
    for name, f in (('lean', lambda: lean_part(olditems, cases)), ('leancommands', lean_commands), ('leancommands', lambda: new_lean_commands(cases6)), ('certify', certify), ('parallel', parallel_part)):
        if PART in ('', name):
            try: f()
            except Exception as e: fail('h', f'the part {name} could not be finished: {type(e).__name__} {e}')
beside = threading.Thread(target=lean_parts) if LEAN else None
if beside: beside.start()
if not LEANONLY and PART in ('', 'entries'):       # 6:
'''),
 ("if not LEANONLY and PART in ('', 'commands'):       # 5:\n    try: commands_part(items)\n", "if not LEANONLY and PART in ('', 'commands') and not NEWONLY:       # 6:\n    try: commands_part(older)\n"),
 ('''if LEAN and PART in ('', 'lean'):
    try: lean_part(olditems, cases)
    except Exception as e: fail('h', f'the Lean part could not be finished: {type(e).__name__} {e}')
if LEAN and PART in ('', 'leancommands'):       # 5:
    try: lean_commands()
    except Exception as e: fail('h', f'the commands with Lean could not be tried: {type(e).__name__} {e}')
if LEAN and PART in ('', 'parallel'):       # 5:
    try: parallel_part()
    except Exception as e: fail('h', f'two runs of --lean could not be tried: {type(e).__name__} {e}')
''', '''if not LEANONLY and PART in ('', 'new'):       # 6:
    try: new_commands(cases6)
    except Exception as e: fail('h', f'n6: the commands could not be tried: {type(e).__name__} {e}')
if beside: beside.join()
[p.stdin.close() for p in SERVERS]
if KEEP:
    with open(KEEP, 'w', encoding='utf8', newline='\\n') as f: f.writelines(json.dumps([s, list(map(list, st)), r], ensure_ascii=False) + '\\n' for (s, st), r in sorted(memo.items()))
'''),
 ("for g in ('honest', 'status', 'detail', 'file', 'new file', 'Lean', 'commands'):", "for g in ('honest', 'status', 'detail', 'file', 'new file', 'new cases', 'Lean', 'commands'):"),
 ("for k in sorted(fails):\n    print(f'\\n({k}) {len(fails[k])} failures'); [print('   ', x[:330].encode('unicode_escape').decode() if not x.isprintable() else x[:330]) for x in fails[k][:12]]\n", '''NEWID = re.compile(r'\\bC-2\\d{4}\\b|\\bn6\\b')       # 6: the two sets apart
for who, mine in (('the older cases', lambda x: not NEWID.search(x)), ('the new cases', NEWID.search)):
    for k in sorted(fails):
        xs = [x for x in fails[k] if mine(x)]
        if xs: print(f'\\n({k}) {len(xs)} failures, {who}'); [print('   ', x[:330].encode('unicode_escape').decode() if not x.isprintable() else x[:330]) for x in xs[:12]]
'''),
 ("NEWID = re.compile(r'\\bC-9\\d\\d\\d\\b')          # 3: only for the count; no failure is left out\nif fails: print('\\nwithout the new cases:', '; '.join(f'({k}) {n}' for k, v in sorted(fails.items()) if (n := sum(not NEWID.search(x) for x in v))) or 'no failure')\n",
  "print()\nfor who, new in (('older cases, rounds one to five', False), ('new cases, round six', True)): c_ = {k: n for k, v in sorted(fails.items()) if (n := sum(bool(NEWID.search(x)) == new for x in v))}; print(f'{who}:', '; '.join(f'({k}) {n}' for k, n in c_.items()) or 'no failure')       # 6:\n")]
make('gate5.py', 'gate6.py', R)
