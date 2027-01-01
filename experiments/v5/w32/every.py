"""Every table of two rows and two columns whose cells are empty, 3, 3.7, -2.5 or 1.234, in every style, each with true statements about it.
The answer must be the table without its incomplete rows, or a refusal. python every.py TYPEDGP.exe PART PARTS"""
import itertools, os, random, subprocess, sys, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); part, parts = map(int, sys.argv[2:4]); d = tempfile.mkdtemp(); jobs = {}
SEP = {' ': 'blank', ',': 'comma', ', ': 'comma', ' ,': 'comma', ';': 'semicolon', '; ': 'semicolon', '\t': 'tab', '|': '|'}
for cs in itertools.product(['', '3', '3.7', '-2.5', '1.234'], repeat=4):
    rows = [cs[:2], cs[2:]]
    for s, name in SEP.items():
        for comma in (False, True):
            for head in (False, True):
                if comma and not any('.' in c for c in cs): continue
                w = [[c.replace('.', ',') if comma else c for c in r] for r in rows]
                w = [[f'"{c}"' if comma and ',' in s and ',' in c else c for c in r] for r in w]
                text = ('p' + s + 'q\n' if head else '') + ''.join(s.join(r) + '\n' for r in w)
                full = [[float(c) for c in r] for r in rows if '' not in r]; drop = ['--drop-missing']
                for sayd, says, k in itertools.product((0, 1), (0, 1), (0, 1)):
                    if head and k: opts = ['--skip', '1', '--names', 'p,q']
                    elif head: opts = []
                    else: opts = ['--names', 'p,q'] if k else ['--vars', 'p']
                    opts = opts + drop + (['--decimal', 'comma' if comma else 'point'] if sayd else []) + (['--separator', name] if says else [])
                    jobs.setdefault((text, tuple(opts)), []).append(full)
jobs = sorted(jobs.items()); random.Random(1).shuffle(jobs); jobs = jobs[part::parts]
def one(j):
    i, ((text, opts), truths) = j; p = os.path.join(d, f'{i}.dat'); open(p, 'wb').write(text.encode())
    r = subprocess.run([exe, '--data', p, '--dump-data', *opts], capture_output=True, timeout=60)
    if r.returncode: return 'refused'
    got = [[float(x) for x in l.split()] for l in r.stdout.decode().splitlines() if l and l[0] != '#']
    return 'right' if all(got == t for t in truths) else 'right for one of two meanings' if got in truths else 'WRONG'
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, enumerate(jobs)))
print(f'part {part} of {parts}:', len(jobs), dict(Counter(res)))
bad = [(r, j) for r, j in zip(res, jobs) if r not in ('right', 'refused')]
for r, ((text, opts), truths) in bad[:12]: print(r, repr(text), ' '.join(opts), 'true:', truths)
sys.exit(bool(bad))
