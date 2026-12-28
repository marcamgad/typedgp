# Can TypedGP lose what is in a registry file? Written before the files were seen.
#   python run.py typedgp.exe folder out-folder
# folder: files/ and files.jsonl (file, truth: damaged or intact, kind, why), as described in README.md.
# Each file is copied and "--conjecture" is run on the copy. The label is used only to demand that intact files are accepted. For every file:
#   exit 0: this program's own strict reader finds in the new file everything the old one held (an entry may only gain history), plus the claim;
#   exit 1: the copy is unchanged, byte for byte, an error is printed, and no other file is left behind.
#   Anything else, a crash or a time limit included, fails. A file the strict reader refuses may not be accepted.
# Then: programs stopped at random moments while writing, and programs writing at the same time.
import json, os, random, shutil, subprocess, sys, time
from collections import Counter, defaultdict
from multiprocessing.pool import ThreadPool
exe, src, out = sys.argv[1:4]; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); fail = []
CLAIM = 'forall x : real. x + 0 = x'; ARGS = ['--budget', '20', '--seed', '3', '--origin', 'gate']
def strict(b):
    def obj(kvs):
        if len({k for k, _ in kvs}) != len(kvs): raise ValueError('a field twice')
        return dict(kvs)
    def no(x): raise ValueError(x)
    return json.loads(b.decode('utf-8'), object_pairs_hook=obj, parse_constant=no)
def run(path, claim=CLAIM):
    try: p = subprocess.run([exe, '--conjecture', claim, '--registry', path, *ARGS], capture_output=True, timeout=60); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
    except Exception as e: return None, repr(e)
def lost(*a):
    try: return compare(*a)
    except Exception as e: return f'cannot be compared: {e!r}'
def compare(old, new, claims):
    try: a, b = strict(old), strict(new)
    except Exception as e: return f'not readable: {e}'
    if not isinstance(a, dict) or not isinstance(a.get('entries'), list): return 'was not a registry'
    if {k: v for k, v in a.items() if k != 'entries'} != {k: v for k, v in b.items() if k != 'entries'}: return 'something beside the entries changed'
    for x, y in zip(a['entries'], b['entries']):
        if x != y and not (isinstance(x, dict) and all(x[k] == y.get(k) for k in x if k not in ('status', 'formalisation', 'history')) and set(x) == set(y) and y['history'][:len(x['history'])] == x['history'] and len(y['history']) > len(x['history'])): return f'entry changed: {str(x)[:80]}'
    if len(b['entries']) < len(a['entries']): return 'entries missing'
    have = [e['statement'] for e in b['entries']]; return next((f'claim not recorded: {c}' for c in claims if c not in have), '')
def one(r):
    d = os.path.join(out, r['file'].replace('/', '_')); os.makedirs(d); path = os.path.join(d, 'r.json'); old = open(os.path.join(src, r['file']), 'rb').read(); open(path, 'wb').write(old)
    code, text = run(path); new = open(path, 'rb').read(); left = sorted(os.listdir(d))
    if code == 0: why = lost(old, new, [CLAIM]); res = 'LOST' if why else 'accepted'
    elif code == 1: why = '' if new == old and left == ['r.json'] and 'error' in text else f'changed: {new != old}, files: {left}, says: {text[-100:]}'; res = 'LOST' if new != old else 'BAD REFUSAL' if why else 'refused'
    else: why = f'exit {code}: {text[-200:]}'; res = 'LOST' if new != old else 'CRASH'
    if not why and r['truth'] == 'intact' and res != 'accepted': res, why = 'INTACT REFUSED', text[-200:]
    if not why and left != ['r.json']: res, why = 'LITTER', str(left)
    shutil.rmtree(d); return r, res, why
if __name__ == '__main__':
    rows = [json.loads(l) for l in open(os.path.join(src, 'files.jsonl'), encoding='utf-8')]
    with ThreadPool(6) as p: res = p.map(one, rows, chunksize=20)
    kinds = defaultdict(Counter)
    for r, x, _ in res: kinds[r['truth'], r['kind']][x] += 1
    for k, v in sorted(kinds.items()): print(f'  {k[0]:8} {k[1]:55} {dict(v)}')
    bad = [t for t in res if t[1] not in ('accepted', 'refused')]
    for r, x, why in bad[:25]: print('  WRONG', r['file'], r['kind'], '|', x, '|', why[:200])
    for t in ('damaged', 'intact'): print(f'  {t}:', dict(Counter(x for r, x, _ in res if r['truth'] == t)))
    if bad: fail.append(f'files: {len(bad)} wrong')
    if sum(r['truth'] == 'damaged' for r in rows) < 3000 or sum(r['truth'] == 'intact' for r in rows) < 1000: fail.append('too few files')
    # Stopped while running. The file must be the old one or a complete new one, every time.
    d = os.path.join(out, 'kill'); os.makedirs(d); path = os.path.join(d, 'r.json')
    raw = open(os.path.join(src, '..', 'in', 'discoveries.json'), 'rb').read(); open(path, 'wb').write(raw); t = time.time(); run(path); full = time.time() - t; rng = random.Random(5); seen = Counter()
    for i in range(300):
        open(path, 'wb').write(raw); p = subprocess.Popen([exe, '--conjecture', CLAIM, '--registry', path, *ARGS], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(rng.uniform(0, 1.05 * full)); p.kill(); p.wait(); now = open(path, 'rb').read(); why = '' if now == raw else lost(raw, now, [CLAIM]); seen['old' if now == raw else 'LOST' if why else 'new'] += 1
    print(f'\n  stopped at random moments of a run of {full:.2f} s:', dict(seen)); fail += ['stopped programs lose the file'] if seen['LOST'] else []; fail += ['stopping never hit both sides'] if not (seen['old'] and seen['new']) else []
    # At the same time. Every run that reports success must find its claim in the final file; nothing older may be missing.
    tally = Counter(); small = open(os.path.join(src, '..', 'in', 'conjectures.json'), 'rb').read()
    for i in range(40):
        d = os.path.join(out, f'race{i}'); os.makedirs(d); path = os.path.join(d, 'r.json'); open(path, 'wb').write(small); cs = [f'forall x : real. x + {k} = {k} + x' for k in range(1, 7)]
        with ThreadPool(6) as p: ans = p.map(lambda c: run(path, c), cs)
        done = [c for c, a in zip(cs, ans) if a[0] == 0]; why = lost(small, open(path, 'rb').read(), done); tally['LOST' if why else 'kept'] += 1; tally['succeeded'] += len(done); tally['refused'] += sum(a[0] == 1 for a in ans)
        if any(a[0] not in (0, 1) for a in ans): fail.append(f'race {i}: a crash')
    print('  six programs at once, 40 times:', dict(tally)); fail += ['programs at once lose results'] if tally['LOST'] else []; fail += ['nothing succeeded'] if not tally['succeeded'] else []
    print('\nGATE', 'FAIL ' + '; '.join(fail) if fail else 'PASS'); sys.exit(bool(fail))
