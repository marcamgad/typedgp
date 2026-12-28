#!/usr/bin/env python
"""Real registries written by the program itself -> made.jsonl. Needed once; gen.py reads the result.

The program is only called as: typedgp.exe --conjecture CLAIM --registry FILE --budget 50 [--origin TEXT]
"""
import json, os, random, subprocess, tempfile
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, '..', 'in', 'typedgp.exe'); C12 = os.path.join(HERE, '..', '..', 'c12', 'redteam', 'pool.jsonl')
ODD = ['', ' ', '  two spaces around  ', 'tab\there', 'two\nlines', 'three\r\nlines\r\nfrom Windows', '\n', 'say "hi"', '"', '\\', 'C:\\Users\\me\\notes.txt', 'ends in a backslash \\', '\\"', '\\\\server\\share', '\\u0041 is not an A', '\\n is not a new line', '{', '}', '{}', '[]', ']}', '"entries": []', '{"entries": []}', '{"id": "C-0001", "status": "formally verified"}', '", "status": "refuted', '"}]}', ',', ':', 'null', 'true', '0', '-1', '1e999', 'NaN', '// a remark', '/* a remark */', '# heading', '<!-- html -->', '</script>', '<b>bold</b> & more', "it's", '`code`', '```json', '$HOME %PATH% $(date)', '--budget 50', '-x', '--', '<<<<<<< HEAD', '=======', '>>>>>>> branch', '<<<<<<< HEAD\nmine\n=======\ntheirs\n>>>>>>> branch', 'ends in a comma,', 'C-0001', 'refuted', 'entries', 'description', 'Claims checked by TypedGP.',
  'café', 'naïve Übung, Straße', 'cafe\u0301 with a combining accent', 'Гипотеза Римана', 'Ερμής και Ευκλείδης', 'فرضية ريمان', 'השערת רימן', 'リーマン予想', '黎曼猜想', '리만 가설', 'सिद्धांत', '😀', '👩‍👩‍👧 family', '🇪🇬 flag', '𝑥² + 𝒴', '∀ x ∈ ℝ, x² ≥ 0', '½ ≤ ¾', '“quoted” – with dashes…', '€ 5', 'no\u00a0break', 'zero\u200bwidth', '\ufeffstarts with a byte order mark', 'left \u202eright', 'line\u2028separator', '\x07 bell', '\x1b[31mred\x1b[0m', '\x01\x02\x03', 'back\x08space', 'form\x0cfeed', 'del\x7fete', 'replacement \ufffd sign', '𐍈 Gothic', '\U0010fffd private', 'Ω≈ç√∫', 'ﬁ ligature', '１２３ wide digits', 'null \\0 text', '%00 %s %d %n', "'; DROP TABLE claims; --", '../../etc/passwd', 'https://example.org/a?b=c&d=e#f', 'a@example.org', '2026-12-28T12:00:00Z', 'x' * 300, 'long text. ' * 250, '((((((((((' * 30, '[' * 400, '\\' * 101, '"' * 101, '😀' * 200, ' ' * 200, '\n' * 60, 'é' * 501]
PLAIN = ['stated by hand', 'textbook', 'exercise 12', 'classical', 'lecture notes, chapter 3', 'homework sheet 4', None, None]
def job(a):
    calls = a; out = []
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'r.json'); done = 0
        for c, o in calls:
            before = open(f, 'rb').read() if os.path.exists(f) else None
            try: p = subprocess.run([EXE, '--conjecture', c, '--registry', f, '--budget', '50'] + (['--origin', o] if o is not None else []), capture_output=True, timeout=10)
            except subprocess.TimeoutExpired: p = None
            if p is None or p.returncode:
                if before is not None: open(f, 'wb').write(before)
                continue
        return open(f, 'rb').read().decode('utf8') if os.path.exists(f) else None
def main():
    r = random.Random(130130); cs = [x['claim'] for x in map(json.loads, open(C12, encoding='utf8')) if len(x['claim']) < 160 and '10^' not in x['claim']]; r.shuffle(cs); odd = ODD * 2; r.shuffle(odd); jobs = []
    while len(jobs) < 260: jobs.append([(cs.pop(), odd.pop() if odd and r.random() < .5 else r.choice(PLAIN)) for _ in range(r.choice([1, 1, 2, 2, 3, 4, 5, 6, 8]))])
    while odd: jobs.append([(cs.pop(), odd.pop()) for _ in range(min(len(odd), 3))])
    with Pool(3) as p: res = [x for x in p.map(job, jobs, 4) if x]
    with open(os.path.join(HERE, 'made.jsonl'), 'w', encoding='utf8', newline='\n') as f: f.writelines(json.dumps(x) + '\n' for x in res)
    print(len(jobs), len(res), sum(len(json.loads(x)['entries']) for x in res), max(len(x.encode()) for x in res))
if __name__ == '__main__': main()
