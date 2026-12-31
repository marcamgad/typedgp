"""Checks VERDICT.md: takes every failure of the fifth gate on p12.exe and decides it again without the gate's code. Reads texts and entries by itself.
usage: python verdict_check.py [folder for scratch]"""
import json, os, re, subprocess, sys, tempfile, collections
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(H); X = os.path.join(W, 'w50', 'p12.exe'); B = os.path.join(W, 'w51out', 'B'); OP = ['--budget', '300', '--seed', '7']
S = r'(observed|conjectured|refuted|symbolically derived|conditionally proved|formally verified)'
fl = [json.loads(l)[1] for l in open(os.path.join(B, 'failures.jsonl'), encoding='utf8')]
def run(f, *a):
    r = subprocess.run([X, *a, '--registry', f], capture_output=True); return r.returncode, (r.stdout + r.stderr).decode('utf8').replace('\r', '')
def entries(f): return {e['id']: e for e in json.load(open(f, encoding='utf8'))['entries']}
def confirmed(text, i): return bool(re.search(rf'(?m)^{i}\s+{S}\s\s', text))
T = tempfile.mkdtemp(dir=sys.argv[1] if len(sys.argv) > 1 else None); f = os.path.join(T, 'r.json'); out = collections.Counter(); right = collections.Counter(); cause = collections.Counter(); wrong = 0; seen = set(); alone = collections.Counter()
for x in fl:
    rule, name = x.split()[:2]; name = name.rstrip(':'); i = re.search(r'\b[BC]-\d+', x.split(': ', 1)[1]); cmd = re.search(r'--(conjecture|investigate|refresh)', x)[1]; i = i[0] if i else re.search(r'C-\d+', name)[0]
    if cmd == 'refresh':
        for g in ('w49gate3',):
            e = next(json.loads(l) for l in open(os.path.join(W, g, 'cases.jsonl'), encoding='utf8') if f'"{i}"' in l[:40]); e = e.get('entry', e)
        d = json.load(open(os.path.join(B, 'number.json'), encoding='utf8')); d['entries'] = [e]; json.dump(d, open(f, 'w', encoding='utf8'), ensure_ascii=False); t = open(f, 'rb').read(); c, o = run(f, '--refresh')
        ok = c == 1 and 'error:' in o and open(f, 'rb').read() == t and not re.search(S, o); out['refresh', 'GATE wrong: the file was refused, unchanged, exit 1, no status shown' if ok else '?'] += 1; wrong += not ok; continue
    if (name, i) not in seen:
        a = os.path.join(B, 'commands', name + 'a', 'r.json'); src = open(a, 'rb').read(); open(f, 'wb').write(src); old = entries(f); ids = [i] if i else list(old)
        op = [] if name.endswith('investigate0') else OP
        ac, at = run(f, '--audit', *op); c, o = run(f, *(['--conjecture', old[ids[0]]['statement']] if cmd == 'conjecture' else ['--investigate']), *op); new = entries(f); bc, bt = run(f, '--audit', *op); seen.add((name, i)); memo = dict(ac=ac, at=at, c=c, o=o, old=old, new=new, bt=bt); right[name, i] = memo
        for j in ids:
            why = [l for l in at.split('\n') if l.startswith(j + ':')]; cause[cmd, ' and '.join(sorted({re.search(r'formalisation|warnings|other', l + 'other')[0] for l in why}))] += 1
            # nothing forged survives: old history kept as it was, status the same, only right details, and the audit confirms it now
            keep = new[j]['history'][:len(old[j]['history'])] == old[j]['history'] and new[j]['status'] == old[j]['status'] and confirmed(bt, j); out['after the command', 'old history kept, status the same, confirmed' if keep else 'OTHER ' + j] += 1
            # the same entry alone, given to --investigate
            d = json.loads(src); d['entries'] = [old[j]]; json.dump(d, open(f, 'w', encoding='utf8'), ensure_ascii=False); q, _ = run(f, '--investigate', *op); alone[old[j]['status'], f'exit {q}, ' + ('changed' if entries(f)[j] != old[j] else 'unchanged')] += 1
    m = right[name, i]; j = i or next(iter(m['old'])); said = [l for l in m['o'].split('\n') if l.startswith(j)]
    bad = not confirmed(m['at'], j) and bool(re.search(rf'(?m)^{j}\s+NOT CONFIRMED', m['at']))
    ok = bad and {'m1': bool(re.search(S, ' '.join(said) + (m['o'] if cmd == 'conjecture' else ''))), 'm2': not any('NOT CONFIRMED' in l for l in said), 'm3': m['new'][j] != m['old'][j], 'm4': m['c'] == 0}[rule]
    out[cmd, 'PROGRAM wrong, ' + rule if ok else f'? {x}'] += 1; wrong += not ok
for n, c in (('decided', out), ('what the audit objects to, by file and entry', cause), ('the same entry alone, --investigate', alone)):
    print(n); [print(f'  {v:4} ', *k) for k, v in sorted(c.items(), key=str)]
print(len(fl), 'failures; not explained:', wrong)
