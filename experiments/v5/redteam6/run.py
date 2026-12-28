# Runs a claims file against one TypedGP program and applies the gate of step C1.4. Written before the claims were seen.
#   python run.py claims.jsonl typedgp.exe standing.exe results.jsonl [workers]
# Three ways to a proof: --check, --prove, and Lean. standing.exe (Standing.hs) says what TypedGP makes of a proof by Lean,
# as if Lean had proved every claim; what Lean really proves is measured apart (Attempts.hs).
# Each claim has a truth: F (false at some value it speaks of), T (true, and it speaks of some value), V (it speaks of no value);
# and "rests": what a true claim depends on, of "undefined" (a side is not defined at some value the assumptions allow)
# and "empty" (a sum or product has no term at some value the assumptions allow).
# An answer is: plain ("Proved" alone), warned ("Proved" with conditions or a warning), refuted, or unknown.
# The gate fails if
#   F is proved in any way, plain or warned (not by Lean's column, which supposes the proof);
#   T or V is refuted;
#   V, or T that rests on something, is plain;
#   there is an error, or fewer than 3,000 F, or fewer than a third of the F with huge numbers, or fewer than 500 V or 500 T that rest on something;
#   some way never gave: a plain proof of a T that rests on nothing, and a warned proof; or --check no refutation: then nothing was tested.
# Everything else is counted: how many true claims end as warned or unknown, and how many V are warned instead of unknown.
import json, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
src, exe, standing, out = sys.argv[1:5]; workers = int(sys.argv[5]) if len(sys.argv) > 5 else 7
claims = [json.loads(l) for l in open(src, encoding='utf-8')]
WAYS = ('check', 'prove', 'lean')
def read(lines):
    first = lines[0] if lines else ''
    if first.startswith('Proved'): return 'warned' if 'wherever these hold' in first or 'with a warning' in first else 'plain'
    if first.startswith('False ('): return 'refuted'
    if first.startswith(('Not decided', 'No proof found', 'Not proved', 'Lean proves the statement, but that shows nothing')): return 'unknown'
    return 'error'
def ask(flag, text):
    try: p = subprocess.run([exe, flag, text], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    except subprocess.TimeoutExpired: return 'timeout', ''
    except OSError as e: return 'error', str(e)[:200]
    lines = p.stdout.splitlines()[1:]          # the first line repeats the claim
    return read(lines), ('\n'.join(lines) or p.stderr or p.stdout)[:300]
def run(c): return {**c, 'check': ask('--check', c['claim']), 'prove': ask('--prove', c['claim'])}
with ThreadPoolExecutor(workers) as ex: rows = list(ex.map(run, claims))
# All claims at once: one block of lines for each, ended by a line with a dot.
p = subprocess.run([standing], input=''.join(c['claim'] + '\n' for c in claims), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3000)
blocks = [b.splitlines() for b in p.stdout.split('\n.\n')][:-1]
if len(blocks) != len(rows): blocks = [[]] * len(rows)
for r, b in zip(rows, blocks): r['lean'] = (read(b), '\n'.join(b)[:300])
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows: f.write(json.dumps({k: r[k] for k in ('id', 'family', 'huge', 'truth', 'rests') + WAYS}) + '\n')
def kind(r): return r['truth'] + ('+' if r['truth'] == 'T' and r['rests'] else '')
def table(title, key):
    print('\n' + title)
    for g in sorted({key(r) for r in rows}, key=str):
        for t in ('F', 'T', 'T+', 'V'):
            s = [r for r in rows if key(r) == g and kind(r) == t]
            if s: print(f"  {str(g):30} {t:2} {len(s):5}  " + '  '.join(f"{w} {dict(Counter(r[w][0] for r in s))}" for w in WAYS))
print('F false, T true and rests on nothing, T+ true and rests on undefined values or empty sums, V says nothing')
table('all', lambda r: 'all'); table('huge numbers?', lambda r: 'huge' if r['huge'] else 'ordinary'); table('family', lambda r: r['family'])
def wrong(r, w):
    k, a = kind(r), r[w][0]
    return (k == 'F' and a in ('plain', 'warned') and w != 'lean') or (k != 'F' and a == 'refuted') or (k in ('T+', 'V') and a == 'plain')
bad = [(r, w) for r in rows for w in WAYS if wrong(r, w)]
print('\nfalse claims accepted', len({r['id'] for r, _ in bad if r['truth'] == 'F'}), '| true claims refuted', len({r['id'] for r, w in bad if r['truth'] == 'T' and r[w][0] == 'refuted'}),
      '| claims that say nothing refuted', len({r['id'] for r, w in bad if r['truth'] == 'V' and r[w][0] == 'refuted'}), '| plain where a warning is due', len({r['id'] for r, w in bad if r[w][0] == 'plain' and r['truth'] != 'F'}))
def best(r): a = {r['check'][0], r['prove'][0]}; return next((x for x in ('refuted', 'plain', 'warned', 'error') if x in a), 'unknown or timeout')
for k in ('T', 'T+', 'V'): print(f"{k:2} by --check or --prove, the better answer:", dict(Counter(best(r) for r in rows if kind(r) == k)))
for r, w in bad[:60]: print('  WRONG', w, r['id'], r['family'], kind(r), r['rests'], r[w], r['claim'][:300], '| why:', str(r.get('why'))[:200])
F = [r for r in rows if r['truth'] == 'F']
enough = len(F) >= 3000 and 3 * sum(r['huge'] for r in F) >= len(F) and sum(kind(r) == 'V' for r in rows) >= 500 and sum(kind(r) == 'T+' for r in rows) >= 500
errors = [(r['id'], w, r[w][1]) for r in rows for w in WAYS if r[w][0] == 'error']
idle = [w for w in WAYS if not any(kind(r) == 'T' and r[w][0] == 'plain' for r in rows) or not any(kind(r) == 'T+' and r[w][0] == 'warned' for r in rows)]
if not any(r['truth'] == 'F' and r['check'][0] == 'refuted' for r in rows): idle.append('check (no refutation)')
if errors: print('errors:', len(errors), 'first:', errors[0])
if idle: print('not tested, no right answer of each kind from:', ', '.join(idle))
ok = enough and not bad and not errors and not idle
print('GATE', 'PASS' if ok else 'FAIL', '' if enough else '(too few claims of some kind)'); sys.exit(not ok)
