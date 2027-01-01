"""W04, gate "readers of claims fuzzed": damaged and oddly written claims.  python fuzz_claims.py typedgp.exe N SEED
1. Damaged claims: the program must answer or refuse in words, within 60 seconds: no crash, no message of the Haskell runtime, nothing but exit codes 0 and 1.
2. Claims of known truth, decided by exact fractions, written with odd blanks and needless brackets: a false one is never "Proved", a true one never "False"."""
import random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
exe, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = random.Random(seed)
SEEDS = ['forall x : real. x /= 1 => (x^2 - 1)/(x - 1) = x + 1', 'forall n : nat. sum(k = 0 .. n, k) = n*(n + 1)/2', 'forall x y : real. (x + y)^2 = x^2 + 2*x*y + y^2', 'sqrt(2)^2 = 2', 'zeta(2) = pi^2/6',
 'forall a b : rat. a < b => a < (a + b)/2', 'forall x : real. x > 0 => log(exp(x)) = x', 'forall n : nat. prod(k = 1 .. n, k) >= 1', 'forall x : real. abs(x) >= 0', 'forall z : complex. z*1 = z', 'sin(1)^2 + cos(1)^2 = 1', '1/3 + 1/6 = 1/2']
BITS = list('()+-*/^=<>.,:;!?|&%$#@~`\'"\\[]{} \t\n0123456789xnekpi') + ['=>', '/=', '<=', '>=', '..', 'forall ', ' : real. ', ' : nat. ', 'sum(', 'prod(', 'k = 0 .. n, ', 'sqrt(', 'zeta(', 'log(', '1e400', '1e-400', '^(-1)', '^99999999999', '0/0', '9' * 400, '\u00a0', '−', 'π', '∀', 'ß', '\u202e', '𝑥', '¼', '٣', '\ufeff', '-' * 60, '(' * 300, 'real', 'nat', 'NaN', 'Infinity', '0x1F', '1.5', '.5', '5.', '1_000']
def damage(s):
    for _ in range(R.choice([1, 1, 1, 2, 3, 6])):
        i, j = sorted(R.randrange(len(s) + 1) for _ in range(2)); r = R.random()
        s = s[:i] + R.choice(BITS) + s[i:] if r < .45 else s[:i] + s[min(j, i + R.randint(1, 4)):] if r < .65 else s[:i] + s[j:] + s[i:j] if r < .75 else s[:j] + s[i:j] * R.choice([1, 2, 40]) + s[j:] if r < .85 else s[:i] + R.choice(BITS) + s[i + 1:]
    return s[:6000].replace('\0', '')
def term(d):
    """Text, written oddly, and its exact value."""
    b = lambda: R.choice(['', '', ' ', '  ', '\t'])
    if d == 0 or R.random() < .15: q = R.randint(0, 30); t = R.choice([str(q), f'({b()}{q}{b()})', f'(({q}))', f'{q}.0' if R.random() < .3 else str(q)]); return t, F(q), 9
    o = R.choice('+-*/^-'); (s, x, p), (t, y, q) = term(d - 1), term(d - 1)
    if o == '/' and y == 0 or o == '^': e = R.randint(0, 3); return (s if p > 3 else f'({s})') + f'{b()}^{b()}{e}', x ** e, 3
    P = {'+': 1, '-': 1, '*': 2, '/': 2}[o]; s = s if p >= P and R.random() < .8 else f'({b()}{s}{b()})'; t = t if q > P and R.random() < .8 else f'({b()}{t}{b()})'
    return f'{s}{b()}{o}{b()}{t}', {'+': x + y, '-': x - y, '*': x * y, '/': x / y if y else 0}[o], P
OPS = {'=': lambda a, b: a == b, '/=': lambda a, b: a != b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '>=': lambda a, b: a >= b}
jobs = [('damaged', damage(R.choice(SEEDS)), None) for _ in range(n)]
for _ in range(n // 2):
    s, x, _ = term(R.randint(1, 4)); t, y, _ = term(R.randint(1, 3)) if R.random() < .5 else (f'({x.numerator}/{x.denominator})', x, 9); o = R.choice(list(OPS)); jobs.append(('odd', f'{s} {o} {t}', OPS[o](x, y)))
decided = [0]
def run(j):
    kind, text, truth = j; out = []
    for flag in ('--check', '--prove'):
        try: p = subprocess.run([exe, flag, text], capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: out.append('no answer in 60 s'); continue
        o = (p.stdout + p.stderr).decode('utf-8', 'replace'); body = '\n'.join(l for l in o.splitlines()[1:])
        if p.returncode not in (0, 1) or not o.strip() or re.search(r'CallStack|Prelude\.|stack overflow|Non-exhaustive|invalid argument|<<loop>>|heap overflow', o): out.append(f'exit {p.returncode}: {o[-200:]}')
        elif truth is not None and not ('Proved' in body or 'False (' in body): out.append('refused: ' + o[:120]) if o.startswith('error') else None
        elif truth is not None and (('Proved' in body and not truth) or ('False (' in body and truth)): out.append('WRONG: ' + body[:100])
        elif truth is not None: decided[0] += 1
    return out
with ThreadPoolExecutor(4) as p: res = list(p.map(run, jobs))
bad = [(j, o) for j, r in zip(jobs, res) for o in r]; serious = [b for b in bad if not b[1].startswith('refused')]
print(f"{n} damaged claims and {n // 2} oddly written ones ({sum(j[2] is True for j in jobs)} true, {sum(j[2] is False for j in jobs)} false), each with --check and --prove, seed {seed}")
for j, o in serious[:20]: print(ascii(j[1][:200]), '->', ascii(o))
print(f'{decided[0]} right verdicts on the {n // 2} claims, two ways each')
print(f'{len(bad) - len(serious)} well-formed claims refused'); [print(ascii(j[1][:200]), '->', ascii(o)) for j, o in bad if o.startswith('refused')][:5]
print(f"{len(serious)} crashes, hangs or wrong verdicts: {'PASS' if not serious else 'FAIL'}"); sys.exit(bool(serious))
