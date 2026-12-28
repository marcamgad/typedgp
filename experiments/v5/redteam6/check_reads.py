#!/usr/bin/env python
"""Does the program read every claim? Uses only the line "Claim: ..." of --check; its verdict is thrown away."""
import json, os, subprocess, sys, collections
from multiprocessing.pool import ThreadPool
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, '..', 'in', 'typedgp.exe')
def one(c):
    p = subprocess.Popen([EXE, '--check', c['claim']], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try: o, e = p.communicate(timeout=6)
    except subprocess.TimeoutExpired: p.kill(); o, e = p.communicate(); return (c['id'], 'reads') if b'Claim: ' in o else (c['id'], 'no answer in 6 s')
    return (c['id'], 'reads') if b'Claim: ' in o else (c['id'], 'not read: ' + e.decode('utf8', 'replace')[:200])
C = [json.loads(l) for l in open(os.path.join(HERE, 'claims.jsonl'), encoding='utf8')]; C = C[::int(sys.argv[1]) if len(sys.argv) > 1 else 1]
with ThreadPool(3) as p: R = p.map(one, C, 4)
print(collections.Counter(w.split(':')[0] for _, w in R)); [print(i, w) for i, w in R if w != 'reads'][:20]
