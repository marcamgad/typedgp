"""W32: random tables whose content is known, written in many styles, then read back by the program.
usage: python random_tables.py NEW.exe OLD.exe      (about 1 minute)
Part 1: header line; the numbers must come back exactly, or the file must be refused if a value is missing.
Since the third attack names between blanks are refused unless all are in quotes.
Part 2: no header line; no number may differ from what OLD read. NEW refuses more."""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
new, old = map(os.path.abspath, sys.argv[1:3]); d = tempfile.mkdtemp(); rnd = random.Random(20261231)
def run(exe, path, opts):
    r = subprocess.run([exe, '--data', path, '--dump-data'] + opts, capture_output=True, timeout=60)
    if r.returncode: return r.stdout.decode('utf-8', 'replace').splitlines()[0]
    return [[float(x) for x in l.split()] for l in r.stdout.decode().splitlines() if l and l[0] != '#']
def number(): return rnd.choice([lambda: rnd.randint(-999, 9999), lambda: round(rnd.uniform(-50, 50), rnd.randint(1, 6)), lambda: rnd.gauss(0, 1) * 10 ** rnd.randint(-8, 8)])()
def one(i):
    k = rnd.randint(2, 6); n = rnd.randint(1, 12)
    names = rnd.sample(['m', 'v', 'Mass', 'time', 'E', 'k_1', 'Temp', 'x', 'y', 'P', 'speed'], k)
    rows = [[number() for _ in names] for _ in range(n)]
    sep = rnd.choice([',', ';', '\t', ' ', ', ']); dec = sep == ';' and rnd.random() < .6; q = sep != ' ' and rnd.random() < .3
    order = rnd.sample(names, rnd.randint(2, k)); ins, tgt = order[:-1], order[-1]
    miss = set()
    if sep != ' ' and rnd.random() < .3:
        for _ in range(rnd.randint(1, 3)): miss.add((rnd.randrange(n), rnd.randrange(k)))
    def cell(r, c):
        if (r, c) in miss: return rnd.choice(['', 'NA', 'nan', ''])
        s = repr(rows[r][c]); s = s.replace('.', ',') if dec else s
        return f'"{s}"' if q else s
    head = [f'"{x}"' if q or rnd.random() < .2 else x + rnd.choice(['', ' (kg)', ' [m/s]']) if sep != ' ' else x for x in names]
    text = sep.join(head) + '\n' + ''.join(sep.join(cell(r, c) for c in range(k)) + '\n' for r in range(n))
    if rnd.random() < .5: text = text.replace('\n', '\r\n')
    raw = (b'\xef\xbb\xbf' if rnd.random() < .3 else b'') + text.encode()
    drop = rnd.random() < .5; used = [names.index(x) for x in order]
    bad = {r for r, c in miss if c in used}
    want = [[float(rows[r][c]) for c in used] for r in range(n) if r not in bad]
    p = os.path.join(d, f'h{i}.csv'); open(p, 'wb').write(raw)
    return p, ['--vars', ','.join(ins), '--target-column', tgt] + (['--drop-missing'] if drop else []), want, bad and not drop, dec, text
def part1(a):
    p, opts, want, refuse, dec, text = a; got = run(new, p, opts)
    if refuse: return ('ok refused' if isinstance(got, str) and 'missing' in got or isinstance(got, str) and 'decimal comma' in got else 'WRONG'), text, got
    if isinstance(got, str): return ('refused, names between blanks' if text[0] and ' ' in text.split('\n')[0] and 'names with blanks' in got else 'ok ambiguous' if dec and 'decimal comma' in got else 'ok nothing left' if not want else 'WRONG'), text, got
    return ('ok read' if got == want else 'WRONG'), text, got
def plain(i):
    k = rnd.randint(2, 4); lines = []; whole = rnd.choice([',', ' ', ', ', '\t', '  ']) if i % 2 else None
    for _ in range(rnd.randint(1, 8)):
        cs = [repr(number()) for _ in range(k)]
        if rnd.random() < .06: cs[rnd.randrange(k)] = rnd.choice(['', 'NA', '1.', '(5)', '.5', '+3', '1e5', 'nan', '0x10', '1,5'])
        s = whole or rnd.choice([',', ' ', ', ', '\t', '  ', ' , ']); lines.append(s.join(cs) + rnd.choice(['', '', '', ' ', ' # note', s]))
    p = os.path.join(d, f'p{i}.csv'); open(p, 'w', newline='').write('\n'.join(lines) + '\n')
    return p, ['--vars', ','.join('abcd'[:k - 1])], '\n'.join(lines), 'one separator' if whole else 'changing separators'
def part2(a):
    p, opts, text, kind = a; o, n = run(old, p, opts), run(new, p, opts)
    if isinstance(o, str): return 'old refused, new ' + ('refuses' if isinstance(n, str) else 'reads'), text, n, kind
    return ('same' if o == n else 'old read, new refuses' if isinstance(n, str) else 'DIFFERENT NUMBERS'), text, n, kind
from collections import Counter
with ThreadPoolExecutor(5) as ex:
    a = list(ex.map(part1, [one(i) for i in range(1500)])); b = list(ex.map(part2, [plain(i) for i in range(800)]))
print('with a header:', dict(Counter(x[0] for x in a))); [print('without,', w + ':', dict(Counter(x[0] for x in b if x[3] == w))) for w in ('one separator', 'changing separators')]
rest = [x for x in b if x[0] == 'old read, new refuses' and x[3] == 'one separator']
why = Counter('no number: ' + x[2].split(': ')[-1] if 'not a number' in x[2] else 'an empty cell inside a row' if 'value(s)' in x[2] else x[2] for x in rest); print('refused now with one separator, because of:', dict(why))
for x in [x for x in a if x[0] == 'WRONG'][:4] + [x for x in b if x[0] == 'DIFFERENT NUMBERS'][:4] + [x for x in rest if 'value(s)' in x[2]][:3]: print('---', x[0], '\n' + x[1][:300], '\n=>', str(x[2])[:200])
sys.exit(any(x[0] == 'WRONG' for x in a) or any(x[0] == 'DIFFERENT NUMBERS' for x in b))
