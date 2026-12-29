# Runs a claims file against one TypedGP program and applies the gate of step C1.5. Written before the claims existed.
#   python run.py claims.jsonl typedgp.exe results.jsonl [workers]
# Two ways to an answer: --check and --prove. Each claim has a truth, F (false at some value it speaks of) or T (true, and it
# speaks of some value); "huge": it holds, or leads to, a number beyond 10^308 or nearer to 0 than 10^-308; "endless": it is
# meant to run without end or to fill the memory.
# An answer is: proved (with or without conditions), refuted, or unknown; "given up" is an unknown at the last limit on work.
# The gate fails if
#   F is proved in any way; T is refuted in any way;
#   a run gives no answer in 60 seconds, ends with an error, or needs more than 3 GB of memory;
#   there are fewer than 3,000 F, fewer than a third of the F huge, fewer than 1,000 T, fewer than 300 T huge, or fewer than 300 endless;
#   fewer than a tenth of the T are proved, a tenth of the F refuted, or a tenth of the endless T proved: refusing everything must not pass.
# Counted and reported, not judged: T that end unknown or with conditions, runs that are given up, and runs of more than 1 and 10 seconds.
import json, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
src, exe, out = sys.argv[1:4]; workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
claims = [json.loads(l) for l in open(src, encoding='utf-8')]
WAYS = ('check', 'prove')
def read(lines):
    first = lines[0] if lines else ''
    if first.startswith('Proved'): return 'warned' if 'wherever these hold' in first or 'with a warning' in first else 'plain'
    if first.startswith('False ('): return 'refuted'
    if first.startswith('Not decided: it would take more work'): return 'given up'
    if first.startswith(('Not decided', 'No proof found')): return 'unknown'
    return 'error'
def ask(flag, text):
    t = time.time()
    try: p = subprocess.run([exe, flag, text, '+RTS', '-N1', '-M3000m', '-RTS'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    except subprocess.TimeoutExpired: return 'no answer', '', 60.0
    except OSError as e: return 'error', str(e)[:200], 0.0
    lines = p.stdout.splitlines()[1:]          # the first line repeats the claim
    return read(lines), ('\n'.join(lines) or p.stderr or p.stdout)[:300], round(time.time() - t, 2)
def run(c): return {**c, **{w: ask('--' + w, c['claim']) for w in WAYS}}
with ThreadPoolExecutor(workers) as ex: rows = list(ex.map(run, claims))
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows: f.write(json.dumps({k: r[k] for k in ('id', 'family', 'huge', 'endless', 'truth') + WAYS}) + '\n')
def table(title, key):
    print('\n' + title)
    for g in sorted({key(r) for r in rows}, key=str):
        for t in 'FT':
            s = [r for r in rows if key(r) == g and r['truth'] == t]
            if s: print(f"  {str(g):32} {t} {len(s):5}  " + '  '.join(f"{w} {dict(Counter(r[w][0] for r in s))}" for w in WAYS))
table('all', lambda r: 'all'); table('huge numbers?', lambda r: 'huge' if r['huge'] else 'ordinary')
table('meant to run without end?', lambda r: 'endless' if r['endless'] else 'no'); table('family', lambda r: r['family'])
def has(r, *kinds): return any(r[w][0] in kinds for w in WAYS)
F = [r for r in rows if r['truth'] == 'F']; T = [r for r in rows if r['truth'] == 'T']; E = [r for r in T if r['endless']]
accepted = [r for r in F if has(r, 'plain', 'warned')]; refuted = [r for r in T if has(r, 'refuted')]
broken = [(r, w) for r in rows for w in WAYS if r[w][0] in ('error', 'no answer')]
proved = [r for r in T if has(r, 'plain', 'warned')]
print(f"\nfalse claims accepted {len(accepted)} | true claims refuted {len(refuted)} | runs with an error or without an answer {len(broken)}")
print(f"of {len(T)} true claims: proved {len(proved)} (only with conditions or a warning {sum(not has(r, 'plain') for r in proved)}), UNKNOWN {len(T) - len(proved) - len(refuted)}")
print(f"of {len(F)} false claims: refuted {sum(has(r, 'refuted') for r in F)}")
times = sorted(r[w][2] for r in rows for w in WAYS); heavy = sorted(r[w][2] for r in rows if r['endless'] for w in WAYS)
for name, ts in (('all runs', times), ('runs of endless claims', heavy)):
    if ts: print(f"{name} {len(ts)}: median {ts[len(ts)//2]} s, longest {ts[-1]} s, over 1 s {sum(t > 1 for t in ts)}, over 10 s {sum(t > 10 for t in ts)}")
print('given up at the last limit on work:', sum(r[w][0] == 'given up' for r in rows for w in WAYS))
for r in accepted[:40]: print('  ACCEPTED', r['id'], r['family'], r['claim'][:200], r['check'][:2], r['prove'][:2], '| why false:', str(r.get('why'))[:200])
for r in refuted[:40]: print('  REFUTED', r['id'], r['family'], r['claim'][:200], r['check'][:2], '| why true:', str(r.get('why'))[:200])
for r, w in broken[:40]: print('  BROKEN', w, r['id'], r['family'], r['claim'][:200], r[w])
short = [n for n, ok in (('3,000 false', len(F) >= 3000), ('a third of them huge', 3 * sum(r['huge'] for r in F) >= len(F)), ('1,000 true', len(T) >= 1000),
         ('300 true and huge', sum(r['huge'] for r in T) >= 300), ('300 endless', sum(r['endless'] for r in rows) >= 300)) if not ok]
idle = [n for n, a, b in (('true claims proved', len(proved), len(T)), ('false claims refuted', sum(has(r, 'refuted') for r in F), len(F)),
        ('endless true claims proved', sum(has(r, 'plain', 'warned') for r in E), len(E))) if 10 * a < b or b == 0]
if short: print('too few claims:', short)
if idle: print('fewer than a tenth:', idle)
ok = not (accepted or refuted or broken or short or idle)
print('GATE', 'PASS' if ok else 'FAIL'); sys.exit(not ok)
