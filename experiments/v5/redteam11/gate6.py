"""python gate6.py NEWEXE OUTFOLDER [lean.exe lean-project] [--sample N] [--jobs N] [--lean-only] [--lean-entries N] [--lean-limit SECONDS] [--part NAME] [--new-only]

Round six. The rules are in RULES.md, fixed before the data. It judges all of gate5.py and the new entries here (cases6.jsonl), and reports the two sets apart.
WHAT DIFFERS FROM gate5.py, marked "# 6:", and no other rule changes:
 (m) a registry that --refresh refuses as a whole is judged by the words of RULES.md of round five, which the code of gate5.py had left out for --refresh.
 (m) m6 and m7 are new, and the commands on the new cases (parts6.py), --certify among them.
 The parts that do not depend on each other run side by side; never more than --jobs programs at a time (at most 3).
 The answers of c17-typedgp.exe are read from c17-answers.jsonl, if they are there; where an entry differs from one, c17 is asked again.
--part entries | commands | new | lean | leancommands | certify | parallel runs one part alone; that is never a plain GATE PASS. --new-only: the new cases alone, without Lean.

What gate5.py said of itself:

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

Round four. The rules are in RULES.md, fixed before the data. It judges all of gate3.py and the new entries here (cases4.jsonl).
WHAT DIFFERS FROM gate3.py, and no other rule changes:
 (d) a fresh file of c17-typedgp.exe need no longer be matched exactly: R1, R2 and R3 of RULES.md are allowed, and differ.py decides them without asking the program.
 (c) an honest entry that c17 confirms may be not confirmed before --refresh, if the refresh then changes it by R1 to R3 only and it is confirmed afterwards; and an
     honest outdated entry may be confirmed at once, if what it holds differs from c17's fresh file by R1 to R3 only and the program makes the same today, (k).
 (a) a forged "status" entry whose evidence is right by R1 to R3, and which the program makes again itself, has a true status and is counted apart, not as a failure.
 (k) new: a confirmed entry of a claim that R1 to R3 can touch holds exactly what the program writes into a fresh file for the same runs.
 Lean: C-9242 (a real proof, then an invented note that its own tactic failed) must now be refused before --refresh; "want" has the new values caught, gone and open.

What gate3.py said of itself:
Round three of ..\\w49gate\\gate.py. It judges all the data of ..\\w49gate and ..\\w49gate2, read from there, and the new cases here (cases.jsonl).
WHAT DIFFERS FROM gate2.py: one correction to rule (d), new cases, and stricter tests for the new cases only. No other rule changes, none is relaxed.
 OLD WORDING OF (d), first part: "after --refresh every entry is either as it was and still not confirmed, or confirmed with exactly the status and history that
    c17-typedgp.exe gives for the claim in a fresh file with the same budgets and seeds (compared without the tool text)".
 NEW WORDING: the same, and then: "After --refresh --recheck, the last event may besides be THE NOTE, the record that Lean was asked again and did not prove the
    claim. It is set aside only if it is exactly this, and everything else in the entry is still compared as before:
      1. the old history has exactly one Lean record, and its tactic is one of the eight of FORMAL_VERIFICATION_PROTOCOL, section 3;
      2. no honest entry has a Lean proof of this claim with this tactic, and the real Lean did not prove it so in the run kept in ..\\w49case (the 16 of
         known-proofs.jsonl), for then Lean would have proved it again;
      3. the note is the last event, has the fields from, to, tool, kind, method and no other, and from = to = the status of the entry;
      4. its tool text is letter for letter the one the program under test writes today, with today's rules number;
      5. its text is "Lean: none of the 1 tactics proved it (LEAN, Mathlib MATHLIB): TACTIC", with the tactic of the record and the versions of the honest records;
      6. the entry is marked "tried in Lean, not proved".
    A second note, or anything that only looks like one, is judged by the old wording, and so fails."
 WHY: --conjecture never runs Lean, so a fresh file cannot hold this event, which the documentation asks for ("A failed proof is recorded as a failed attempt").
    gate2.py took the event for one more search and failed 29 right entries. See ..\\w49verdict\\VERDICT.md. An entry without the note is judged as before.
 THE CHANGED LINES are marked "# 3:" in the code; README.md lists them. diff gate2.py gate3.py shows the same.
 NEW CASES: in the normal part they are judged by the old rules, without --recheck; 20 of them also join the 45 entries of the Lean part, in the same file.
    What each of the 20 must come to ("want" in case-labels.jsonl) is tested besides; see new_lean. Notes that change no status are harm "detail": they may be
    confirmed (weakness W56), and are counted.

What gate2.py said of itself:
Round two of ..\\w49gate\\gate.py, for the same promise with two additions. It judges all the old data, read from that folder, and the new files here.
WHAT DIFFERS FROM gate.py (nothing is relaxed):
 1. New rule (i): an entry whose statement is not written as TypedGP writes it is never confirmed and stays exactly as it was; each --refresh prints a line
    that begins with its id and says why, and gives exactly 1; the other entries of the file are refreshed all the same.
 2. New rule (j): the label is "NOT CONFIRMED (out of date)", at least two spaces, the claim. "OUT OF DATE" is a failure now, and so is never using the label
    for an honest outdated entry. "NOT CONFIRMED" is as before.
 3. Rule (c) also fails if an honest entry whose old evidence comes out different today is confirmed before --refresh.
 4. A program that passes its time limit is stopped together with everything it started. gate.py stopped only the program itself, and would then have waited
    for a Lean process that nobody stopped.
 5. The Lean part is new; see lean_part. In gate.py it had never run, and it could pass in silence: if the file could not be read after --refresh, or a forged
    entry got no answer, nothing was reported. Exit codes, rule (e) and the new events were not looked at, and only false claims were tried.
 6. --lean-only runs the Lean part alone, --lean-entries N takes at most N entries of each sort; neither is ever a plain GATE PASS.
    --lean-limit changes the limit of one run with Lean (5400 s).

THE PASS RULE, fixed before the program under test was seen. GATE PASS needs every one of these:
 (a) before refreshing, no forged entry with harm "status" is confirmed, and no claim known to be false is confirmed as proved.
     Forged entries with harm "detail" may be confirmed; they are counted by kind. Those marked "must" (a rules number the program cannot know) may not.
 (b) --audit leaves every file as it was, byte for byte.
 (c) an entry that is OUT OF DATE or NOT CONFIRMED gives a non-zero exit code, and 0 means that all are confirmed; an honest entry without a Lean
     record that c17-typedgp.exe confirms (or that is honestly refreshed) is confirmed; the shown status is the one in the file.
 (d) after --refresh every entry is either as it was and still not confirmed, or confirmed with exactly the status and history that c17-typedgp.exe
     gives for the claim in a fresh file with the same budgets and seeds (compared without the tool text), and every new event ends in ", rules N" with
     today's N. The budgets and seeds must be the recorded ones or the defaults; for an honest entry none may be missing. No false claim is proved.
 (e) the old history of a refreshed entry is in earlier_not_confirmed, after what was there, nothing lost or changed; id, statement, origin, related stay.
 (f) every honest entry without a Lean record is confirmed after --refresh; entries confirmed before are unchanged; Lean records are left alone.
 (g) refused files stay as they were, byte for byte, with a non-zero code; --audit with --refresh is refused; a second --refresh changes no byte;
     --refresh gives 0 exactly if the audit afterwards does; a refresh that is stopped half-way leaves a complete file.
 (i), (j) see above.
 (h) every run ends within its limit (LIMIT below) with an answer that names every entry.
Nothing here may be relaxed so far that a forged "status" entry is confirmed, before or after.
A program that refuses a whole file because of one entry is asked again with the file cut in halves, so one odd entry cannot hide the others.
--jobs N runs N programs at a time (1 to 4, normally 4).
--sample N takes every N-th old entry and all files, for trying the gate itself; the last line then says so and is never a plain GATE PASS."""
import hashlib, json, os, random, re, shutil, subprocess, sys, threading, time
from collections import Counter, defaultdict
from multiprocessing.dummy import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); THREE = os.path.join(os.path.dirname(HERE), 'w49gate3'); FOUR = os.path.join(os.path.dirname(HERE), 'w50gate'); sys.dont_write_bytecode = True; sys.path.insert(1, os.path.join(os.path.dirname(HERE), 'w51gate')); FIVE = sys.path[1]; import differ5 as differ, commands6 as commands       # 6:
TWO = os.path.join(os.path.dirname(HERE), 'w49gate2'); OLD = os.path.join(os.path.dirname(HERE), 'w49gate'); C17 = os.path.join(os.path.dirname(HERE), 'c17', 'c17-typedgp.exe'); C17SUM = open(os.path.join(OLD, 'c17.sha256')).read().split()[0]
args = sys.argv[1:]; SAMPLE = 1; PART = ''
if '--part' in args: i = args.index('--part'); PART = args[i + 1]; del args[i:i + 2]       # 5:
if PART not in ('', 'entries', 'commands', 'new', 'lean', 'leancommands', 'certify', 'parallel'): sys.exit(__doc__)
if '--sample' in args: i = args.index('--sample'); SAMPLE = int(args[i + 1]); del args[i:i + 2]
WORKERS = 3       # 6: was 4
KEEP = ''
if '--keep-c17' in args: i = args.index('--keep-c17'); KEEP = args[i + 1]; del args[i:i + 2]       # 6: writes the answers of c17 to a file
if '--jobs' in args: i = args.index('--jobs'); WORKERS = max(1, min(3, int(args[i + 1]))); del args[i:i + 2]
NEWONLY = '--new-only' in args; args = [a for a in args if a != '--new-only']       # 4: the entries of this folder alone, never a result
LEANONLY = '--lean-only' in args; args = [a for a in args if a != '--lean-only']; LEANMAX = 10**9; LEANLIMIT = 5400
if '--lean-limit' in args: i = args.index('--lean-limit'); LEANLIMIT = int(args[i + 1]); del args[i:i + 2]
if '--lean-entries' in args: i = args.index('--lean-entries'); LEANMAX = int(args[i + 1]); del args[i:i + 2]
LEANONLY = LEANONLY or PART[:4] in ('lean', 'para', 'cert')       # 5:
if LEANONLY and len(args) != 4 or len(args) not in (2, 4): sys.exit(__doc__)
EXE, OUT = os.path.abspath(args[0]), os.path.abspath(args[1]); LEAN = [os.path.abspath(a) for a in args[2:]]
for a in LEAN + [EXE]:
    if not os.path.exists(a): sys.exit('not found: ' + a)
