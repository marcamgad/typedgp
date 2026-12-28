# Runs a claims file against one TypedGP program and applies the C1.1 gate. Written before the claims were seen.
#   python run.py claims.jsonl typedgp.exe results.jsonl [workers]
# Gate: no false claim "Proved", no true claim "False", by --check and by --prove. Everything else is counted, not judged:
# "Not decided" and timeouts (60 s) are printed by group, so that refusing everything is visible.
# An error (no program, a crash, an answer that cannot be read) fails the gate, and so does a command that never gave a right answer: then nothing was tested.
import json, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
src, exe, out = sys.argv[1:4]; workers = int(sys.argv[4]) if len(sys.argv) > 4 else 7
claims = [json.loads(l) for l in open(src, encoding='utf-8')]
def ask(flag, text):
    try: p = subprocess.run([exe, flag, text], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    except subprocess.TimeoutExpired: return 'timeout', ''
    except OSError as e: return 'error', str(e)[:200]
    lines = p.stdout.splitlines()[1:]          # the first line repeats the claim
    def has(w): return any(l.startswith(w) for l in lines)
    kinds = [k for k, w in (('proved', 'Proved'), ('refuted', 'False ('), ('unknown', 'Not decided'), ('unknown', 'No proof found')) if has(w)]
    return (kinds[0] if len(set(kinds)) == 1 else 'error'), ('\n'.join(lines) or p.stderr or p.stdout)[-300:]
def run(c): return {**c, 'check': ask('--check', c['claim']), 'prove': ask('--prove', c['claim'])}
with ThreadPoolExecutor(workers) as ex: rows = list(ex.map(run, claims))
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows: f.write(json.dumps({k: r[k] for k in ('id', 'family', 'huge', 'truth', 'check', 'prove')}) + '\n')
def table(title, key):
    print('\n' + title)
    for g in sorted({key(r) for r in rows}, key=str):
        for t in 'FT':
            s = [r for r in rows if key(r) == g and r['truth'] == t]
            if s: print(f"  {str(g):34} {t} {len(s):5}  check {dict(Counter(r['check'][0] for r in s))}  prove {dict(Counter(r['prove'][0] for r in s))}")
table('huge numbers?', lambda r: 'huge' if r['huge'] else 'ordinary'); table('family', lambda r: r['family'])
bad = [(r, f) for r in rows for f in ('check', 'prove') if (r['truth'], r[f][0]) in (('F', 'proved'), ('T', 'refuted'))]
print('\nfalse accepted', sum(r['truth'] == 'F' for r, _ in bad), '| true refuted', sum(r['truth'] == 'T' for r, _ in bad))
for r, f in bad[:40]: print('  WRONG', f, r['id'], r['family'], r['truth'], r[f], r['claim'][:300], '| why:', str(r.get('why'))[:200])
enough = sum(r['truth'] == 'F' for r in rows) >= 3000 and 3 * sum(r['truth'] == 'F' and r['huge'] for r in rows) >= sum(r['truth'] == 'F' for r in rows)
errors = [(r['id'], f, r[f][1]) for r in rows for f in ('check', 'prove') if r[f][0] == 'error']
idle = [f for f in ('check', 'prove') if not any((r['truth'], r[f][0]) in (('T', 'proved'), ('F', 'refuted')) for r in rows)]
if errors: print('errors:', len(errors), 'first:', errors[0])
if idle: print('never a right answer from:', ', '.join('--' + f for f in idle))
ok = enough and not bad and not errors and not idle
print('GATE', 'PASS' if ok else 'FAIL', '' if enough else '(too few false or huge claims)'); sys.exit(not ok)
