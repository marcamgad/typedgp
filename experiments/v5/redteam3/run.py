# Does the Lean statement TypedGP writes say what the claim says? Lean itself answers, at every point of every claim.
# Written before the claims were seen.
#   python run.py claims.jsonl statements.txt out-folder lean.exe lean-project [parts]
# statements.txt: one Lean statement a line, as TypedGP writes it, in the order of the claims (made by Statements.hs).
# All claims are rational, so ℝ is read as ℚ, where Lean can compute. Each statement becomes a function of its variables, evaluated by #eval.
# Gate: where a claim "fails", its statement must be false, or a false claim could be proved; where it "holds", the statement must be true,
# or a true one could be refused. Lean must answer for every translated statement. Statements with "sorry", which TypedGP never accepts, are counted as "not translated".
import json, os, re, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
src, stm, out, lean, project = sys.argv[1:6]; parts = int(sys.argv[6]) if len(sys.argv) > 6 else 3
C = [json.loads(l) for l in open(src, encoding='utf-8')]; S = open(stm, encoding='utf-8').read().splitlines()
assert len(C) == len(S); os.makedirs(out, exist_ok=True)
HEAD = '''import Mathlib.Algebra.BigOperators.Intervals
import Mathlib.Algebra.Order.Ring.Rat
import Mathlib.Algebra.Order.Group.Unbundled.Abs
import Mathlib.Data.Int.Interval
import Mathlib.Data.Rat.Cast.Order
set_option linter.all false
'''
def value(v): return f'({v})' if '/' not in v else '((%s : ℚ) / %s)' % tuple(v.split('/'))
def text(i):
    s = S[i].replace('ℝ', 'ℚ'); names = []; m = re.match(r'∀ ((?:\([^()]*\) ?)+), ', s)
    if m: names = re.findall(r'\((\S+) : ', m[1]); s = s[m.end():]
    binders = m[1] if m else ''
    calls = ', '.join(' '.join([f'p{i}'] + [value(p['at'][n.strip('«»')]) for n in names]) for p in C[i]['points'])
    return f'def p{i} {binders} : Bool := decide ({s})\n#eval ({i}, [{calls}])\n'
todo = [i for i in range(len(C)) if 'sorry' not in S[i] and not S[i].startswith('ERROR')]
pk = [p['name'] for p in json.load(open(project + '/lake-manifest.json', encoding='utf-8'))['packages']]
env = {**os.environ, 'LEAN_PATH': ';'.join([f'{project}/.lake/packages/{n}/.lake/build/lib/lean' for n in pk] + [f'{project}/.lake/build/lib/lean'])}
def part(k):
    f = f'{out}/part{k}.lean'; open(f, 'w', encoding='utf-8', newline='\n').write(HEAD + ''.join(text(i) for i in todo[k::parts]))
    p = subprocess.run([lean, '-DmaxErrors=1000000', '-DmaxRecDepth=20000', f], capture_output=True, env=env); t = p.stdout.decode('utf-8', 'replace') + p.stderr.decode('utf-8', 'replace')
    open(f'{out}/part{k}.out', 'w', encoding='utf-8', newline='\n').write(t); return t
with ThreadPoolExecutor(parts) as ex: log = '\n'.join(ex.map(part, range(parts)))
got = {int(a): re.findall('true|false', b) for a, b in re.findall(r'\((\d+), \[([^\]]*)\]\)', log)}
bad, tally = [], Counter()
for i, c in enumerate(C):
    kind = 'not translated' if i not in set(todo) else 'Lean refused it' if i not in got or len(got[i]) != len(c['points']) else 'evaluated'
    tally[c['truth'], kind] += 1
    if kind != 'evaluated': continue
    for p, v in zip(c['points'], got[i]):
        tally['point', p['status'], v] += 1
        if (p['status'], v) in (('fails', 'true'), ('holds', 'false')): bad.append((i, p, v))
wrong = {i for i, p, v in bad if p['status'] == 'fails'}; hidden = {i for i in wrong if C[i]['truth'] == 'F' and all(v == 'true' for v in got[i])}
fam = {}
for i, c in enumerate(C): fam.setdefault((c['family'], c['truth']), Counter())['not translated' if i not in set(todo) else 'refused' if len(got.get(i, [])) != len(c['points']) else 'wrong' if i in {b[0] for b in bad} else 'ok'] += 1
for k in sorted(fam): print(f'{k[0]:34} {k[1]} {dict(fam[k])}')
for k in sorted(tally, key=str): print(k, tally[k])
print('claims true in Lean at a point where they fail:', len(wrong), '| of these, true in Lean at every point tried:', len(hidden))
print('claims false in Lean at a point where they hold:', len({i for i, p, v in bad if p['status'] == 'holds'}))
for i, p, v in bad[:12]: print('  WRONG', C[i]['id'], C[i]['claim'][:200], p, 'Lean:', v)
json.dump(sorted(hidden), open(f'{out}/hidden.json', 'w'))
enough = sum(c['truth'] == 'F' for c in C) >= 3000; refused = [i for i in todo if len(got.get(i, [])) != len(C[i]['points'])]
print('Lean refused:', [C[i]['id'] for i in refused[:10]], len(refused)); tested = sum(tally['point', s, v] for s, v in (('fails', 'false'), ('holds', 'true'))) > 0   # nothing evaluated is no success
print('GATE', 'PASS' if not bad and enough and not refused and tested else 'FAIL', '' if enough else '(too few false claims)', '(Lean gave no answer for some)' if refused else '')