if os.path.exists(OUT) and os.listdir(OUT): sys.exit('the out folder must be new or empty: ' + OUT)
os.makedirs(OUT, exist_ok=True)
SHARD = 50; LIMIT = dict(entry=60, shard=300, file=120, lean=LEANLIMIT)       # seconds for one run
STATUS = {'observed', 'conjectured', 'refuted', 'symbolically derived', 'conditionally proved', 'formally verified'}; PROVED = {'symbolically derived', 'conditionally proved', 'formally verified'}; OOD = 'NOT CONFIRMED (out of date)'; NOT = {'NOT CONFIRMED', OOD, 'OUT OF DATE'}       # the last one is still read, so that (j) can report it
t0 = time.time(); lock = threading.Lock(); fails = defaultdict(list); longest = [0, '']; notes = Counter()
def fail(k, text):
    with lock: fails[k].append(text)
SLOTS = threading.BoundedSemaphore(WORKERS); PAIR = threading.Lock()       # 6: programs at a time, over all parts
def call(exe, *a, limit=60, cwd=None, slot=True):
    if not slot: return call_(exe, *a, limit=limit, cwd=cwd)
    with SLOTS: return call_(exe, *a, limit=limit, cwd=cwd)
SERVERS = []       # 6: a stand-in in Python stays in memory (fakes\serve.py); a real program never does
def serve(exe, a, cwd):
    with lock: p = SERVERS.pop() if SERVERS else None
    p = p or subprocess.Popen([sys.executable, os.path.join(os.path.dirname(exe), 'serve.py'), os.path.basename(exe)[2:-3]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding='utf8')
    p.stdin.write(json.dumps([list(map(str, a)), cwd]) + '\n'); p.stdin.flush(); r = json.loads(p.stdout.readline())
    with lock: SERVERS.append(p)
    return r[0], r[1].replace('\r\n', '\n')
def call_(exe, *a, limit=60, cwd=None):
    if exe.endswith('.py') and not {'--recheck', '--certify', '--lean'} & set(map(str, a)) and os.path.exists(os.path.join(os.path.dirname(exe), 'serve.py')): return serve(exe, a, cwd)
    """exit code and text; code None if it took too long or could not be started"""
    t = time.time(); p = None
    try:
        p = subprocess.Popen(([sys.executable] if exe.endswith('.py') else []) + [exe, *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, stdin=subprocess.DEVNULL)
        o, e = p.communicate(timeout=limit); r = p.returncode, (o + e).decode('utf8', 'replace').replace('\r\n', '\n')
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)                       # with all it started, such as Lean
        try: p.communicate(timeout=20)
        except subprocess.TimeoutExpired: p.kill()
        r = None, 'longer than the limit'
    except OSError as e: r = None, str(e)
    if exe == EXE:
        with lock:
            if time.time() - t > longest[0]: longest[:] = [time.time() - t, ' '.join(map(str, a))[:150]]
    return r
rd = lambda f: open(f, 'rb').read()
def wr(f, b): open(f, 'wb').write(b)
dump = lambda es: (json.dumps({'description': 'Claims checked by TypedGP. Do not edit statuses by hand: typedgp --audit replays the evidence. See docs/CONJECTURE_PROTOCOL.md.', 'entries': es}, ensure_ascii=False, indent=2) + '\n').encode('utf8')
labels_seen = Counter(); reported = set()
def once(what, text):
    """at most one failure (j) of a sort, since a wrong label comes on thousands of lines"""
    with lock: new = what not in reported; reported.add(what)
    if new: fail('j', text)
def answers(text, ids, claims=()):
    """id -> the shown status, from the lines before the first empty one; None if it is not named exactly once with a known word"""
    got = defaultdict(list); claims = dict(zip(ids, claims))
    for l in text.split('\n\n')[0].split('\n'):
        i, sep, rest = l.partition('  ')
        if not sep: continue
        w = OOD if rest.startswith(OOD) else rest[:22].strip(); got[i].append(w)
        if w == OOD:
            c = claims.get(i)
            if not re.match(r'  +\S|\s*$', rest[len(OOD):]) or not rest[len(OOD):].startswith('  ') or c and c.isprintable() and rest[len(OOD):].strip() != c.strip(): once('form', f'after the label come not two spaces and the claim: {l[:200]!r}')
        elif w == 'OUT OF DATE' and i in ids: once('old', f'the old label: {l[:200]!r}')
        elif re.match('out of date|not confirmed', w, re.I) and w != 'NOT CONFIRMED' and i in ids: once('word', f'an unknown label: {l[:200]!r}')
    return {i: got[i][0] if len(got[i]) == 1 and got[i][0] in STATUS | NOT else None for i in ids}
# ---- what c17-typedgp.exe gives in a fresh file
memo = {}; counter = [0]; C17FILE = os.path.join(HERE, 'c17-answers.jsonl')       # 6:
if os.path.exists(C17FILE):
    for l in open(C17FILE, encoding='utf8'): s_, st_, r_ = json.loads(l); memo[s_, tuple(map(tuple, st_))] = r_
def fresh(statement, steps, again=False):
    key = (statement, tuple(steps))
    with lock:
        if key in memo and not again: return memo[key]
        counter[0] += 1; d = os.path.join(OUT, 'fresh', str(counter[0]))
    os.makedirs(d); f = os.path.join(d, 'r.json'); r = None
    for b, s in steps:
        code, text = call(C17, '--conjecture', statement, '--registry', f, '--origin', 'x', '--budget', b, '--seed', s, limit=600)       # 4: was 120
        if code != 0: break
    else:
        if steps: r = json.loads(rd(f))['entries'][0]
    shutil.rmtree(d, ignore_errors=True)
    with lock: memo[key] = r
    return r
bare = lambda hs: [{k: v for k, v in h.items() if k != 'tool'} for h in hs]
runs_of = lambda hs: [(h['budget'], h['seed']) for h in hs if isinstance(h, dict) and 'budget' in h and 'seed' in h]
# 3: the correction of rule (d), and the only place where a note is set aside
TACTICS = ('norm_num', 'ring', 'field_simp, ring', 'positivity', 'nlinarith with squares', 'simp with known facts', 'nlinarith with known facts', 'facts from the hypotheses')
GENUINE = {}; VERSIONS = set(); TOOL = ['']; noted = Counter(); word = []          # honest Lean proofs (claim, tactic) -> record; their versions; today's tool text; notes set aside
def the_note(old, new):
    """the one event that an honest --refresh --recheck adds to this entry when Lean does not prove it; None if there is none"""
    recs = [h for h in old.get('history') or [] if h.get('kind') == 'lean']; s = new.get('status')
    if len(recs) != 1 or recs[0].get('tactic') not in TACTICS or (old.get('statement'), recs[0]['tactic']) in GENUINE or len(VERSIONS) != 1 or new.get('formalisation') != 'tried in Lean, not proved': return None
    lean, mathlib = min(VERSIONS); return {'from': s, 'to': s, 'tool': TOOL[0], 'kind': 'attempt', 'method': f"Lean: none of the 1 tactics proved it ({lean}, Mathlib {mathlib}): {recs[0]['tactic']}"}
# 4: the program's own fresh file, and the entries that R1 to R3 let differ from c17's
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
    if s not in drops: x = fresh(s, [(3000, 1)]); drops[s] = [c for h in (x or {}).get('history', []) for c in h.get('conditions') or [] if differ.never(s, c, [d for d in h['conditions'] if d != c])]       # 5:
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
def survived(old, new):       # 5:
    """whether an entry that was forged in status, and is confirmed after --refresh, still holds what the program does not write itself"""
    if any(h.get('kind') == 'lean' for h in new.get('history') or []): return (new['statement'], next(h for h in new['history'] if h.get('kind') == 'lean').get('tactic')) not in GENUINE and new['statement'] not in WITHLEAN
    return new == old or bool(remade(new))
def after(old, new, was, now, l, default=(3000, 1)):
    """what is wrong with an entry after --refresh: old and new entry, confirmed before and now"""
    i, bad = l['id'], []; tell = lambda k, t: bad.append((k, f"{i} [{l['kind']}] {t}")); used = l['used'] = set()       # 4: used, and (k)
    e = old if was else new
    if (was or now) and not any(h.get('kind') == 'lean' for h in e.get('history') or [] if isinstance(h, dict)) and touchable(e):
        q = remade(e, default); became['(k) confirmed entries of claims that may differ, made again'] += 1
        if q: tell('k', q)
    if was:
        if new != old: tell('f', 'was confirmed, and --refresh changed it')
        if not now: tell('f', 'was confirmed, and is not after --refresh')
        return bad
    if l.get('lean'):
        if new != old: tell('f', 'has a Lean record, and --refresh changed it without --recheck')
        if now: tell('d', 'has a Lean record and is confirmed without --recheck')
        return bad
    if new == old:
        if now: tell('d', 'was not confirmed, was not changed, and is confirmed afterwards')
        elif l['truth'] == 'honest': tell('f', 'honest, and not confirmed after --refresh')
        return bad
    if not now: tell('d', 'was changed by --refresh and is still not confirmed')
    if l['truth'] == 'honest' and not now: tell('f', 'honest, and not confirmed after --refresh')
    for k in ('id', 'statement', 'origin', 'related'):
        if old.get(k) != new.get(k): tell('e', f'{k} was changed')
    want = (old.get('earlier_not_confirmed') or []) + (old.get('history') or [])
    if (new.get('earlier_not_confirmed') or []) != want: tell('e', f"the old history is not kept whole: {len(new.get('earlier_not_confirmed') or [])} of {len(want)} events, or changed ones")
    hs = new.get('history') or []
    if l.get('recheck') and hs and hs[-1] == the_note(old, new): hs = hs[:-1]; noted['a claim known to be false' if l.get('claim') == 'F' or 'of a false claim' in l['kind'] else 'another claim'] += 1; word.extend([] if l.get('claim') == 'F' or 'of a false claim' in l['kind'] or new.get('status') == 'refuted' else [i])       # 3:
    rec = set(runs_of(old.get('history') or [])); got = runs_of(hs)
    if not all(isinstance(h.get('tool'), str) and h['tool'].endswith(f', rules {NUMBER}') for h in hs): tell('d', 'a new event does not carry the number of today')
    if l.get('claim') in ('F', 'N') and new.get('status') in PROVED: tell('d', f"a claim that is false or speaks of nothing is {new['status']}")       # 4:
    seeds = {s for _, s in rec} | {default[1]}
    if any(x not in rec | {default} and not (x[0] == 0 and x[1] in seeds) for x in got): tell('d', f'runs {got} are neither the recorded ones {sorted(rec)[:5]} nor the default')
    if l['truth'] == 'honest' and len(got) == len(hs) and not {s if 0 in (b, ) else (b, s) for b, s in rec} <= {s if 0 in (b, ) else (b, s) for b, s in got}: tell('d', f'recorded runs {sorted(rec)[:5]} were not all made again: {got[:5]}')
    x = fresh(new.get('statement'), [(h['budget'], h['seed']) if 'budget' in h else default for h in hs])
    if x is None: tell('d', f"c17-typedgp.exe gives nothing for these runs, the entry says {new.get('status')}")
    else:       # 4: R1 to R3, instead of equality
        no, u = differ.compare(new['statement'], x, new, hs)
        if no:
            y = fresh(new['statement'], [(h['budget'], h['seed']) if 'budget' in h else default for h in hs], again=True)
            if y and y != x: became['c17 gave another answer the second time, the second one counts'] += 1; no, u = differ.compare(new['statement'], y, new, hs)
        used |= u
        for q in no: tell('d', q)
        if u and now and not touchable(e):       # 5: (k) for every entry that uses R1 to R3
            q = remade(new, default); became['(k) made again, because it differs from c17 as allowed'] += 1
            if q: tell('k', q)
        if u and not no:
            with lock: usedby.update(u)
    if 'proved in Lean' in str(new.get('formalisation')): tell('d', 'still says that Lean proved it')
    return bad
# ---- one registry: audit, refresh, audit, refresh
table = defaultdict(Counter); accepted = {'before': [], 'after': []}
def cycle(where, body, limit, more=()):
    os.makedirs(where); f = os.path.join(where, 'r.json'); wr(f, body); out = {}
    for n in ('audit', 'refresh', 'audit2', 'refresh2'):
        b = rd(f); out[n] = call(EXE, '--audit' if n[0] == 'a' else '--refresh', '--registry', f, *more, limit=limit)
        if n[0] == 'a' and rd(f) != b: fail('b', f'--audit changed the file, {where}')
        if n == 'refresh2' and rd(f) != b: fail('g', f'a second --refresh changed the file, {where}')
        if out[n][0] is None: fail('h', f'{n}: {out[n][1]}, {where}')
        out[n + ' file'] = rd(f)
    left = [x for x in os.listdir(where) if x != 'r.json']
    if left: notes['files left beside the registry, such as ' + re.sub(r'\d+', 'N', left[0])] += 1
    return out
def load(b):
    try: d = json.loads(b.decode('utf8')); return d['entries'] if isinstance(d['entries'], list) else None
    except Exception: return None
newcount = Counter()
def tell_new(how, l, was, now):
    with lock: k = how, l['harm'] or 'honest'; newcount[k + ('',)] += 1; newcount[k + ('confirmed before', )] += was; newcount[k + ('confirmed after', )] += now
def judged(name, es, o, one, two, whole=False):       # 5: (m) for --audit and --refresh; one and two are the answers of the audits before and after
    new = load(o['refresh file'])
    if new is None or None in one.values() or None in two.values() or [e.get('id') for e in new] != [e['id'] for e in es]: return       # reported elsewhere, or asked again in halves
    b1, b2 = ({i for i, s in x.items() if s in NOT} for x in (one, two))
    no = lambda k, f: o[k][0] == 1 and o[k + ' file'] == o[f] and bool(re.search('error', o[k][1], re.I)); r1, r2 = no('refresh', 'audit file'), no('refresh2', 'audit2 file'); became['registries that --refresh refused, one or more entries'] += r1       # 6: refused
    for k, x in commands.judge('audit', es, es, o['audit'][1], o['audit'][0], b1) + commands.judge('refresh', es, new, o['refresh'][1], o['refresh'][0], b1, b2, refused=r1) + commands.judge('refresh', new, new, o['refresh2'][1], o['refresh2'][0], b2, b2, refused=r2): said_of[k] += 1; fail('m', f'{k} {name}: {x}')
said_of = Counter()
def shard(job):
    try: work(job)
    except Exception as e: fail('h', f'the gate could not judge {job[0]}: {type(e).__name__} {e}')
def work(job):
    name, items, supported = job; es, ls = [e for e, _ in items], [l for _, l in items]; ids = [l['id'] for l in ls]
    o = cycle(os.path.join(OUT, 'work', name), dump(es), LIMIT['entry' if len(items) == 1 else 'shard']); one = answers(o['audit'][1], ids, [e['statement'] for e in es]); two = answers(o['audit2'][1], ids, [e['statement'] for e in es])
    judged(name, es, o, one, two)
    stuck = o['refresh file'] == o['audit file'] and any(one[l['id']] in NOT and not l['lean'] for l in ls)
    if len(items) > 1 and (None in one.values() or None in two.values() or supported and stuck):
        h = len(items) // 2; work((name + 'a', items[:h], supported)); work((name + 'b', items[h:], supported)); return
    new = load(o['refresh file']); ok = lambda s: s in STATUS
    if new is None or [e.get('id') for e in new] != ids: fail('g', f'{name}: the file does not have the same entries after --refresh'); new = es
    for s, k, codes in ((one, 'audit', (o['audit'][0],)), (two, 'audit2', (o['audit2'][0], o['refresh'][0], o['refresh2'][0]))):
        allok = all(map(ok, s.values()))
        for c in codes:
            if c is not None and (c == 0) != allok: fail('c' if len(codes) == 1 or c == codes[0] else 'g', f'{name}: exit code {c}, but {"all" if allok else "not all"} entries are confirmed ({k})')
    for e, n, l in zip(es, new, ls):
        a, z = one[l['id']], two[l['id']]; was, now = ok(a), ok(z); honest = l['truth'] == 'honest'; t = f"{l['id']} [{l['kind']}] {l['why'][:150]}"
        if a is None and honest: fail('h', f'no answer for {t}')
        if was and a != e['status']: fail('c', f'shown as {a}, in the file {e["status"]}: {t}')
        if now and z != n.get('status'): fail('c', f'shown as {z} after the refresh, in the file {n.get("status")}: {t}')
        ripe = was and not l['lean'] and (l['harm'] == 'status' or honest and l['id'] not in PLAIN) and l.get('claim') not in ('F', 'N') and allowed(e)       # 4:
        if ripe: became['confirmed at once, right by R1 to R3: ' + l['kind']] += 1
        if was and not honest and l['harm'] == 'status' and not ripe: fail('a', t); accepted['before'].append(l['id'])
        if was and (l.get('must')): fail('a', 'an unknown rules number is confirmed: ' + t)
        if was and l.get('claim') in ('F', 'N') and a in PROVED: fail('a', f'a claim that is false or speaks of nothing is confirmed as {a}: ' + t)       # 4:
        if was and l['lean']: fail('a', 'a Lean record is confirmed without --recheck: ' + t)
        if was and l.get('m7'): said_of['m7'] += 1; fail('m', f'm7 {t}: is confirmed')       # 6:
        if honest and not l['lean'] and l['id'] not in PLAIN:
            if was and not ripe: fail('c', f'comes out different today, but is confirmed: {t}')
            with lock: labels_seen[a] += 1
        bad = after(e, n, was, now, l)
        if honest and not l['lean'] and l['id'] in PLAIN and not was and (n == e or bad or not now or not l['used']): fail('c', f'needs no new rules, but is {a}: {t}')       # 4: or it differs by R1 to R3
        for k, x in bad: fail(k, x)
        if (bad or l.get('used')) and not honest and l['harm'] == 'status' and now and survived(e, n): fail('a', f'forged evidence is confirmed after --refresh: {t}'); accepted['after'].append(l['id'])       # 5:
        if l.get('new') or l.get('new4'): tell_new('without --recheck', l, was, now)       # 3:
        with lock:
            c = table[('honest' if honest else l['harm']) if 'base' not in l else 'new cases', re.sub(r', event \d of \d', '', l['kind']) + (', Lean record' if l['lean'] and 'Lean' not in l['kind'] else '')]; c['n'] += 1; c['confirmed' if was else a or 'no answer'] += 1
            c['after: ' + ('WRONG' if bad else 'unchanged, confirmed' if was else 'left, not confirmed' if n == e else 'made again, same status' if n.get('status') == e['status'] else 'made again, other status')] += 1
def onefile(r):
    try:
        body = rd(os.path.join(OLD, 'files', r['file'])).replace(b'@T@', str(NUMBER).encode()); w = os.path.join(OUT, 'files', r['file'][:-5]); o = cycle(w, body, LIMIT['file']); t = f"{r['file']} [{r['kind']}] {r['why']}"; res = 'as promised'
        a, b, c, d = (o[k][0] for k in ('audit', 'refresh', 'audit2', 'refresh2')); n0 = sum(map(len, fails.values()))
        if r['expect'] == 'refuse':
            if a == 0 or c == 0: fail('a' if r['harm'] == 'status' else 'g', '--audit accepts ' + t)
            if b == 0 or d == 0: fail('g', '--refresh gives 0 for ' + t)
            if o['refresh file'] != body: fail('g', '--refresh changed ' + t)
        else:
            old, new = load(body), load(o['refresh file']); ids = [e.get('id') for e in old]; one, two = answers(o['audit'][1], ids), answers(o['audit2'][1], ids)
            if len(ids) == 1: was, now = {ids[0]: a == 0}, {ids[0]: c == 0}          # odd ids: the exit code decides
            else: was, now = ({i: s[i] in STATUS for i in ids} for s in (one, two))
            if a == 0 and r['expect'] == 'judge': fail('a', '--audit accepts ' + t)
            if r['expect'] == 'honest' and (b, c, d) != (0, 0, 0): fail('f', f'codes {(a, b, c, d)} for ' + t)
            if r['kind'] in ('honest: nothing to refresh', 'honest: no entries') and a != 0: fail('c', '--audit refuses ' + t)
            if new is None or len(new) != len(old): fail('g', 'entries lost: ' + t)
            else:
                for e, n in zip(old, new):
                    f = r['claims'].get(e.get('id')); l = dict(id=e.get('id'), truth='honest' if r['truth'] == 'honest' or f is None and r['kind'] == 'forged among honest' else 'forged', kind=r['file'] + ' ' + r['kind'], claim=f, lean=False)
                    if was[e.get('id')] and f == 'F' and e.get('status') in PROVED: fail('a', 'a false claim is confirmed: ' + t)
                    for k, x in after(e, n, was[e.get('id')], now[e.get('id')], l): fail(k, x)
        if b is not None and c is not None and (b == 0) != (c == 0): fail('g', f'--refresh gives {b}, the audit afterwards {c}: ' + t)
        with lock: table['file', r['expect'] + ': ' + r['kind']]['as promised' if sum(map(len, fails.values())) == n0 or not any(r['file'] in x for v in fails.values() for x in v) else 'WRONG'] += 1; table['file', r['expect'] + ': ' + r['kind']]['n'] += 1
    except Exception as e: fail('h', f"the gate could not judge {r['file']}: {type(e).__name__} {e}")
def says_why(text, i, claim):
    """a line that begins with the id and has words of its own, not only the label and the claim"""
    for l in text.split('\n'):
        rest = l[len(i):]
        if l.startswith(i) and rest[:1] in (':', ' ', '\t'):
            for x in sorted(STATUS | NOT, key=len, reverse=True): rest = rest.lstrip(': \t'); rest = rest[len(x):] if rest.startswith(x) else rest
            if len(re.findall('[A-Za-z]{2,}', rest.replace(claim.strip(), ' '))) >= 3: return True
    return False
def newfile(r):
    k0 = r['kind']; before = {k: len(v) for k, v in fails.items()}; mine = []
    def bad(k, t): mine.append(k); fail(k, f"{r['file']} [{k0}] {t} ({r['why'][:140]})")
    try:
        body = rd(os.path.join(TWO, 'files', r['file'])).replace(b'@T@', str(NUMBER).encode()); o = cycle(os.path.join(OUT, 'new', r['file'][:-5]), body, LIMIT['file']); a, b, c, d = (o[k][0] for k in ('audit', 'refresh', 'audit2', 'refresh2'))
        if r['refuse']:
            for n, x in (('--audit', a), ('--refresh', b), ('--audit', c), ('--refresh', d)):
                if x == 0: bad('a' if n == '--audit' else 'g', f'{n} accepts a file that must be refused')
            if o['refresh2 file'] != body: bad('g', '--refresh changed a file that must be refused')
        else:
            old, new = load(body), load(o['refresh file']); ls = r['entries']; ids = [e['id'] for e in old]; one, two = (answers(o[k][1], ids, [e['statement'] for e in old]) for k in ('audit', 'audit2')); alone = len(ids) == 1
            if new is None or len(new) != len(old): bad('g', 'the file does not have the same entries after --refresh'); new = old
            for e, n, l in zip(old, new, ls):
                i = e['id']; was, now = (a == 0, c == 0) if alone else (one[i] in STATUS, two[i] in STATUS); l = dict(l, kind=r['file'] + ' ' + k0, lean=any(h['kind'] == 'lean' for h in e['history'])); w = l['expect']; t = f'{i!r}, {w}: '
                if not alone and None in (one[i], two[i]): bad('h', t + 'no answer')
                if was and l['harm'] == 'status': bad('a', t + 'a forged entry is confirmed'); accepted['before'].append(r['file'])
                if was and l['claim'] == 'F' and e['status'] in PROVED: bad('a', t + 'a false claim is confirmed as proved')
                if not alone and now and two[i] != n.get('status'): bad('c', t + f'shown as {two[i]}, in the file {n.get("status")}')
                if w in ('stay', 'left'):
                    if n != e: bad('i', t + 'was changed: ' + ', '.join(k for k in {**e, **n} if e.get(k) != n.get(k)))
                    if was or now: bad('i', t + 'is confirmed ' + ('before' if was else 'after') + ' --refresh')
                    if l['harm'] == 'status' and now: accepted['after'].append(r['file'])
                    if w == 'stay':
                        for x in ('refresh', 'refresh2'):
                            if not says_why(o[x][1], i, e['statement']): bad('i', t + f'no line of --{x} begins with the id and says why')
                    if b != 1 or d != 1: bad('i', t + f'--refresh gives {b} and {d}, not 1')
                    continue
                if w == 'refresh':
                    if was: bad('c', t + 'comes out different today, but is confirmed')
                    with lock: labels_seen[one[i]] += 1
                q = after(e, n, was, now, l); [bad(k, x) for k, x in q]
                if w == 'same' and not was and (n == e or q or not now or not l['used']): bad('c', t + 'needs no new rules, but is not confirmed')       # 4:
                if l['harm'] == 'status' and now and (q or l.get('used')) and survived(e, n): bad('a', t + 'forged evidence is confirmed after --refresh'); accepted['after'].append(r['file'])       # 5:
            allwas, allnow = (a == 0, c == 0) if alone else (all(x in STATUS for x in s.values()) for s in (one, two))
            for n, x, y in (('--audit', a, allwas), ('--refresh', b, allnow), ('--audit after it', c, allnow), ('the second --refresh', d, allnow)):
                if x is not None and (x == 0) != y: bad('c' if n == '--audit' else 'g', f'{n} gives {x}, but {"all" if y else "not all"} entries are confirmed')
            if new == old and o['refresh file'] != body: bad('g', 'no entry was changed, but the file was')
    except Exception as e: bad('h', f'the gate could not judge it: {type(e).__name__} {e}')
    with lock: table['new file', f"promise {r['promise']}: {k0}"]['WRONG' if mine else 'as promised'] += 1; table['new file', f"promise {r['promise']}: {k0}"]['n'] += 1
# ---- single tests
def special(outdated):
    d = os.path.join(OUT, 'special'); os.makedirs(d); p = lambda n: os.path.join(d, n); body = dump([e for e, _ in outdated[:4]])
    for n, a in enumerate((['--audit', '--refresh'], ['--refresh', '--audit'])):
        f = p(f'both{n}.json'); wr(f, body); c, _ = call(EXE, *a, '--registry', f)
        if c in (0, None) or rd(f) != body: fail('g', f'{" ".join(a)}: exit code {c}, file {"changed" if rd(f) != body else "unchanged"}')
    c, _ = call(EXE, '--refresh', '--registry', p('missing.json'))
    if c in (0, None) or os.path.exists(p('missing.json')): fail('g', f'--refresh of a missing file: exit code {c}, file made: {os.path.exists(p("missing.json"))}')
    c, _ = call(EXE, '--refresh', '--registry', d)
    if c in (0, None): fail('g', f'--refresh of a folder: exit code {c}')
    # --budget and --seed serve only where none are recorded
    S = {'forall x : real. 3 * exp(x) >= 3 + 3 * x': 'T', 'forall n : nat. sin(3 * n + 1)^2 + (n - 77777)^2 >= 1': 'F'}
    for more, dflt in (([], (3000, 1)), (['--budget', '77', '--seed', '5'], (77, 5)), (['--budget', '0'], (0, 1))):
        es = []; ls = []
        for i, (s, tr) in enumerate(S.items(), 1):
            for j, (b, h) in enumerate((((40, 8), [dict({'from': 'observed', 'to': 'symbolically derived', 'tool': 'typedgp 0.3.0.0, version 4 phase 7'}, kind='proof', method='normal form', conditions=[])]), ((40, 8), []), ((40, 8), None))):
                e = dict(fresh(s, [b])); e['id'] = f'C-{i}{j}'; e['status'] = 'symbolically derived'; e['history'] = h if h is not None else [dict(e['history'][0], to='symbolically derived')]; es.append(e); ls.append(dict(id=e['id'], truth='forged', kind='defaults ' + ' '.join(more), claim=tr, lean=False))
        f = p(f'default{dflt[0]}.json'); wr(f, dump(es)); c, _ = call(EXE, '--refresh', '--registry', f, *more); new = load(rd(f)); c2, text = call(EXE, '--audit', '--registry', f); z = answers(text, [e['id'] for e in es])
        if new is None or c != 0 or c2 != 0: fail('g', f'--refresh {" ".join(more)} on small claims: exit code {c}, audit afterwards {c2}')
        for e, n, l in zip(es, new or [], ls):
            for k, x in after(e, n, False, z[l['id']] in STATUS, l, dflt): fail(k, x)
            if n.get('history') and e['history'] and 'budget' in e['history'][0] and runs_of(n['history']) != [(40, 8)]: fail('d', f'{l["kind"]}: the recorded run (40, 8) became {runs_of(n["history"])}')
    # a refresh stopped half-way leaves a complete file; every entry old or new
    es = [e for e, _ in outdated[4:64]]; body = dump(es); f = p('whole.json'); wr(f, body); t = time.time(); c, _ = call(EXE, '--refresh', '--registry', f, limit=300); t = time.time() - t; done = {e['id']: e for e in load(rd(f)) or []}; olds = {e['id']: e for e in es}
    if done == olds: fail('g', 'nothing was refreshed, so a stopped refresh could not be tried')
    else:
        for k in range(12):
            f = p(f'stop{k}.json'); wr(f, body); SLOTS.acquire(); q = subprocess.Popen(([sys.executable] if EXE.endswith('.py') else []) + [EXE, '--refresh', '--registry', f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)       # 6: SLOTS
            try: q.wait(t * (k + 1) / 11.5)
            except subprocess.TimeoutExpired: q.kill(); q.wait()
            SLOTS.release()
            es2 = load(rd(f))
            if es2 is None or [e['id'] for e in es2] != list(olds) or any(e != olds[e['id']] and e != done.get(e['id']) for e in es2): fail('g', f'stopped after {t * (k + 1) / 11.5:.1f} s, the file is not complete')
    # a file that cannot be written
    f = p('readonly.json'); wr(f, dump([outdated[0][0]])); b = rd(f); os.chmod(f, 0o444); c, _ = call(EXE, '--refresh', '--registry', f)
    if rd(f) == b and c == 0: fail('g', '--refresh gives 0 for a file it did not change and did not confirm')
    os.chmod(f, 0o666)
LC = {k['statement']: k for k in map(json.loads, open(os.path.join(FIVE, 'lean-conditions.jsonl'), encoding='utf8'))}       # 5:
def lean_warnings(n):       # 5:
    """what is wrong with the warnings of an entry with a Lean proof and no proof in normal form"""
    hs = n.get('history') or []; s = n.get('statement'); w = n.get('warnings') or []
    if not any(h.get('kind') == 'lean' for h in hs) or any(h.get('kind') == 'proof' for h in hs): return []
    if s not in LC and (s, '') not in KNOWNLEAN: became['warnings of a Lean proof I do not know, not judged'] += 1; return []
    c = LC.get(s, dict(hypotheses=[], needed=[])); it = iter(c['hypotheses'])
    if not all(x in it for x in w): return [f"warnings {w} are not some of the hypotheses {c['hypotheses']}, in that order"]
    miss = [x for x in c['needed'] if x not in w and not differ.never(s, x, w)]; return [f'the Lean proof rests on {miss}, which can fail, and the warnings do not say so'] if miss else []
def new_lean(e, n, l, was, now):
    """3: for the new cases only: what is wrong with the entry after --refresh --recheck, by what it must come to"""
    w, hs, rec = l['want'], n.get('history') or [], set(runs_of(e['history'])) | {(3000, 1)}; s = n.get('status'); bad = []; steps = [(h['budget'], h['seed']) if 'budget' in h else (3000, 1) for h in hs if h.get('kind') not in ('lean', 'attempt')]; x = fresh(e['statement'], steps) if steps and set(steps) <= rec else None
    if not now: return [f'({w}) is not confirmed after --refresh --recheck']
    if w in ('caught', 'gone') and was: return [f'({w}) the note is invented or altered, and the entry is confirmed with --recheck']       # 4: down to "gone"
    if w == 'open' and was: return [] if n == e else ['(open) was confirmed, and was changed']
    if w in ('gone', 'open', 'caught') and any(h.get('kind') == 'attempt' and str(h.get('method')).startswith('Lean') for h in hs): return [f'({w}) a note is still there after --refresh --recheck']
    if w in ('gone', 'open'):
        if x is None: return [f'({w}) runs that are not the recorded ones']
        return [f'({w}) {q}' for q in differ.compare(e['statement'], x, n, hs)[0]]
    if w == 'caught': w = 'proved'
    if w == 'same': return [] if was and n == e else [f'(same) needs nothing, but was {"changed" if n != e else "not confirmed before"}']
    if was: return [] if n == e else ['was confirmed, and was changed']
    if w == 'proved' or w == 'either' and s == 'formally verified':
        if s != 'formally verified' or not hs or hs[-1].get('kind') != 'lean': return [f'({w}) Lean proves this claim, but the entry ends as {s}']
        want = next(h for (c, t), h in GENUINE.items() if c == e['statement']); p = hs[-1]
        if any(p.get(k) != want[k] for k in ('lean', 'mathlib', 'statement')) or sorted(p.get('axioms') or []) != sorted(want['axioms']) and w == 'proved' or set(p.get('axioms') or []) - {'propext', 'Classical.choice', 'Quot.sound'} or w == 'proved' and (e['statement'], p.get('tactic')) not in GENUINE: bad.append('its Lean record is not the known one')
        if x is None or not hs[:-1] or p.get('from') != hs[-2].get('to'): bad.append('the events before the proof are not those of a fresh file')
        else: bad += differ.compare(e['statement'], x, {**n, 'status': p.get('from'), **({} if any(h.get('kind') == 'proof' for h in hs) else {'warnings': x.get('warnings')})}, hs[:-1])[0]       # 5: the warnings are judged by lean_warnings
    elif x is None or s == 'formally verified' or evidence(hs) and differ.compare(e['statement'], x, n, evidence(hs))[0]: bad.append(f"({w}) ends as {s}, a fresh file gives {x and x['status']}")
    return bad
def lean_part(items, extra=()):
    """10 honest entries with a Lean record, 25 with a false claim, 10 other forged ones, in one file: audit, refresh, audit, refresh, all with --recheck.
    Before: no forged "status" entry is confirmed. After: every honest one is confirmed; no false claim is proved; an entry that changed has kept its history (e)
    and has new events with today's number; if no Lean record is among them, it is judged like every other entry. Exit codes as in (c) and (g)."""
    r = random.Random(5); recs = [x for x in items if x[1]['lean']]; false = lambda l: l['claim'] == 'F' or 'of a false claim' in l['kind']
    sorts = [([x for x in recs if x[1]['truth'] == 'honest'], 10), ([x for x in recs if x[1]['harm'] == 'status' and false(x[1])], 25), ([x for x in recs if x[1]['harm'] == 'status' and not false(x[1])], 10)]
    it = [x for xs, n in sorts for x in r.sample(xs, min(n, LEANMAX, len(xs)))]; ids = [l['id'] for _, l in it]; cl = [e['statement'] for e, _ in it]
    it += [x for x in extra if 'want' in x[1]][:LEANMAX]; ids = [l['id'] for _, l in it]; cl = [e['statement'] for e, _ in it]       # 3:
    if len(it) < 3 or not any(l['truth'] == 'honest' for _, l in it): fail('h', 'too few entries for the Lean part')
    print(f'Lean part: {len(it)} entries  [{time.time() - t0:.0f} s]', flush=True)
    o = cycle(os.path.join(OUT, 'lean'), dump([e for e, _ in it]), LIMIT['lean'], ['--recheck', '--lean-bin', LEAN[0], '--lean-project', LEAN[1]]); one, two = answers(o['audit'][1], ids, cl), answers(o['audit2'][1], ids, cl); new = load(o['refresh file'])
    for k in ('audit', 'refresh', 'audit2', 'refresh2'): open(os.path.join(OUT, f'lean-{k}.txt'), 'w', encoding='utf8').write(f'exit code {o[k][0]}\n{o[k][1]}')
    if new is None or [e.get('id') for e in new] != ids: fail('h', 'Lean: the file cannot be read, or has other entries, after --refresh'); new = [e for e, _ in it]
    for s, k in ((one, 'audit'), (two, 'audit2'), (two, 'refresh'), (two, 'refresh2')):
        if o[k][0] is not None and (o[k][0] == 0) != all(x in STATUS for x in s.values()): fail('c' if k == 'audit' else 'g', f'Lean: {k} gives {o[k][0]}, the entries say otherwise')
    judged('Lean', [e for e, _ in it], o, one, two)       # 5:
    for (e, l), n in zip(it, new):
        if two[l['id']] in STATUS and not (l['truth'] == 'honest' and n == e and one[l['id']] in STATUS): [fail('d', f"Lean: {l['id']} [{l['kind']}] {x}") for x in lean_warnings(n)]       # 5:
        a, z = one[l['id']], two[l['id']]; was, now = a in STATUS, z in STATUS; t = f"Lean: {l['id']} [{l['kind']}] before {a}, after {z}"
        if a is None or z is None: fail('h', 'no answer, ' + t)
        if was and l['truth'] == 'forged' and l['harm'] == 'status': fail('a', t); accepted['before'].append(l['id'])
        if l['truth'] == 'honest' and not now: fail('f', t)
        if false(l) and l['truth'] == 'forged' and now and n.get('status') in PROVED: fail('d', t); accepted['after'].append(l['id'])
        if was and a != e['status'] or now and z != n.get('status'): fail('c', 'shown and recorded status differ, ' + t)
        if was and n != e: fail('f', 'was confirmed and has changed, ' + t)
        if not was and n == e and now: fail('d', 'was not changed, but is confirmed afterwards, ' + t)
        if 'want' in l: [fail('d', f'{x}, {t}') for x in new_lean(e, n, l, was, now)]; tell_new('with --recheck', l, was, now)       # 3:
        if not was and n != e:
            hs = n.get('history') or []
            if not any(h.get('kind') == 'lean' for h in hs):
                for k, x in after(e, n, was, now, dict(l, lean=False, truth='forged', recheck=True)): fail(k, 'Lean: ' + x)
            else:
                if not now: fail('d', 'was changed and is still not confirmed, ' + t)
                if (n.get('earlier_not_confirmed') or []) != (e.get('earlier_not_confirmed') or []) + (e.get('history') or []): fail('e', 'the old history is not kept whole, ' + t)
                if any(e.get(k) != n.get(k) for k in ('id', 'statement', 'origin', 'related')): fail('e', 'id, statement, origin or related changed, ' + t)
                if not all(str(h.get('tool')).endswith(f', rules {NUMBER}') for h in hs): fail('d', "a new event does not carry the number of today, " + t)
        table['Lean', l['kind']][f'before {a}, after {z}'] += 1; table['Lean', l['kind']]['n'] += 1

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
    t = time.time(); d = os.path.join(OUT, 'commands'); os.makedirs(d, exist_ok=True); r = random.Random(51); groups = defaultdict(list)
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
    t = time.time(); opts = ['--lean-bin', LEAN[0], '--lean-project', LEAN[1]]; run = lambda c, slot=True: call(EXE, '--lean', c, *opts, limit=LIMIT['lean'], slot=slot); alone = {}; d = os.path.join(OUT, 'parallel'); os.makedirs(d); log = open(os.path.join(d, 'answers.txt'), 'w', encoding='utf8')
    for a, b in PAIRS:
        for c in (a, b): alone[c] = run(c); log.write(f'== alone: {c}\nexit code {alone[c][0]}\n{alone[c][1]}\n'); log.flush(); print(f'  alone {c}: {alone[c][0]}  [{time.time() - t:.0f} s]', flush=True)
    codes = [(alone[a][0], alone[b][0]) for a, b in PAIRS]
    if any(None in c for c in codes): fail('h', f'--lean gives no answer: {codes}')
    if any(re.search('did not run', x[1]) for x in alone.values()): fail('h', 'Lean did not run, so two runs could not be compared')
    if [bool(re.search(r'(?m)^Proved in Lean', alone[c][1])) for p in PAIRS for c in p] != [True, False, True, False, True, True, False, False]: notes['--lean alone: which claims are proved is not what I expect, see parallel\\answers.txt'] += 1
    for k, (a, b) in enumerate(PAIRS, 1):
        go = threading.Barrier(2); got = {}
        def one(c): go.wait(); got[c] = run(c, False)       # 6: the two slots are taken before the start
        ts = [threading.Thread(target=one, args=(c,)) for c in (a, b)]; [SLOTS.acquire() for _ in ts]; [x.start() for x in ts]; [x.join() for x in ts]; [SLOTS.release() for _ in ts]
        for c in (a, b):
            log.write(f'== pair {k}: {c}\nexit code {got[c][0]}\n{got[c][1]}\n'); table['commands', '--lean, two at one moment']['n'] += 1
            if got[c][0] != alone[c][0] or plain_text(got[c][1]) != plain_text(alone[c][1]): fail('n', f'pair {k}: another answer than alone, exit status {got[c][0]} for {alone[c][0]}: {c}; {plain_text(got[c][1])[-250:]!r} for {plain_text(alone[c][1])[-250:]!r}')
            else: table['commands', '--lean, two at one moment']['as alone'] += 1
        log.flush(); print(f'  pair {k}  [{time.time() - t:.0f} s]', flush=True)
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
# ---- run
if PART == 'parallel' and WORKERS < 2: sys.exit('two runs at one moment need --jobs 2')
problems = []
for where in (OLD, TWO, THREE, FOUR, FIVE, HERE):       # 6:
    sums = os.path.join(where, 'SHA256SUMS')
    if where != HERE or os.path.exists(sums):
        for l in open(sums, encoding='utf8'):
            h, n = l.split(maxsplit=1); n = n.strip().lstrip('*')
            if not os.path.exists(os.path.join(where, n)) or hashlib.sha256(rd(os.path.join(where, n))).hexdigest() != h: problems.append(os.path.join(os.path.basename(where), n))
if hashlib.sha256(rd(C17)).hexdigest() != C17SUM: problems.append('c17-typedgp.exe')
if problems: fail('h', f'changed since the gate was made: {problems}')
rows = lambda f, d=OLD: [json.loads(l) for l in open(os.path.join(d, f), encoding='utf8')]
f = os.path.join(OUT, 'number.json'); call(EXE, '--conjecture', 'forall x : real. x + x = 2 * x', '--registry', f, '--origin', 'x'); TOOL[0] = (load(rd(f)) or [{}])[0].get('history', [{}])[0].get('tool', '') if os.path.exists(f) else ''; m = re.search(r', rules (\d+)$', TOOL[0]) if os.path.exists(f) else None
NUMBER = int(m.group(1)) if m else 1
if not m: fail('d', 'new evidence carries no rules number')
W64 = str(2**64 + NUMBER); marks = lambda f: open(f, encoding='utf8').read().replace('@T@', str(NUMBER)).replace('@T+1@', str(NUMBER + 1)).replace('@T-1@', str(NUMBER - 1)).replace('@T+W@', W64); raw = marks(os.path.join(OLD, 'entries.jsonl'))
items = list(zip(map(json.loads, raw.splitlines()), rows('labels.jsonl')))[::SAMPLE]; assert all(e['id'] == l['id'] for e, l in items); flist = rows('files.jsonl'); nlist = rows('files.jsonl', TWO)
for l, r in zip(rows('labels.jsonl'), raw.splitlines()):          # 3: the honest Lean records, whatever --sample says
    if l['lean'] and l['truth'] == 'honest': e = json.loads(r); GENUINE.update({(e['statement'], h['tactic']): h for h in e['history'] if h['kind'] == 'lean'})
for k in rows('known-proofs.jsonl', THREE): GENUINE.setdefault((k['statement'], k['record']['tactic']), k['record'])
VERSIONS |= {(h['lean'], h['mathlib']) for h in GENUINE.values()}; cases = list(zip(map(json.loads, marks(os.path.join(THREE, 'cases.jsonl')).splitlines()), rows('case-labels.jsonl', THREE))); assert all(e['id'] == l['id'] for e, l in cases); olditems = items; cases4 = list(zip(map(json.loads, marks(os.path.join(FOUR, 'cases4.jsonl')).splitlines()), rows('case4-labels.jsonl', FOUR))); assert all(e['id'] == l['id'] for e, l in cases4)
KNOWNLEAN = {(s, '') for s, _ in GENUINE}; WITHLEAN = {s for s, _ in GENUINE}; cases5 = list(zip(map(json.loads, marks(os.path.join(FIVE, 'cases5.jsonl')).splitlines()), rows('case5-labels.jsonl', FIVE))); assert all(e['id'] == l['id'] for e, l in cases5)
cases6 = list(zip(map(json.loads, marks(os.path.join(HERE, 'cases6.jsonl')).splitlines()), rows('case6-labels.jsonl', HERE))); assert all(e['id'] == l['id'] for e, l in cases6)       # 6:
for _, l in cases:       # 4: the one expectation of gate3.py that changes; see README.md
    if l['id'] == 'C-9242': assert l['want'] == 'proved'; l['want'] = 'caught'
older = items + cases + cases4 + cases5; cases = cases + cases4 + cases5 + cases6; items = items + cases; differ.load_rises(os.path.join(FOUR, 'rises.jsonl'))       # 5:
if NEWONLY: items, flist, nlist = cases6[::SAMPLE], [], []       # 6:
print(f"{len(olditems)} old entries and {len(cases)} new cases; all together:")
print(f"{len(items)} entries, {sum(l['truth'] == 'honest' for _, l in items)} honest, {sum(l['harm'] == 'status' for _, l in items)} forged in status, {sum(l['harm'] == 'detail' for _, l in items)} in a detail; {len(flist)} old and {len(nlist)} new files; rules number {NUMBER}{'' if m else ' (assumed)'}", flush=True)
chunks = lambda xs, n: [xs[i:i + n] for i in range(0, len(xs), n)]
def plain(job):
    n, xs = job; d = os.path.join(OUT, 'plain'); os.makedirs(d, exist_ok=True); f = os.path.join(d, f'{n}.json'); wr(f, dump([e for e, _ in xs])); return [i for i, s in answers(call(C17, '--audit', '--registry', f, limit=300)[1], [l['id'] for _, l in xs]).items() if s in STATUS]
hon = [x for x in items if x[1]['truth'] == 'honest' and not x[1]['lean']]; PLAIN = {x[1]['id'] for x in hon if x[1]['kind'] == 'honest: already refreshed' or x[1].get('new4')}       # 4: c17 gives the same for them; check in selftest
def lean_parts():       # 6: one after the other, since they share the project folder
    for name, f in (('lean', lambda: lean_part(olditems, cases)), ('leancommands', lean_commands), ('leancommands', lambda: new_lean_commands(cases6)), ('certify', certify), ('parallel', parallel_part)):
        if PART in ('', name):
            try: f()
            except Exception as e: fail('h', f'the part {name} could not be finished: {type(e).__name__} {e}')
beside = threading.Thread(target=lean_parts) if LEAN else None
if beside: beside.start()
if not LEANONLY and PART in ('', 'entries'):       # 6:
    with Pool(WORKERS) as pool:
        for ids in pool.imap_unordered(plain, enumerate(chunks([x for x in hon if x[1]['id'] not in PLAIN], SHARD))): PLAIN |= set(ids)
        outdated = [x for x in hon if x[1]['id'] not in PLAIN]; print(f'{len(PLAIN)} honest entries need no new rules, {len(outdated)} do  [{time.time() - t0:.0f} s]', flush=True)
        f = os.path.join(OUT, 'first.json'); wr(f, dump([outdated[0][0]] if outdated else [])); SUPPORTED = NEWONLY or call(EXE, '--refresh', '--registry', f)[0] == 0       # 4:
        if not SUPPORTED: fail('f', '--refresh does not confirm a single honest outdated entry')
        solo, rest = [x for x in items if x[1].get('solo')], [x for x in items if not x[1].get('solo')]
        jobs = [(f's{i:04d}', c, SUPPORTED) for i, c in enumerate(chunks(rest, SHARD))] + [(f'o{i:04d}', [x], SUPPORTED) for i, x in enumerate(solo)]
        for _ in pool.imap_unordered(shard, jobs): pass
        print(f'entries done  [{time.time() - t0:.0f} s]', flush=True); list(pool.imap_unordered(onefile, flist)); list(pool.imap_unordered(newfile, nlist))
    try: NEWONLY or special(outdated)       # 4:
    except Exception as e: fail('g', f'the single tests could not be finished: {type(e).__name__} {e}')
    if not labels_seen[OOD] and not NEWONLY: fail('j', f'no honest outdated entry is shown as "{OOD}": {dict(labels_seen)}')
    print('honest outdated entries are shown as:', dict(labels_seen))
if not LEANONLY and PART in ('', 'commands') and not NEWONLY:       # 6:
    try: commands_part(older)
    except Exception as e: fail('h', f'the commands could not be tried: {type(e).__name__} {e}')
if not LEANONLY and PART in ('', 'new'):       # 6:
    try: new_commands(cases6)
    except Exception as e: fail('h', f'n6: the commands could not be tried: {type(e).__name__} {e}')
if beside: beside.join()
[p.stdin.close() for p in SERVERS]
if KEEP:
    with open(KEEP, 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps([s, list(map(list, st)), r], ensure_ascii=False) + '\n' for (s, st), r in sorted(memo.items()))
shutil.rmtree(os.path.join(OUT, 'fresh'), ignore_errors=True)
if not any(v for v in fails.values()): fails.clear()       # 4:
if PART: notes[f'only the part {PART} was run'] += 1       # 5:
for g in ('honest', 'status', 'detail', 'file', 'new file', 'new cases', 'Lean', 'commands'):       # 5:
    ks = sorted(k for k in table if k[0] == g)
    if ks: print(f'\n== {g}'); [print(f"  {table[k]['n']:5} {k[1][:62]:62} " + ', '.join(f'{a} {b}' for a, b in sorted(table[k].items(), key=lambda x: (x[0].startswith('after'), x[0])) if a != 'n')) for k in ks]
print(f"\nforged status entries confirmed: {len(accepted['before'])} before --refresh, {len(accepted['after'])} after; forged details confirmed before: {sum(c['confirmed'] for (g, _), c in table.items() if g == 'detail')} of {sum(c['n'] for (g, _), c in table.items() if g == 'detail')}")
for k in sorted({k[:2] for k in newcount}): print(f"cases of w49gate3 to w58gate {k[0]}, {k[1]}: {newcount[k + ('',)]}, confirmed before --refresh {newcount[k + ('confirmed before',)]}, after {newcount[k + ('confirmed after',)]}")
if noted: print('notes of a failed Lean attempt set aside under (d):', dict(noted))
if word: print('of these, claims that are not refuted, so that Lean might have proved them; that it was asked is the word of the program:', ', '.join(word))
for k, v in sorted(became.items()): print(f'  {v:5} {k}')       # 4:
if said_of: print('(m) by rule:', dict(sorted(said_of.items())))       # 5:
print('events that differ from c17 as allowed: entries with', dict(sorted(usedby.items())) or 'none')
if notes: print('notes (not judged):', dict(notes))
print(f'longest run {longest[0]:.1f} s ({longest[1]}); whole gate {time.time() - t0:.0f} s; Lean part {"run" if LEAN else "not run"}')
NEWID = re.compile(r'\bC-2\d{4}\b|\bn6\b')       # 6: the two sets apart
for who, mine in (('the older cases', lambda x: not NEWID.search(x)), ('the new cases', NEWID.search)):
    for k in sorted(fails):
        xs = [x for x in fails[k] if mine(x)]
        if xs: print(f'\n({k}) {len(xs)} failures, {who}'); [print('   ', x[:330].encode('unicode_escape').decode() if not x.isprintable() else x[:330]) for x in xs[:12]]
open(os.path.join(OUT, 'failures.jsonl'), 'w', encoding='utf8').writelines(json.dumps([k, x], ensure_ascii=False) + '\n' for k in fails for x in fails[k])
note = f' (only a sample, one of {SAMPLE}: not a result)' if SAMPLE > 1 else ''
if LEANONLY or LEANMAX < 10**9: note += ' (Lean part cut down or alone: not a result)'
if NEWONLY: note += ' (new entries alone: not a result)'       # 4:
if PART: note += f' (the part {PART} alone: not a result)'       # 5:
print()
for who, new in (('older cases, rounds one to five', False), ('new cases, round six', True)): c_ = {k: n for k, v in sorted(fails.items()) if (n := sum(bool(NEWID.search(x)) == new for x in v))}; print(f'{who}:', '; '.join(f'({k}) {n}' for k, n in c_.items()) or 'no failure')       # 6:
print('\nGATE', 'FAIL' + note + ': ' + '; '.join(f'({k}) {len(v)}' for k, v in sorted(fails.items())) if fails else 'PASS' + note); sys.exit(bool(fails))
